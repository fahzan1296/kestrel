#!/usr/bin/env python3
"""Pengawas bot Lichess: jalankan bot anak + putar ulang gim yang macet.

Bot Lichess dapat hidup tanpa bergerak: proses sehat dan akun daring,
tetapi satu gim berhenti di giliran kita selamanya — misalnya langkah
ditolak server (429) sesudah upaya ulang habis, atau aliran permainan
putus tanpa event berikut yang memicu percobaan ulang. Dari luar gejala
itu tak terlihat; hanya API ``/api/account/playing`` yang masih menjawab
``isMyTurn=true`` dengan FEN sama dari poll ke poll.

Modul ini stdlib murni (tanpa berserk/requests) agar selalu bisa jalan
di VM. Ia:

- men-spawn bot sebagai anak dalam grup prosesnya sendiri, sehingga
  restart menjangkau grup (mesin-host sesi ikut mati, tak ada anak yatim
  yang memegang sesi mesin);
- mem-poll ``/api/account/playing`` tiap ``--jeda-poll`` detik dan
  memutuskan macet lewat :class:`PelacakMacet` (murni, dapat diuji tanpa
  jaringan): ``isMyTurn`` dengan FEN tak berubah lebih dari
  ``--batas-macat`` detik → bot di-restart (TERM grup → tunggu → KILL),
  lalu di-spawn lagi;
- me-restart anak yang mati sendiri dengan backoff naik (5 dtk → 300
  dtk); anak yang hidup sehat >= 60 dtk mereset backoff;
- tidak pernah me-restart gara-gara API gagal: poll yang gagal
  (``None``) hanya dicatat — keputusan macet hanya dari data API nyata;
- ``--dry-run``: hanya poll + catat keputusan, tidak men-spawn/membunuh
  apa pun (aman untuk inspeksi manual di VM).

Token dibaca dari ``$LICHESS_TOKEN``, lalu ``./.env``, lalu
``~/secrets/.env`` — sama dengan ``klien.baca_token_bebas`` — dan tidak
pernah dicetak atau masuk log. Perintah bot baku:
``python3 <folder ini>/../bot.py``; argumen sesudah ``--`` diteruskan
apa adanya ke bot (mis. ``-- --model models/kestrel-1.knn``).

Jalankan: ``python3 tools/lichess/pengawas/pengawas.py [--dry-run] [-- bot-arg ...]``
"""

import argparse
import logging
import os
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pelacak import PelacakMacet, ambil_bermain, baca_token  # noqa: E402
from pelacak import TEKAN_MAKS_DETIK, URL_BERMAIN  # noqa: E402,F401 - re-ekspor nama lama

LOG = logging.getLogger("pengawas-bot")

JEDA_POLL_BAKU_DETIK = 20.0
BATAS_MACET_BAKU_DETIK = 300.0
JEDA_AWAL_HIDUP_ULANG_DETIK = 5.0
JEDA_MAKS_HIDUP_ULANG_DETIK = 300.0
UMUR_ANAK_SEHAT_DETIK = 60.0  # hidup >= ini mereset backoff restart anak
BATAS_TERM_DETIK = 10.0  # TERM grup → tunggu segini → KILL grup

def _tidur_terpotong(detik: float, berhenti) -> None:
    """Tidur dalam potongan 1 dtk agar sinyal berhenti cepat terasa."""
    sisa = max(0.0, detik)
    while sisa > 0 and not berhenti():
        potong = min(1.0, sisa)
        time.sleep(potong)
        sisa -= potong


