"""Catatan Colab — konstanta dan pembangun notebook fallback Colab.

Kaggle backend utama. Modul ini menyiapkan notebook Colab (JSON
nbformat 4) untuk dipakai bila Kaggle tidak tersedia: sel konfigurasi
membaca commit dari env ``KESTREL_COMMIT`` (tanpa kredensial tertulis),
repo di-clone lalu ``make mesin`` + selfplay membuat shard, pelatih
``tools/latih/latih.py`` dijalankan persis dengan hiperparameter loop
(lokasi tidak mengubah hiperparameter), dan artefak (shard, ``.knn``,
``manifest.json`` + ``epoch.jsonl``) disalin ke Drive bila ter-mount
atau hanya diringkas ke output sel. Trainer kini numpy (CPU); runtime
GPU Colab tetap disiapkan/dicetak sebagai bukti lingkungan.

Pembangun sel-selnya tinggal di ``sel_notebook``; berkas ini menyimpan
konstanta, normalisasi konfigurasi, dan validasi notebook.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

try:
    from .sel_notebook import (
        sel_artefak, sel_clone, sel_konfigurasi, sel_latih, sel_markdown,
        sel_mesin, sel_selfplay,
    )
except ImportError:  # dijalankan langsung: `python3 .../colab/catatan_colab.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from sel_notebook import (  # type: ignore[no-redef]
        sel_artefak, sel_clone, sel_konfigurasi, sel_latih, sel_markdown,
        sel_mesin, sel_selfplay,
    )

REPO_URL = "https://github.com/fahzan1296/kestrel.git"
NAMA_NOTEBOOK = "kestrel-colab.ipynb"
NAMA_CONFIG = "config.json"
KEDALAMAN_MAKS = 6
AKAR_DRIVE = "/content/drive/MyDrive/kestrel-colab"
# Akar repo dari lokasi berkas ini (colab <- siklus <- orkestrator <- tools
# <- repo); path staging/hasil relatif selalu dijangkarkan ke sini, bukan
# ke CWD proses, agar wiring nanti deterministik.
AKAR_REPO = Path(__file__).resolve().parents[4]
PENANDA_WAJIB = (REPO_URL, "KESTREL_COMMIT", "mesin-host", "selfplay",
                 "latih.py", "manifest.json", "epoch.jsonl", "google.colab",
                 "drive.mount")
# Default identik dengan default loop Kaggle (loop.py/latih_kernel.py);
# paritasnya dijaga uji_colab.uji_paritas_default_loop.
DEFAULT_CONFIG = {
    "commit": "", "permainan": 2000, "kedalaman": 4, "benih_data": 42,
    "ply_acak": 8, "pekerja": 4, "hidden": 128, "epoch": 10, "ste_epoch": 1,
    "lr": 0.02, "benih": 7, "bentuk": 512, "label": "final-h128-lr02-ste1",
}
ALIAS = {"total_permainan": "permainan", "kedalaman_data": "kedalaman",
         "benih_awal": "benih_data", "ste-epoch": "ste_epoch"}
_POLA_COMMIT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")


def normalisasi_config(config: dict | None = None) -> dict:
    """Gabung config pengguna dengan default; tolak nilai di luar guardrail."""
    hasil = dict(DEFAULT_CONFIG)
    if config:
        masukan = dict(config)
        for lama, baru in ALIAS.items():
            if lama in masukan:
                masukan.setdefault(baru, masukan.pop(lama))
        for kunci in DEFAULT_CONFIG:
            if kunci in masukan:
                hasil[kunci] = masukan[kunci]
    for kunci in ("permainan", "kedalaman", "benih_data", "ply_acak",
                  "pekerja", "hidden", "epoch", "ste_epoch", "benih", "bentuk"):
        hasil[kunci] = int(hasil[kunci])
    hasil["lr"] = float(hasil["lr"])
    hasil["commit"] = str(hasil["commit"]).strip()
    hasil["label"] = str(hasil["label"]).strip() or DEFAULT_CONFIG["label"]
    if not 1 <= hasil["kedalaman"] <= KEDALAMAN_MAKS:
        raise ValueError(f"kedalaman {hasil['kedalaman']} di luar 1..{KEDALAMAN_MAKS} (guardrail bukti NPS)")
    if hasil["permainan"] < 1 or hasil["pekerja"] < 0:
        raise ValueError("permainan harus >= 1 dan pekerja >= 0")
    if hasil["hidden"] < 1 or hasil["epoch"] < 1 or hasil["bentuk"] < 1:
        raise ValueError("hidden/epoch/bentuk harus positif")
    # Commit akan disematkan ke `git checkout` di notebook: tolak bentuk
    # yang bisa lolos sebagai opsi/path (.., @{...}, trailing / atau .).
    komit = hasil["commit"]
    if komit and (not _POLA_COMMIT.match(komit) or ".." in komit
                  or "@{" in komit or komit.endswith(("/", "."))):
        raise ValueError(f"commit tak valid: {komit!r}")
    return hasil


def jalur_di_repo(jalur: str | Path) -> Path:
    """Path absolut apa adanya; path relatif dijangkarkan ke AKAR_REPO.

    Staging/hasil relatif tidak boleh bergantung pada CWD proses, agar
    perilaku sama dari terminal/worktree mana pun.
    """
    p = Path(jalur)
    return p if p.is_absolute() else AKAR_REPO / p


def baca_json(jalur: Path, apa: str) -> object:
    """Baca JSON dari jalur; kegagalan menjadi SystemExit berpesan jelas."""
    try:
        return json.loads(jalur.read_text(encoding="utf-8"))
    except OSError as e:
        raise SystemExit(f"backend colab: {apa} tak bisa dibaca: {jalur} ({e})") from e
    except json.JSONDecodeError as e:
        raise SystemExit(f"backend colab: {apa} bukan JSON yang sah: {jalur} ({e})") from e


def bangun_notebook(config: dict | None = None) -> dict:
    """Bangun dict notebook nbformat 4 lengkap dari config (default loop)."""
    konfig = normalisasi_config(config)
    judul = sel_markdown([
        "# Kestrel — notebook latih Colab (fallback Kaggle)", "",
        "Kaggle backend utama; notebook ini hanya bila Kaggle tak tersedia.",
        "Pilih runtime GPU Colab, jalankan semua sel. Commit diatur lewat",
        "env `KESTREL_COMMIT` (sel 1 membacanya); jangan tulis kredensial",
        "di berkas. Hiperparameter dari konfigurasi loop TIDAK diubah.",
        "Artefak disalin ke Drive bila ter-mount, selain itu diringkas.",
    ])
    sel = [judul, sel_konfigurasi(konfig, AKAR_DRIVE), sel_clone(REPO_URL),
           sel_mesin(), sel_selfplay(), sel_latih(), sel_artefak()]
    return {"nbformat": 4, "nbformat_minor": 4, "cells": sel, "metadata": {
        "accelerator": "GPU", "colab": {"name": NAMA_NOTEBOOK, "provenance": []},
        "kernelspec": {"display_name": "Python 3", "name": "python3"},
        "language_info": {"name": "python", "version": "3"}}}


def teks_notebook(nb: dict) -> str:
    """Serialisasi notebook ke JSON pretty dengan newline akhir."""
    return json.dumps(nb, ensure_ascii=False, indent=1) + "\n"


def sumber_sel(sel: dict) -> str:
    """Gabung sumber satu sel (bentuk list maupun string nbformat)."""
    sumber = sel.get("source", [])
    return "".join(sumber) if isinstance(sumber, list) else str(sumber)


def validasi_notebook(nb: dict) -> list[str]:
    """Daftar pelanggaran struktur/penanda notebook; kosong berarti valid.

    Setiap sel kode juga di-compile: sintaks tak sah dilaporkan sebagai
    pelanggaran (bukan traceback), agar pemanggil bisa memaparkannya jelas.
    """
    galat: list[str] = []
    if not isinstance(nb, dict) or nb.get("nbformat") != 4:
        return ["nbformat harus 4"]
    sel = nb.get("cells")
    if not isinstance(sel, list) or not sel:
        return ["cells harus list tak kosong"]
    teks: list[str] = []
    for nomor, satu in enumerate(sel):
        if satu.get("cell_type") not in ("code", "markdown"):
            galat.append(f"sel {nomor}: cell_type tak dikenal")
            continue
        isi = sumber_sel(satu)
        teks.append(isi)
        if satu["cell_type"] == "code":
            if not isi.strip():
                galat.append(f"sel {nomor}: sel kode kosong")
            else:
                try:
                    compile(isi, f"sel-kode-{nomor}", "exec")
                except SyntaxError as e:
                    galat.append(f"sel {nomor}: sintaks kode tak valid: {e.msg}")
    gabungan = "\n".join(teks)
    for penanda in PENANDA_WAJIB:
        if penanda not in gabungan:
            galat.append(f"penanda wajib hilang: {penanda}")
    return galat
