"""Kestrel MK1 — pembaca rekam self-play (format "KMRCDS01").

Layout biner mantap (112 byte per rekam) ditulis `core/dataset/dataset.c`;
modul ini hanya membacanya. Header diperiksa lebih dulu: penanda dan versi
harus cocok, kalau tidak, berkas ditolak — salah bara 1 byte akan menghasilkan
label terbalik yang jauh lebih mahal daripada latih gagal.

Rekam berisi FEN (bukan hanya kunci Zobrist) karena kunci tak bisa dibalik
menjadi posisi, sementara pelatih butuh fitur satu-panas.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PENANDA = b"KMRCDS01"
VERSI = 1
HEADER_UKURAN = 32
REKAM_UKURAN = 112
HASIL_TAK_SELESAI, HASIL_PUTIH, HASIL_HITAM, HASIL_SERI = 0, 1, 2, 3

SKOR_DTYPE = "<i4"
# dtype rekam: urutan field identik dengan `k_rekam_posisi`.
REKAM = np.dtype([
    ("kunci", "<u8"),
    ("fen", "S96"),
    ("skor", SKOR_DTYPE),
    ("giliran", "u1"),
    ("hasil", "u1"),
    ("ply", "u1"),
    ("cadangan", "u1"),
])
assert REKAM.itemsize == REKAM_UKURAN  # jaga kontrak layout di sisi data


@dataclass(frozen=True)
class Kumpulan:
    """Kumpulan rekam terurai, siap dibangun fiturnya oleh pelatih."""
    fen: np.ndarray        # (N,) objek str — FEN per posisi
    skor: np.ndarray       # (N,) int32 cp, sudut pandang pihak berjalan
    hasil: np.ndarray      # (N,) u8 K_HASIL_* absolut (bukan relatif)
    giliran: np.ndarray    # (N,) u8 0 putih berjalan, 1 hitam berjalan


def baca(berkas: str | bytes) -> Kumpulan:
    """Baca satu berkas dataset; ValueError bila penanda/versi/ukuran salah."""
    mentah = np.fromfile(berkas, dtype=np.uint8)
    if mentah.size < HEADER_UKURAN:
        raise ValueError(f"{berkas}: lebih kecil dari header")
    if bytes(mentah[:8].tobytes()) != PENANDA:
        raise ValueError(f"{berkas}: penanda bukan {PENANDA!r}")
    versi = int(np.frombuffer(mentah[8:12].tobytes(), dtype="<u4")[0])
    if versi != VERSI:
        raise ValueError(f"{berkas}: versi {versi} tak didukung (harus {VERSI})")
    if (mentah.size - HEADER_UKURAN) % REKAM_UKURAN:
        raise ValueError(f"{berkas}: panjang bukan kelipatan {REKAM_UKURAN}")

    rekam = np.frombuffer(
        mentah[HEADER_UKURAN:].tobytes(), dtype=REKAM, count=-1
    )
    return Kumpulan(
        fen=np.array([f.decode("ascii", "replace") for f in rekam["fen"]]),
        skor=rekam["skor"].astype(np.int32),
        hasil=rekam["hasil"].copy(),
        giliran=rekam["giliran"].copy(),
    )


def hasil_ke_z(hasil: np.ndarray, giliran: np.ndarray) -> np.ndarray:
    """Hasil absolut → skor z relatif pihak berjalan (-1, 0, +1).

    Permainan tak selesai (batas ply) diberi 0: tidak ada informasi menang.
    """
    z = np.zeros(hasil.shape, dtype=np.float32)
    putih = hasil == HASIL_PUTIH
    hitam = hasil == HASIL_HITAM
    z[putih] = 1.0
    z[hitam] = -1.0
    return np.where(giliran == 1, -z, z)


def ilegal(kumpulan: Kumpulan) -> np.ndarray:
    """Mask rekam yang papan tak mungkin ada: lebih dari 32 bidak.

    Hanya posisi LEBIH banyak bidak yang mustahil — posisi tengah permainan
    memang berisi kurang dari 32 bidak (sudah ada yang tertangkap), jadi
    syarat salah (!= 32) membuang 91% rekam. Satu pembukaan statis mesin dulu
    salah ketik (33 bidak); rekam seperti itu diperiksa di sini.
    """
    bidak = np.fromiter(
        (sum(c.isalpha() for c in fen.split(" ")[0]) for fen in kumpulan.fen),
        dtype=np.int64, count=len(kumpulan.fen),
    )
    return bidak > 32