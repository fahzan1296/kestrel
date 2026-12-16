#!/usr/bin/env python3
"""Antarmuka baris perintah bot Lichess: parse argumen + titik masuk.

Dipisah dari bot.py agar modul BotLichess tetap di bawah batas 250 SLOC.
``bot.py`` tetap berkas yang dijalankan pengawas; ``main()``-nya
mendelegasikan ke sini dengan kelas ``BotLichess`` sebagai argumen,
sehingga tidak ada impor melingkar (berkas ini hanya mengimpor
argparse/logging).
"""

import argparse
import logging

LOG = logging.getLogger("bot-lichess")


def argumen_baris() -> argparse.Namespace:
    """Parse argumen baris perintah bot."""
    parser = argparse.ArgumentParser(description="Bot Lichess Kestrel (auto-seek khusus bot)")
    parser.add_argument("--mesin", default="build/mesin-host", help="binari mesin")
    parser.add_argument("--model", default="", help="berkas .knn (kosong=otomatis)")
    parser.add_argument("--kedalaman", type=int, default=30, help="kedalaman maks cari ID")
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


def main(kelas_bot) -> int:
    """Titik masuk bot; mengembalikan 0 saat aliran event berakhir bersih."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    bot = kelas_bot(argumen_baris())
    try:
        bot.jalankan()
    except KeyboardInterrupt:
        LOG.info("bot dihentikan pengguna")
    return 0
