#!/usr/bin/env python3
"""Klien Lichess: pemuatan token dan pembuatan klien berserk.

Urutan sumber token: variabel lingkungan ``LICHESS_TOKEN``, berkas
``./.env`` di direktori kerja, lalu ``$HOME/secrets/.env``. Nilai token
tidak pernah dicetak ke log maupun pesan kesalahan.
"""

import os
import sys

# modul ini hidup di tools/lichess/; paket berserk terpasang via pip.
try:
    import berserk
except ImportError as galat:  # pragma: no cover - dependensi hilang
    raise SystemExit(
        "berserk tidak terpasang; pasang dengan: pip install berserk"
    ) from galat


NAMA_KUNCI_TOKEN = "LICHESS_TOKEN"
# nama kunci token di berkas .env (sama dengan variabel lingkungan)


def baca_token_bebas() -> str:
    """Muat token dari lingkungan atau berkas .env.

    Mengembalikan string kosong bila tak ditemukan di mana pun; pemanggil
    yang memutuskan apakah itu fatal.
    """
    token = os.environ.get(NAMA_KUNCI_TOKEN, "").strip()
    if token:
        return token
    kandidat = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.expanduser("~"), "secrets", ".env"),
    ]
    for berkas in kandidat:
        try:
            with open(berkas, "r", encoding="utf-8") as pegangan:
                for baris in pegangan:
                    baris = baris.strip()
                    if baris.startswith(NAMA_KUNCI_TOKEN + "="):
                        token = baris.split("=", 1)[1].strip().strip('"').strip("'")
                        if token:
                            return token
        except OSError:
            continue
    return ""


def buat_klien(token: str | None = None) -> berserk.Client:
    """Buat klien berserk; ``token`` kosong berarti muat dari sumber baku."""
    kunci = token if token else baca_token_bebas()
    if not kunci:
        raise SystemExit(
            "token Lichess tidak ditemukan (LICHESS_TOKEN, ./.env, "
            "~/secrets/.env)"
        )
    import requests

    sesi = requests.Session()
    sesi.headers.update({"Authorization": f"Bearer {kunci}"})
    klien_baru = berserk.Client(session=sesi)
    # jamin akses sesi untuk panggilan API mentah (rekonsiliasi bot)
    klien_baru.session = sesi
    return klien_baru


def nama_pengguna(klien: berserk.Client) -> str:
    """Ambil username akun bot dari API (huruf kecil untuk pencocokan)."""
    akun = klien.account.get()
    return str(akun.get("username", "")).lower()


if __name__ == "__main__":  # pragma: no cover - gerbang impor module
    sys.exit(0)
