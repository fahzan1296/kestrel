"""Uji staging dan urutan tahap loop — snapshot persis, slug, dispatch main.

Tanpa pytest, tanpa Kaggle, tanpa jaringan. Dipisah dari uji_loop.py agar
berkas itu tetap di bawah batas 250 SLOC; uji_loop mengimpor fungsi di
sini ke dalam daftarnya, dan berkas ini juga dapat dijalankan sendiri.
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
    from .. import loop as modul_loop
    from .. import loop_kernel
    from .. import loop_tahap
    from ..loop_config import ENGINE_SRC, KERNEL_BUAT, KERNEL_LATIH, TRAINER
    from ..loop_kernel import (
        _metadata_kernel,
        _slug_dari_judul,
        siapkan_pelatih,
        siapkan_snapshot,
    )
except ImportError:  # dijalankan sebagai skrip langsung
    import loop as modul_loop  # type: ignore[no-redef]
    import loop_tahap  # type: ignore[no-redef]
    import loop_kernel  # type: ignore[no-redef]
    from loop_config import ENGINE_SRC, KERNEL_BUAT, KERNEL_LATIH, TRAINER  # type: ignore[no-redef]
    from loop_kernel import (  # type: ignore[no-redef]
        _metadata_kernel,
        _slug_dari_judul,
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


def uji_snapshot_engine() -> None:
    """siapkan_snapshot: himpunan berkas persis core/devices/Makefile/.commit/metadata."""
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
        assert set(meta) == {"id", "title", "licenses"}, f"kunci metadata tak persis: {meta}"
        assert meta["id"] == ENGINE_SRC, f"slug snapshot salah: {meta}"
        assert meta["title"] == "Kestrel MK1 engine snapshot", f"judul salah: {meta}"
        assert meta["licenses"] == [{"name": "CC0-1.0"}], f"lisensi salah: {meta}"
        aktual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        assert aktual == {"core/mesin.c", "devices/papan.c", "Makefile",
                          ".commit", "dataset-metadata.json"}, \
            f"himpunan berkas snapshot tak persis: {sorted(aktual)}"


def uji_snapshot_pelatih() -> None:
    """siapkan_pelatih: himpunan persis 5 pelatih + pemantauan datar + .commit + metadata."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = siapkan_pelatih(AKAR_REPO, Path(tmp) / "staging")
        meta = json.loads((folder / "dataset-metadata.json").read_text(encoding="utf-8"))
        assert set(meta) == {"id", "title", "licenses"}, f"kunci metadata tak persis: {meta}"
        assert meta["id"] == TRAINER, f"slug pelatih salah: {meta}"
        assert meta["title"] == "Kestrel MK1 trainer snapshot", f"judul salah: {meta}"
        assert meta["licenses"] == [{"name": "CC0-1.0"}], f"lisensi salah: {meta}"
        diharapkan = {"latih.py", "dataset.py", "fitur.py", "jaringan.py", "uji_peta.py",
                      ".commit", "dataset-metadata.json"}
        diharapkan |= {f"pemantauan_{p.name}" for p in
                       (AKAR_REPO / "tools" / "latih" / "pemantauan").glob("*.py")}
        aktual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}
        assert aktual == diharapkan, \
            f"himpunan berkas pelatih tak persis: aktual={sorted(aktual)} diharapkan={sorted(diharapkan)}"


def uji_slug_dari_judul() -> None:
    """Judul staging kedua kernel menghasilkan slug config; metadata mismatch ditolak.

    Judul dibaca dari kernel-metadata.json staging nyata (bukan literal
    uji), sehingga perubahan judul produksi yang mematahkan derivasi
    slug Kaggle menggagalkan uji ini.
    """
    asli = _pasang_stub()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
            loop_tahap._tahap_data(staging, hasil, _argumen_data())
            loop_tahap._tahap_latih(staging, hasil, _argumen_latih())
            pasangan = [
                (KERNEL_BUAT, staging / "buat_data" / "kernel-metadata.json"),
                (KERNEL_LATIH, staging / "latih" / "kernel-metadata.json"),
            ]
            for slug, berkas_meta in pasangan:
                meta = json.loads(berkas_meta.read_text(encoding="utf-8"))
                assert meta["id"] == slug, f"id staging harus slug config {slug!r}: {meta}"
                turunan = _slug_dari_judul(meta["title"])
                assert turunan == slug.rsplit("/", 1)[-1], (
                    f"derivasi title {meta['title']!r} -> {turunan!r} "
                    f"!= slug config {slug!r}"
                )
    finally:
        _pulihkan(asli)
    try:
        _metadata_kernel(KERNEL_BUAT, "Kestrel MK1 buat data selfplay", "x.py", [])
    except SystemExit:
        pass
    else:
        raise AssertionError("judul mismatch harus SystemExit, bukan slug hantu")


