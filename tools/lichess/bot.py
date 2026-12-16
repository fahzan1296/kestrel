#!/usr/bin/env python3
"""Bot Lichess Kestrel: terima/tolak tantangan + auto-seek khusus bot.

Langkah permainan dicari lewat sesi persisten ``mesin-host sesi`` dengan
batas waktu lunak adaptif dari sisa jam + increment (``batas_waktu`` di
mesin.py) dan bobot ``.knn``. Papan dipertahankan python-chess dari FEN
awal + daftar UCI. Auto-seek hanya menantang akun bot (kebijakan
``hanya_bot``), dipicu saat mulai, sesudah menolak tantangan, dan sesudah
permainan selesai — thread khusus menjaganya agar tidak spam (backoff per lawan + interval global).
Watermark per gim, papan terakhir, dan dedup kirim tinggal di aliran.py;
guard thread di berkas ini mencegah thread kedua untuk satu gim yang sama.
Parse argumen tinggal di cli/argumen.py (batas 250 SLOC modul ini).
"""

import argparse
import logging
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import chess  # noqa: E402

import aliran as modul_aliran  # noqa: E402
import klien as modul_klien  # noqa: E402
import kebijakan as modul_kebijakan  # noqa: E402
import mesin as modul_mesin  # noqa: E402
import cli.argumen as modul_cli  # noqa: E402

LOG = logging.getLogger("bot-lichess")