class Pengawas:
    """Supervisor satu bot anak: spawn, poll macet, restart, backoff."""

    def __init__(self, perintah_bot: list[str], jeda_poll: float = JEDA_POLL_BAKU_DETIK,
                 batas_macat: float = BATAS_MACET_BAKU_DETIK,
                 kering: bool = False, log_bot: str | None = None) -> None:
        self.perintah_bot = list(perintah_bot)
        self.jeda_poll = float(jeda_poll)
        self.kering = kering
        self.pelacak = PelacakMacet(batas_macat)
        self.token = "" if kering else baca_token()
        self.berhenti_flag = False
        self.anak: subprocess.Popen | None = None
        self.log_bot = log_bot  # berkas log anak (append); None=warisi stdout
        self._log_anak = None  # handle berkas log anak yang sedang dibuka
        self._ditekan_dilog: set[str] = set()  # gid yang sudah dilog tekanannya

    # -- siklus hidup anak --------------------------------------------
    def berhenti(self) -> bool:
        """True bila sinyal berhenti sudah diterima."""
        return self.berhenti_flag

    def mulai_anak(self) -> None:
        """Spawn bot anak dalam grup prosesnya sendiri."""
        self._tutup_log_anak()
        stdout_anak = None
        if self.log_bot:
            self._log_anak = open(self.log_bot, "a", encoding="utf-8")
            stdout_anak = self._log_anak
        self.anak = subprocess.Popen(
            self.perintah_bot, start_new_session=True,
            stdout=stdout_anak,
            stderr=subprocess.STDOUT if stdout_anak is not None else None)
        LOG.info("bot anak dimulai (pid=%d): %s", self.anak.pid,
                 " ".join(self.perintah_bot))

    def _tutup_log_anak(self) -> None:
        """Tutup berkas log bot anak bila sedang dibuka (--log-bot)."""
        if self._log_anak is not None:
            try:
                self._log_anak.close()
            except OSError:
                pass
            self._log_anak = None

    def akhiri_anak(self, alasan: str) -> None:
        """Hentikan grup anak: TERM, tunggu BATAS_TERM_DETIK, lalu KILL."""
        anak = self.anak
        if anak is None or anak.poll() is not None:
            self.anak = None
            self._tutup_log_anak()
            return
        LOG.warning("akhiri bot anak (%s): TERM grup pid=%d", alasan, anak.pid)
        try:
            os.killpg(os.getpgid(anak.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            pass
        try:
            anak.wait(timeout=BATAS_TERM_DETIK)
        except subprocess.TimeoutExpired:
            LOG.warning("bot anak tak mati dalam %.0f dtk; KILL grup", BATAS_TERM_DETIK)
            try:
                os.killpg(os.getpgid(anak.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
            anak.wait()
        self.anak = None

    # -- putaran utama --------------------------------------------------
    def _poll(self) -> list[dict] | None:
        """Satu poll API; kering tetap poll (keputusan dicatat, tak dieksekusi)."""
        token = self.token or baca_token()
        return ambil_bermain(token)

    def _catat_ditekan(self, kini: float) -> None:
        """Log sekali per gim per periode penekanan backoff."""
        aktif = self.pelacak.gim_ditekan(kini)
        self._ditekan_dilog.intersection_update(aktif)
        for gid in aktif:
            if gid not in self._ditekan_dilog:
                self._ditekan_dilog.add(gid)
                LOG.warning(
                    "gim %s ditekan %.0f dtk (backoff restart per gim); "
                    "bot tetap hidup untuk gim lain",
                    gid, self.pelacak.sisa_tekan(gid, kini))


    def putar_kering(self) -> None:
        """Dry-run: poll + catat keputusan macet tanpa menyentuh proses."""
        LOG.info("DRY-RUN: hanya memantau; batas macet=%.0f dtk", self.pelacak.batas)
        while not self.berhenti():
            gid = self.pelacak.periksa(self._poll(), time.monotonic())
            if gid:
                LOG.warning("DRY-RUN: gim %s macet; bot akan di-restart (tidak dieksekusi)", gid)
                self.pelacak.tandai_restart(gid, time.monotonic())
            _tidur_terpotong(self.jeda_poll, self.berhenti)

    def putar(self) -> None:
        """Loop supervisor: spawn → pantau → restart macet/mati."""
        if self.kering:
            self.putar_kering()
            return
        if not self.token:
            LOG.warning("token Lichess tidak ditemukan; poll API dilewati "
                        "(hanya restart anak yang mati yang aktif)")
        jeda_hidup = JEDA_AWAL_HIDUP_ULANG_DETIK
        while not self.berhenti():
            self.mulai_anak()
            mulai = time.monotonic()
            macet = False
            while not self.berhenti():
                if self.anak is not None and self.anak.poll() is not None:
                    break  # anak mati sendiri: tangani di bawah
                kini = time.monotonic()
                gid = self.pelacak.periksa(self._poll(), kini)
                if gid:
                    LOG.warning("gim %s macet (giliran kita, FEN diam); restart bot", gid)
                    self.pelacak.tandai_restart(gid, kini)
                    self.akhiri_anak(f"gim {gid} macet")
                    macet = True
                    break
                self._catat_ditekan(kini)
                _tidur_terpotong(self.jeda_poll, self.berhenti)
            if self.berhenti():
                self.akhiri_anak("pengawas berhenti")
                break
            umur = time.monotonic() - mulai
            if macet:
                jeda_hidup = JEDA_AWAL_HIDUP_ULANG_DETIK
                LOG.info("spawn ulang bot sesudah restart macet")
                continue  # spawn segera di iterasi berikut
            kode = self.anak.returncode if self.anak is not None else None
            if umur >= UMUR_ANAK_SEHAT_DETIK:
                jeda_hidup = JEDA_AWAL_HIDUP_ULANG_DETIK  # anak sehat: reset
            LOG.warning("bot anak keluar (kode=%s, umur=%.1f dtk); "
                        "hidupkan lagi dalam %.0f dtk", kode, umur, jeda_hidup)
            self.anak = None
            self._tutup_log_anak()
            _tidur_terpotong(jeda_hidup, self.berhenti)
            jeda_hidup = min(jeda_hidup * 2, JEDA_MAKS_HIDUP_ULANG_DETIK)


def argumen_baris(argv: list[str] | None = None) -> tuple[argparse.Namespace, list[str]]:
    """Parse argumen pengawas; kembalikan (namespace, sisa argumen bot).

    Argumen sesudah ``--`` pertama diteruskan ke bot apa adanya.
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" in argv:
        pisah = argv.index("--")
        sisa, argv = argv[pisah + 1:], argv[:pisah]
    else:
        sisa = []
    parser = argparse.ArgumentParser(
        description="Pengawas bot Lichess (restart gim macet + anak mati)")
    parser.add_argument("--jeda-poll", type=float, default=JEDA_POLL_BAKU_DETIK,
                        help="jeda antar-poll /api/account/playing (dtk)")
    parser.add_argument("--batas-macat", type=float, default=BATAS_MACET_BAKU_DETIK,
                        help="isMyTurn+FEN diam lebih dari ini = macet (dtk)")
    parser.add_argument("--dry-run", action="store_true",
                        help="hanya poll + catat keputusan; jangan spawn/kill")
    parser.add_argument("--log-bot", default="",
                        help="berkas log bot anak (append); kosong=warisi stdout pengawas")
    return parser.parse_args(argv), sisa


def perintah_bot(sisa_bot: list[str]) -> list[str]:
    """Perintah lengkap bot anak dari argumen teruskan.

    Argumen sesudah ``--`` adalah argumen ``bot.py`` (bukan perintah
    bebas): ``-- --mesin X --model Y`` menjadi ``python bot.py --mesin
    X --model Y``. Selalu sisipkan ``bot.py`` — tanpa itu Popen akan
    mengeksekusi ``--mesin`` sebagai program dan pengawas crash.
    """
    bot_py = os.path.normpath(os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "bot.py"))
    return [sys.executable, "-u", bot_py, *sisa_bot]


def main(argv: list[str] | None = None) -> int:
    """Titik masuk: pasang handler sinyal, jalankan loop pengawas."""
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)s pengawas: %(message)s")
    argumen, sisa_bot = argumen_baris(argv)
    perintah = perintah_bot(sisa_bot)
    pengawas = Pengawas(perintah, jeda_poll=argumen.jeda_poll,
                        batas_macat=argumen.batas_macat, kering=argumen.dry_run,
                        log_bot=argumen.log_bot or None)

    def _minta_berhenti(_signum, _frame):  # noqa: ANN001 - handler sinyal
        pengawas.berhenti_flag = True

    signal.signal(signal.SIGTERM, _minta_berhenti)
    signal.signal(signal.SIGINT, _minta_berhenti)
    LOG.info("pengawas mulai (jeda_poll=%.0f dtk batas_macat=%.0f dtk kering=%s)",
             argumen.jeda_poll, argumen.batas_macat, argumen.dry_run)
    try:
        pengawas.putar()
    finally:
        pengawas.akhiri_anak("pengawas keluar")
    LOG.info("pengawas berhenti")
    return 0


if __name__ == "__main__":
    sys.exit(main())
