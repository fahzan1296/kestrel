"""Kestrel MK1 — pemetaan FEN ke indeks fitur satu-panas (kontrak inti C).

Satu-satunya sumber kebenaran indeks ada di `core/model/model.c`
(`k_model_fitur`); modul ini menirukan rumus itu secara utuh agar pelatih dan
mesin memakainya identik. Setiap deviasi di sini berarti model dilatih untuk
fitur yang berbeda dari yang dibaca mesin — karena itu berisi uji silang.

Normalisasi sudut pandang (bila hitam jalan): balik baris (kotak ^ 56) dan
tukar warna bidak, sehingga keluaran jaringan selalu relatif pihak berjalan.
"""
from __future__ import annotations

import numpy as np

FITUR = 770          # 768 fisik + giliran hitam + separuh
JENIS_AKSARA = {     # indeks fitur 0..11: jenis 0..5 putih, 6..11 hitam
    "P": 0, "N": 1, "B": 2, "R": 3, "Q": 4, "K": 5,
    "p": 6, "n": 7, "b": 8, "r": 9, "q": 10, "k": 11,
}
FITUR_GILIRAN_HITAM = 768   # separuh (769) tak dipakai posisi: selalu 0
SLOT_AKTIF = 33             # maksimum 32 bidak + 1 fitur giliran
PAD = np.int16(-1)          # penanda slot tak terisi


def _papan_dari_fen(fens: list[str]) -> np.ndarray:
    """Kode bidak 1..12 per kotak (0 = kosong), bentuk (N, 64), A1 = 0.

    Kode di-offset 1 agar pion putih (jenis 0) tak bertabrakan dengan 0 = kosong.
    """
    papan = np.zeros((len(fens), 64), dtype=np.uint8)
    for n, fen in enumerate(fens):
        baris = 7  # FEN menulis baris 8 lebih dulu
        for token in fen.split(" ")[0].split("/"):
            lajur = 0
            for aksara in token:
                if aksara.isdigit():
                    lajur += int(aksara)
                    continue
                papan[n, baris * 8 + lajur] = JENIS_AKSARA[aksara] + 1
                lajur += 1
            baris -= 1
    return papan


def _giliran_hitam(fens: list[str]) -> np.ndarray:
    """Mask (N,) true bila pihak yang berjalan hitam."""
    return np.fromiter(
        (fen.split(" ")[1] == "b" for fen in fens), dtype=bool, count=len(fens)
    )


def indeks_aktif(fens: list[str]) -> np.ndarray:
    """Indeks fitur aktif per posisi, bentuk (N, 33) int16; -1 = padding.

    Slot terisi sebelum fitur giliran; setiap bidak menduduki satu slot, jadi
    kedua jenis tak bisa saling menimpa (regresi: pemetaan per jenis dulu
    menimpa slot untuk semua pion putih).
    """
    papan = _papan_dari_fen(fens).astype(np.int16)
    hitam = _giliran_hitam(fens)

    kotak = np.broadcast_to(np.arange(64, dtype=np.int16), papan.shape)
    kotak_rel = np.where(hitam[:, None], kotak ^ 56, kotak).astype(np.int16)
    jenis_rel = np.where(hitam[:, None], (papan - 1 + 6) % 12, papan - 1).astype(np.int16)
    fitur = jenis_rel * 64 + kotak_rel  # valid hanya pada kotak terisi

    isi = papan > 0
    urut = np.argsort(~isi, axis=1, kind="stable")  # bidak ke depan, kolom stabil
    urut_fitur = np.take_along_axis(fitur, urut, axis=1)
    urut_isi = np.take_along_axis(isi, urut, axis=1)

    out = np.full((len(fens), SLOT_AKTIF), PAD, dtype=np.int16)
    potong = SLOT_AKTIF - 1  # satu slot terakhir disimpan untuk giliran
    out[:, :potong] = np.where(urut_isi[:, :potong], urut_fitur[:, :potong], PAD).astype(np.int16)

    jumlah = isi.sum(axis=1).astype(np.int64)
    baris = np.arange(len(fens))
    out[baris, jumlah] = np.where(hitam, FITUR_GILIRAN_HITAM, PAD).astype(np.int16)
    return out


def one_hot(fen: str) -> np.ndarray:
    """Vektor bool (770,) satu posisi — dipakai uji silang, bukan latih."""
    v = np.zeros(FITUR, dtype=bool)
    for f in indeks_aktif([fen])[0]:
        if f >= 0:
            v[f] = True
    return v