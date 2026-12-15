"""CLI backend Colab — parser dan dispatch perintah siapkan/kering/jalankan.

Dipisah dari ``backend`` agar ``ColabBackend`` tetap ringkas; berkas
``backend.py`` tetap bisa dijalankan langsung (shim ke ``main`` di sini).

Mode ``--kering``: dengan argumen staging, staging lama divalidasi apa
adanya (tidak ditimpa); tanpa staging, notebook hasil bangun divalidasi
di memori — tidak ada berkas yang ditulis — lalu exit 0 bila valid.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Impor yang bekerja sebagai modul paket maupun skrip langsung.
try:
    from .backend import ColabBackend
    from .catatan_colab import (
        NAMA_NOTEBOOK,
        bangun_notebook,
        jalur_di_repo,
        validasi_notebook,
    )
except ImportError:  # dijalankan langsung: `python3 .../colab/cli.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backend import ColabBackend  # type: ignore[no-redef]
    from catatan_colab import (  # type: ignore[no-redef]
        NAMA_NOTEBOOK,
        bangun_notebook,
        jalur_di_repo,
        validasi_notebook,
    )


def _parser() -> argparse.ArgumentParser:
    """Parser CLI backend Colab (siapkan / kering / jalankan / unduh)."""
    p = argparse.ArgumentParser(
        description="Backend Colab fallback Kestrel (Kaggle tetap utama)"
    )
    p.add_argument("staging", nargs="?", help="folder staging notebook")
    p.add_argument("--kering", action="store_true",
                   help="validasi saja, tanpa jaringan/env: dengan staging "
                        "memvalidasi staging apa adanya; tanpa staging "
                        "memvalidasi notebook hasil bangun di memori")
    p.add_argument("--jalankan", action="store_true",
                   help="mode nyata; wajib env COLAB_ENABLED=1")
    p.add_argument("--unduh", metavar="HASIL",
                   help="baca ringkasan artefak dari folder hasil lokal")
    p.add_argument("--commit", default="", help="commit repo (env KESTREL_COMMIT)")
    p.add_argument("--permainan", type=int, help="jumlah permainan selfplay")
    p.add_argument("--kedalaman", type=int, help="kedalaman data (1..6)")
    p.add_argument("--hidden", type=int, help="hidden layer latih")
    p.add_argument("--epoch", type=int, help="jumlah epoch latih")
    p.add_argument("--ste-epoch", type=int, dest="ste_epoch", help="epoch STE")
    p.add_argument("--lr", type=float, help="learning rate")
    p.add_argument("--benih", type=int, help="benih latih")
    p.add_argument("--bentuk", type=int, help="bentuk jaringan")
    p.add_argument("--label", help="label run")
    return p


def main(argv: list[str] | None = None) -> int:
    """Dispatch CLI: unduh, atau siapkan/validasi staging lalu kering/jalankan.

    Staging yang sudah berisi notebook TIDAK pernah ditimpa diam-diam:
    ``--kering``/``--jalankan`` (dan ``<staging>`` polos) memvalidasi
    staging lama apa adanya. ``siapkan`` baru hanya berjalan bila staging
    belum ada, atau ada opsi konfigurasi eksplisit di CLI.

    ``--kering`` tanpa staging memvalidasi notebook hasil bangun di
    memori (tanpa menulis berkas apa pun) dan exit 0 bila valid.
    """
    a = _parser().parse_args(argv)
    backend = ColabBackend()
    if a.unduh:
        backend.unduh(a.unduh)
        return 0
    konfig = {
        k: v for k, v in {
            "commit": a.commit or None, "permainan": a.permainan,
            "kedalaman": a.kedalaman, "hidden": a.hidden, "epoch": a.epoch,
            "ste_epoch": a.ste_epoch, "lr": a.lr, "benih": a.benih,
            "bentuk": a.bentuk, "label": a.label,
        }.items() if v is not None
    }
    staging = jalur_di_repo(a.staging) if a.staging else None
    sudah_ada = staging is not None and (staging / NAMA_NOTEBOOK).is_file()
    disiapkan = False
    if staging is not None and (not sudah_ada or konfig):
        backend.siapkan(staging, konfig or None)
        disiapkan = True
    elif staging is not None:
        backend.staging = staging
        print(f"[colab] staging lama dipakai apa adanya (tidak ditimpa): {staging}")
    if a.kering:
        if staging is None:
            galat = validasi_notebook(bangun_notebook(konfig or None))
            if galat:
                raise SystemExit("backend colab: notebook tak valid: " + "; ".join(galat))
            print("[colab] kering OK: notebook hasil bangun valid "
                  "(tanpa staging: validasi di memori, tanpa menulis berkas, "
                  "tanpa jaringan)")
        else:
            backend.jalankan(kering=True)
        return 0
    if a.jalankan:
        if staging is None:
            raise SystemExit(
                "backend colab: --jalankan butuh argumen staging, contoh: "
                "COLAB_ENABLED=1 python3 .../colab/backend.py <staging> --jalankan"
            )
        backend.jalankan(kering=False)
        return 0
    if staging is not None:
        if disiapkan:
            print("[colab] siapkan selesai; validasi: --kering, eksekusi Colab "
                  "manual setelah COLAB_ENABLED=1 --jalankan")
        else:
            print("[colab] staging tidak berubah; --kering memvalidasinya, "
                  "eksekusi Colab manual setelah COLAB_ENABLED=1 --jalankan")
        return 0
    _parser().print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
