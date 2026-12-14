"""Kestrel MK1 — uji mandiri seleksi: gate, uji tanda duel, pembacaan skor, bukti.

Berjalan tanpa pytest: ``python3 tools/orkestrator/uji_pemilih.py``. Setiap
``uji_*`` mengembalikan pesan kesalahan (str kosong bila lulus); ``main()``
mengembalikan 0 bila semua lulus. Semua kasus kecil dan murni — tak menjalankan
mesin, tak melatih, tak menyentuh berkas status.
"""
from __future__ import annotations

import sys
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
for _jalur in (
    str(_DI_SINI.parent / "latih" / "pemantauan"),
    str(_DI_SINI),
):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import bukti as mod_bukti  # noqa: E402
import duel as mod_duel  # noqa: E402
import gate as mod_gate  # noqa: E402


def _manifest(metrik: dict, commit: str = "abc123", benih: int = 7) -> dict:
    """Manifest tiruan secukupnya untuk gate (hanya ``metrik`` yang dibaca)."""
    return {"run": "tiruan", "commit": commit, "metrik": metrik,
            "konfigurasi": {"benih": benih}, "shard": []}


def uji_gate_tanpa_incumbent() -> str:
    """Tanpa pembanding, kandidat jadi baseline — bukan alasan menolak."""
    putusan = mod_gate.putuskan(_manifest({"mae_cp": 300.0}), None)
    if not putusan.lulus:
        return f"baseline seharusnya lulus: {putusan.alasan}"
    return ""


def uji_gate_membaik() -> str:
    """Semua metrik galat turun 10% (metrik kecil bagus) dan bergerak naik 10%
    (metrik besar bagus): harus terima."""
    inc = {"mae_cp": 300.0, "rms_cp": 400.0, "korelasi": 0.5,
           "akurasi_bucket": 0.4, "persetujuan": 0.6, "galat_int8_rerata_cp": 5.0}
    kan = {k: (v * 0.9 if k in mod_gate.KECIL_BAIK else v * 1.1) for k, v in inc.items()}
    putusan = mod_gate.putuskan(_manifest(kan), _manifest(inc))
    if not putusan.lulus:
        return f"seharusnya terima: {putusan.alasan}"
    if not any(n.verdict == "membaik" for n in putusan.nilai):
        return "tak ada metrik ditandai membaik"
    return ""


def uji_gate_regresi() -> str:
    """Satu metrik inti mundur 20%: harus tolak walau yang lain membaik."""
    inc = {"mae_cp": 300.0, "rms_cp": 400.0, "korelasi": 0.5}
    kan = {"mae_cp": 240.0, "rms_cp": 480.0, "korelasi": 0.55}
    putusan = mod_gate.putuskan(_manifest(kan), _manifest(inc))
    if putusan.lulus:
        return "regresi rms 20% seharusnya ditolak"
    if not any(n.verdict == "regresi" and n.metrik == "rms_cp" for n in putusan.nilai):
        return "rms_cp seharusnya ditandai regresi"
    return ""


def uji_gate_setara() -> str:
    """Kembar: tak ada peningkatan → tak dipromosikan."""
    met = {"mae_cp": 300.0, "rms_cp": 400.0, "korelasi": 0.5}
    putusan = mod_gate.putuskan(_manifest(dict(met)), _manifest(dict(met)))
    if putusan.lulus:
        return "setara seharusnya ditolak (tak ada peningkatan)"
    return ""


def uji_p_tanda_ekstrem() -> str:
    """p-value eksak: 5-0 ≈ 0.0625, 6-0 ≈ 0.03125 (dua sisi)."""
    lima = mod_duel.p_tanda(5, 0)
    enam = mod_duel.p_tanda(6, 0)
    if abs(lima - 0.0625) > 1e-9:
        return f"p_tanda(5,0)={lima}, harap 0.0625"
    if abs(enam - 0.03125) > 1e-9:
        return f"p_tanda(6,0)={enam}, harap 0.03125"
    return ""


def uji_p_tanda_seimbang() -> str:
    """5-5: p=1.0; dan tak ada permainan menentukan → 1.0."""
    if mod_duel.p_tanda(5, 5) != 1.0:
        return "p_tanda(5,5) harus 1.0"
    if mod_duel.p_tanda(0, 0) != 1.0:
        return "p_tanda(0,0) harus 1.0"
    return ""


