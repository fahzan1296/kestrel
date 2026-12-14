"""Kestrel MK1 — gate regresi holdout: bandingkan kandidat terhadap incumbent.

Lapis pertama seleksi, dan yang paling sering dipakai: fungsi murni atas dua
manifest run, tanpa menjalankan mesin, sehingga boleh berjalan setiap kali satu
run Kaggle selesai. Ia TIDAK mengukur Elo — ia hanya memastikan model nilai int8
ter-ekspor tidak mundur pada metrik holdout sebelum duel; duel tetap pengukur
kekuatan yang diterima (lihat ``docs/training-architecture.md``).

Aturan putus (dicantumkan ulang di bukti supaya bisa diaudit): kandidat menang
bila TIDAK ada metrik inti yang mundur melewati toleransi dan ADA metrik inti
yang membaik melewati margin. "Setara" bukan menang: incumbent dipertahankan,
supaya klaim peningkatan harus dibayar dengan bukti, bukan dengan noise.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Metrik holdout menurut definisi ``metrik.py``. Arah lebih-baik harus eksplisit:
# galat yang mengecil hanya berarti bila keputusan memakai ambang yang sama.
KECIL_BAIK = ("mae_cp", "rms_cp", "galat_int8_rerata_cp", "galat_int8_maks_cp")
BESAR_BAIK = ("korelasi", "persetujuan", "akurasi_bucket")
METRIK_INTI = KECIL_BAIK + BESAR_BAIK


@dataclass(frozen=True)
class Nilai:
    """Verdict satu metrik kandidat terhadap incumbent."""

    metrik: str
    kandidat: float
    incumbent: float
    perubahan: float  # relatif, sudah dinormalkan ke arah lebih-baik
    verdict: str      # "membaik" | "setara" | "regresi"


@dataclass(frozen=True)
class Keputusan:
    """Hasil gate: lulus atau tidak, dengan alasan yang bisa dikutip."""

    lulus: bool
    alasan: str
    nilai: list[Nilai] = field(default_factory=list)


def perubahan_relatif(kandidat: float, incumbent: float, kecil_baik: bool) -> float:
    """Perubahan relatif satu metrik, dinormalkan ke arah lebih-baik.

    Positif = membaik. Metrik dengan incumbent nol dikembalikan sebagai
    +1/-1/0 supaya tetap terurut tanpa pembagian nol.
    """
    selisih = kandidat - incumbent
    if incumbent == 0.0:
        if selisih == 0.0:
            return 0.0
        return 1.0 if (selisih > 0.0) != kecil_baik else -1.0
    rel = selisih / abs(incumbent)
    return -rel if kecil_baik else rel


def putuskan(
    kandidat: dict,
    incumbent: dict | None,
    margin: float = 0.02,
    toleransi: float = 0.02,
) -> Keputusan:
    """Bandingkan metrik holdout kandidat dan incumbent.

    ``incumbent`` kosong berarti belum ada baseline: kandidat diterima
    sebagai baseline pertama agar iterasi berikutnya punya pembanding.
    """
    k_met = (kandidat or {}).get("metrik") or {}
    i_met = (incumbent or {}).get("metrik") or {}
    if not i_met:
        return Keputusan(True, "belum ada incumbent: kandidat jadi baseline", [])

    nilai: list[Nilai] = []
    membaikan = 0
    regresi = 0
    for nama in METRIK_INTI:
        kan, inc = k_met.get(nama), i_met.get(nama)
        if kan is None or inc is None:
            continue  # metrik tak dihitung run ini: tak menjadi bukti apa pun
        ubah = perubahan_relatif(float(kan), float(inc), nama in KECIL_BAIK)
        if ubah >= margin:
            verdict = "membaik"
            membaikan += 1
        elif ubah <= -toleransi:
            verdict = "regresi"
            regresi += 1
        else:
            verdict = "setara"
        nilai.append(Nilai(nama, float(kan), float(inc), ubah, verdict))

    if regresi:
        return Keputusan(False, f"{regresi} metrik inti mundur (tolak)", nilai)
    if membaikan:
        return Keputusan(
            True, f"{membaikan} metrik inti membaik, nol regresi (terima)", nilai
        )
    return Keputusan(False, "setara dengan incumbent: tak ada peningkatan", nilai)