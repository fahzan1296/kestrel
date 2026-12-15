"""Kestrel — metrik holdout untuk model nilai int8 ter-ekspor.

Semua metrik dihitung pada model yang sudah dibulatkan (bobot int8 bulat),
bukan versi float: fungsi yang menentukan kekuatan mesin adalah fungsi int8
yang dijalankan ``k_model_nilai`` — loss pelatihan float bisa menutupi
pergeseran ratusan cp setelah pembulatan.

Bucket cp (ambang pada unit jaringan, cp_klip = 400):

| bucket | rentang cp   |
|--------|--------------|
| 0      | < -200       |
| 1      | -200 .. -60  |
| 2      | -60 .. +60   |
| 3      | +60 .. +200  |
| 4      | > +200       |
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

_DI_RINI = Path(__file__).resolve().parent
for _jalur in (str(_DI_RINI.parent), str(_DI_RINI)):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import catatan  # noqa: E402  — satu-satunya implementasi SHA-256 berkas
import jaringan  # noqa: E402  — emulator int8 / kontrak ekspor KNN1

AMBANG = (-0.5, -0.15, 0.15, 0.5)   # bucket cp dalam unit jaringan


# Sidik jari berkas: nama Indonesia yang kanonis, plus alias teknis yang
# dipakai alat promosi. Satu implementasi, dua nama panggilan.
sha256_berkas = catatan.sha256_berkas
sha256_file = catatan.sha256_berkas


def bagi_berbenih(n: int, benih: int, fraksi: float = 0.1) -> tuple[np.ndarray, np.ndarray]:
    """Bagi ``n`` indeks menjadi (latih, validasi) berbenih yang reprodusibel.

    Satu-satunya definisi split: permutasi ``default_rng(benih)``; potongan
    awal sebesar ``fraksi`` (minimum satu, bila ``n > 0``) adalah holdout.
    Fase latih utama, STE, dan metrik akhir memakai fungsi yang sama, jadi
    "holdout" benar-benar tak pernah dilihat pelatihan.
    """
    if n <= 0:
        kosong = np.empty(0, dtype=np.intp)
        return kosong, kosong
    urutan = np.random.default_rng(benih).permutation(n)
    potong = max(1, int(n * fraksi))
    return urutan[potong:], urutan[:potong]


def _prediksi(w: jaringan.Bobot, idx: np.ndarray, keluaran: str) -> np.ndarray:
    """Nilai model int8 ter-ekspor (unit jaringan, sudut pandang berjalan)."""
    head = jaringan.baca_head(Path(keluaran).read_bytes())
    s1 = head["skala1"] / (1 << jaringan.Q)
    s2 = head["skala2"] / (1 << jaringan.Q)
    return jaringan.depan_kuant(w, idx, s1, s2)


def bucket(cp: np.ndarray) -> np.ndarray:
    """Indeks bucket 0..4 untuk nilai cp (unit jaringan)."""
    return np.digitize(np.asarray(cp, dtype=np.float64), AMBANG).astype(np.int64)


def semua(
    w: jaringan.Bobot, idx: np.ndarray, cp: np.ndarray, keluaran: str
) -> dict:
    """Metrik holdout lengkap pada model int8 ter-ekspor.

    - ``mae_cp`` / ``rms_cp`` : galat absolut / RMS terhadap target, dalam cp.
    - ``persetujuan``          : fraksi posisi dengan tanda (menang/seri/kalah) sama.
    - ``akurasi_bucket``       : fraksi posisi yang jatuh di bucket cp yang sama.
    - ``korelasi``             : korelasi Pearson prediksi vs target.
    - ``galat_int8_*_cp``      : selisih forward int8 vs float = efek pembulatan.
    """
    if idx.shape[0] == 0:
        raise ValueError("holdout kosong: tak ada metrik yang bisa dihitung")
    pred = _prediksi(w, idx, keluaran)
    beda = pred - cp
    galat = np.abs(pred - jaringan.depan(w, idx)) * jaringan.CP_UNIT
    corr = 0.0 if float(cp.std()) == 0.0 else float(np.corrcoef(pred, cp)[0, 1])
    return {
        "posisi": int(idx.shape[0]),
        "mae_cp": float(np.abs(beda).mean() * jaringan.CP_UNIT),
        "rms_cp": float(np.sqrt((beda**2).mean()) * jaringan.CP_UNIT),
        "persetujuan": float((np.sign(pred) == np.sign(cp)).mean()),
        "akurasi_bucket": float((bucket(pred) == bucket(cp)).mean()),
        "korelasi": corr,
        "galat_int8_rerata_cp": float(galat.mean()),
        "galat_int8_maks_cp": float(galat.max()),
    }