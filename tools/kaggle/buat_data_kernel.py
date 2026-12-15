"""Pembuat dataset selfplay Kestrel MK1 sebagai kernel Kaggle (CPU).

Kernel ini TIDAK memuat logika permainan — ia menyusun binari mesin dari
snapshot sumber repo (dataset ``kestrel-engine-src``), lalu menjalankan
`mesin-host selfplay` pada beberapa pekerja paralel. Keluaran
(``shard-*.dat``, format ``KMRCDS01``) + ``ringkasan.json`` ditulis ke
``/kaggle/working`` supaya bisa diunduh dan diunggah ulang sebagai dataset
untuk kernel latih.

Konfigurasi (urutan menimpa): default di bawah ini → lapisan staging
``_DARI_STAGING`` (disematkan loop ke skrip ini; menang bila ada, lihat
``_konfig``) → ``config.json`` (hanya bila tak ada lapisan staging) →
env ``KESTREL_*``. Kunci: ``kedalaman``, ``total_permainan``,
``benih_awal``, ``ply_acak``, ``pekerja`` (0 = otomatis, maks 4).
Alias lama ``KESTREL_PERMAINAN`` tetap diterima untuk ``total_permainan``;
nama kanonis menang bila keduanya ada.

Kedalaman ditolak > 6 — dengan sengaja dan berdasar bukti: di host terukur
depth 4 = 14 dtk/permainan, depth 5 > 60 dtk/permainan, dan ekstrapolasi
NPS menempatkan depth 12 pada ±4 jam per langkah. Data gen-2 memakai
depth 4: label permainan cukup kuat dan volumenya layak dalam sesi Kaggle.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

AKAR = "/kaggle/working"  # direktori keluaran kernel (selalu tersedia di Kaggle)
KEDALAMAN_MAKS = 6  # lihat docstring modul: guardrail bukti-terukur
PEKERJA_MAKS = 4  # vCPU notebook Kaggle umum; lebih dari ini antri percuma

# Diisi loop saat staging (sisipan sebelum guard __main__); kosong bila
# dijalankan langsung dari repo. Bila terisi, lapisan ini MENANG atas
# config.json di disk — berkas sisa/basi tak boleh membatalkan config loop.
_DARI_STAGING: dict = {}

# Alias env lama (sebelum kunci config bernama total_permainan) tetap
# diterima; nama kanonis KESTREL_TOTAL_PERMAINAN menang bila keduanya ada.
_ALIAS_ENV_LAMA = {"total_permainan": "KESTREL_PERMAINAN"}


def _gabung_konfig(dasar: dict, berkas_konfig: dict, env: dict) -> dict:
    """Timpa default dengan lapisan staging/config lalu env; pisahkan untuk uji."""
    hasil = dict(dasar)
    hasil.update(berkas_konfig)
    # Nama variabel env dibentuk dari kunci config: KESTREL_ + upper(kunci);
    # alias lama KESTREL_PERMAINAN diterima untuk total_permainan.
    for kunci, konversi in (
        ("kedalaman", int),
        ("total_permainan", int),
        ("benih_awal", int),
        ("ply_acak", int),
        ("pekerja", int),
    ):
        nama_env = "KESTREL_" + kunci.upper()
        if nama_env in env:
            hasil[kunci] = konversi(env[nama_env])
        elif kunci in _ALIAS_ENV_LAMA and _ALIAS_ENV_LAMA[kunci] in env:
            hasil[kunci] = konversi(env[_ALIAS_ENV_LAMA[kunci]])
    return hasil


def _konfig() -> dict:
    """Konfigurasi efektif kernel pembuatan data saat ini."""
    dasar = {
        "kedalaman": 4,
        "total_permainan": 800,
        "benih_awal": 1000,
        "ply_acak": 8,
        "pekerja": 0,
    }
    # Lapisan staging yang tersemat di skrip menang atas config.json di
    # disk (bisa basi/asing, mis. sisa di /kaggle/working); berkas hanya
    # dipakai bila tak ada nilai tersemat sama sekali.
    dari_berkas = dict(_DARI_STAGING)
    if not dari_berkas:
        for berkas in (
            Path(__file__).resolve().parent / "config.json",
            Path.cwd() / "config.json",
            Path(AKAR) / "config.json",
        ):
            if berkas.is_file():
                with berkas.open(encoding="utf-8") as f:
                    dari_berkas = json.load(f)
                break
    return _gabung_konfig(dasar, dari_berkas, dict(os.environ))


def _bagi(total: int, pekerja: int) -> list[int]:
    """Bagi ``total`` permainan ke pekerja; selisih maks 1 per pekerja."""
    if pekerja <= 0:
        return [total]
    dasar, sisa = divmod(total, pekerja)
    return [dasar + (1 if i < sisa else 0) for i in range(pekerja)]


def _sumber_mesin(akar: Path) -> list[str]:
    """Daftar sumber binari mesin persis seperti ``src_mesin`` di Makefile.

    Semua glob relatif terhadap ``akar`` snapshot — BUKAN cwd proses kernel
    (/kaggle/working). Glob relatif-cwd membuat daftar hanya berisi 3 berkas
    host hardcode pada run nyata Kaggle (ld: undefined reference k_streq,
    k_model_isi) karena core/ tak ada di working dir.
    """
    core = sorted(str(p.relative_to(akar)) for p in (akar / "core").rglob("*.c"))
    host = [
        "devices/host/channel.c",
        "devices/host/system.c",
        "devices/host/model/berkas.c",
    ]
    mesin = sorted(
        str(p.relative_to(akar)) for p in (akar / "devices" / "mesin").glob("*.c")
    )
    devices = sorted(str(p.relative_to(akar)) for p in (akar / "devices").glob("*.c"))
    return core + devices + host + mesin


def _susun(akar: Path, binari: Path) -> None:
    """Susun ``mesin-host`` dengan gcc; gagal harus keras, bukan diam."""
    # -lgcc WAJIB setelah sumber: pada gcc x86_64 baseline (Kaggle),
    # __builtin_popcountll menjadi libcall __popcountdi2 dari libgcc yang
    # tak masuk saat -nostdlib; host aarch64 meng-inline-nya sehingga
    # Makefile host tak pernah gagal. -nostdlib tetap menghormati -l eksplisit.
    perintah = [
        "gcc", "-std=c11", "-ffreestanding", "-fno-builtin",
        "-fno-stack-protector", "-Wall", "-Wextra", "-Werror", "-O2",
        "-DKESTREL_HOST=1", "-I.", *_sumber_mesin(akar), "-o", str(binari),
        "-nostdlib", "-nostartfiles", "-static", "-no-pie",
        "-Wl,--build-id=none", "-Wl,-z,max-page-size=4096",
        "-lgcc",
    ]
    print("$ " + " ".join(perintah), flush=True)
    hasil = subprocess.run(perintah, cwd=akar, capture_output=True, text=True)
    if hasil.returncode != 0:
        raise SystemExit(
            "kernel: susun mesin gagal\n" + (hasil.stderr or hasil.stdout)[-2000:]
        )


def _akar_sumber() -> Path:
    """Cari root snapshot sumber (``core/`` + ``devices/``) di /kaggle/input."""
    for root, daftar, _berkas in os.walk("/kaggle/input"):
        if root.count(os.sep) - "/kaggle/input".count(os.sep) > 4:
            daftar[:] = []
            continue
        if (Path(root) / "core").is_dir() and (Path(root) / "devices").is_dir():
            return Path(root)
    raise SystemExit("kernel: snapshot sumber mesin tak ditemukan di /kaggle/input")


def _sha256(berkas: Path) -> str:
    """SHA-256 berkas (dibaca bertahap, untuk ringkasan dataset)."""
    h = hashlib.sha256()
    with berkas.open("rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def main() -> int:
    konfig = _konfig()
    if not 1 <= int(konfig["kedalaman"]) <= KEDALAMAN_MAKS:
        raise SystemExit(
            f"kernel: kedalaman {konfig['kedalaman']} di luar 1..{KEDALAMAN_MAKS} "
            "(bukti NPS: depth 5 >60 dtk/game, depth 12 ±4 jam/langkah)"
        )
    print("konfigurasi:", konfig, flush=True)
    akar = _akar_sumber()
    binari = Path(AKAR) / "mesin-host"
    _susun(akar, binari)

    pekerja = int(konfig["pekerja"]) or min(os.cpu_count() or 1, PEKERJA_MAKS)
    beban = _bagi(int(konfig["total_permainan"]), pekerja)
    berjalan: list[tuple[int, Path, subprocess.Popen]] = []
    for i, banyak in enumerate(beban):
        if banyak <= 0:
            continue
        # Rentang benih per pekerja jauh terpisah supaya pembukaan tiap shard unik.
        benih = int(konfig["benih_awal"]) + i * 100000
        shard = Path(AKAR) / f"shard-{i}.dat"
        perintah = [
            str(binari), "selfplay", str(shard), str(banyak),
            str(konfig["kedalaman"]), str(benih), str(konfig["ply_acak"]),
        ]
        print("$ " + " ".join(perintah), flush=True)
        proses = subprocess.Popen(perintah, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True)
        berjalan.append((i, shard, proses))

    ringkasan: list[dict] = []
    gagal = False
    for i, shard, proses in berjalan:
        for _baris in proses.stdout or []:  # alirkan log tiap permainan
            print(f"[pekerja {i}] {_baris}", end="", flush=True)
        rc = proses.wait()
        gagal = gagal or rc != 0
        ringkasan.append({
            "pekerja": i,
            "shard": shard.name,
            "byte": shard.stat().st_size if shard.is_file() else 0,
            "sha256": _sha256(shard) if shard.is_file() else "",
            "rc": rc,
        })
    (Path(AKAR) / "ringkasan.json").write_text(
        json.dumps({"konfigurasi": konfig, "pekerja": ringkasan}, indent=2) + "\n",
        encoding="utf-8",
    )
    print("ringkasan:", ringkasan, flush=True)
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())