def uji_urutan_tahap_main() -> None:
    """loop.main menjalankan tahap_kode → data → dataset → latih → gate berurutan."""
    panggilan: list[str] = []
    nama_tahap = ("tahap_kode", "_tahap_data", "_tahap_dataset", "_tahap_latih", "_tahap_gate")
    asli = {nama: getattr(modul_loop, nama) for nama in nama_tahap}
    modul_loop.tahap_kode = lambda staging, hasil: panggilan.append("kode")
    modul_loop._tahap_data = lambda staging, hasil, a: panggilan.append("data")
    modul_loop._tahap_dataset = lambda staging, hasil: panggilan.append("dataset")

    def _latih(staging: Path, hasil: Path, a: argparse.Namespace) -> Path:
        panggilan.append("latih")
        return hasil / "manifest.json"

    modul_loop._tahap_latih = _latih
    modul_loop._tahap_gate = lambda manifest, hasil, a: panggilan.append("gate")
    argv_asli = sys.argv
    try:
        with tempfile.TemporaryDirectory() as tmp:
            sys.argv = ["loop", "--staging", str(Path(tmp) / "staging"),
                        "--hasil", str(Path(tmp) / "hasil")]
            assert modul_loop.main() == 0, "main harus 0 bila semua tahap stub lulus"
    finally:
        sys.argv = argv_asli
        for nama, nilai in asli.items():
            setattr(modul_loop, nama, nilai)
    assert panggilan == ["kode", "data", "dataset", "latih", "gate"], \
        f"urutan tahap main salah: {panggilan}"


def uji_push_kernel_validasi_metadata_disk() -> None:
    """_push_kernel menolak metadata disk yang slug-nya tak cocok judul."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        meta = {"id": KERNEL_BUAT, "title": "Judul Sama Sekali Berbeda",
                "code_file": "x.py", "language": "python"}
        (folder / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        panggilan: list[list[str]] = []
        asli = loop_kernel.subprocess.check_call
        loop_kernel.subprocess.check_call = lambda perintah, **_kw: panggilan.append(list(perintah))
        try:
            try:
                loop_kernel._push_kernel(folder, 60)
            except SystemExit as e:
                assert "slug" in str(e), f"pesan harus menyebut slug config: {e}"
            else:
                raise AssertionError("metadata mismatch harus SystemExit sebelum push")
        finally:
            loop_kernel.subprocess.check_call = asli
        assert not panggilan, f"push tak boleh jalan untuk metadata mismatch: {panggilan}"


def uji_push_kernel_kembalikan_slug_config() -> None:
    """_push_kernel membaca ulang metadata disk; slug disk yang dikembalikan."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        meta = loop_kernel._metadata_kernel(KERNEL_BUAT, "Kestrel Buat Data Gen3",
                                            "buat_data_kernel.py", [ENGINE_SRC])
        (folder / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        meta_disk = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
        meta_disk["id"] = KERNEL_LATIH
        meta_disk["title"] = "Kestrel Latih Gen3"
        (folder / "kernel-metadata.json").write_text(json.dumps(meta_disk), encoding="utf-8")
        panggilan: list[list[str]] = []
        asli = loop_kernel.subprocess.check_call
        loop_kernel.subprocess.check_call = lambda perintah, **_kw: panggilan.append(list(perintah))
        try:
            hasil = loop_kernel._push_kernel(folder, 60)
        finally:
            loop_kernel.subprocess.check_call = asli
        assert hasil == KERNEL_LATIH, f"slug harus dari metadata disk: {hasil!r}"
        assert panggilan == [["kaggle", "kernels", "push", "-p", str(folder), "-t", "60"]], \
            f"perintah push tak persis: {panggilan!r}"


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
        ("snapshot_engine", uji_snapshot_engine),
        ("snapshot_pelatih", uji_snapshot_pelatih),
        ("slug_dari_judul", uji_slug_dari_judul),
        ("urutan_tahap_main", uji_urutan_tahap_main),
        ("push_validasi_disk", uji_push_kernel_validasi_metadata_disk),
        ("push_kernel_slug", uji_push_kernel_kembalikan_slug_config),
    ]
    lebar = _banner("Uji staging dan urutan tahap", "Tanpa pytest, tanpa Kaggle, tanpa jaringan")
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
