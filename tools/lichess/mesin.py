#!/usr/bin/env python3
"""Jembatan ke binari mesin Kestrel (devices/mesin) untuk satu langkah.

Kontrak CLI mesin (``perintah_cari`` di devices/mesin/mesin.c): panggil
``mesin-host cari --model <berkas.knn> <fen> <kedalaman>``; keluaran memuat
baris ``langkah-terbaik: <uci>`` (lihat hasil_cari.c). Posisi dipertahankan
dengan python-chess: papan dibangun dari FEN awal + daftar UCI permainan.
"""

import re
import subprocess

import chess

# pola baris langkah terbaik pada keluaran `[mesin-host cari`
POLA_LANGKAH = re.compile(r"^langkah-terbaik:\s*(\S+)", re.MULTILINE)
# penanda terminal mesin bila tak ada langkah legal
TANDA_TAK_ADA = "(tak-ada)"


def papan_dari(
    fen_awal: str | None, langkah_uci: list[str]
) -> chess.Board:
    """Bangun papan dari FEN awal (``startpos`` = posisi awal baku)."""
    fen = chess.STARTING_FEN if fen_awal in (None, "", "startpos") else fen_awal
    papan = chess.Board(fen)
    for teks in langkah_uci:
        papan.push_uci(teks)
    return papan


def parse_langkah_terbaik(keluaran: str) -> str | None:
    """Ekstrak UCI dari keluaran mesin; None bila penanda terminal/kosong."""
    cocok = POLA_LANGKAH.search(keluaran)
    if not cocok:
        return None
    teks = cocok.group(1)
    return None if teks == TANDA_TAK_ADA else teks


def cari_langkah(
    biner: str,
    model: str | None,
    fen: str,
    kedalaman: int,
    batas_detik: float = 30.0,
) -> str | None:
    """Jalankan satu pencarian kedalaman-tetap; kembalikan UCI terbaik.

    ``model`` None berarti mesin memakai evaluasi PSQT bawaan tanpa file
    bobot. Kegagalan proses/timeout menghasilkan None — pemanggil wajib
    punya cadangan (mis. langkah legal pertama).
    """
    perintah = [biner, "cari"]
    if model:
        perintah += ["--model", model]
    perintah += [fen, str(kedalaman)]
    try:
        hasil = subprocess.run(
            perintah,
            capture_output=True,
            text=True,
            timeout=batas_detik,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if hasil.returncode != 0:
        return None
    return parse_langkah_terbaik(hasil.stdout)


def langkah_cadangan(papan: chess.Board) -> str | None:
    """Langkah legal pertama (determinis) sebagai cadangan; None bila mate."""
    for langkah in papan.legal_moves:
        return langkah.uci()
    return None


def pilih_langkah(
    papan: chess.Board,
    biner: str,
    model: str | None,
    kedalaman: int,
    batas_detik: float = 30.0,
) -> str | None:
    """Langkah mesin bila legal pada papan, jika tidak langkah cadangan."""
    uci = cari_langkah(biner, model, papan.fen(), kedalaman, batas_detik)
    if uci is not None:
        try:
            if papan.is_legal(chess.Move.from_uci(uci)):
                return uci
        except ValueError:
            pass
    return langkah_cadangan(papan)
