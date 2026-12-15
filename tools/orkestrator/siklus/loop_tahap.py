"""Implementasi 5 tahap loop tertutup Kestrel MK1.

Modul ini memisahkan logika tahap dari `loop.py` agar slim dan fokus dispatch.
Setiap fungsi tahap mengembalikan artefak yang dibutuhkan tahap berikutnya.
"""

from __future__ import annotations

import argparse
import json
import os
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
        _manifest_terbaru,
        _metadata_kernel,
        _push_kernel,
        _tulis_json,
        _tunggu_kernel,
        _unduh_output,
        _unggah_dataset,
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
        _manifest_terbaru,
        _metadata_kernel,
        _push_kernel,
        _tulis_json,
        _tunggu_kernel,
        _unduh_output,
        _unggah_dataset,
    )

def _komit() -> str:
    """SHA HEAD repo sekarang (bukti determinisme tahap ini)."""
    try:
        hasil = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            cwd=AKAR_REPO,
        )
        return hasil.stdout.strip() if hasil.returncode == 0 else "tak-diketahui"
    except Exception:
        return "tak-diketahui"


def _periksa_kedalaman(kedalaman: int) -> None:
    """Tolak kedalaman data di luar bukti (depth 12 tidak akan pernah selesai)."""
    if kedalaman > KEDALAMAN_DATA_MAKS:
        raise SystemExit(
            f"kedalaman data {kedalaman} > {KEDALAMAN_DATA_MAKS} (guardrail: "
            "bukti NPS hanya valid ≤6; depth 12 tak akan pernah selesai)"
        )


def _catat(akar_hasil: Path, tahap: str, isi: dict) -> None:
    """Tulis satu baris bukti tahap ke loop.jsonl (append + fsync)."""
    baris = {"tahap": tahap, **isi}
    jalur = akar_hasil / "loop.jsonl"
    jalur.parent.mkdir(parents=True, exist_ok=True)
    with jalur.open("a", encoding="utf-8") as f:
        f.write(json.dumps(baris, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    print(f"[loop] tahap {tahap} selesai", flush=True)


def _tahap_kode(staging: Path, akar_hasil: Path) -> None:
    """Perbarui snapshot mesin + pelatih di Kaggle (sumber kebenaran = git)."""
    src = staging / "engine_src"
    if src.exists():
        shutil.rmtree(src)
    src.mkdir(parents=True)

    # Salin core/ + devices/ + Makefile sebagai snapshot sumber
    for item in ("core", "devices", "Makefile"):
        asal = AKAR_REPO / item
        if not asal.exists():
            raise SystemExit(f"loop berhenti: sumber tidak ditemukan: {asal}")
        if asal.is_dir():
            shutil.copytree(asal, src / item)
        elif asal.is_file():
            shutil.copy2(asal, src / item)

    # Catat commit SHA sebagai bukti determinisme
    sha = _komit()

    meta = _metadata_kernel(
        ENGINE_SRC,
        "Kestrel MK1 engine snapshot",
        "snapshot.py",
        ["core/", "devices/", "Makefile"],
    )
    _tulis_json(src / "kernel-metadata.json", meta)
    slug = _push_kernel(src, 300)
    _tunggu_kernel(slug, 10, 300)

    trn = staging / "trainer"
    if trn.exists():
        shutil.rmtree(trn)
    trn.mkdir(parents=True)
    asal_latih = AKAR_REPO / "tools" / "latih"
    if not asal_latih.exists():
        raise SystemExit(f"loop berhenti: sumber latih tidak ditemukan: {asal_latih}")
    shutil.copytree(asal_latih, trn / "latih")
    meta = _metadata_kernel(
        TRAINER,
        "Kestrel MK1 trainer snapshot",
        "trainer.py",
        ["latih/"],
    )
    _tulis_json(trn / "kernel-metadata.json", meta)
    slug = _push_kernel(trn, 300)
    _tunggu_kernel(slug, 10, 300)

    _catat(akar_hasil, "kode", {"engine_src": ENGINE_SRC, "trainer": TRAINER, "sha": sha})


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

    meta = _metadata_kernel(
        KERNEL_BUAT,
        "Kestrel MK1 buat data selfplay",
        "buat_data_kernel.py",
        ["buat_data_kernel.py", "config.json"],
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
    shard_files = sorted(unduh.glob("*.bin"))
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
    if not shard.exists() or not any(shard.glob("*.bin")):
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

    meta = _metadata_kernel(
        KERNEL_LATIH,
        "Kestrel MK1 latih gen3",
        "latih_kernel.py",
        ["latih_kernel.py", "config.json"],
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
