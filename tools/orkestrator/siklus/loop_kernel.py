"""Utilitas Kaggle loop: snapshot dataset, kernel push/poll/unduh, unggah dataset."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
AKAR_REPO = _DI_SINI.parents[2]  # akar repo untuk bukti commit snapshot

# Impor absolut/relatif yang bekerja baik sebagai module maupun script
try:
    from .loop_config import (
        ENGINE_SRC,
        TRAINER,
        STATUS_SELESAI,
        STATUS_GAGAL,
    )
except ImportError:
    # Fallback saat dijalankan sebagai script langsung
    import sys
    if str(_DI_SINI) not in sys.path:
        sys.path.insert(0, str(_DI_SINI))
    from loop_config import (
        ENGINE_SRC,
        TRAINER,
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

def _slug_dari_judul(judul: str) -> str:
    """Turunkan slug kernel dari judul metadata, meniru derivasi Kaggle."""
    return re.sub(r"[^a-z0-9]+", "-", judul.lower()).strip("-")


def _validasi_slug(slug: str, judul: str) -> None:
    """Pastikan slug config sama dengan derivasi judul; SystemExit bila tidak.

    Kaggle menurunkan slug dari title metadata, jadi pasangan yang
    tak konsisten membuat poll menunggu kernel yang tak pernah ada.
    """
    turunan = _slug_dari_judul(judul)
    if turunan != slug.rsplit("/", 1)[-1]:
        raise SystemExit(
            f"Judul kernel {judul!r} tidak menghasilkan slug config "
            f"{slug!r}; samakan judul metadata dengan slug."
        )


def _metadata_kernel(slug: str, judul: str, code_file: str,
                     sumber: list[str]) -> dict:
    """Bangun kernel-metadata.json untuk `kaggle kernels push`.

    Syarat determinisme slug: slug yang dikembalikan `_push_kernel`
    harus sama dengan slug yang diturunkan Kaggle dari `title`
    metadata, karena `_tunggu_kernel` me-poll slug tersebut. Bila
    judul tidak menghasilkan slug yang sama dengan bagian slug
    config, bangun gagal keras di sini daripada me-poll slug hantu.
    """
    _validasi_slug(slug, judul)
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


def metadata_dataset(slug: str, judul: str) -> dict:
    """Bangun isi dataset-metadata.json (id/title/licenses, ala siapkan_dataset)."""
    return {
        "title": judul,
        "id": slug,
        "licenses": [{"name": "CC0-1.0"}],
    }


def _komit() -> str:
    """SHA HEAD repo sekarang (bukti determinisme snapshot ini)."""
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


def _unggah_dataset(folder: Path, pesan: str) -> None:
    """Unggah dataset: versi baru bila slug ada, create bila belum."""
    rc = subprocess.call(["kaggle", "datasets", "version", "-p", str(folder),
                          "-m", pesan, "-r", "zip", "-q"])
    if rc == 0:
        return
    subprocess.check_call(["kaggle", "datasets", "create", "-p", str(folder), "-r", "zip"])


def siapkan_snapshot(akar: Path, staging: Path) -> Path:
    """Salin core/+devices/+Makefile sebagai dataset engine-src (bukan kernel)."""
    folder = staging / "engine_src"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for item in ("core", "devices", "Makefile"):
        asal = akar / item
        if not asal.exists():
            raise SystemExit(f"loop berhenti: sumber tidak ditemukan: {asal}")
        if asal.is_dir():
            shutil.copytree(asal, folder / item)
        elif asal.is_file():
            shutil.copy2(asal, folder / item)
    (folder / ".commit").write_text(_komit() + "\n", encoding="utf-8")
    _tulis_json(folder / "dataset-metadata.json",
                metadata_dataset(ENGINE_SRC, "Kestrel MK1 engine snapshot"))
    return folder


def siapkan_pelatih(akar: Path, staging: Path) -> Path:
    """Salin kode pelatih datar sebagai dataset trainer (pola siapkan_dataset)."""
    folder = staging / "trainer"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    latih = akar / "tools" / "latih"
    if not latih.exists():
        raise SystemExit(f"loop berhenti: sumber latih tidak ditemukan: {latih}")
    # Kaggle datasets hanya mengunggah berkas tingkat atas: pemantauan/ diratakan
    # menjadi pemantauan_*.py agar latih_kernel menemukan modulnya.
    for nama in ("latih.py", "dataset.py", "fitur.py", "jaringan.py", "uji_peta.py"):
        shutil.copy2(latih / nama, folder / nama)
    for berkas in sorted((latih / "pemantauan").glob("*.py")):
        shutil.copy2(berkas, folder / f"pemantauan_{berkas.name}")
    (folder / ".commit").write_text(_komit() + "\n", encoding="utf-8")
    _tulis_json(folder / "dataset-metadata.json",
                metadata_dataset(TRAINER, "Kestrel MK1 trainer snapshot"))
    return folder


def tahap_kode(staging: Path, akar_hasil: Path) -> None:
    """Unggah snapshot mesin + pelatih sebagai dataset Kaggle; catat buktinya."""
    sha = _komit()
    _unggah_dataset(siapkan_snapshot(AKAR_REPO, staging), f"snapshot mesin {sha}")
    _unggah_dataset(siapkan_pelatih(AKAR_REPO, staging), f"snapshot pelatih {sha}")
    _catat(akar_hasil, "kode",
           {"engine_src": ENGINE_SRC, "trainer": TRAINER, "sha": sha})


def _tunggu_kernel(slug: str, jeda: int, batas_detik: int) -> None:
    """Poll status kernel sampai COMPLETE; ERROR/dibatalkan/waktu habis = berhenti keras."""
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
            if status == "CANCEL_ACKNOWLEDGED":
                raise SystemExit(
                    f"loop berhenti: kernel {slug} dibatalkan "
                    f"(CANCEL_ACKNOWLEDGED) — tidak ada log error engine")
            raise SystemExit(f"loop berhenti: kernel {slug} berakhir {status}")
        if time.monotonic() - mulai > batas_detik:
            raise SystemExit(f"loop berhenti: tunggu {slug} melewati {batas_detik} dtk")
        time.sleep(jeda)


def _push_kernel(folder: Path, batas_kernel_detik: int) -> str:
    """Push folder kernel; kembalikan slug-nya.

    Metadata dibaca ulang dari disk dan divalidasi terhadap judulnya
    sebelum push: slug yang dikembalikan harus slug yang benar-benar
    ter-push, bukan nilai sisa dari pembangunan metadata di memori.
    """
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    _validasi_slug(str(meta["id"]), str(meta["title"]))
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
