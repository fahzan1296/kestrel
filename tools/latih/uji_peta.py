"""Kestrel MK1 — uji silang peta fitur: Python (pelatih) vs C (mesin).

Risiko terburuk pipa latih bukan bobot meleset, melainkan peta fitur pelatih
berbeda dari yang dibaca mesin: model terlihat baik di emulator, aneh di
pencarian. Uji ini menutup lubang itu dengan dua berkas probe:

  kandidat : w1 = 1 hanya pada fitur yang menurut Python aktif
  komplemen: w1 = 1 pada seluruh fitur di luar himpunan itu

Dengan H = 1, w2 = 1, skala1 = 2^20, cp_klip = 2^20, keluaran mesin menjadi
`jumlah_fitur_mesin_yang_aktif_di_himpunan * skala2`. Maka:

  * kandidat  harus = |himpunan Python| * skala2  (tak ada yang terlewat),
  * komplemen harus = 0                            (tak ada tambahan),
  dan keduanya bersamaan membuktikan himpunan fitur keduanya identik.
"""
from __future__ import annotations

import argparse
import subprocess
import sys

import numpy as np

import dataset
import fitur
import jaringan


UJI_BOBOT = 32.0
# w1_q = 32, w2_q = 127, skala2 = 8257 → per fitur 33.822.208; 32 fitur /
# posisi = 1,08e9, masih di bawah 2^31 (cp int32 keluaran mesin). Bobot 127
# meluap int32 mulai 17 fitur sehingga hasil kandidat tampak "terbalik tanda".


def _probe(mask: np.ndarray, h: int = 2) -> dict:
    """Bobot tiruan dua hidden (batas bawah mesin); hanya kolom 0 dipakai."""
    w = {
        "w1": np.stack([mask.astype(np.float32) * UJI_BOBOT,
                        np.zeros(jaringan.FITUR, np.float32)], axis=1),
        "b1": np.zeros(h, dtype=np.float32),
        "w2": np.zeros((2, h), dtype=np.float32),
        "b2": np.zeros(2, dtype=np.float32),
        "bobot": 0.0,
    }
    w["w2"][0, 0] = 1.0
    return w


def _harapan(k: dict, jumlah: int) -> int:
    """Nilai kandidat analitik: (jumlah_fitur * w1_q * skala1) * w2_q * skala2 >> Q.

    Dihitung dari header berkas probe, bukan konstanta: skala1 = rint(s1*2^20)
    bergantung pada bobot probe, dan pergeseran >> Q memotong pecahan sehingga
    hasil TIDAK linear di `jumlah` (sisa tiap fitur terakumulasi sekali).
    """
    w1q = int(np.abs(k["w1"][:, 0]).max())
    w2q = int(np.abs(k["w2"][0, :]).max())
    hq = jumlah * w1q * int(k["skala1"])
    return (hq * w2q * int(k["skala2"])) >> jaringan.Q


def _mesin(mesin: str, model: str, fen: str) -> int:
    """Satu panggilan `eval --model`; mengembalikan cp (sudut pandang putih).

    `perintah_eval` mencetak cp dari sudut pandang putih, sehingga giliran hitam
    tampil negatif; jadi nilai balik diperbaiki agar uji bisa membandingkan
    langsung dengan hasil emulasi Python.
    """
    keluar = subprocess.run(
        [mesin, "eval", "--model", model, fen],
        capture_output=True, text=True, check=True,
    )
    cp = int(keluar.stdout.split(":")[-1].strip())
    return -cp if fen.split(" ")[1] == "b" else cp


