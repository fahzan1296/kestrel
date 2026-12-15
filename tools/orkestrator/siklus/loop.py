"""Kestrel MK1 — orchestrator loop tertutup (versi slim).

Dispatch ke 5 tahap via `loop_tahap`; argparse semua opsi lama dipertahankan.
Entry point: `python3 -m tools.orkestrator.siklus.loop` ATAU
`python3 tools/orkestrator/siklus/loop.py`.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
# Relative imports untuk package
try:
    from .loop_tahap import (
        _tahap_kode,
        _tahap_data,
        _tahap_dataset,
        _tahap_latih,
        _tahap_gate,
        _periksa_kedalaman,
    )
    from .loop_config import TAHAP_URUT
    from .loop_kernel import _manifest_terbaru
except ImportError:
    # Fallback saat dijalankan sebagai script langsung
    sys.path.insert(0, str(_DI_SINI))
    from loop_tahap import (
        _tahap_kode,
        _tahap_data,
        _tahap_dataset,
        _tahap_latih,
        _tahap_gate,
        _periksa_kedalaman,
    )
    from loop_config import TAHAP_URUT
    from loop_kernel import _manifest_terbaru

def _argumen() -> argparse.Namespace:
    """Parser argumen command line lengkap (kompatibel loop lama)."""
    p = argparse.ArgumentParser(
        description="Loop tertutup Kestrel MK1: selfplay → dataset → latih → gate"
    )
    p.add_argument(
        "--tahap",
        choices=TAHAP_URUT,
        default="kode",
        help="Tahap awal (default: kode)",
    )
    p.add_argument(
        "--staging",
        default="staging",
        help="Folder staging kernel (default: staging)",
    )
    p.add_argument(
        "--hasil",
        default="hasil_loop",
        help="Folder hasil bukti loop.jsonl (default: hasil_loop)",
    )

    # Tahap data
    p.add_argument("--permainan", type=int, default=2000, help="Jumlah permainan selfplay")
    p.add_argument("--kedalaman-data", type=int, default=4, help="Kedalaman data (maks 6)")
    p.add_argument("--benih-data", type=int, default=42, help="Benih RNG data")
    p.add_argument("--ply-acak", type=int, default=8, help="Ply acak awal")
    p.add_argument("--pekerja", type=int, default=4, help="Jumlah pekerja kernel")

    # Tahap latih
    p.add_argument("--hidden", type=int, default=128, help="Ukuran hidden layer")
    p.add_argument("--epoch", type=int, default=10, help="Jumlah epoch")
    p.add_argument("--ste-epoch", type=int, default=1, help="Epoch STE")
    p.add_argument("--lr", type=float, default=0.02, help="Learning rate")
    p.add_argument("--benih", type=int, default=7, help="Benih RNG latih")
    p.add_argument("--bentuk", type=int, default=512, help="Bentuk jaringan (hidden size)")
    p.add_argument("--label", default="final-h128-lr02-ste1", help="Label run")

    # Tahap gate
    p.add_argument("--duel", type=int, help="Jumlah permainan duel")
    p.add_argument("--kedalaman-duel", type=int, default=4, help="Kedalaman duel")
    p.add_argument("--mesin", help="Path mesin untuk duel")
    p.add_argument("--margin", type=float, default=0.02, help="Margin promosi Elo")
    p.add_argument("--toleransi", type=float, default=0.02, help="Toleransi regresi")
    p.add_argument("--alfa", type=float, default=0.05, help="Alpha uji tanda")
    p.add_argument("--gate-kering", action="store_true", help="Hanya gate holdout")

    # Kernel runtime
    p.add_argument("--jeda-poll", type=int, default=30, help="Jeda poll status (detik)")
    p.add_argument("--batas-tunggu-detik", type=int, default=3600, help="Batas tunggu kernel")
    p.add_argument("--batas-kernel-detik", type=int, default=600, help="Batas push kernel")

    return p.parse_args()


def main() -> int:
    """Jalankan tahap-tahap loop berurutan mulai dari `--tahap` pilihan."""
    a = _argumen()

    staging = Path(a.staging).resolve()
    akar_hasil = Path(a.hasil).resolve()
    staging.mkdir(parents=True, exist_ok=True)
    akar_hasil.mkdir(parents=True, exist_ok=True)

    # Guardrail kedalaman: panggil sebelum tahap apa pun
    _periksa_kedalaman(a.kedalaman_data)

    mulai = TAHAP_URUT.index(a.tahap)

    manifest = None
    if mulai <= 0:
        _tahap_kode(staging, akar_hasil)
    if mulai <= 1:
        _tahap_data(staging, akar_hasil, a)
    if mulai <= 2:
        _tahap_dataset(staging, akar_hasil)
    if mulai <= 3:
        manifest = _tahap_latih(staging, akar_hasil, a)
    if mulai <= 4:
        # Jika memulai dari gate (manifest belum diset), cari manifest terbaru
        if manifest is None:
            latih_output = akar_hasil / "run_latih"
            if latih_output.exists():
                manifest = _manifest_terbaru(latih_output)
        if manifest is None:
            raise SystemExit("loop berhenti: manifest tidak ditemukan untuk gate. Jalankan tahap latih dulu atau berikan --hasil yang berisi run_latih/.")
        _tahap_gate(manifest, akar_hasil, a)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
