"""Uji mandiri loop tertutup Kestrel MK1 — tanpa pytest, tanpa Kaggle, tanpa jaringan.

Regresi yang dipin di sini (run gagal 2026-12-15):
1. Snapshot mesin/pelatih diterbitkan sebagai dataset, bukan kernel mainan.
2. `dataset_sources` kernel data/latih adalah slug Kaggle, bukan nama berkas
   lokal (`config.json` tetap berkas kernel yang disalin ke folder kernel).
3. Shard selfplay di-glob sebagai `*.dat` (tulisan kernel buat-data), bukan `*.bin`.

Push/poll/unduh Kaggle di-stub di namespace `loop_tahap`, jadi tahap data dan
latih berjalan penuh di host dan metadata kernelnya dapat diperiksa.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent  # .../siklus/uji
_SIKLUS = _DI_SINI.parent  # .../siklus
AKAR_REPO = _SIKLUS.parents[2]  # akar repo untuk snapshot pelatih asli
if str(_SIKLUS) not in sys.path:
    sys.path.insert(0, str(_SIKLUS))

try:
    from .. import loop_kernel, loop_tahap
    from ..loop_config import DATASET_GEN3, ENGINE_SRC, KERNEL_BUAT, KERNEL_LATIH, TRAINER
    from ..loop_kernel import metadata_dataset
    from .uji_staging import (
        uji_slug_dari_judul, uji_snapshot_engine, uji_snapshot_pelatih,
        uji_urutan_tahap_main,
    )
except ImportError:  # dijalankan sebagai skrip langsung
    import loop_tahap  # type: ignore[no-redef]
    import loop_kernel  # type: ignore[no-redef]
    from loop_config import DATASET_GEN3, ENGINE_SRC, KERNEL_BUAT, KERNEL_LATIH, TRAINER  # type: ignore[no-redef]
    from loop_kernel import metadata_dataset  # type: ignore[no-redef]
    from uji_staging import (  # type: ignore[no-redef]
        uji_slug_dari_judul, uji_snapshot_engine, uji_snapshot_pelatih,
        uji_urutan_tahap_main,
    )


def _pasang_stub() -> dict[str, object]:
    """Ganti push/poll/unduh/manifest loop_tahap dengan stub host-only."""
    asli = {nama: getattr(loop_tahap, nama) for nama in (
        "_push_kernel", "_tunggu_kernel", "_unduh_output",
        "_manifest_terbaru", "_unggah_dataset")}
    loop_tahap._push_kernel = lambda folder, batas: "pengguna/kernel-uji"  # noqa: ARG005
    loop_tahap._tunggu_kernel = lambda slug, jeda, batas: None  # noqa: ARG005

    def _unduh(slug: str, tujuan: Path) -> None:
        (tujuan / "shard-0.dat").write_bytes(b"shard-0")
        (tujuan / "shard-1.dat").write_bytes(b"shard-1")

    loop_tahap._unduh_output = _unduh
    loop_tahap._manifest_terbaru = lambda folder: folder / "run-uji" / "manifest.json"
    loop_tahap._unggah_dataset = lambda folder, pesan: None  # noqa: ARG005
    return asli


def _pulihkan(asli: dict[str, object]) -> None:
    """Pulihkan fungsi asli loop_tahap yang di-stub _pasang_stub."""
    for nama, nilai in asli.items():
        setattr(loop_tahap, nama, nilai)


def _argumen_data() -> argparse.Namespace:
    """Namespace minimal untuk _tahap_data (kedalaman 4, guardrail lolos)."""
    return argparse.Namespace(
        permainan=10, kedalaman_data=4, benih_data=42, ply_acak=8, pekerja=2,
        batas_kernel_detik=60, jeda_poll=1, batas_tunggu_detik=60)


def _argumen_latih() -> argparse.Namespace:
    """Namespace untuk _tahap_latih (sesuai default argparse loop.py)."""
    return argparse.Namespace(
        hidden=128, epoch=10, ste_epoch=1, lr=0.02, benih=7, bentuk=512,
        label="final-h128-lr02-ste1", batas_kernel_detik=60, jeda_poll=1,
        batas_tunggu_detik=60)


def uji_metadata_dataset() -> None:
    """metadata_dataset: himpunan kunci persis id/title/licenses + nilai kanonis."""
    meta = metadata_dataset(ENGINE_SRC, "judul uji")
    assert set(meta) == {"id", "title", "licenses"}, f"kunci metadata tak persis: {meta}"
    assert meta["id"] == ENGINE_SRC, f"id harus slug dataset: {meta}"
    assert meta["title"] == "judul uji", f"title hilang: {meta}"
    assert meta["licenses"] == [{"name": "CC0-1.0"}], f"licenses wajib CC0: {meta}"


def uji_sumber_data_dan_glob_dat() -> None:
    """Kernel buat-data: dataset_sources=[ENGINE_SRC], config.json tetap, glob *.dat."""
    with tempfile.TemporaryDirectory() as tmp:
        staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
        asli = _pasang_stub()
        try:
            loop_tahap._tahap_data(staging, hasil, _argumen_data())
        finally:
            _pulihkan(asli)
        folder = staging / "buat_data"
        meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
        kunci = {"id", "title", "code_file", "language", "kernel_type", "is_private",
                 "enable_gpu", "enable_tpu", "enable_internet", "dataset_sources",
                 "competition_sources", "kernel_sources"}
        assert set(meta) == kunci, f"himpunan kunci metadata tak persis: {sorted(meta)}"
        assert meta["id"] == KERNEL_BUAT, f"id harus KERNEL_BUAT config: {meta['id']!r}"
        assert meta["title"] == "Kestrel Buat Data Gen3", f"judul kernel salah: {meta['title']!r}"
        assert meta["code_file"] == "buat_data_kernel.py" and (folder / meta["code_file"]).is_file(), \
            f"code_file harus ada di staging: {meta['code_file']!r}"
        statis = (meta["language"], meta["kernel_type"], meta["is_private"], meta["enable_gpu"],
                  meta["enable_tpu"], meta["enable_internet"], meta["competition_sources"], meta["kernel_sources"])
        assert statis == ("python", "script", True, False, False, False, [], []), f"field statis salah: {statis}"
        assert meta["dataset_sources"] == [ENGINE_SRC], \
            f"bug #2: sumber data harus slug engine: {meta['dataset_sources']}"
        assert (folder / "config.json").is_file(), \
            "config.json fallback harus tetap ada (embed kosong)"
        konfig = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        assert konfig == {"total_permainan": 10, "kedalaman": 4, "benih_awal": 42,
                          "ply_acak": 8, "pekerja": 2}, f"config staging tak persis argumen loop: {konfig}"
        baris = [json.loads(b) for b in (hasil / "loop.jsonl").read_text(
            encoding="utf-8").splitlines()]
        data = [b for b in baris if b["tahap"] == "data"][0]
        assert data["shard"] == 2, \
            f"bug #3: stub menulis 2 shard .dat, tercatat {data['shard']}"


def uji_sumber_latih() -> None:
    """Kernel latih: dataset_sources=[DATASET_GEN3, TRAINER], config.json tetap."""
    with tempfile.TemporaryDirectory() as tmp:
        staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
        asli = _pasang_stub()
        try:
            loop_tahap._tahap_latih(staging, hasil, _argumen_latih())
        finally:
            _pulihkan(asli)
        folder = staging / "latih"
        meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
        kunci = {"id", "title", "code_file", "language", "kernel_type", "is_private",
                 "enable_gpu", "enable_tpu", "enable_internet", "dataset_sources",
                 "competition_sources", "kernel_sources"}
        assert set(meta) == kunci, f"himpunan kunci metadata tak persis: {sorted(meta)}"
        assert meta["id"] == KERNEL_LATIH, f"id harus KERNEL_LATIH config: {meta['id']!r}"
        assert meta["title"] == "Kestrel Latih Gen3", f"judul kernel salah: {meta['title']!r}"
        assert meta["code_file"] == "latih_kernel.py" and (folder / meta["code_file"]).is_file(), \
            f"code_file harus ada di staging: {meta['code_file']!r}"
        statis = (meta["language"], meta["kernel_type"], meta["is_private"], meta["enable_gpu"],
                  meta["enable_tpu"], meta["enable_internet"], meta["competition_sources"], meta["kernel_sources"])
        assert statis == ("python", "script", True, False, False, False, [], []), f"field statis salah: {statis}"
        assert meta["dataset_sources"] == [DATASET_GEN3, TRAINER], \
            f"bug #2: sumber latih harus slug data+trainer: {meta['dataset_sources']}"
        assert (folder / "config.json").is_file(), \
            "config.json fallback harus tetap ada (embed kosong)"
        konfig = json.loads((folder / "config.json").read_text(encoding="utf-8"))
        assert konfig == {"hidden": 128, "epoch": 10, "ste_epoch": 1, "lr": 0.02,
                          "benih": 7, "bentuk": 512, "label": "final-h128-lr02-ste1"}, \
            f"config staging tak persis argumen loop: {konfig}"


def uji_tahap_dataset_glob_dat() -> None:
    """_tahap_dataset menerima shard *.dat (tanpa SystemExit) dan mengunggahnya."""
    with tempfile.TemporaryDirectory() as tmp:
        staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
        shard = hasil / "shard"
        shard.mkdir(parents=True)
        (shard / "shard-0.dat").write_bytes(b"shard")
        terunggah: list[Path] = []
        asli = _pasang_stub()
        loop_tahap._unggah_dataset = lambda folder, pesan: terunggah.append(folder)
        try:
            loop_tahap._tahap_dataset(staging, hasil)
        finally:
            _pulihkan(asli)
        assert terunggah == [shard], f"dataset harus mengunggah folder shard: {terunggah}"


def uji_status_cancel_acknowledged() -> None:
    """CANCEL_ACKNOWLEDGED terminal: parser memetakannya, tunggu keluar poll pertama.

    Regresi run2: STATUS_GAGAL tak memuatnya sehingga loop poll 7200 dtk.
    """
    assert loop_kernel._status_dari_teks(
        "k has status KernelWorkerStatus.CANCEL_ACKNOWLEDGED"
    ) == "CANCEL_ACKNOWLEDGED"
    assert loop_kernel._status_dari_teks(
        'k has status "CANCEL_ACKNOWLEDGED"'
    ) == "CANCEL_ACKNOWLEDGED", "bentuk CLI tanpa awalan enum juga harus terpetakan"
    assert "CANCEL_ACKNOWLEDGED" in loop_kernel.STATUS_GAGAL, \
        "status cancel wajib ada di STATUS_GAGAL"
    asli_run, asli_sleep = loop_kernel.subprocess.run, loop_kernel.time.sleep
    jumlah_poll = jumlah_tidur = 0

    def _run(_perintah: list[str], **_kw: object) -> argparse.Namespace:
        nonlocal jumlah_poll
        jumlah_poll += 1
        assert jumlah_poll <= 3, "polling berulang: cancel tak lagi terminal"
        return argparse.Namespace(
            stdout='k has status "KernelWorkerStatus.CANCEL_ACKNOWLEDGED"', stderr="")

    def _tidur(_detik: float) -> None:
        nonlocal jumlah_tidur
        jumlah_tidur += 1

    loop_kernel.subprocess.run = _run
    loop_kernel.time.sleep = _tidur
    try:
        loop_kernel._tunggu_kernel("pengguna/kernel-cancel", jeda=7200, batas_detik=7200)
        raise AssertionError("kernel ter-cancel harus SystemExit")
    except SystemExit as e:
        pesan = str(e)
    finally:
        loop_kernel.subprocess.run = asli_run
        loop_kernel.time.sleep = asli_sleep
    assert jumlah_poll == 1, f"harus keluar poll pertama, dapat {jumlah_poll} poll"
    assert jumlah_tidur == 0, "tak boleh sleep sebelum berhenti pada cancel"
    assert "dibatalkan (CANCEL_ACKNOWLEDGED)" in pesan, pesan
    assert "tidak ada log error engine" in pesan, pesan


def _sloc(berkas: Path) -> int:
    """Hitung SLOC ala check-structure.sh: kosong dan baris '#' dilewati."""
    return sum(1 for b in berkas.read_text(encoding="utf-8").splitlines()
               if (t := b.strip()) and not t.startswith("#"))


def uji_struktur_folder() -> None:
    """Folder siklus/ dan uji/ <=5 berkas .py, tiap berkas <=250 SLOC."""
    assert len(list(_SIKLUS.glob("*.py"))) <= 5, "siklus/ melebihi 5 berkas .py"
    assert len(list(_DI_SINI.glob("*.py"))) <= 5, "uji/ melebihi 5 berkas .py"
    for f in sorted(_SIKLUS.glob("*.py")) + sorted(_DI_SINI.glob("*.py")):
        assert _sloc(f) <= 250, f"{f.name} {_sloc(f)} SLOC > 250"


def _banner(judul: str, subjudul: str) -> int:
    """Cetak banner pembuka suite; kembalikan lebar isi untuk footer."""
    lebar = max(len(judul), len(subjudul))
    garis = "─" * (lebar + 2)
    print(f"┌{garis}┐")
    print(f"│ {judul:<{lebar}} │")
    print(f"│ {subjudul:<{lebar}} │")
    print(f"└{garis}┘")
    return lebar


def main() -> int:
    """Jalankan semua uji_*, cetak banner + ikon per uji; 0 hanya bila semua lulus."""
    daftar: list[tuple[str, Callable[[], None]]] = [
        ("metadata_dataset", uji_metadata_dataset),
        ("snapshot_engine", uji_snapshot_engine),
        ("snapshot_pelatih", uji_snapshot_pelatih),
        ("sumber_data_dan_glob_dat", uji_sumber_data_dan_glob_dat),
        ("sumber_latih", uji_sumber_latih),
        ("tahap_dataset_glob_dat", uji_tahap_dataset_glob_dat),
        ("struktur_folder", uji_struktur_folder),
        ("slug_dari_judul", uji_slug_dari_judul),
        ("urutan_tahap_main", uji_urutan_tahap_main),
        ("status_cancel_ack", uji_status_cancel_acknowledged),
    ]
    lebar = _banner("Uji loop tertutup Kestrel MK1", "Tanpa pytest, tanpa Kaggle, tanpa jaringan")
    lulus = gagal = 0
    for nama, uji in daftar:
        try:
            uji()
        except (AssertionError, SystemExit, Exception) as e:
            print(f"✗ gagal  {nama}: {type(e).__name__}: {e}")
            gagal += 1
        else:
            print(f"✓ lulus  {nama}")
            lulus += 1
    print("─" * (lebar + 2))
    ikon = "✓" if gagal == 0 else "✗"
    print(f"{ikon} Berakhir: {lulus} lulus, {gagal} gagal, total {len(daftar)} uji")
    print("─" * (lebar + 2))
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())
