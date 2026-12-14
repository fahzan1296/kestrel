"""Unduh + verifikasi keluaran kernel Kaggle (`.knn` + arsip pemantauan).

Memakai `kaggle kernels output` (berkas keluaran kernel), lalu mencetak ringkas
isi `manifest.json` (posisi, metrik holdout, sidik jari berkas) sehingga hasil
run Kaggle bisa diperiksa tanpa membuka seluruh log — dan sidik jari SHA-256
`gen-kaggle.knn` yang dicetak di sini yang dipakai untuk duel.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def _sha256(berkas: Path) -> str:
    h = hashlib.sha256()
    with berkas.open("rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description="Unduh keluaran kernel latih.")
    p.add_argument("--kernel", default="fahzandewantara/kestrel-latih-gen1",
                   help="slug kernel Kaggle")
    p.add_argument("--tujuan", required=True, help="folder unduhan (di luar repo)")
    a = p.parse_args()

    tujuan = Path(a.tujuan)
    tujuan.mkdir(parents=True, exist_ok=True)
    # tanpa -w: -w mengunduh ke cwd dan mengalahkan -p
    rc = subprocess.call(
        ["kaggle", "kernels", "output", a.kernel, "-p", str(tujuan)]
    )
    if rc:
        print("unduhan gagal", file=sys.stderr)
        return 1

    knn = tujuan / "gen-kaggle.knn"
    if not knn.is_file():
        print("gen-kaggle.knn tidak ada di keluaran kernel", file=sys.stderr)
        return 1
    print(f"knn: {knn} ({knn.stat().st_size} B) sha256={_sha256(knn)}")

    run = sorted(tujuan.glob("hasil/run-*"))
    if not run:
        print("arsip run (hasil/) tidak ikut terunduh", file=sys.stderr)
        return 1
    manifest = json.loads((run[-1] / "manifest.json").read_text(encoding="utf-8"))
    print(f"run: {manifest['run']} | status {manifest['status']} | "
          f"posisi {manifest['posisi']} | epoch dicatat {manifest['epoch_dicatat']}")
    met = manifest.get("metrik")
    if met:
        print("metrik holdout: " + " ".join(
            f"{k}={v:.4g}" for k, v in sorted(met.items())
        ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())