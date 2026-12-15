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
    from ..loop_kernel import (
        _metadata_kernel,
        _push_kernel,
        _slug_dari_judul,
        metadata_dataset,
        siapkan_pelatih,
        siapkan_snapshot,
    )
except ImportError:  # dijalankan sebagai skrip langsung
    import loop_kernel  # type: ignore[no-redef]
    import loop_tahap  # type: ignore[no-redef]
    from loop_config import DATASET_GEN3, ENGINE_SRC, KERNEL_BUAT, KERNEL_LATIH, TRAINER  # type: ignore[no-redef]
    from loop_kernel import (  # type: ignore[no-redef]
        _metadata_kernel,
        _push_kernel,
        _slug_dari_judul,
        metadata_dataset,
        siapkan_pelatih,
        siapkan_snapshot,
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
    """metadata_dataset memuat field wajib siapkan_dataset: id/title/licenses."""
    meta = metadata_dataset(ENGINE_SRC, "judul uji")
    assert meta["id"] == ENGINE_SRC, f"id harus slug dataset: {meta}"
    assert meta["title"] == "judul uji", f"title hilang: {meta}"
    assert meta["licenses"] == [{"name": "CC0-1.0"}], f"licenses wajib CC0: {meta}"


def uji_snapshot_engine() -> None:
    """siapkan_snapshot menyalin core/devices/Makefile + metadata di tmpdir."""
    with tempfile.TemporaryDirectory() as tmp:
        akar = Path(tmp) / "akar"
        (akar / "core").mkdir(parents=True)
        (akar / "devices").mkdir()
        (akar / "core" / "mesin.c").write_text("int x;\n", encoding="utf-8")
        (akar / "devices" / "papan.c").write_text("int y;\n", encoding="utf-8")
        (akar / "Makefile").write_text("all: ;\n", encoding="utf-8")
        staging = Path(tmp) / "staging"
        folder = siapkan_snapshot(akar, staging)
        assert folder == staging / "engine_src", "folder snapshot harus engine_src"
        meta = json.loads((folder / "dataset-metadata.json").read_text(encoding="utf-8"))
        assert meta["id"] == ENGINE_SRC, f"slug snapshot salah: {meta}"
        assert (folder / "core" / "mesin.c").is_file(), "core/ tidak tersalin"
        assert (folder / "devices" / "papan.c").is_file(), "devices/ tidak tersalin"
        assert (folder / "Makefile").is_file(), "Makefile tidak tersalin"


def uji_snapshot_pelatih() -> None:
    """siapkan_pelatih datar: latih.py + pemantauan_*.py + .commit + metadata trainer."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = siapkan_pelatih(AKAR_REPO, Path(tmp) / "staging")
        meta = json.loads((folder / "dataset-metadata.json").read_text(encoding="utf-8"))
        assert meta["id"] == TRAINER, f"slug pelatih salah: {meta}"
        assert (folder / "latih.py").is_file(), "latih.py harus datar di dataset"
        assert any(f.name.startswith("pemantauan_") for f in folder.glob("*.py")), \
            "pemantauan/ harus diratakan jadi pemantauan_*.py"
        assert (folder / ".commit").is_file(), ".commit bukti repo harus ada"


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
        assert meta["dataset_sources"] == [ENGINE_SRC], \
            f"bug #2: sumber data harus slug engine: {meta['dataset_sources']}"
        assert (folder / "config.json").is_file(), \
            "config.json harus tetap berkas kernel (bukan dataset source)"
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
        assert meta["dataset_sources"] == [DATASET_GEN3, TRAINER], \
            f"bug #2: sumber latih harus slug data+trainer: {meta['dataset_sources']}"
        assert (folder / "config.json").is_file(), \
            "config.json harus tetap berkas kernel (dibaca _konfig latih_kernel)"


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


def uji_slug_dari_judul() -> None:
    """Judul metadata menghasilkan slug config (derivasi Kaggle == slug)."""
    pasangan = [
        (KERNEL_BUAT, "Kestrel Buat Data Gen3"),
        (KERNEL_LATIH, "Kestrel Latih Gen3"),
    ]
    for slug, judul in pasangan:
        meta = _metadata_kernel(slug, judul, "x.py", [])
        turunan = _slug_dari_judul(meta["title"])
        assert turunan == slug.rsplit("/", 1)[-1], (
            f"derivasi title {turunan!r} != slug config {slug!r}"
        )
    try:
        _metadata_kernel(KERNEL_BUAT, "Kestrel MK1 buat data selfplay", "x.py", [])
    except SystemExit:
        pass
    else:
        raise AssertionError("judul mismatch harus SystemExit, bukan slug hantu")


def uji_push_kernel_kembalikan_slug_config() -> None:
    """_push_kernel (stub check_call) mengembalikan slug yang akan di-poll."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        meta = _metadata_kernel(
            KERNEL_BUAT, "Kestrel Buat Data Gen3", "buat_data_kernel.py", [ENGINE_SRC]
        )
        (folder / "kernel-metadata.json").write_text(
            json.dumps(meta), encoding="utf-8"
        )
        panggilan: list[list[str]] = []
        asli = loop_kernel.subprocess.check_call
        loop_kernel.subprocess.check_call = (
            lambda perintah, **_kw: panggilan.append(list(perintah))
        )
        try:
            hasil = _push_kernel(folder, 60)
        finally:
            loop_kernel.subprocess.check_call = asli
        assert hasil == KERNEL_BUAT, f"_push_kernel harus kembalikan slug config: {hasil!r}"
        assert panggilan and panggilan[0][:3] == ["kaggle", "kernels", "push"], (
            f"push harus memanggil kaggle kernels push: {panggilan!r}"
        )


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


def main() -> int:
    """Jalankan semua uji_*, cetak ok/GAGAL per uji; 0 hanya bila semua lulus."""
    daftar: list[tuple[str, Callable[[], None]]] = [
        ("metadata_dataset", uji_metadata_dataset),
        ("snapshot_engine", uji_snapshot_engine),
        ("snapshot_pelatih", uji_snapshot_pelatih),
        ("sumber_data_dan_glob_dat", uji_sumber_data_dan_glob_dat),
        ("sumber_latih", uji_sumber_latih),
        ("tahap_dataset_glob_dat", uji_tahap_dataset_glob_dat),
        ("struktur_folder", uji_struktur_folder),
        ("slug_dari_judul", uji_slug_dari_judul),
        ("push_kernel_slug", uji_push_kernel_kembalikan_slug_config),
    ]
    gagal = 0
    for nama, uji in daftar:
        try:
            uji()
        except AssertionError as e:
            print(f"GAGAL {nama}: {e}")
            gagal += 1
            continue
        except Exception as e:  # noqa: BLE001 - uji gagal harus terlihat jelas
            print(f"GAGAL {nama}: {type(e).__name__}: {e}")
            gagal += 1
            continue
        print(f"ok   {nama}")
    if gagal:
        print(f"GAGAL {gagal} uji loop")
        return 1
    print("SUKSES semua uji loop lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
