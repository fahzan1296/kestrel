#!/usr/bin/env python3
"""Bot Lichess Kestrel: terima/tolak tantangan + auto-seek khusus bot.

Langkah permainan dicari lewat sesi persisten ``mesin-host sesi`` dengan
batas waktu lunak adaptif dari sisa jam + increment (``batas_waktu`` di
mesin.py) dan bobot ``.knn``. Papan dipertahankan python-chess dari FEN
awal + daftar UCI. Auto-seek hanya menantang akun bot (kebijakan
``hanya_bot``), dipicu saat mulai, sesudah menolak tantangan, dan sesudah
permainan selesai — thread khusus menjaganya agar tidak spam (backoff per lawan + interval global).
"""

import argparse
import logging
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import chess  # noqa: E402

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
        LOG.info("permainan %s dimulai", game_id)
        sesi = modul_mesin.MesinPersisten(self.argumen.mesin, self.model)
        warna_kita: chess.Color | None = None
        fen_awal: str | None = None
        try:
            for kejadian in self.klien.bots.stream_game_state(game_id):
                tipe = kejadian.get("type", "")
                if tipe == "gameFull":
                    fen_awal = kejadian.get("initialFen")
                    putih = str((kejadian.get("white") or {}).get("id", "")).lower()
                    warna_kita = (
                        chess.WHITE if putih == self.username else chess.BLACK
                    )
                    lawan = str((kejadian.get("black" if warna_kita == chess.WHITE else "white") or {}).get("id", "")).lower()
                    if lawan: self.pelacak_seek.catat_diterima(lawan)
                    keadaan = kejadian.get("state") or {}
                elif tipe == "gameState":
                    keadaan = kejadian
                elif tipe == "opponentGone":
                    continue
                else:
                    continue
                status = str(keadaan.get("status", "started"))
                if status != "started":
                    LOG.info("permainan %s selesai (%s)", game_id, status)
                    return
                if warna_kita is None:
                    continue
                moves = str(keadaan.get("moves", "")).split()
                papan = modul_mesin.papan_dari(fen_awal, moves)
                if papan.turn != warna_kita or papan.is_game_over():
                    continue
                putih = warna_kita == chess.WHITE
                sisa_kita = modul_mesin.ke_milidetik(keadaan.get("wtime" if putih else "btime"))
                sisa_lawan = modul_mesin.ke_milidetik(keadaan.get("btime" if putih else "wtime"))
                inc_kita = modul_mesin.ke_milidetik(keadaan.get("winc" if putih else "binc"))
                soft, hard = modul_mesin.batas_waktu(sisa_kita, sisa_lawan, inc_kita, papan)
                uci, dalam, alasan_cadangan = modul_mesin.langkah_dari_sesi(
                    sesi, papan, soft, hard, self.argumen.kedalaman
                )
                if uci is None:
                    LOG.warning("%s: tak ada langkah tersedia", game_id)
                    continue
                if alasan_cadangan:
                    LOG.warning("[CADANGAN] %s: %s — langkah legal pertama %s dalam=%s", game_id, alasan_cadangan, uci, dalam)
                else:
                    LOG.info("%s: langkah %s soft=%dms hard=%dms sisa=%dms dalam=%s",
                             game_id, uci, soft, hard, sisa_kita, dalam)
                try:
                    self.klien.bots.make_move(game_id, uci)
                except Exception as galat:  # noqa: BLE001
                    LOG.warning("gagal langkah %s: %s", uci, galat)
        except Exception as galat:  # noqa: BLE001 - aliran putus
            LOG.warning("aliran permainan %s putus: %s", game_id, galat)
        finally:
            sesi.tutup()
            with self.kunci:
                self.permainan_aktif.discard(game_id)
            self.minta_seek.set()  # selesai → auto-seek lawan bot baru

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

    def mulai_permainan(self, gid: str) -> None:
        """Daftarkan permainan dan jalankan thread-nya bila belum aktif."""
        with self.kunci:
            if gid in self.permainan_aktif:
                return
            self.permainan_aktif.add(gid)
        threading.Thread(
            target=self.putar_permainan, args=(gid,), daemon=True
        ).start()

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
            if gid not in self.permainan_aktif:
                LOG.info("rekonsiliasi: ambil alih permainan %s", gid)
                self.mulai_permainan(gid)

    def utas_seek(self) -> None:
        """Thread seek: tantang bot saat idle, hormati jeda antarseek."""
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
        for kejadian in self.klien.bots.stream_incoming_events():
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
                    gid = str(konten.get("id", ""))
                    with self.kunci:
                        self.permainan_aktif.discard(gid)
                    self.minta_seek.set()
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
