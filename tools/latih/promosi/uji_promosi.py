"""Kestrel — uji gate promosi (urai permil, vonis dua warna, holdout).

Berkas uji standalone: jalankan ``python3 uji_promosi.py`` tanpa pytest;
setiap fungsi ``uji_*`` melempar AssertionError bila melanggar, dan
``main()`` mengembalikan 0 (lulus) / 1 (gagal).
"""
from __future__ import annotations

import contextlib
import io
import stat
import sys
import tempfile
from pathlib import Path
_DI = Path(__file__).resolve().parent
for _jalur in (str(_DI), str(_DI.parent / "pemantauan")):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import gate  # noqa: E402

# Metrik uji: kandidat menang holdout (mae lebih kecil, korelasi lebih besar).
METRIK_KAN = {"mae_cp": 100.0, "korelasi": 0.95, "akurasi_bucket": 0.8}
METRIK_INC = {"mae_cp": 150.0, "korelasi": 0.90, "akurasi_bucket": 0.75}


def _teks_skor(menang: float, seri: float, kalah: float) -> str:
    """Tiru baris akhir mesin dari sudut pandang putih (persen 1 desimal)."""
    tak = round(100.0 - menang - seri - kalah, 1)
    return (f"  duel 0: ply 40, hasil 1\n"
            f"skor (putih): menang  {menang:.1f}%, seri {seri:.1f}%, "
            f"kalah  {kalah:.1f}%, tak selesai {tak:.1f}%\n")


def uji_urai_skor() -> None:
    """Permil terbaca dari baris skor; teks tanpa baris itu ditolak."""
    skor = gate.urai_skor(_teks_skor(60.0, 20.0, 20.0))
    assert skor is not None
    assert (skor.menang, skor.seri, skor.kalah) == (600, 200, 200)
    assert gate.urai_skor("tak ada skor di sini") is None
    # Skor kandidat memperhitungkan seri setengah dan warna nominal.
    assert gate.skor_kandidat(skor, kandidat_putih=True) == 700
    assert gate.skor_kandidat(skor, kandidat_putih=False) == 300


def uji_menang_dua_warna_promosi() -> None:
    """Kandidat menang sebagai putih DAN sebagai hitam -> lulus."""
    jalan_putih = gate.urai_skor(_teks_skor(60.0, 20.0, 20.0))   # kan putih
    jalan_hitam = gate.urai_skor(_teks_skor(20.0, 20.0, 60.0))   # kan hitam
    vonis = gate.putuskan(jalan_putih, jalan_hitam, METRIK_KAN, METRIK_INC)
    assert vonis.lulus, vonis.alasan
    assert vonis.skor_kandidat_putih == 700
    assert vonis.skor_kandidat_hitam == 700


def uji_warna_terbelah_tolak() -> None:
    """Menang hanya satu warna (split colour) -> tolak walau holdout baik."""
    jalan_putih = gate.urai_skor(_teks_skor(60.0, 20.0, 20.0))
    jalan_hitam = gate.urai_skor(_teks_skor(60.0, 20.0, 20.0))   # putih menang lagi
    vonis = gate.putuskan(jalan_putih, jalan_hitam, METRIK_KAN, METRIK_INC)
    assert not vonis.lulus
    assert vonis.skor_kandidat_hitam == 300
    assert "dua warna" in vonis.alasan


def uji_holdout_lebih_buruk_tolak() -> None:
    """Duel menang dua warna tapi mae kandidat lebih besar -> tolak."""
    jalan_putih = gate.urai_skor(_teks_skor(60.0, 20.0, 20.0))
    jalan_hitam = gate.urai_skor(_teks_skor(20.0, 20.0, 60.0))
    buruk = dict(METRIK_KAN, mae_cp=999.0)
    vonis = gate.putuskan(jalan_putih, jalan_hitam, buruk, METRIK_INC)
    assert not vonis.lulus and not vonis.holdout_lulus
    assert "holdout" in vonis.alasan


def _mesin_palsu(folder: Path, mode: str) -> Path:
    """Skrip mesin tiruan: mencetak skor tetap per penugasan warna nominal."""
    if mode == "menang":
        baris_putih = "menang  60.0%, seri 20.0%, kalah  20.0%, tak selesai 0.0%"
        baris_hitam = "menang  20.0%, seri 20.0%, kalah  60.0%, tak selesai 0.0%"
    else:  # "belah": putih yang menang pada kedua penugasan nama
        baris_putih = "menang  60.0%, seri 20.0%, kalah  20.0%, tak selesai 0.0%"
        baris_hitam = baris_putih
    skrip = folder / f"mesin-{mode}.py"
    skrip.write_text(
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "argv = sys.argv\n"
        f"PUTIH = {baris_putih!r}\nHITAM = {baris_hitam!r}\n"
        "i = argv.index('--model-putih')\n"
        "baris = PUTIH if 'kandidat' in argv[i + 1] else HITAM\n"
        "print('skor (putih): ' + baris)\n",
        encoding="utf-8")
    skrip.chmod(skrip.stat().st_mode | stat.S_IEXEC)
    return skrip


def _jalankan_main(folder: Path, mode: str) -> tuple[int, Path]:
    """Jalankan gate.main dengan mesin palsu (shebang); kembalikan (rc, dest)."""
    folder.mkdir(parents=True, exist_ok=True)
    kan = folder / "kandidat.knn"
    inc = folder / "incumbent.knn"
    kan.write_bytes(b"KNN1-kandidat-uji")
    inc.write_bytes(b"KNN1-incumbent-uji")
    (folder / "man-kan.json").write_text(
        '{"metrik": {"mae_cp": 100.0, "korelasi": 0.95}}', encoding="utf-8")
    (folder / "man-inc.json").write_text(
        '{"metrik": {"mae_cp": 150.0, "korelasi": 0.90}}', encoding="utf-8")
    dest = folder / "dest"
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        rc = gate.main([
            "--kandidat", str(kan), "--incumbent", str(inc),
            "--metrik-kandidat", str(folder / "man-kan.json"),
            "--metrik-incumbent", str(folder / "man-inc.json"),
            "--dest", str(dest), "--mesin", str(_mesin_palsu(folder, mode)),
            "--duel", "2", "--kedalaman", "1",
        ])
    return int(rc), dest


def uji_main_promosi_dan_penolakan() -> None:
    """End-to-end palsu: menang dua warna menyalin; belah warna menolak."""
    with tempfile.TemporaryDirectory() as d:
        rc, dest = _jalankan_main(Path(d) / "menang", "menang")
        assert rc == 0, "kandidat menang dua warna wajib dipromosikan (rc 0)"
        assert (dest / "kandidat.knn").read_bytes() == b"KNN1-kandidat-uji"
    with tempfile.TemporaryDirectory() as d:
        rc, dest = _jalankan_main(Path(d) / "belah", "belah")
        assert rc != 0, "warna terbelah wajib menolak (rc != 0)"
        assert not (dest / "kandidat.knn").exists()


def main() -> int:
    for uji in (uji_urai_skor, uji_menang_dua_warna_promosi,
                uji_warna_terbelah_tolak, uji_holdout_lebih_buruk_tolak,
                uji_main_promosi_dan_penolakan):
        try:
            uji()
        except AssertionError as e:
            print(f"GAGAL {uji.__name__}: {e}")
            return 1
        print(f"ok   {uji.__name__}")
    print("SUKSES semua uji promosi lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
