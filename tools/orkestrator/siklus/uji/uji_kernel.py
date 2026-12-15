"""Uji regresi kernel Kaggle loop (glob akar snapshot + config tersemat).

Tanpa pytest, tanpa Kaggle, tanpa jaringan. Dipisah dari uji_loop.py agar
tiap berkas tetap di bawah batas 250 SLOC check-structure.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent  # .../siklus/uji
_SIKLUS = _DI_SINI.parent  # .../siklus

try:
    from .. import loop_kernel, loop_tahap
    from ..loop_config import ENGINE_SRC, KERNEL_BUAT
    from .uji_loop import AKAR_REPO, _argumen_data, _argumen_latih, _pasang_stub, _pulihkan
except ImportError:  # dijalankan sebagai skrip langsung
    sys.path.insert(0, str(_SIKLUS))
    import loop_kernel  # type: ignore[no-redef]
    import loop_tahap  # type: ignore[no-redef]
    from loop_config import ENGINE_SRC, KERNEL_BUAT  # type: ignore[no-redef]
    from uji_loop import (  # type: ignore[no-redef]
        AKAR_REPO, _argumen_data, _argumen_latih, _pasang_stub, _pulihkan)


def uji_sumber_mesin_dari_akar() -> None:
    """_sumber_mesin(akar) glob dari akar snapshot, bukan cwd proses."""
    jalur = AKAR_REPO / "tools" / "kaggle" / "buat_data_kernel.py"
    spec = importlib.util.spec_from_file_location("buat_data_kernel", jalur)
    assert spec is not None and spec.loader is not None, "spec kernel harus termuat"
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    with tempfile.TemporaryDirectory() as tmp:
        akar = Path(tmp) / "snapshot"
        (akar / "core" / "sub").mkdir(parents=True)
        (akar / "devices" / "mesin").mkdir(parents=True)
        for rel in ["core/a.c", "core/sub/b.c", "devices/c.c", "devices/mesin/d.c"]:
            (akar / rel).write_text("", encoding="utf-8")
        cwd_kosong = Path(tmp) / "cwd_kosong"
        cwd_kosong.mkdir()
        cwd_asli = Path.cwd()
        try:
            modul.os.chdir(cwd_kosong)
            hasil = modul._sumber_mesin(akar)
        finally:
            modul.os.chdir(cwd_asli)
        for wajib in ["core/a.c", "core/sub/b.c", "devices/c.c", "devices/mesin/d.c",
                      "devices/host/channel.c", "devices/host/system.c",
                      "devices/host/model/berkas.c"]:
            assert wajib in hasil, f"{wajib} hilang dari daftar sumber: {hasil}"
        assert all(not Path(h).is_absolute() for h in hasil), (
            "sumber harus relatif terhadap akar"
        )


def uji_config_tertanam_di_skrip() -> None:
    """Staging menyematkan config loop ke skrip kernel data (bukan hanya JSON)."""
    asli = _pasang_stub()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
            loop_tahap._tahap_data(staging, hasil, _argumen_data())
            teks = (staging / "buat_data" / "buat_data_kernel.py").read_text(
                encoding="utf-8"
            )
            assert "_DARI_STAGING = {" in teks, "config harus tersemat di skrip"
            assert '"benih_awal": 42' in teks, "benih loop 42 harus tersemat"
            assert '"total_permainan": 10' in teks, "permainan loop harus tersemat"
    finally:
        _pulihkan(asli)


def _env_bersih() -> dict[str, str]:
    """Kosongkan env KESTREL_* host; kembalikan simpanan untuk dipulihkan."""
    tersimpan = {k: v for k, v in os.environ.items() if k.startswith("KESTREL_")}
    for k in tersimpan:
        del os.environ[k]
    return tersimpan


def _pulihkan_env(tersimpan: dict[str, str]) -> None:
    """Pulihkan env KESTREL_* yang dikosongkan _env_bersih."""
    for k in [k for k in os.environ if k.startswith("KESTREL_")]:
        del os.environ[k]
    os.environ.update(tersimpan)


def _muat_kernel_dari(folder: Path, nama_skrip: str, config_loop: dict,
                      config_basi: dict) -> object:
    """Salin skrip kernel ke folder, sematkan config loop, tulis config.json basi, muat.

    Folder salinan memuat config.json basi sehingga _konfig modul yang
    dimuat benar-benar menghadapi berkas basi di disk.
    """
    tujuan = folder / nama_skrip
    sumber = AKAR_REPO / "tools" / "kaggle" / nama_skrip
    tujuan.write_text(sumber.read_text(encoding="utf-8"), encoding="utf-8")
    loop_tahap._sematkan_konfig(tujuan, config_loop)
    (folder / "config.json").write_text(json.dumps(config_basi), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("kernel_uji_" + Path(nama_skrip).stem, tujuan)
    assert spec is not None and spec.loader is not None, "spec kernel harus termuat"
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def uji_konfig_staging_menang_data() -> None:
    """_konfig kernel data: nilai tersemat loop menang atas config.json basi."""
    loop = {"kedalaman": 4, "total_permainan": 10, "benih_awal": 42,
            "ply_acak": 8, "pekerja": 2}
    basi = {"kedalaman": 6, "total_permainan": 999, "benih_awal": 1,
            "ply_acak": 99, "pekerja": 9}
    tersimpan = _env_bersih()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            modul = _muat_kernel_dari(Path(tmp), "buat_data_kernel.py", loop, basi)
            konfig = modul._konfig()
            for kunci, nilai in loop.items():
                assert konfig[kunci] == nilai, (
                    f"{kunci}: tersemat {nilai!r} menang, dapat {konfig[kunci]!r}")
    finally:
        _pulihkan_env(tersimpan)


def uji_konfig_staging_menang_latih() -> None:
    """_konfig kernel latih: nilai tersemat loop menang atas config.json basi."""
    loop = {"hidden": 64, "epoch": 3, "label": "uji-loop"}
    basi = {"hidden": 999, "epoch": 99, "label": "basi"}
    tersimpan = _env_bersih()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            modul = _muat_kernel_dari(Path(tmp), "latih_kernel.py", loop, basi)
            konfig = modul._konfig()
            for kunci, nilai in loop.items():
                assert konfig[kunci] == nilai, (
                    f"{kunci}: tersemat {nilai!r} menang, dapat {konfig[kunci]!r}")
    finally:
        _pulihkan_env(tersimpan)


def uji_env_pekerja_ejaan_benar() -> None:
    """Env pekerja dengan ejaan benar dibaca; ejaan lama (kurang R) tidak."""
    with tempfile.TemporaryDirectory() as tmp:
        modul = _muat_kernel_dari(Path(tmp), "buat_data_kernel.py", {}, {})
    nama_benar = "KESTREL_" + "pekerja".upper()
    hasil = modul._gabung_konfig({"pekerja": 0}, {}, {nama_benar: "3"})
    assert hasil["pekerja"] == 3, f"env {nama_benar} harus terbaca: {hasil}"
    hasil_lama = modul._gabung_konfig({"pekerja": 0}, {}, {"KESTREL_PEKEJA": "3"})
    assert hasil_lama["pekerja"] == 0, "ejaan lama tanpa R tak boleh terbaca"


def uji_sematkan_guard_terakhir_dan_tipe_ketat() -> None:
    """Sisipan tepat sebelum guard TERAKHIR; bool/None/list ditolak keras."""
    tanda = 'if __name__ == "__main__":'
    with tempfile.TemporaryDirectory() as tmp:
        berkas = Path(tmp) / "skrip.py"
        berkas.write_text("DOC = '" + tanda + "'\n" + tanda + "\n    pass\n",
                          encoding="utf-8")
        loop_tahap._sematkan_konfig(berkas, {"hidden": 64})
        teks = berkas.read_text(encoding="utf-8")
        assert teks.index(tanda) < teks.index("_DARI_STAGING") < teks.rfind(tanda), "sisipan di guard terakhir"
        for buruk in ({"flag": True}, {"flag": None}, {"flag": [1]}):
            try:
                loop_tahap._sematkan_konfig(berkas, buruk)
            except SystemExit:
                pass
            else:
                raise AssertionError(f"nilai {buruk!r} harus ditolak")


def uji_penyematan_latih_di_staging() -> None:
    """Staging latih menyematkan config loop (hidden) ke skrip kernel latih."""
    asli = _pasang_stub()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            staging, hasil = Path(tmp) / "staging", Path(tmp) / "hasil"
            args = _argumen_latih()
            args.hidden = 64
            loop_tahap._tahap_latih(staging, hasil, args)
            teks = (staging / "latih" / "latih_kernel.py").read_text(
                encoding="utf-8")
            assert "_DARI_STAGING = {" in teks, "config latih harus tersemat"
            assert '"hidden": 64' in teks, "hidden loop 64 harus tersemat"
    finally:
        _pulihkan(asli)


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
            except SystemExit:
                pass
            else:
                raise AssertionError("metadata mismatch harus SystemExit sebelum push")
        finally:
            loop_kernel.subprocess.check_call = asli
        assert not panggilan, f"push tak boleh jalan untuk metadata mismatch: {panggilan}"


def uji_push_kernel_kembalikan_slug_config() -> None:
    """_push_kernel (stub check_call) mengembalikan slug yang akan di-poll."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        meta = loop_kernel._metadata_kernel(KERNEL_BUAT, "Kestrel Buat Data Gen3",
                                            "buat_data_kernel.py", [ENGINE_SRC])
        (folder / "kernel-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        panggilan: list[list[str]] = []
        asli = loop_kernel.subprocess.check_call
        loop_kernel.subprocess.check_call = lambda perintah, **_kw: panggilan.append(list(perintah))
        try:
            hasil = loop_kernel._push_kernel(folder, 60)
        finally:
            loop_kernel.subprocess.check_call = asli
        assert hasil == KERNEL_BUAT, f"_push_kernel harus kembalikan slug config: {hasil!r}"
        assert panggilan and panggilan[0][:3] == ["kaggle", "kernels", "push"], (
            f"push harus memanggil kaggle kernels push: {panggilan!r}")


def main() -> int:
    """Jalankan semua uji_*, cetak ok/GAGAL per uji; 0 hanya bila semua lulus."""
    daftar: list[tuple[str, Callable[[], None]]] = [
        ("sumber_mesin_akar", uji_sumber_mesin_dari_akar),
        ("config_tertanam", uji_config_tertanam_di_skrip),
        ("konfig_staging_data", uji_konfig_staging_menang_data),
        ("konfig_staging_latih", uji_konfig_staging_menang_latih),
        ("env_pekerja", uji_env_pekerja_ejaan_benar),
        ("sematkan_guard_akhir", uji_sematkan_guard_terakhir_dan_tipe_ketat),
        ("penyematan_latih", uji_penyematan_latih_di_staging),
        ("push_validasi_disk", uji_push_kernel_validasi_metadata_disk),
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
        except SystemExit as e:
            print(f"GAGAL {nama}: SystemExit: {e}")
            gagal += 1
            continue
        except Exception as e:  # noqa: BLE001 - uji gagal harus terlihat jelas
            print(f"GAGAL {nama}: {type(e).__name__}: {e}")
            gagal += 1
            continue
        print(f"ok   {nama}")
    if gagal:
        print(f"GAGAL {gagal} uji kernel")
        return 1
    print("SUKSES semua uji kernel lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
