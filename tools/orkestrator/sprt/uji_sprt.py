"""Kestrel — uji standalone gerbang SPRT (tanpa pytest, tanpa mesin).

Jalankan: ``python3 tools/orkestrator/sprt/uji_sprt.py`` — keluar 0 bila
semua uji lulus. Yang diuji adalah kontrak statistiknya: LLR seri ~0,
kandidat kuat/lemah ekstrem terputus ke arah benar, aliran setara (seed
tetap) tidak pernah naik ke terima_h1, lantai sampel unik menahan h1 dini,
dedupe per (langkah, warna), dan klasifikasi gagal-proses sebagai
tak-selesai (bukan kalah) yang adil untuk kedua sisi.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "duel_ab"))

import sprt  # noqa: E402
from duel_ab import HasilGame  # noqa: E402


def uji_seri_llr_nol() -> None:
    """Seri tidak menggerakkan LLR: peluang seri sama di kedua hipotesis."""
    uji = sprt.UjiSPRT()
    for _ in range(60):
        uji.perbarui(sprt.SERI)
    assert abs(uji.llr) < 1e-9, f"llr seri harus 0, dapat {uji.llr}"
    assert uji.status == sprt.LANJUT, uji.status


def uji_kandidat_kuat() -> None:
    """Aliran menang murni (150x) wajib mencapai terima_h1."""
    uji = sprt.UjiSPRT()
    for _ in range(150):
        uji.perbarui(sprt.MENANG)
    assert uji.status == sprt.TERIMA_H1, (uji.status, uji.llr)
    assert uji.unik_selesai >= 30


def uji_kandidat_lemah() -> None:
    """Aliran kalah murni (150x) wajib mencapai terima_h0."""
    uji = sprt.UjiSPRT()
    for _ in range(150):
        uji.perbarui(sprt.KALAH)
    assert uji.status == sprt.TERIMA_H0, (uji.status, uji.llr)


def uji_setara_tak_promosi() -> None:
    """Aliran setara sejati (seed tetap) tidak boleh naik ke terima_h1."""
    acak = random.Random(20261216)
    uji = sprt.UjiSPRT()
    for _ in range(400):
        r = acak.random()
        hasil = sprt.SERI if r < 0.6 else sprt.MENANG if r < 0.8 else sprt.KALAH
        uji.perbarui(hasil)
    assert uji.status != sprt.TERIMA_H1, (uji.status, uji.llr)


def uji_lantai_unik_h1() -> None:
    """LLR menembus batas atas <30 unik tetap LANJUT; di 30 baru terima_h1."""
    uji = sprt.UjiSPRT(elo1=200.0)  # LLR per menang besar: tembus dini
    while uji.llr < uji.batas_atas and uji.unik_selesai < 30:
        uji.perbarui(sprt.MENANG)
    assert uji.unik_selesai < 30 and uji.status == sprt.LANJUT, (
        uji.unik_selesai, uji.status)
    while uji.unik_selesai < 30:
        uji.perbarui(sprt.MENANG)
    assert uji.status == sprt.TERIMA_H1, uji.status


def uji_elo_estimasi_dan_ci() -> None:
    """Skor seimbang -> Elo 0; skor 60% -> ~70.4 Elo; CI memuat estimasi."""
    seimbang = sprt.UjiSPRT()
    for _ in range(80):
        seimbang.perbarui(sprt.MENANG)
        seimbang.perbarui(sprt.KALAH)
    for _ in range(40):
        seimbang.perbarui(sprt.SERI)
    assert abs(seimbang.elo_estimasi()) < 1e-9, seimbang.elo_estimasi()
    unggul = sprt.UjiSPRT()
    for _ in range(120):
        unggul.perbarui(sprt.MENANG)
    for _ in range(80):
        unggul.perbarui(sprt.KALAH)
    harap = 400.0 * math.log10(0.6 / 0.4)
    assert abs(unggul.elo_estimasi() - harap) < 0.5, unggul.elo_estimasi()
    ci = unggul.ci95_elo()
    assert ci is not None and ci[0] < harap < ci[1], ci


def uji_cap_belum_terputus() -> None:
    """Cap maks_game tercapai tanpa putusan -> belum_terputus (anti-promosi)."""
    uji = sprt.UjiSPRT(maks_game=10)
    for _ in range(10):
        uji.perbarui(sprt.SERI)
    assert uji.status == sprt.BELUM, uji.status


def uji_kunci_unik() -> None:
    """Kunci dedupe sensitif langkah dan warna kandidat."""
    a = sprt.kunci_unik(["e2e4", "e7e5"], "putih")
    assert a == sprt.kunci_unik(["e2e4", "e7e5"], "putih")
    assert a != sprt.kunci_unik(["e2e4", "e7e5"], "hitam")
    assert a != sprt.kunci_unik(["e2e4", "c7c5"], "putih")


def uji_klasifikasi() -> None:
    """Gagal proses/timeout adalah tak-selesai, bukan kalah kandidat."""
    mate_putih = HasilGame(fen_awal="x", pemenang="putih", alasan="mate")
    assert sprt.klasifikasi(mate_putih, True) == sprt.MENANG
    assert sprt.klasifikasi(mate_putih, False) == sprt.KALAH
    gagal = HasilGame(fen_awal="x", pemenang="hitam", alasan="gagal:timeout")
    assert sprt.klasifikasi(gagal, True) == sprt.TAK_SELESAI
    seri = HasilGame(fen_awal="x", pemenang="seri", alasan="50-langkah")
    assert sprt.klasifikasi(seri, False) == sprt.SERI
    tak = HasilGame(fen_awal="x")  # default tak-selesai/batas-ply
    assert sprt.klasifikasi(tak, True) == sprt.TAK_SELESAI


def uji_batas_wald() -> None:
    """Batas atas/bawah sesuai rumus ln((1-beta)/alfa) dan negatifnya."""
    uji = sprt.UjiSPRT(alfa=0.05, beta=0.05)
    harap = math.log(0.95 / 0.05)
    assert abs(uji.batas_atas - harap) < 1e-12
    assert abs(uji.batas_bawah + harap) < 1e-12


DAFTAR_UJI = [
    uji_seri_llr_nol, uji_kandidat_kuat, uji_kandidat_lemah,
    uji_setara_tak_promosi, uji_lantai_unik_h1, uji_elo_estimasi_dan_ci,
    uji_cap_belum_terputus, uji_kunci_unik, uji_klasifikasi, uji_batas_wald,
]


def main() -> int:
    """Jalankan semua uji_*; 0 bila semua lulus, 1 bila ada gagal."""
    gagal = 0
    for uji in DAFTAR_UJI:
        try:
            uji()
            print(f"LULUS {uji.__name__}")
        except AssertionError as galat:
            gagal += 1
            print(f"GAGAL {uji.__name__}: {galat}")
    print(f"hasil: {len(DAFTAR_UJI) - gagal}/{len(DAFTAR_UJI)} lulus")
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())