def uji(mesin: str, fens: list[str]) -> tuple[int, int]:
    """Jalankan probe untuk semua FEN; kembalikan (uji_lulus, uji_total)."""
    lulus = total = 0
    for fen in fens:
        idx = fitur.indeks_aktif([fen])[0]
        aktif = idx[idx >= 0]
        if aktif.size == 0:
            continue  # posisi kosong tak lazim; dilewati
        kandidat = np.zeros(jaringan.FITUR, dtype=bool)
        kandidat[aktif] = True
        komplemen = np.ones(jaringan.FITUR, dtype=bool)
        komplemen[aktif] = False

        jaringan.simpan("/tmp/uji_kandidat.knn", _probe(kandidat),
                       cp_klip=1 << jaringan.Q)
        jaringan.simpan("/tmp/uji_komplemen.knn", _probe(komplemen),
                       cp_klip=1 << jaringan.Q)
        total += 2
        cp_k = _mesin(mesin, "/tmp/uji_kandidat.knn", fen)
        cp_c = _mesin(mesin, "/tmp/uji_komplemen.knn", fen)
        harapan_k = _harapan(jaringan.baca_head(open("/tmp/uji_kandidat.knn", "rb").read()),
                             int(aktif.size))
        if cp_k == harapan_k:
            lulus += 1
        else:
            print(f"  GAGAL kandidat: {fen}\n    mesin={cp_k} harapan={harapan_k}")
        if cp_c == 0:
            lulus += 1
        else:
            print(f"  GAGAL komplemen: {fen} mesin={cp_c} (harapan 0)")
    return lulus, total


def uji_model(mesin: str, model: str, fens: list[str], toleransi: int = 2) -> tuple[int, int, int]:
    """Bandingkan `eval --model` mesin vs emulasi int Python pada satu `.knn`.

    Toleransi 2 cp (bukan eksak): mesin menjumlahkan arah i64 lalu shift
    sekali, sementara emulasi Python meniru langkah itu — selisih hanya lahir
    dari pembulatan skala masing-masing kepala, jadi eksak bukan kontrak.
    Kembalikan (lulus, total, galat_maks).
    """
    buf = open(model, "rb").read()
    lulus = total = 0
    galat_maks = 0
    for fen in fens:
        idx = fitur.indeks_aktif([fen])[0]
        harapan_py = int(jaringan.emulasi(buf, idx[None, :])[0])
        cp_mesin = _mesin(mesin, model, fen)
        beda = abs(harapan_py - cp_mesin)
        galat_maks = max(galat_maks, beda)
        total += 1
        if beda <= toleransi:
            lulus += 1
        else:
            print(f"  GAGAL model: {fen}\n    mesin={cp_mesin} python={harapan_py} Δ={beda}")
    return lulus, total, galat_maks


def main() -> int:
    p = argparse.ArgumentParser(description="uji peta fitur Python vs engine C")
    p.add_argument("--mesin", default="./build/mesin-host")
    p.add_argument("--fen", action="append", default=[],
                   help="FEN yang diuji (boleh diulang)")
    p.add_argument("--dataset", help="berkas KMRCDS01: sampel acak FEN darinya")
    p.add_argument("--sampek", type=int, default=64,
                   help="banyak sampel FEN dari dataset")
    p.add_argument("--benih", type=int, default=7)
    p.add_argument("--model", help="berkas .knn terlatih: uji e2e mesin vs emulasi")
    a = p.parse_args()

    fens = list(a.fen)
    if a.dataset:
        kumpulan = dataset.baca(a.dataset)
        acak = np.random.default_rng(a.benih)
        pilih = acak.choice(len(kumpulan.fen), size=min(a.sampek, len(kumpulan.fen)),
                            replace=False)
        fens += [str(kumpulan.fen[i]) for i in pilih]
    if not fens:
        fens = ["rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"]

    if a.model:
        lulus, total, galat = uji_model(a.mesin, a.model, fens)
        print(f"uji model e2e: {lulus}/{total} lulus (galat maks {galat} cp)")
        return 0 if lulus == total else 1
    lulus, total = uji(a.mesin, fens)
    print(f"uji peta fitur: {lulus}/{total} lulus")
    return 0 if lulus == total else 1


if __name__ == "__main__":
    sys.exit(main())