"""Kestrel — pembuatan shard self-play depth 12 + sidik jarinya.

Satu-satunya tempat kedalaman data didefinisikan: konstanta ``KEDALAMAN``
bernilai 12 dan hanya dipakai sebagai argumen perintah ``selfplay`` mesin.
Tak ada argumen kedalaman di CLI orkestrasi — depth 12 adalah kebijakan
data, bukan selera pemanggil, supaya setiap generasi model dilatih dari
label pencarian dengan kualitas yang sama.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

# Impor catatan dari folder pemantauan-tetangga: satu implementasi SHA-256.
_PEMANTAUAN = Path(__file__).resolve().parent.parent / "pemantauan"
if str(_PEMANTAUAN) not in sys.path:
    sys.path.insert(0, str(_PEMANTAUAN))

import catatan  # noqa: E402

KEDALAMAN = 12            # kebijakan tetap: label self-play selalu depth 12
LANGKAH_BENIH = 100_000   # jarak benih antar-shard (tak tumpang tindih per game)
NAMA_INDEKS = "indeks-shard.json"


def perintah_selfplay(mesin: str, berkas: str | Path, jumlah: int,
                     benih: int, ply_acak: int = 8) -> list[str]:
    """Bangun perintah ``selfplay`` mesin pada kedalaman tetap 12.

    Urutan argumen mengikuti kontrak CLI mesin:
    ``selfplay <berkas> <n> <kedalaman> <benih> <ply_acak>``.
    """
    return [mesin, "selfplay", str(berkas), str(jumlah),
            str(KEDALAMAN), str(benih), str(ply_acak)]


def buat_shard(folder: str | Path, jumlah_shard: int, game_per_shard: int,
               benih_awal: int, mesin: str = "build/mesin-host",
               ply_acak: int = 8, penjalan=None) -> list[Path]:
    """Hasilkan ``jumlah_shard`` berkas ``shard-N.dat`` secara berurutan.

    Benih shard ke-i adalah ``benih_awal + i * LANGKAH_BENIH`` sehingga
    seluruh urutan permainan ter-reproduksi dari satu benih awal.
    ``penjalan`` dapat disuntik uji (menerima daftar perintah); bawaan
    menjalankan subprocess dengan ``check=True``.
    """
    jalan = penjalan or (lambda cmd: subprocess.run(cmd, check=True))
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    hasil: list[Path] = []
    for i in range(jumlah_shard):
        berkas = folder / f"shard-{i}.dat"
        benih = benih_awal + i * LANGKAH_BENIH
        jalan(perintah_selfplay(mesin, berkas, game_per_shard, benih, ply_acak))
        hasil.append(berkas)
    return hasil


def sidik(shard: list[str | Path]) -> list[dict]:
    """Daftar sidik jari shard: nama berkas, SHA-256, ukuran byte."""
    return [
        {"nama": Path(s).name, "sha256": catatan.sha256_berkas(s),
         "byte": os.path.getsize(s)}
        for s in shard
    ]


def sidik_sha_lokal(teks: bytes) -> str:
    """SHA-256 atas bytes — pembanding independen untuk uji sidik berkas."""
    return hashlib.sha256(teks).hexdigest()


def tulis_indeks(folder: str | Path, shard: list[str | Path]) -> Path:
    """Tulis ``indeks-shard.json``: kedalaman + sidik semua shard.

    Indeks ditulis dengan flush + fsync: bukti data harus selamat bersama
    berkas datanya bila sesi pembuatan terputus setelah sebagian selesai.
    """
    muatan = {"kedalaman": KEDALAMAN, "shard": sidik(shard)}
    jalur = Path(folder) / NAMA_INDEKS
    with open(jalur, "w", encoding="utf-8") as f:
        json.dump(muatan, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    return jalur
