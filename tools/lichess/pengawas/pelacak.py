#!/usr/bin/env python3
"""Pelacak macet pengawas bot: token, poll API, keputusan restart per gim.

Dipisah dari pengawas.py agar modul supervisor tetap di bawah batas 250
SLOC. Isi modul ini keputusan murni (daftar API + waktu → gameId macet)
plus akses token/poll — tanpa subprocess atau sinyal — sehingga bisa
diuji tanpa jaringan dan tanpa proses anak.
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request

LOG = logging.getLogger("pengawas-bot")
URL_BERMAIN = "https://lichess.org/api/account/playing"


def baca_token() -> str:
    """Muat token dari lingkungan atau berkas .env; "" bila tak ada.

    Urutan sama dengan klien bot: ``$LICHESS_TOKEN``, ``./.env``,
    ``~/secrets/.env``. Nilai tak pernah dicatat ke log.
    """
    token = os.environ.get("LICHESS_TOKEN", "").strip()
    if token:
        return token
    for kandidat in (os.path.join(os.getcwd(), ".env"),
                     os.path.expanduser(os.path.join("~", "secrets", ".env"))):
        try:
            with open(kandidat, encoding="utf-8") as berkas:
                for baris in berkas:
                    kunci, sep, nilai = baris.partition("=")
                    if sep and kunci.strip() == "LICHESS_TOKEN":
                        return nilai.strip().strip('"').strip("'")
        except OSError:
            continue
    return ""


def ambil_bermain(token: str) -> list[dict] | None:
    """GET daftar gim berjalan; None bila token kosong/API gagal.

    ``None`` adalah sinyal "keputusan apa pun tak boleh diambil dari
    poll ini" — pemanggil (PelacakMacet) mengabaikannya.
    """
    if not token:
        return None
    req = urllib.request.Request(
        URL_BERMAIN, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as respons:
            data = json.load(respons)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as galat:
        LOG.warning("poll /api/account/playing gagal: %s", galat)
        return None
    daftar = data.get("nowPlaying") if isinstance(data, dict) else None
    return daftar if isinstance(daftar, list) else None


# Jeda tekan maksimum backoff restart per gim (detik).
TEKAN_MAKS_DETIK = 3600.0


class PelacakMacet:
    """Mesin keputusan macet murni: daftar API + waktu → gameId macet.

    Keadaan per gim adalah pasangan (fen terakhir, monotonic sejak fen
    itu pertama terlihat sebagai giliran kita). Gim dinyatakan macet
    bila ``isMyTurn`` dan FEN sama selama >= batas, kecuali gim itu
    sedang ditekan backoff restart (lihat ``tandai_restart``). FEN
    berubah, giliran lawan, atau gim hilang dari daftar mereset semua
    keadaan gim itu termasuk hitungan restart. Poll ``None`` (API
    gagal) tidak mengubah keadaan sama sekali.
    """

    def __init__(self, batas_macat_detik: float) -> None:
        self.batas = float(batas_macat_detik)
        self.keadaan: dict[str, tuple[str, float]] = {}
        self.tekan: dict[str, float] = {}  # gid -> monotonic: abaikan sampai
        self.jumlah_restart: dict[str, int] = {}  # gid -> kali jadi sebab restart

    def _lupakan(self, gid: str) -> None:
        """Buang semua keadaan gim: timer, penekanan, hitungan restart."""
        self.keadaan.pop(gid, None)
        self.tekan.pop(gid, None)
        self.jumlah_restart.pop(gid, None)

    def ditekan(self, gid: str, kini: float) -> bool:
        """True bila deteksi macet gim ini sedang ditekan backoff."""
        return kini < self.tekan.get(gid, float("-inf"))

    def sisa_tekan(self, gid: str, kini: float) -> float:
        """Sisa detik penekanan gim ini (0 bila tak ditekan)."""
        return max(0.0, self.tekan.get(gid, float("-inf")) - kini)

    def gim_ditekan(self, kini: float) -> list[str]:
        """gameId yang saat ini ditekan backoff."""
        return [g for g in self.tekan if self.ditekan(g, kini)]

    def periksa(self, daftar: list[dict] | None, kini: float) -> str | None:
        """gameId macet bila ada; None bila tidak / API gagal / ditekan."""
        if daftar is None:
            return None  # API gagal: jangan restart membabi buta
        macet: str | None = None
        terlihat: set[str] = set()
        for entri in daftar:
            if not isinstance(entri, dict):
                continue
            gid = str(entri.get("gameId", ""))
            if not gid:
                continue
            terlihat.add(gid)
            if not entri.get("isMyTurn"):
                self._lupakan(gid)  # giliran lawan: tak relevan
                continue
            fen = str(entri.get("fen", ""))
            lama = self.keadaan.get(gid)
            if lama is not None and lama[0] != fen:
                self.tekan.pop(gid, None)  # FEN bergerak: backoff selesai
                self.jumlah_restart.pop(gid, None)
            if lama is None or lama[0] != fen:
                self.keadaan[gid] = (fen, kini)  # (fen baru) mulai hitung
                continue
            if (kini - lama[1] >= self.batas and macet is None
                    and not self.ditekan(gid, kini)):
                macet = gid
        for gid in [g for g in self.keadaan if g not in terlihat]:
            del self.keadaan[gid]  # gim selesai/hilang: buang hitungan
        for gid in [g for g in self.tekan if g not in terlihat]:
            self._lupakan(gid)
        for gid in [g for g in self.jumlah_restart if g not in terlihat]:
            self._lupakan(gid)
        return macet

    def tandai_restart(self, gid: str, kini: float | None = None) -> None:
        """Catat restart sebab gim ini; tekan deteksi berikutnya.

        Restart ke-n menekan deteksi selama ``batas * 2**n`` detik
        (maks ``TEKAN_MAKS_DETIK``). Gim beracun — mis. tak bisa
        dimainkan via Bot API sehingga thread bot mati dalam 0,1 dtk
        dan cooldown sisi-bot (di memori proses) reset tiap restart —
        tidak boleh memicu restart bot tanpa akhir; bot tetap hidup
        melayani gim lain selama gim beracun ditekan.
        """
        if kini is None:
            kini = time.monotonic()
        lama = self.keadaan.pop(gid, None)
        if lama is not None:
            # Timer diam dihitung dari restart; FEN terakhir disimpan
            # agar perubahan FEN sesudah restart tetap membersihkan
            # penekanan (bukan dianggap kemunculan pertama).
            self.keadaan[gid] = (lama[0], kini)
        jumlah = self.jumlah_restart.get(gid, 0) + 1
        self.jumlah_restart[gid] = jumlah
        jeda = min(self.batas * (2 ** jumlah), TEKAN_MAKS_DETIK)
        self.tekan[gid] = kini + jeda