class BotLichess:
    """Satu akun bot: aliran event masuk, permainan, dan thread seek."""

    def __init__(self, argumen: argparse.Namespace) -> None:
        self.argumen = argumen
        self.klien = modul_klien.buat_klien()
        self.username = modul_klien.nama_pengguna(self.klien)
        self.konfig = modul_kebijakan.KonfigurasiKebijakan(
            hanya_bot=not argumen.semua_manusia, terima_rated=not argumen.tak_berrating,
            terima_kasual=True, jam_minimum_dtk=argumen.jam_min_dtk, jam_maksimum_dtk=argumen.jam_maks_dtk)
        self.model = modul_kebijakan.model_default(argumen.model)
        self.kunci = threading.Lock()
        self.permainan_aktif: set[str] = set()
        self.thread_permainan: dict[str, threading.Thread] = {}
        self.pending_cleanup: set[str] = set()
        self.penanda_air = modul_aliran.PenandaAir()
        self.pelacak_seek = modul_kebijakan.PelacakSeek(interval_global_dtk=float(getattr(argumen, "jeda_seek", 45) or 45))
        self.minta_seek = threading.Event()
        self.mulai_pada: dict[str, float] = {}  # monotonic dimulainya thread gim
        self.gagal_cepat: dict[str, int] = {}  # hitungan mati-cepat beruntun per gim
        self.diabaikan_sampai: dict[str, float] = {}  # cooldown adopsi rekonsiliasi
        self.rekonsiliasi_terakhir = 0.0  # monotonic rekonsiliasi terakhir
        self.seek_mundur_sampai, self.seek_gagal_beruntun = 0.0, 0  # mundur seek + streak 429


    # -- tantangan ------------------------------------------------------
    def tangani_tantangan(self, konten: dict) -> None:
        """Terima/tolak satu tantangan masuk sesuai kebijakan."""
        self._pastikan_keadaan()
        if konten.get("direction") != "in":
            return  # tantangan keluar milik thread seek
        with self.kunci:
            sibuk = bool(self.permainan_aktif)
        terima, alasan = modul_kebijakan.keputusan(konten, self.konfig, sibuk)
        cid = str(konten.get("id", ""))
        if terima:
            LOG.info("tantangan %s diterima", cid)
            try:
                self.klien.bots.accept_challenge(cid)
            except Exception as galat:  # noqa: BLE001 - API tak stabil
                LOG.warning("gagal menerima %s: %s", cid, galat)
        else:
            LOG.info("tantangan %s ditolak (%s)", cid, alasan)
            try:
                self.klien.bots.decline_challenge(cid, alasan or "generic")
            except Exception as galat:  # noqa: BLE001
                LOG.warning("gagal menolak %s: %s", cid, galat)
            # tolak → auto-seek: cari lawan bot baru segera
            self.minta_seek.set()

    # -- permainan ------------------------------------------------------
    def putar_permainan(self, game_id: str) -> None:
        """Alirkan satu permainan sampai selesai; kirim langkah kita."""
        # loop + watermark + dedup tinggal di aliran.py agar bisa diuji tanpa jaringan
        self._pastikan_keadaan()
        modul_aliran.putar_permainan(self, game_id)

    def _pastikan_keadaan(self) -> None:
        """Init guard/watermark bila objek dibuat tanpa __init__ (uji)."""
        # object.__new__ pada uji melewati __init__; atribut dibuat malas di sini
        if not hasattr(self, "kunci"): self.kunci = threading.Lock()
        if not hasattr(self, "permainan_aktif"): self.permainan_aktif = set()
        if not hasattr(self, "thread_permainan"): self.thread_permainan = {}
        if not hasattr(self, "pending_cleanup"): self.pending_cleanup = set()
        if not hasattr(self, "penanda_air"): self.penanda_air = modul_aliran.PenandaAir()
        if not hasattr(self, "minta_seek"): self.minta_seek = threading.Event()
        if not hasattr(self, "mulai_pada"): self.mulai_pada = {}
        if not hasattr(self, "gagal_cepat"): self.gagal_cepat = {}
        if not hasattr(self, "diabaikan_sampai"): self.diabaikan_sampai = {}
        if not hasattr(self, "rekonsiliasi_terakhir"): self.rekonsiliasi_terakhir = 0.0

    def _bersihkan_permainan(self, gid: str) -> None:
        """Cleanup pemilik thread: lepas guard + penanda gim ini di finally.

        Pemanggil adalah thread pemain gim itu sendiri (finally aliran).
        Batas diterima: thread yang menggantung di baca stream (klien tanpa
        timeout) tak pernah mencapai finally sehingga guard gim itu bertahan
        sampai proses keluar — perbaikan nyata ada di batas waktu stream
        (klien.py), diluar cakupan perbaikan ini.
        """
        self._pastikan_keadaan()
        kini = time.monotonic()
        with self.kunci:
            self.permainan_aktif.discard(gid)
            self.thread_permainan.pop(gid, None)
            self.pending_cleanup.discard(gid)
            mulai = self.mulai_pada.pop(gid, kini)
            hasil = modul_kebijakan.cooldown_mati_cepat(
                kini - mulai, self.gagal_cepat.get(gid, 0), kini)
            if hasil is None:
                self.gagal_cepat.pop(gid, None)
                self.diabaikan_sampai.pop(gid, None)
            else:
                self.gagal_cepat[gid], self.diabaikan_sampai[gid] = hasil
                LOG.warning("%s: thread mati cepat (%.1f dtk); adopsi diabaikan %.0f dtk",
                            gid, kini - mulai, hasil[1] - kini)
        self.penanda_air.hapus(gid)
        self.minta_seek.set()  # selesai → auto-seek lawan bot baru

    def tangani_game_finish(self, gid: str) -> None:
        """Tangani gameFinish tanpa merebut guard dari thread yang hidup."""
        # Bila thread gim masih hidup, hanya tandai pending-cleanup: thread
        # pemiliklah yang membersihkan guard di finally miliknya sendiri.
        # Membuang guard sekarang membuat rekonsiliasi memunculkan thread kedua.
        self._pastikan_keadaan()
        gid = str(gid or "")
        if not gid:
            return
        with self.kunci:
            utas = self.thread_permainan.get(gid)
            hidup = utas is not None and utas.is_alive()
            if hidup:
                self.pending_cleanup.add(gid)
                LOG.debug("gameFinish %s: thread hidup; pending-cleanup", gid)
            else:
                self.permainan_aktif.discard(gid)
                self.thread_permainan.pop(gid, None)
                self.pending_cleanup.discard(gid)
        if not hidup:
            self.penanda_air.hapus(gid)
        self.minta_seek.set()

    # -- auto-seek (khusus bot) -----------------------------------------
    def seek_sekali(self, kini: float | None = None) -> bool:
        """Tantang bot online pertama yang lolos backoff+interval global."""
        kini = time.time() if kini is None else kini
        if kini < getattr(self, "seek_mundur_sampai", 0.0): return False
        try:
            daftar = self.klien.bots.get_online_bots(limit=60)
            for entri in daftar or []:
                nama = str(entri.get("username", "") or "").lower()
                if not nama or nama == self.username or not self.pelacak_seek.boleh(nama, kini):
                    continue
                # Catat percobaan SEBELUM create: interval global maju pada
                # percobaan pertama, jadi satu siklus seek mengirim maks satu
                # create. Kegagalan create (dulu: continue ke bot berikut)
                # tak lagi menjadi burst puluhan create dalam hitungan detik
                # yang membakar kuota laju create sampai 429 beruntun.
                self.pelacak_seek.catat_seek(nama, kini)
                try:
                    hasil = self.klien.challenges.create(
                        entri.get("username", nama), rated=not self.argumen.tak_berrating,
                        clock_limit=self.argumen.jam, clock_increment=self.argumen.increment)
                except Exception as galat:  # noqa: BLE001
                    if modul_klien.batas_laju(galat):
                        self._tunda_seek(kini, galat)
                        return False
                    LOG.warning("auto-seek: tantang %s gagal; siklus berhenti: %s", nama, galat)
                    return False
                self.seek_gagal_beruntun = 0
                LOG.info("auto-seek: tantang bot %s -> %s", nama, hasil.get("id"))
                return True
        except Exception as galat:  # noqa: BLE001 - daftar bot putus di tengah iterasi
            LOG.warning("auto-seek gagal: %s", galat)
            self._tunda_seek(kini, galat)
        return False

    def _tunda_seek(self, kini: float, galat: Exception) -> None:
        """Mundur seek eksponensial sesudah 429/putus; WARNING terlihat."""
        self.seek_gagal_beruntun = getattr(self, "seek_gagal_beruntun", 0) + 1
        jeda = modul_klien.jeda_mundur(galat, self.seek_gagal_beruntun)
        self.seek_mundur_sampai = kini + jeda
        LOG.warning("auto-seek mundur %.0f dtk (gagal beruntun %d): %s", jeda, self.seek_gagal_beruntun, galat)

    def mulai_permainan(self, gid: str) -> bool:
        """Daftarkan permainan dan jalankan thread-nya bila belum aktif."""
        # cek-tambah guard atomic dalam satu kunci: hanya satu thread per gim
        self._pastikan_keadaan()
        with self.kunci:
            if gid in self.permainan_aktif:
                return False
            self.permainan_aktif.add(gid)
            utas = threading.Thread(
                target=self.putar_permainan, args=(gid,), daemon=True
            )
            self.thread_permainan[gid] = utas
            self.mulai_pada[gid] = time.monotonic()
            self.pending_cleanup.discard(gid)
        utas.start()
        return True

    def rekonsiliasi(self) -> None:
        """Selaraskan permainan aktif dari API bila event awal terlewat.

        Aliran event dapat kehilangan ``gameStart`` (mis. sambung ulang
        sesudah putus); tanpa rekonsiliasi bot diam selamanya padahal
        giliran tiba. Dipanggil tiap iterasi thread seek.
        """
        self._pastikan_keadaan()
        kini = time.monotonic()
        if kini - self.rekonsiliasi_terakhir < modul_kebijakan.JEDA_REKONSILIASI_MIN_DETIK:
            return  # jeda minimum: adopsi→mati→adopsi tak jadi storm API
        self.rekonsiliasi_terakhir = kini
        sesi = getattr(self.klien, "session", None)
        if sesi is None:
            return
        try:
            respons = sesi.get("https://lichess.org/api/account/playing", timeout=15)
            respons.raise_for_status()
            daftar = respons.json().get("nowPlaying", [])
        except Exception as galat:  # noqa: BLE001
            if modul_klien.batas_laju(galat):
                LOG.warning("rekonsiliasi kena batas laju; tunda 300 dtk: %s", galat); self.rekonsiliasi_terakhir = kini + 285.0
            else:
                LOG.debug("rekonsiliasi gagal: %s", galat)
            return
        for entri in daftar:
            gid = str(entri.get("gameId", ""))
            if not gid:
                continue
            if kini < self.diabaikan_sampai.get(gid, 0.0):
                LOG.debug("rekonsiliasi: %s diabaikan (cooldown adopsi)", gid)
                continue
            # mulai_permainan mengecek guard secara atomic: gim yang sudah
            # punya thread hidup tidak pernah dibuatkan thread kedua di sini
            if self.mulai_permainan(gid):
                LOG.info("rekonsiliasi: ambil alih permainan %s", gid)

    def utas_seek(self) -> None:
        """Thread seek: tantang bot saat idle, hormati jeda antarseek."""
        self._pastikan_keadaan()
        while True:
            self.rekonsiliasi()
            with self.kunci:
                idle = not self.permainan_aktif
            if idle:
                self.seek_sekali()
            # tunggu jeda, atau bangun segera bila diminta (tolak/selesai)
            if self.minta_seek.wait(timeout=max(5, self.argumen.jeda_seek, getattr(self, "seek_mundur_sampai", 0.0) - time.time())):
                self.minta_seek.clear()

    # -- loop utama -----------------------------------------------------
    def jalankan(self) -> None:
        """Aliran event masuk: tantangan dan awal/akhir permainan."""
        LOG.info("bot %s daring (mesin=%s model=%s kedalaman=%d)", self.username,
                 self.argumen.mesin, self.model or "(tanpa bobot)", self.argumen.kedalaman)
        threading.Thread(target=self.utas_seek, daemon=True).start()
        self.minta_seek.set()
        # aliran disupervisi klien: galat jaringan menyambung-ulang otomatis,
        # bot tak lagi mati total gara-gara satu stream putus (issue lapangan).
        for kejadian in modul_klien.aliran_event(self.klien):
            tipe = getattr(kejadian, "type", "")
            konten = getattr(kejadian, "content", {}) or {}
            LOG.debug("event masuk: %s", tipe)
            try:
                if tipe == "challenge":
                    self.tangani_tantangan(konten)
                elif tipe == "gameStart":
                    gid = str(konten.get("id") or konten.get("gameId", ""))
                    if not gid:
                        continue
                    self.mulai_permainan(gid)
                elif tipe == "gameFinish":
                    self.tangani_game_finish(str(konten.get("id", "")))
            except Exception as galat:  # noqa: BLE001 - satu event tak boleh mati
                LOG.warning("event %s gagal: %s", tipe, galat)


def main() -> int:
    """Titik masuk bot; delegasi ke cli.argumen.main(BotLichess)."""
    return modul_cli.main(BotLichess)


if __name__ == "__main__":
    sys.exit(main())
