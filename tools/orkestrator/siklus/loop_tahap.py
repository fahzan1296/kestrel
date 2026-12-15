"""Implementasi 5 tahap loop tertutup Kestrel MK1.

Modul ini memisahkan logika tahap dari `loop.py` agar slim dan fokus dispatch.
Setiap fungsi tahap mengembalikan artefak yang dibutuhkan tahap berikutnya.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
AKAR_REPO = _DI_SINI.parents[2]  # akar repo (/tmp/kerja)

# Impor absolut/relatif yang bekerja baik sebagai module maupun script
try:
    from .loop_config import (
        KERNEL_BUAT,
        KERNEL_LATIH,
        DATASET_GEN3,
        ENGINE_SRC,
        TRAINER,
        KEDALAMAN_DATA_MAKS,
    )
    from .loop_kernel import (
        _catat,
        _manifest_terbaru,
        _metadata_kernel,
        _push_kernel,
        _tulis_json,
        _tunggu_kernel,
        _unduh_output,
        _unggah_dataset,
        tahap_kode,
    )
except ImportError:
    # Fallback saat dijalankan sebagai script langsung
    sys.path.insert(0, str(_DI_SINI))
    from loop_config import (
        KERNEL_BUAT,
        KERNEL_LATIH,
        DATASET_GEN3,
        ENGINE_SRC,
        TRAINER,
        KEDALAMAN_DATA_MAKS,
    )
    from loop_kernel import (
        _catat,
        _manifest_terbaru,
        _metadata_kernel,
        _push_kernel,
        _tulis_json,
        _tunggu_kernel,
        _unduh_output,
        _unggah_dataset,
        tahap_kode,
    )

def _periksa_kedalaman(kedalaman: int) -> None:
    """Tolak kedalaman data di luar bukti (depth 12 tidak akan pernah selesai)."""
    if kedalaman > KEDALAMAN_DATA_MAKS:
        raise SystemExit(
            f"kedalaman data {kedalaman} > {KEDALAMAN_DATA_MAKS} (guardrail: "
            "bukti NPS hanya valid ≤6; depth 12 tak akan pernah selesai)"
        )

def _sematkan_konfig(jalur_skrip: Path, config: dict) -> None:
    """Sematkan config staging ke salinan skrip kernel sebelum guard __main__.

    config.json di folder push tidak terbukti sampai ke kernel (log run
    nyata menunjukkan default dasar kernel, bukan nilai loop), sedangkan
    code_file pasti dijalankan — jadi config dibawa di dalam skrip itu
    sendiri sebagai lapisan _DARI_STAGING pada _konfig kernel.

    Hanya nilai int/float/str berhingga yang boleh disematkan:
    json.dumps menghasilkan true/false/null untuk bool/None dan
    NaN/Infinity untuk float tak berhingga, yang bukan literal Python
    yang sah — nilai seperti itu (termasuk bool, subkelas int)
    ditolak keras di sini. Sisipan dilakukan di kemunculan TERAKHIR
    guard __main__ agar penyebutan guard lebih dini (mis. dalam
    docstring) tak menggeser sisipan ke tempat yang salah.
    """
    for kunci, nilai in config.items():
        if (isinstance(nilai, bool) or not isinstance(nilai, (int, float, str))
                or (isinstance(nilai, float) and not math.isfinite(nilai))):
            raise SystemExit(
                f"loop berhenti: nilai config {kunci}={nilai!r} tak bisa "
                "disematkan sebagai literal Python (hanya int/float/str berhingga)"
            )
    tanda = 'if __name__ == "__main__":'
    teks = jalur_skrip.read_text(encoding="utf-8")
    posisi = teks.rfind(tanda)
    if posisi < 0:
        raise SystemExit(f"loop berhenti: guard __main__ tak ditemukan di {jalur_skrip}")
    sisipan = f"_DARI_STAGING = {json.dumps(config, ensure_ascii=False)}\n\n\n"
    jalur_skrip.write_text(teks[:posisi] + sisipan + teks[posisi:], encoding="utf-8")


def _tahap_data(staging: Path, akar_hasil: Path, a: argparse.Namespace) -> None:
    """Jalankan kernel buat-data di Kaggle; unduh shard + ringkasannya."""
    _periksa_kedalaman(a.kedalaman_data)

    folder = staging / "buat_data"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)

    # Salin skrip kernel pembuatan data
    shutil.copy2(
        AKAR_REPO / "tools" / "kaggle" / "buat_data_kernel.py",
        folder / "buat_data_kernel.py",
    )

    config = {
        "total_permainan": a.permainan,
        "kedalaman": a.kedalaman_data,
        "benih_awal": a.benih_data,
        "ply_acak": a.ply_acak,
        "pekerja": a.pekerja,
    }
    _tulis_json(folder / "config.json", config)
    _sematkan_konfig(folder / "buat_data_kernel.py", config)

    # dataset_sources wajib slug Kaggle; nilai efektif disematkan di skrip
    # (_sematkan_konfig), config.json hanya fallback bila embed kosong.
    meta = _metadata_kernel(
        KERNEL_BUAT,
        "Kestrel Buat Data Gen3",
        "buat_data_kernel.py",
        [ENGINE_SRC],
    )
    _tulis_json(folder / "kernel-metadata.json", meta)

    slug = _push_kernel(folder, a.batas_kernel_detik)
    _tunggu_kernel(slug, a.jeda_poll, a.batas_tunggu_detik)

    # Unduh output
    unduh = akar_hasil / "shard"
    if unduh.exists():
        shutil.rmtree(unduh)
    unduh.mkdir(parents=True)
    _unduh_output(slug, unduh)

    # Ringkasan shard
    shard_files = sorted(unduh.glob("*.dat"))
    total_byte = sum(f.stat().st_size for f in shard_files)
    _catat(
        akar_hasil,
        "data",
        {
            "kernel": slug,
            "shard": len(shard_files),
            "byte": total_byte,
            "permainan": a.permainan,
        },
    )


def _tahap_dataset(staging: Path, akar_hasil: Path) -> None:
    """Unggah shard hasil kernel buat-data sebagai dataset gen3."""
    shard = akar_hasil / "shard"
    if not shard.exists() or not any(shard.glob("*.dat")):
        raise SystemExit("loop berhenti: tidak ada shard untuk diunggah")

    # Unggah dataset gen3
    _unggah_dataset(shard, "Kestrel MK1 data gen3 selfplay")
    _catat(akar_hasil, "dataset", {"dataset": DATASET_GEN3})


def _tahap_latih(staging: Path, akar_hasil: Path, a: argparse.Namespace) -> Path:
    """Jalankan kernel latih gen3 di Kaggle; unduh .knn + manifestnya."""
    folder = staging / "latih"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)

    # Salin skrip kernel pelatihan
    shutil.copy2(
        AKAR_REPO / "tools" / "kaggle" / "latih_kernel.py",
        folder / "latih_kernel.py",
    )

    config = {
        "hidden": a.hidden,
        "epoch": a.epoch,
        "ste_epoch": a.ste_epoch,
        "lr": a.lr,
        "benih": a.benih,
        "bentuk": a.bentuk,
        "label": a.label,
    }
    _tulis_json(folder / "config.json", config)
    _sematkan_konfig(folder / "latih_kernel.py", config)

    # dataset_sources wajib slug Kaggle; nilai efektif disematkan di skrip
    # (_sematkan_konfig), config.json hanya fallback bila embed kosong.
    meta = _metadata_kernel(
        KERNEL_LATIH,
        "Kestrel Latih Gen3",
        "latih_kernel.py",
        [DATASET_GEN3, TRAINER],
    )
    _tulis_json(folder / "kernel-metadata.json", meta)

    slug = _push_kernel(folder, a.batas_kernel_detik)
    _tunggu_kernel(slug, a.jeda_poll, a.batas_tunggu_detik)

    # Unduh output
    unduh = akar_hasil / "run_latih"
    if unduh.exists():
        shutil.rmtree(unduh)
    unduh.mkdir(parents=True)
    _unduh_output(slug, unduh)

    manifest = _manifest_terbaru(unduh)
    _catat(akar_hasil, "latih", {"kernel": slug, "manifest": str(manifest)})
    return manifest


def _tahap_gate(manifest: Path, akar_hasil: Path, a: argparse.Namespace) -> None:
    """Serahkan keputusan ke `pemilih.py` (gate holdout, lalu duel)."""
    # Akar repo untuk cwd (import package pemilih butuh ini)
    akar_repo = AKAR_REPO

    cmd = [
        sys.executable,
        "-m",
        "tools.orkestrator.pemilih",
        str(manifest),
        "--hasil",
        str(akar_hasil),
    ]
    if a.duel is not None:
        cmd += ["--duel", str(a.duel)]
    if a.kedalaman_duel is not None:
        cmd += ["--kedalaman", str(a.kedalaman_duel)]
    if a.mesin is not None:
        cmd += ["--mesin", a.mesin]
    if a.margin is not None:
        cmd += ["--margin", str(a.margin)]
    if a.toleransi is not None:
        cmd += ["--toleransi", str(a.toleransi)]
    if a.alfa is not None:
        cmd += ["--alfa", str(a.alfa)]
    if a.gate_kering:
        cmd += ["--kering"]

    rc = subprocess.call(cmd, cwd=akar_repo)
    if rc:
        raise SystemExit(f"loop berhenti: gate gagal ({rc})")
    _catat(akar_hasil, "gate", {"manifest": str(manifest)})
