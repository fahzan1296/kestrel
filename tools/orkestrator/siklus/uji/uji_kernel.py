"""Uji regresi kernel Kaggle loop (glob akar snapshot + config tersemat).

Tanpa pytest, tanpa Kaggle, tanpa jaringan. Dipisah dari uji_loop.py agar
tiap berkas tetap di bawah batas 250 SLOC check-structure.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent  # .../siklus/uji
_SIKLUS = _DI_SINI.parent  # .../siklus

try:
    from .. import loop_tahap
    from .uji_loop import AKAR_REPO, _argumen_data, _pasang_stub, _pulihkan
except ImportError:  # dijalankan sebagai skrip langsung
    sys.path.insert(0, str(_SIKLUS))
    import loop_tahap  # type: ignore[no-redef]
    from uji_loop import AKAR_REPO, _argumen_data, _pasang_stub, _pulihkan  # type: ignore[no-redef]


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


def main() -> int:
    """Jalankan semua uji_*, cetak ok/GAGAL per uji; 0 hanya bila semua lulus."""
    daftar: list[tuple[str, Callable[[], None]]] = [
        ("sumber_mesin_akar", uji_sumber_mesin_dari_akar),
        ("config_tertanam", uji_config_tertanam_di_skrip),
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
        print(f"GAGAL {gagal} uji kernel")
        return 1
    print("SUKSES semua uji kernel lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
