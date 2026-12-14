"""Kestrel MK1 — jaringan nilai int8 "KNN1": latih float, ekspor, emulator.

Berisi tiga peran yang harus konsisten satu sama lain:
  1. `depan`  — forward float untuk pelatihan (numpy, vektor per batch);
  2. `simpan` — kuantisasi int8 + penulis berkas `.knn` yang layout-nya sama
     dengan `core/model/model.c` (feature-major: w1[f*H + j], w2[k*H + j]);
  3. `emulasi` — tiruan aritmetika integer `k_model_nilai` persis (int64),
     untuk membuktikan berkas ekspor benar sebelum dipakai mesin.

Semua skala tetap Q0.20 seperti mesin: skala1/skala2 adalah langkah
dekuantisasi bobot int8, b1/b2/bobot_hasil/cp_klip adalah nilai Q0.20 utuh.
Keluaran jaringan dalam "unit" (1 unit = `CP_UNIT` cp) supaya rentang nilai
dan ReLU stabil; cp_klip mengubahnya jadi cp integer untuk mesin.
"""
from __future__ import annotations

import numpy as np

FITUR = 770            # harus sama dengan K_MODEL_FITUR
H_MAKS = 256           # harus sama dengan K_MODEL_H_MAKS
KEPALA_UKURAN = 32     # header biner (byte)
Q = 20                 # bit pecahan tetap (K_MODEL_Q)
MAGIC = b"KNN1"
VERSI = 1
CP_UNIT = 400.0        # cp per unit keluaran jaringan

Bobot = dict[str, np.ndarray | float]


def bangun(h: int, benih: int) -> Bobot:
    """Bobot awal kecil determinis: w1/w2 acak terkendali, bias nol."""
    p = np.random.default_rng(benih)
    return {
        "w1": (p.standard_normal((FITUR, h)) * 0.05).astype(np.float32),
        "b1": np.zeros(h, dtype=np.float32),
        "w2": (p.standard_normal((2, h)) * 0.05).astype(np.float32),
        "b2": np.zeros(2, dtype=np.float32),
        "bobot": 0.5,  # bobot jalur keluaran 1 (Q0.20 di ekspor)
    }


def depan(w: Bobot, idx: np.ndarray, s1: float = 1.0, s2: float = 1.0) -> np.ndarray:
    """Forward float berbentuk (N,) unit cp/CP_UNIT; `idx` (N, 33) aktif."""
    n_sampel = idx.shape[0]
    h = w["b1"].shape[0]
    acc = np.zeros((n_sampel, h), dtype=np.float32)
    for slot in range(idx.shape[1]):
        kolom = idx[:, slot]
        sah = kolom >= 0
        acc[sah] += w["w1"][kolom[sah]]  # akumulasi satu-panas, tanpa matmul
    tersembunyi = np.maximum(acc * np.float32(s1) + w["b1"], 0.0)  # ReLU Q0.20
    v = tersembunyi @ w["w2"].T * np.float32(s2) + w["b2"]
    return v[:, 0] + float(w["bobot"]) * v[:, 1]


def snap(w: Bobot, s1: float, s2: float) -> Bobot:
    """Bobot float yang sudah di-snap ke grid int8 (b1/b2/bobot tak berubah).

    Dipakai fine-tune sadar-kuantisasi: maju lewat bobot yang sudah bulat,
    sehingga galat yang diminimalkan adalah galat fungsi yang dijalankan mesin.
    """
    return {
        "w1": np.clip(np.rint(w["w1"] / s1), -127, 127) * s1,
        "w2": np.clip(np.rint(w["w2"] / s2), -127, 127) * s2,
        "b1": w["b1"].astype(np.float32),
        "b2": w["b2"].astype(np.float32),
        "bobot": float(w["bobot"]),
    }


def depan_kuant(w: Bobot, idx: np.ndarray, s1: float, s2: float) -> np.ndarray:
    """Maju dengan bobot sudah bulat int8 — tiruan `k_model_nilai` (unit).

    `depan` memakai bobot float mentah; fungsi ini yang setara dengan berkas
    `.knn` yang dibaca mesin, jadi dipakai untuk mengukur galat kuantisasi.
    """
    wq = snap(w, s1, s2)
    n_sampel = idx.shape[0]
    h = wq["b1"].shape[0]
    acc = np.zeros((n_sampel, h), dtype=np.float32)
    for slot in range(idx.shape[1]):
        kolom = idx[:, slot]
        sah = kolom >= 0
        acc[sah] += wq["w1"][kolom[sah]]
    tersembunyi = np.maximum(acc * np.float32(s1) + wq["b1"], 0.0)
    v = tersembunyi @ wq["w2"].T * np.float32(s2) + wq["b2"]
    return v[:, 0] + float(wq["bobot"]) * v[:, 1]


