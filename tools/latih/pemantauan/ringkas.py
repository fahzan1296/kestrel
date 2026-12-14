"""Kestrel MK1 — ringkasan hasil run latih dari folder manifest.

Membaca setiap ``manifest.json`` di bawah akar folder run dan mencetak:

- indeks run (tabel), urut id run — id berawalan stempel waktu UTC;
- diff dua run terbaru (latest vs sebelumnya) untuk metrik inti;
- ``--json`` untuk keluaran mesin-baca (alat lain / CI).

Contoh::

    python3 tools/latih/pemantauan/ringkas.py /kaggle/working/hasil
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_DI_RINI = Path(__file__).resolve().parent
for _jalur in (str(_DI_RINI), str(_DI_RINI.parent)):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import catatan  # noqa: E402  — akar folder run default + nama manifest

METRIK_INTI = ("mae_cp", "akurasi_bucket", "korelasi", "galat_int8_rerata_cp")
JUDUL = ("run", "waktu", "holdout", "h", "epok", "mae_cp", "bucket",
         "korelasi", "galat_int8", "knn_sha", "commit", "status")


def indeks(akar: str | Path) -> list[dict]:
    """Manifest semua run di bawah akar, urut id run (stempel waktu UTC)."""
    return [
        json.loads(b.read_text(encoding="utf-8"))
        for b in sorted(Path(akar).glob(f"*/{catatan.MANIFEST}"))
    ]


def _baris(m: dict) -> tuple:
    """Satu baris tabel indeks; metrik tak ada ditulis ``-``."""
    k = m.get("konfigurasi", {})
    met = m.get("metrik", {})
    return (
        m.get("run", "?"),
        m.get("waktu_mulai", "?"),
        str(met.get("posisi", "-")),
        str(k.get("hidden", "-")),
        str(m.get("epoch_dicatat", "-")),
        *(f"{met[x]:.1f}" if isinstance(met.get(x), (int, float)) else "-"
          for x in METRIK_INTI),
        (m.get("keluaran", {}).get("sha256") or "-")[:12],
        (m.get("commit") or "-")[:8],
        m.get("status", "?"),
    )


def _tabel(judul: tuple, baris: list[tuple]) -> str:
    """Tabel rata kiri; lebar kolom mengikuti isi terpanjang."""
    lebar = [
        max([len(str(judul[i]))] + [len(str(b[i])) for b in baris])
        for i in range(len(judul))
    ]
    tolok = ["  ".join(str(judul[i]).ljust(lebar[i]) for i in range(len(judul)))]
    tolok += [
        "  ".join(str(b[i]).ljust(lebar[i]) for i in range(len(b))) for b in baris
    ]
    return "\n".join(tolok)


def delta(a: dict, b: dict) -> list[tuple[str, float, float, float]]:
    """Selisih metrik inti (``b - a``) untuk metrik numerik yang ada di keduanya."""
    ma, mb = a.get("metrik", {}), b.get("metrik", {})
    return [
        (nama, float(ma[nama]), float(mb[nama]), float(mb[nama]) - float(ma[nama]))
        for nama in METRIK_INTI
        if isinstance(ma.get(nama), (int, float))
        and isinstance(mb.get(nama), (int, float))
    ]


def cetak_delta(a: dict, b: dict) -> str:
    """Tabel diff dua run terbaru: metrik | sebelumnya | terbaru | delta."""
    return _tabel(
        ("metrik", "sebelum", "terbaru", "delta"),
        [(n, f"{x:.3f}", f"{y:.3f}", f"{d:+.3f}") for n, x, y, d in delta(a, b)],
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="ringkas hasil run latih Kestrel MK1"
    )
    p.add_argument(
        "akar", nargs="?", default=None,
        help="akar folder run (default: $KESTREL_HASIL, "
             "/kaggle/working/hasil bila ada, jika tidak hasil/)",
    )
    p.add_argument("--json", action="store_true", help="keluaran JSON, bukan tabel")
    a = p.parse_args(argv)
    akar = Path(a.akar) if a.akar else catatan.akar_default()
    daftar = indeks(akar)
    if not daftar:
        print(f"tak ada run di {akar}")
        return 1
    if a.json:
        muatan: dict = {"run": daftar}
        if len(daftar) >= 2:
            muatan["delta"] = [
                {"metrik": n, "sebelum": x, "terbaru": y, "delta": d}
                for n, x, y, d in delta(daftar[-2], daftar[-1])
            ]
        print(json.dumps(muatan, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    print(_tabel(JUDUL, [_baris(m) for m in daftar]))
    if len(daftar) >= 2:
        print()
        print(cetak_delta(daftar[-2], daftar[-1]))
    else:
        print("\n(hanya satu run: diff butuh minimal dua run)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())