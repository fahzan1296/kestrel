"""Utilitas kernel Kaggle: push, poll, unduh output, unggah dataset."""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

# Impor absolut/relatif yang bekerja baik sebagai module maupun script
try:
    from .loop_config import (
        STATUS_SELESAI,
        STATUS_GAGAL,
    )
except ImportError:
    # Fallback saat dijalankan sebagai script langsung
    import sys
    _DI_SINI = Path(__file__).resolve().parent
    if str(_DI_SINI) not in sys.path:
        sys.path.insert(0, str(_DI_SINI))
    from loop_config import (
        STATUS_SELESAI,
        STATUS_GAGAL,
    )


def _status_dari_teks(teks: str) -> str:
    """Ambil status kernel dari keluaran `kaggle kernels status`."""
    cocok = re.search(r"KernelWorkerStatus\.(\w+)", teks)
    if cocok:
        return cocok.group(1).upper()
    for status in STATUS_SELESAI + STATUS_GAGAL + ("QUEUED", "RUNNING"):
        if status in teks.upper():
            return status
    return ""


def _metadata_kernel(slug: str, judul: str, code_file: str,
                     sumber: list[str]) -> dict:
    """Bangun kernel-metadata.json untuk `kaggle kernels push`."""
    return {
        "id": slug,
        "title": judul,
        "code_file": code_file,
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": False,
        "enable_tpu": False,
        "enable_internet": False,
        "dataset_sources": sumber,
        "competition_sources": [],
        "kernel_sources": [],
    }


def _tulis_json(jalur: Path, isi: dict) -> None:
    """Tulis JSON pretty + newline di akhir."""
    jalur.write_text(json.dumps(isi, indent=2, ensure_ascii=False) + "\n",
                     encoding="utf-8")


def _unggah_dataset(folder: Path, pesan: str) -> None:
    """Unggah dataset: versi baru bila slug ada, create bila belum."""
    rc = subprocess.call(["kaggle", "datasets", "version", "-p", str(folder),
                          "-m", pesan, "-r", "zip", "-q"])
    if rc == 0:
        return
    subprocess.check_call(["kaggle", "datasets", "create", "-p", str(folder), "-r", "zip"])


def _tunggu_kernel(slug: str, jeda: int, batas_detik: int) -> None:
    """Poll status kernel sampai COMPLETE; ERROR/waktu habis = berhenti keras."""
    mulai = time.monotonic()
    terakhir = ""
    while True:
        hasil = subprocess.run(["kaggle", "kernels", "status", slug],
                               capture_output=True, text=True)
        status = _status_dari_teks((hasil.stdout or "") + (hasil.stderr or ""))
        if status != terakhir:
            print(f"[loop] {slug}: {status or 'tak-diketahui'}", flush=True)
            terakhir = status
        if status in STATUS_SELESAI:
            return
        if status in STATUS_GAGAL:
            raise SystemExit(f"loop berhenti: kernel {slug} berakhir {status}")
        if time.monotonic() - mulai > batas_detik:
            raise SystemExit(f"loop berhenti: tunggu {slug} melewati {batas_detik} dtk")
        time.sleep(jeda)


def _push_kernel(folder: Path, batas_kernel_detik: int) -> str:
    """Push folder kernel; kembalikan slug-nya."""
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    subprocess.check_call(["kaggle", "kernels", "push", "-p", str(folder),
                           "-t", str(batas_kernel_detik)])
    return str(meta["id"])


def _unduh_output(slug: str, tujuan: Path) -> None:
    """Unduh output kernel ke folder tujuan."""
    tujuan.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["kaggle", "kernels", "output", slug, "-p", str(tujuan)])


def _manifest_terbaru(folder_hasil: Path) -> Path:
    """Manifest run terbaru dari arsip hasil kernel latih."""
    run = sorted(folder_hasil.glob("run-*"))
    if not run:
        raise SystemExit(f"loop berhenti: tak ada run di {folder_hasil}")
    return run[-1] / "manifest.json"
