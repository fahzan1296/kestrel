"""Kestrel — orkestrator loop: buat shard depth 12, lalu panggil pelatih.

Alur satu putaran lokal (tanpa Kaggle): ``selfplay`` mesin menghasilkan
shard-shard ``KMRCDS01`` pada kedalaman tetap 12 (lihat ``shard.py``),
sidik SHA-256 tiap shard dicatat ke ``indeks-shard.json``, lalu
``tools/latih/latih.py`` dipanggil atas shard yang sama. Pelatih sendiri
menulis manifest run berisi commit repo, benih, sidik shard yang sama, dan
sidik ``.knn`` — jadi kombinasi commit + benih + daftar SHA-256 shard pada
manifest cukup untuk mereproduksi byte ``.knn`` yang identik pada run ulang.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

_DI = Path(__file__).resolve().parent
if str(_DI) not in sys.path:
    sys.path.insert(0, str(_DI))

import shard  # noqa: E402

AKAR_REPO = _DI.parents[2]             # tools/latih/orkestrasi -> akar repo
PELATIH = AKAR_REPO / "tools" / "latih" / "latih.py"


def _mesin_default() -> str:
    """Jalur binari mesin bawaan relatif terhadap akar repo."""
    return str(AKAR_REPO / "build" / "mesin-host")


def _tambah_argumen_latih(p: argparse.ArgumentParser) -> None:
    """Argumen pelatih yang diteruskan apa adanya ke ``latih.py``."""
    p.add_argument("--hidden", type=int, default=64)
    p.add_argument("--epoch", type=int, default=3)
    p.add_argument("--lr", type=float, default=0.02)
    p.add_argument("--bentuk", type=int, default=512)
    p.add_argument("--benih-lat", dest="benih_latih", type=int, default=7)
    p.add_argument("--ste-epoch", type=int, default=2)
    p.add_argument("--decay", type=float, default=1e-5)


def perintah_latih(shard_paths: list[Path], folder: Path, a) -> list[str]:
    """Bangun perintah pelatih; keluaran sengaja tak diteruskan.

    Tanpa ``--keluaran``, pelatih menulis ``model.knn`` di dalam folder run
    barunya di bawah ``folder/run-latih`` — satu folder, satu bukti utuh.
    """
    return [
        sys.executable, str(PELATIH),
        *[str(s) for s in shard_paths],
        "--hidden", str(a.hidden), "--epoch", str(a.epoch),
        "--lr", str(a.lr), "--bentuk", str(a.bentuk),
        "--benih", str(a.benih_latih), "--ste-epoch", str(a.ste_epoch),
        "--decay", str(a.decay),
        "--label", a.label,
        "--hasil", str(folder / "run-latih"),
    ]


def main(argv: list[str] | None = None) -> int:
    """Satu putaran orkestrasi; 0 bila shard (dan latih) berhasil."""
    p = argparse.ArgumentParser(
        description="Buat shard self-play depth 12 lalu latih model.")
    p.add_argument("--folder", default="hasil/loop",
                   help="folder shard + indeks + arsip run")
    p.add_argument("--jumlah-shard", type=int, default=4)
    p.add_argument("--game-per-shard", type=int, default=50)
    p.add_argument("--benih", type=int, default=42,
                   help="benih awal shard pertama")
    p.add_argument("--ply-acak", type=int, default=8)
    p.add_argument("--mesin", default=_mesin_default())
    p.add_argument("--label", default="loop",
                   help="label folder run pelatih")
    p.add_argument("--tanpa-latih", action="store_true",
                   help="hanya buat shard + indeks, jangan latih")
    _tambah_argumen_latih(p)
    a = p.parse_args(argv)

    folder = Path(a.folder)
    shard_paths = shard.buat_shard(
        folder, a.jumlah_shard, a.game_per_shard, a.benih,
        mesin=a.mesin, ply_acak=a.ply_acak)
    indeks = shard.tulis_indeks(folder, shard_paths)
    for s in shard.sidik(shard_paths):
        print(f"shard {s['nama']}: {s['byte']} byte sha256={s['sha256']}")
    print(f"indeks: {indeks} (kedalaman={shard.KEDALAMAN})")

    if a.tanpa_latih:
        return 0
    # check=True: pelatih gagal = orkestrasi gagal, tak ada promosi senyap.
    subprocess.run(perintah_latih(shard_paths, folder, a), check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
