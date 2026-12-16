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
        self.model = self._model_default(argumen.model)
        self.kunci = threading.Lock()
        self.permainan_aktif: set[str] = set()
        self.thread_permainan: dict[str, threading.Thread] = {}
        self.pending_cleanup: set[str] = set()
        self.penanda_air = modul_aliran.PenandaAir()
        self.pelacak_seek = modul_kebijakan.PelacakSeek(interval_global_dtk=float(getattr(argumen, "jeda_seek", 45) or 45))
        self.minta_seek = threading.Event()

    @staticmethod
    def _model_default(model_arg: str) -> str | None:
        """Pilih berkas bobot: argumen, lalu lokasi artefak, lalu repo."""
        if model_arg:
            return model_arg if os.path.isfile(model_arg) else None
        for kandidat in (
            "/tmp/models/kestrel-1.knn",
            os.path.join(os.getcwd(), "models", "kestrel-1.knn"),
        ):
            if os.path.isfile(kandidat):
                return kandidat
        return None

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

    def _bersihkan_permainan(self, gid: str) -> None:
        """Cleanup pemilik thread: lepas guard + penanda gim ini di finally.

        Pemanggil adalah thread pemain gim itu sendiri (finally aliran).
        Batas diterima: thread yang menggantung di baca stream (klien tanpa
        timeout) tak pernah mencapai finally sehingga guard gim itu bertahan
        sampai proses keluar — perbaikan nyata ada di batas waktu stream
        (klien.py), diluar cakupan perbaikan ini.
        """
        self._pastikan_keadaan()
        with self.kunci:
            self.permainan_aktif.discard(gid)
            self.thread_permainan.pop(gid, None)
            self.pending_cleanup.discard(gid)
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
        try:
            daftar = self.klien.bots.get_online_bots(limit=60)
        except Exception as galat:  # noqa: BLE001
            LOG.warning("auto-seek gagal: %s", galat)
            return False
        for entri in daftar or []:
            nama = str(entri.get("username", "") or "").lower()
            if not nama or nama == self.username or not self.pelacak_seek.boleh(nama, kini):
                continue
            try:
                hasil = self.klien.challenges.create(
                    entri.get("username", nama), rated=not self.argumen.tak_berrating,
                    clock_limit=self.argumen.jam, clock_increment=self.argumen.increment)
            except Exception as galat:  # noqa: BLE001
                LOG.debug("tantang %s gagal: %s", nama, galat)
                continue
            self.pelacak_seek.catat_seek(nama, kini)
            LOG.info("auto-seek: tantang bot %s -> %s", nama, hasil.get("id"))
            return True
        return False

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
            self.pending_cleanup.discard(gid)
        utas.start()
        return True

    def rekonsiliasi(self) -> None:
        """Selaraskan permainan aktif dari API bila event awal terlewat.

        Aliran event dapat kehilangan ``gameStart`` (mis. sambung ulang
        sesudah putus); tanpa rekonsiliasi bot diam selamanya padahal
        giliran tiba. Dipanggil tiap iterasi thread seek.
        """
        sesi = getattr(self.klien, "session", None)
        if sesi is None:
            return
        try:
            respons = sesi.get("https://lichess.org/api/account/playing", timeout=15)
            respons.raise_for_status()
            daftar = respons.json().get("nowPlaying", [])
        except Exception as galat:  # noqa: BLE001
            LOG.debug("rekonsiliasi gagal: %s", galat)
            return
        for entri in daftar:
            gid = str(entri.get("gameId", ""))
            if not gid:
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
            if self.minta_seek.wait(timeout=max(5, self.argumen.jeda_seek)):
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


def argumen_baris() -> argparse.Namespace:
    """Parse argumen baris perintah bot."""
    parser = argparse.ArgumentParser(description="Bot Lichess Kestrel (auto-seek khusus bot)")
    parser.add_argument("--mesin", default="build/mesin-host", help="binari mesin")
    parser.add_argument("--model", default="", help="berkas .knn (kosong=otomatis)")
    parser.add_argument("--kedalaman", type=int, default=128, help="kedalaman maks cari ID")
    parser.add_argument("--batas-detik", type=float, default=30.0, help="timeout cari")
    parser.add_argument("--jam", type=int, default=300, help="clock.limit seek (dtk)")
    parser.add_argument("--increment", type=int, default=3, help="clock.increment seek")
    parser.add_argument("--jam-min-dtk", type=int, default=0, help="batas bawah jam terima")
    parser.add_argument("--jam-maks-dtk", type=int, default=0, help="batas atas jam terima")
    parser.add_argument("--tak-berrating", action="store_true",
                        help="seek/tolak berlawanan: kasual saja")
    parser.add_argument("--semua-manusia", action="store_true", help="terima manusia juga (lawan kebijakan baku hanya-bot)")
    parser.add_argument("--jeda-seek", type=int, default=45, help="jeda antar-seek (dtk)")
    return parser.parse_args()


def main() -> int:
    """Titik masuk bot; mengembalikan 0 saat aliran event berakhir bersih."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    bot = BotLichess(argumen_baris())
    try:
        bot.jalankan()
    except KeyboardInterrupt:
        LOG.info("bot dihentikan pengguna")
    return 0


if __name__ == "__main__":
    sys.exit(main())