def uji_putuskan_duel() -> str:
    """Unggul tapi tak signifikan harus ditolak; signifikan harus diterima."""
    lemah = mod_duel.putuskan(mod_duel.Skor(8, 2, 0, 0, 10), 0.05)
    if lemah[0]:
        return "8-2 (p=0.11) seharusnya ditolak pada alfa 0.05"
    kuat = mod_duel.putuskan(mod_duel.Skor(9, 0, 0, 0, 9), 0.05)
    if not kuat[0]:
        return "9-0 seharusnya lulus"
    kalah = mod_duel.putuskan(mod_duel.Skor(2, 8, 0, 0, 10), 0.05)
    if kalah[0]:
        return "tak unggul seharusnya ditolak"
    return ""


def uji_baca_skor_baris_game() -> str:
    """Baris per permainan: skor kandidat, dengan warna yang ditukar mesin."""
    teks = ("duel 0: ply 46, hasil 1\nduel 1: ply 40, hasil 2\n"
            "duel 2: ply 50, hasil 2\nduel 3: ply 60, hasil 3\n"
            "skor (putih): menang  50.0%, seri  25.0%, kalah  25.0%\n")
    skor = mod_duel.baca_skor(teks)
    # game 0/1 = kandidat menang (genap putih, ganjil hitam), game 3 seri
    if (skor.menang, skor.kalah, skor.seri) != (2, 1, 1):
        return f"skor salah: {skor}"
    if skor.permainan != 4:
        return f"permainan={skor.permainan}, harap 4"
    return ""


def uji_baca_skor_persen() -> str:
    """Tanpa baris game, persentase dipakai; skor putih = skor kandidat."""
    teks = "skor (putih): menang  75.0%, seri  0.0%, kalah  25.0%, tak selesai  0.0%\n"
    skor = mod_duel.baca_skor(teks, 4)
    if (skor.menang, skor.kalah) != (3, 1):
        return f"fallback persen salah: {skor}"
    return ""


def uji_baca_skor_kosong() -> str:
    """Keluaran tanpa skor → nol, bukan galat."""
    skor = mod_duel.baca_skor("pakai: kestrel versi | ...\n")
    if skor.permainan or skor.menang or skor.kalah:
        return f"seharusnya nol: {skor}"
    if mod_duel.putuskan(skor)[0]:
        return "tak ada permainan menentukan harus ditolak"
    # baris skor tanpa baris game + jumlah game tetap aman: tetap nol
    kosong = mod_duel.baca_skor("skor (putih): menang  75.0%, seri  0.0%, kalah  25.0%\n", 4)
    if kosong.permainan or kosong.menang or kosong.kalah:
        return f"tanpa baris game seharusnya nol: {kosong}"
    return ""


def uji_id_masukan_stabil() -> str:
    """Sidik jari masukan: stabil untuk input sama, berubah saat benih berubah."""
    a = mod_bukti.id_masukan(_manifest({"mae_cp": 1.0}, commit="aaa", benih=7))
    b = mod_bukti.id_masukan(_manifest({"mae_cp": 1.0}, commit="aaa", benih=7))
    c = mod_bukti.id_masukan(_manifest({"mae_cp": 1.0}, commit="aaa", benih=8))
    if a != b:
        return "id_masukan tak stabil untuk input identik"
    if a == c:
        return "id_masukan tak mengikuti benih"
    if len(a) != 64:
        return f"sha256 harus 64 hex, dapat {len(a)}"
    return ""


SEMUA_UJI = (
    uji_gate_tanpa_incumbent, uji_gate_membaik, uji_gate_regresi,
    uji_gate_setara, uji_p_tanda_ekstrem, uji_p_tanda_seimbang,
    uji_putuskan_duel, uji_baca_skor_baris_game, uji_baca_skor_persen,
    uji_baca_skor_kosong, uji_id_masukan_stabil,
)


def main() -> int:
    gagal = 0
    for uji in SEMUA_UJI:
        pesan = uji()
        if pesan:
            gagal += 1
            print(f"GAGAL {uji.__name__}: {pesan}")
        else:
            print(f"ok   {uji.__name__}")
    print(f"{'GAGAL' if gagal else 'OK'}: {len(SEMUA_UJI)} uji, {gagal} gagal")
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())