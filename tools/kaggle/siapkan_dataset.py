"""Siapkan + unggah dua dataset Kaggle dari jalur latih repo.

1. `kestrel-data-gen2`  — shard data KMRCDS01 (baca dari --sumber).
2. `kestrel-trainer`    — snapshot kode `tools/latih/` (latih, dataset, fitur,
   jaringan, uji_peta + subfolder pemantauan) supaya kernel menjalankan pelatih
   yang sama seperti di host, bukan salinan lain.

Keterangan idempotensi: tanpa `--perbarui`, hanya `kaggle datasets create`
(yang butuh dataset baru), jadi slug yang sudah ada membuat skrip ini
melaporkan kegagalan dan keluar non-nol supaya pengambilnya memilih
`kaggle kernels push` langsung. Dengan `--perbarui`, snapshot unggah
sebagai versi dataset baru (`kaggle datasets version`), dengan fallback ke
`kaggle datasets create` bila slug belum ada. Snapshot kode selalu
menyertakan berkas `.commit` berisi HEAD repo, sehingga manifest di
kernel mencatat komit asli (bukan `tak-diketahui`).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

AKAR_REPO = Path(__file__).resolve().parent.parent.parent
LATIH = AKAR_REPO / "tools" / "latih"
PEMANTAUAN = LATIH / "pemantauan"


def _tulis_metadata(tujuan: Path, slug: str, judul: str) -> None:
    """Tulis dataset-metadata.json (dibutuhkan CLI Kaggle)."""
    (tujuan / "dataset-metadata.json").write_text(
        json.dumps(
            {"title": judul, "id": slug, "licenses": [{"name": "CC0-1.0"}]},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _komit_repo() -> str:
    """HEAD repo (`git rev-parse HEAD`), atau `tak-diketahui` bila gagal."""
    hasil = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=AKAR_REPO, capture_output=True, text=True
    )
    komit = hasil.stdout.strip()
    return komit if hasil.returncode == 0 and komit else "tak-diketahui"


def _unggah(tujuan: Path, perbarui: bool = False) -> int:
    """Unggah staging, buat atau perbarui dataset; kembalikan kode keluar.

    Bila `perbarui` dan slug sudah ada, jalankan `kaggle datasets version`
    dulu; bila itu gagal (mis. slug belum ada), turunkan ke `datasets create`.
    """
    if perbarui:
        catatan = f"snapshot pelatih {datetime.now().isoformat(timespec='seconds')}"
        print(f"$ kaggle datasets version -p {tujuan} -m {catatan!r}")
        rc = subprocess.call(
            [
                "kaggle", "datasets", "version",
                "-p", str(tujuan), "-m", catatan,
            ]
        )
        if rc == 0:
            return 0
        print("version gagal, fallback ke datasets create", file=sys.stderr)
    print(f"$ kaggle datasets create -p {tujuan}")
    return subprocess.call(["kaggle", "datasets", "create", "-p", str(tujuan)])


def _siapkan_kode(tujuan: Path) -> None:
    """Salin snapshot kode pelatih (bukan data) ke folder unggah."""
    for nama in ("latih.py", "dataset.py", "fitur.py", "jaringan.py", "uji_peta.py"):
        shutil.copy2(LATIH / nama, tujuan / nama)
    # `kaggle datasets create` hanya mengunggah berkas tingkat atas, jadi subfolder
    # `pemantauan/` hilang; kernel yang membangun ulang folder `pemantauan/`
    # menemukannya lewat awalan `pemantauan_`.
    for berkas in sorted(PEMANTAUAN.glob("*.py")):
        shutil.copy2(berkas, tujuan / f"pemantauan_{berkas.name}")
    (tujuan / ".commit").write_text(_komit_repo() + "\n", encoding="utf-8")
    _tulis_metadata(tujuan, "fahzandewantara/kestrel-trainer",
                    "Kestrel MK1 trainer snapshot")


def _siapkan_data(tujuan: Path, sumber: Path) -> int:
    """Salin shard KMRCDS01 dari sumber; kembalikan jumlah shard."""
    (tujuan).mkdir(parents=True, exist_ok=True)
    shard = sorted(sumber.glob("*.bin")) + sorted(sumber.glob("*.dat"))
    if not shard:
        print(f"tidak ada shard di {sumber}", file=sys.stderr)
        return 0
    for berkas in shard:
        shutil.copy2(berkas, tujuan / berkas.name)
    _tulis_metadata(tujuan, "fahzandewantara/kestrel-data-gen2",
                    "Kestrel MK1 selfplay data gen2")
    return len(shard)


def main() -> int:
    p = argparse.ArgumentParser(description="Unggah dataset Kaggle jalur latih.")
    p.add_argument("--sumber", required=True,
                   help="folder berisi shard *.bin/*.dat (KMRCDS01)")
    p.add_argument("--staging", default="/tmp/kaggle-staging",
                   help="folder kerja unggah (di luar repo)")
    p.add_argument("--hanya-kode", action="store_true",
                   help="lewati data, unggah snapshot kode saja")
    p.add_argument("--perbarui", action="store_true",
                   help="unggah sebagai versi baru bila slug ada, buat jika belum")
    a = p.parse_args()

    kode = Path(a.staging) / "kestrel-trainer"
    data = Path(a.staging) / "kestrel-data-gen2"
    for d in (kode, data):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)

    _siapkan_kode(kode)
    rc_kode = _unggah(kode, perbarui=a.perbarui)

    rc_data = 0
    if not a.hanya_kode:
        n = _siapkan_data(data, Path(a.sumber))
        if n == 0:
            return 1
        rc_data = _unggah(data, perbarui=a.perbarui)
    if rc_kode or rc_data:
        print("gagal membuat dataset (slug mungkin sudah ada)", file=sys.stderr)
        return 1
    print("dataset siap; jalankan: kaggle kernels push -p tools/kaggle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())