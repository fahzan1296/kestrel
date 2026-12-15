"""Pelatih Kestrel MK1 dijalankan sebagai kernel Kaggle (CPU).

Kernel ini TIDAK memuat kembali logika latih — ia hanya menaruh berkas dataset
dan snapshot kode pelatih dari repo pada path Kaggle, lalu memanggil
`tools/latih/latih.py` persis seperti di host. Semua artefak (`.knn`,
`manifest.json`, `epoch.jsonl`) ditulis ke `/kaggle/working/hasil` supaya
selamat diunduh walau sesi kernel diputus — itulah tujuan paket pemantauan.

Hiperparameter (urutan menimpa): default modul → lapisan staging
``_DARI_STAGING`` yang disematkan loop (menang atas ``config.json``;
berkas hanya dipakai bila embed kosong) → env ``KESTREL_*``
(``KESTREL_HIDDEN``, ``KESTREL_EPOCH``, ``KESTREL_STE_EPOCH``, ``KESTREL_LABEL``).
"""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

AKAR = "/kaggle/working"  # direktori keluaran kernel (selalu tersedia di Kaggle)

# Diisi loop saat staging (sisipan sebelum guard __main__); kosong bila
# dijalankan langsung dari repo. Bila terisi, lapisan ini MENANG atas
# config.json di disk — berkas sisa/basi tak boleh membatalkan config loop.
_DARI_STAGING: dict = {}


def _satu(pola: str, apa: str) -> str:
    """Ambil satu berkas pertama yang cocok; gagal jelas kalau tidak ada,
    mencetak pohon /kaggle/input dua tingkat supaya kegagalan mount terlihat."""
    for p in sorted(glob.glob(pola, recursive=True)):
        if os.path.isfile(p):
            return p
    pohon = []
    for root, _daftar, berkas in os.walk("/kaggle/input"):
        if root.count(os.sep) - "/kaggle/input".count(os.sep) <= 2:
            pohon.append(root + "/" + " ".join(sorted(berkas)))
    raise SystemExit(
        f"kernel: {apa} tidak ditemukan ({pola})\npohon:\n" + "\n".join(pohon)
    )


def _semua(pola: str) -> list[str]:
    """Semua berkas yang cocok, urut (maleo; kosong = gagal)."""
    berkas = sorted(p for p in glob.glob(pola, recursive=True) if os.path.isfile(p))
    if not berkas:
        raise SystemExit(f"kernel: tidak ada berkas ({pola})")
    return berkas


def _konfig() -> dict[str, object]:
    """Gabungkan default, lapisan staging tersemat (menang atas
    config.json di disk), lalu env Kaggle."""
    konfig: dict[str, object] = {
        "hidden": 128,
        "epoch": 10,
        "ste_epoch": 1,
        "lr": 0.02,
        "benih": 7,
        "bentuk": 512,
        "label": "final-h128-lr02-ste1",
    }
    # Lapisan staging yang tersemat di skrip menang atas config.json di
    # disk (bisa basi/asing, mis. sisa di /kaggle/working); berkas hanya
    # dipakai bila tak ada nilai tersemat sama sekali — perilaku sama
    # dengan kernel data, termasuk berkas kosong/parsial.
    if _DARI_STAGING:
        konfig.update(_DARI_STAGING)
    else:
        for berkas in (
            Path(__file__).resolve().parent / "config.json",
            Path.cwd() / "config.json",
            Path(AKAR) / "config.json",
        ):
            if berkas.is_file():
                with berkas.open(encoding="utf-8") as f:
                    konfig.update(json.load(f))
                break
    for nama, kunci in (
        ("KESTREL_HIDDEN", "hidden"),
        ("KESTREL_EPOCH", "epoch"),
        ("KESTREL_STE_EPOCH", "ste_epoch"),
        ("KESTREL_LR", "lr"),
        ("KESTREL_BENIH", "benih"),
        ("KESTREL_BENTUK", "bentuk"),
        ("KESTREL_LABEL", "label"),
    ):
        if nama in os.environ:
            konfig[kunci] = os.environ[nama]
    return konfig


def main() -> int:
    print("input:", *(f"{r} → {len(b)} berkas" for r, _d, b in os.walk("/kaggle/input")), flush=True)
    # dua dataset input: shard data (KMRCDS01) dan snapshot kode pelatih.
    shard = _semua("/kaggle/input/datasets/**/gen2-*.bin") + sorted(
        glob.glob("/kaggle/input/datasets/**/shard-*.dat", recursive=True)
    )
    latih = _satu("/kaggle/input/datasets/**/latih.py", "skrip pelatih repo")
    akar_kode = os.path.dirname(latih)
    kode = Path(AKAR) / "kode"
    shutil.rmtree(kode, ignore_errors=True)
    kode.mkdir(parents=True)
    (kode / "pemantauan").mkdir()
    for berkas in Path(akar_kode).glob("pemantauan_*.py"):
        shutil.copy2(berkas, kode / "pemantauan" / berkas.name.removeprefix("pemantauan_"))
    for berkas in Path(akar_kode).glob("*.py"):
        shutil.copy2(berkas, kode / berkas.name)
    commit = Path(akar_kode) / ".commit"
    if commit.is_file():
        shutil.copy2(commit, kode / ".commit")
    akar_kode = str(kode)
    latih = str(kode / "latih.py")

    keluaran = os.path.join(AKAR, "gen-kaggle.knn")
    arsip = os.path.join(AKAR, "hasil")
    konfig = _konfig()
    perintah = [
        sys.executable, latih, *shard,
        "--hidden", str(konfig["hidden"]),
        "--epoch", str(konfig["epoch"]),
        "--ste-epoch", str(konfig["ste_epoch"]),
        "--lr", str(konfig["lr"]),
        "--benih", str(konfig["benih"]),
        "--bentuk", str(konfig["bentuk"]),
        "--keluaran", keluaran,
        "--hasil", arsip,
        "--label", str(konfig["label"]),
    ]
    print("$ " + " ".join(perintah), flush=True)
    # cwd = akar kode pelatih supaya `import dataset/fitur/jaringan` normal.
    return subprocess.call(perintah, cwd=akar_kode)


if __name__ == "__main__":
    raise SystemExit(main())