def kuantisasi(
    w: Bobot, cp_klip: int = CP_UNIT, klip: float = 99.9
) -> tuple[dict, float, float]:
    """Bulatkan bobot ke int8; `klip`% tertinggi dipakai sebagai rentang.

    Rentang dari maksimum absolut membuat satu bobot terpencil memperkasar
    seluruh grid; persentil 99.9 memotong sedikit outlier demi resolusi 10x
    lebih halus di bobot biasa (STE di latih.py memulihkan kerugian potong).
    """

    def _skala(nilai: np.ndarray) -> float:
        ambang = float(np.percentile(np.abs(nilai), klip))
        return max(ambang / 127.0, 1e-9)

    s1 = _skala(w["w1"])
    s2 = _skala(w["w2"])
    h = int(w["b1"].shape[0])
    if not (2 <= h <= H_MAKS):
        raise ValueError(f"H di luar rentang mesin 2..{H_MAKS}")
    hasil = {
        "h": h,
        "w1": np.clip(np.rint(w["w1"] / s1), -127, 127).astype(np.int8),
        "b1": np.rint(w["b1"] * (1 << Q)).astype("<i4"),
        "w2": np.clip(np.rint(w["w2"] / s2), -127, 127).astype(np.int8),
        "b2": np.rint(w["b2"] * (1 << Q)).astype("<i4"),
        "skala1": int(np.rint(s1 * (1 << Q))),
        "skala2": int(np.rint(s2 * (1 << Q))),
        "bobot_hasil": int(np.rint(float(w["bobot"]) * (1 << Q))),
        "cp_klip": int(cp_klip),
    }
    if hasil["skala1"] <= 0 or hasil["skala2"] <= 0:
        raise ValueError("skala hasil kuantisasi tidak positif")
    return hasil, s1, s2


def _hdr(hasil: dict) -> bytes:
    return (
        MAGIC
        + np.uint32(VERSI).tobytes()
        + np.uint32(hasil["h"]).tobytes()
        + np.uint32(FITUR).tobytes()
        + np.int32(hasil["skala1"]).tobytes()
        + np.int32(hasil["skala2"]).tobytes()
        + np.int32(hasil["bobot_hasil"]).tobytes()
        + np.int32(hasil["cp_klip"]).tobytes()
    )


def simpan(berkas: str, w: Bobot, cp_klip: int = CP_UNIT) -> dict:
    """Kuantisasi `w` dan tulis berkas `.knn`; kembalikan header terpakai."""
    hasil, s1, s2 = kuantisasi(w, cp_klip)
    badan = (
        hasil["w1"].tobytes()          # [fitur][H], sama dengan C
        + hasil["b1"].tobytes()
        + hasil["w2"].tobytes()        # [2][H]
        + hasil["b2"].tobytes()
    )
    hdr = _hdr(hasil)
    if len(hdr) != KEPALA_UKURAN:
        raise ValueError("ukuran header ekspor tidak 32 byte")
    with open(berkas, "wb") as f:
        f.write(hdr)
        f.write(badan)
    return hasil


def baca_head(buf: bytes) -> dict:
    """Urai header `.knn` menjadi dict; ValueError bila layout tak didukung."""
    if len(buf) < KEPALA_UKURAN or bytes(buf[:4]) != MAGIC:
        raise ValueError("bukan berkas KNN1")
    (versi, h, fitur, s1, s2, bobot, cp) = np.frombuffer(
        buf[4:32], dtype="<u4,u4,u4,i4,i4,i4,i4", count=1
    )[0]
    if int(versi) != VERSI or int(fitur) != FITUR or not (2 <= int(h) <= H_MAKS):
        raise ValueError("header KNN1 tidak didukung")
    if int(s1) <= 0 or int(s2) <= 0:
        raise ValueError("skala header tidak positif")
    akhir = KEPALA_UKURAN + int(h) * FITUR + 4 * int(h) + 2 * int(h) + 8
    if len(buf) < akhir:
        raise ValueError("berkas KNN1 terpotong")
    return {
        "h": int(h), "skala1": int(s1), "skala2": int(s2),
        "bobot_hasil": int(bobot), "cp_klip": int(cp),
        "w1": np.frombuffer(buf[KEPALA_UKURAN:KEPALA_UKURAN + int(h) * FITUR], np.int8)
                .reshape(FITUR, int(h)),
        "b1": np.frombuffer(buf[KEPALA_UKURAN + int(h) * FITUR:
                                KEPALA_UKURAN + int(h) * FITUR + 4 * int(h)], "<i4"),
        "w2": np.frombuffer(buf[KEPALA_UKURAN + int(h) * FITUR + 4 * int(h):
                                KEPALA_UKURAN + int(h) * FITUR + 4 * int(h) + 2 * int(h)],
                            np.int8).reshape(2, int(h)),
        "b2": np.frombuffer(buf[-8:], "<i4"),
    }


def emulasi(buf: bytes, idx: np.ndarray) -> np.ndarray:
    """Tiruan `k_model_nilai` (int64) — cp per sampel, sudut pandang berjalan."""
    k = baca_head(buf)
    h = k["h"]
    acc = np.zeros((idx.shape[0], h), dtype=np.int64)
    for slot in range(idx.shape[1]):
        kolom = idx[:, slot].astype(np.int64)
        sah = kolom >= 0
        acc[sah] += k["w1"][kolom[sah]]        # Σ kolom fitur aktif (int8)
    hq = np.maximum(acc * np.int64(k["skala1"]) + k["b1"], 0)   # Q0.20 + ReLU
    v = (hq.astype(np.int64) @ k["w2"].T.astype(np.int64)
         * np.int64(k["skala2"])) >> Q
    v = v + k["b2"]                            # (2,) broadcast
    nilai = v[:, 0] + ((np.int64(k["bobot_hasil"]) * v[:, 1]) >> Q)
    return (nilai * np.int64(k["cp_klip"])) >> Q