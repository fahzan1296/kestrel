"""Uji regresi kernel Kaggle loop (glob akar snapshot + config tersemat).

Tanpa pytest, tanpa Kaggle, tanpa jaringan. Dipisah dari uji_loop.py agar
tiap berkas tetap di bawah batas 250 SLOC check-structure.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent  # .../siklus/uji
_SIKLUS = _DI_SINI.parent  # .../siklus

try:
    from .. import loop_tahap
    from .uji_loop import AKAR_REPO, _argumen_data, _argumen_latih, _pasang_stub, _pulihkan
except ImportError:  # dijalankan sebagai skrip langsung
    sys.path.insert(0, str(_SIKLUS))
    import loop_tahap  # type: ignore[no-redef]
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
            assert all(f'"{k}": {json.dumps(v)}' in teks for k, v in
                       {"total_permainan": 10, "kedalaman": 4, "benih_awal": 42,
                        "ply_acak": 8, "pekerja": 2}.items()), \
                "semua nilai argumen loop harus tersemat persis di skrip data"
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
    loop = {"hidden": 64, "epoch": 3, "ste_epoch": 2, "lr": 0.5, "benih": 9,
            "bentuk": 256, "label": "uji-loop"}
    basi = {"hidden": 999, "epoch": 99, "ste_epoch": 9, "lr": 9.9, "benih": 1,
            "bentuk": 999, "label": "basi"}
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
    """Env pekerja ejaan benar; alias lama KESTREL_PERMAINAN diterima, kanonis menang."""
    with tempfile.TemporaryDirectory() as tmp:
        modul = _muat_kernel_dari(Path(tmp), "buat_data_kernel.py", {}, {})
    nama_benar = "KESTREL_" + "pekerja".upper()
    hasil = modul._gabung_konfig({"pekerja": 0}, {}, {nama_benar: "3"})
    assert hasil["pekerja"] == 3, f"env {nama_benar} harus terbaca: {hasil}"
    # Sengaja: ejaan lama KESTREL_PEKEJA (kurang R) harus tetap ditolak.
    hasil_lama = modul._gabung_konfig({"pekerja": 0}, {}, {"KESTREL_PEKEJA": "3"})
    assert hasil_lama["pekerja"] == 0, "ejaan lama tanpa R tak boleh terbaca"
    alias = modul._gabung_konfig({"total_permainan": 0}, {}, {"KESTREL_PERMAINAN": "7"})
    assert alias["total_permainan"] == 7, f"alias lama harus diterima: {alias}"
    keduanya = modul._gabung_konfig({"total_permainan": 0}, {},
                                    {"KESTREL_PERMAINAN": "7", "KESTREL_TOTAL_PERMAINAN": "3"})
    assert keduanya["total_permainan"] == 3, f"nama kanonis harus menang atas alias: {keduanya}"


def uji_sematkan_guard_terakhir_dan_tipe_ketat() -> None:
    """Sisipan tepat sebelum guard TERAKHIR; bool/None/list dan float tak berhingga ditolak."""
    tanda = 'if __name__ == "__main__":'
    with tempfile.TemporaryDirectory() as tmp:
        berkas = Path(tmp) / "skrip.py"
        berkas.write_text("DOC = '" + tanda + "'\n" + tanda + "\n    pass\n",
                          encoding="utf-8")
        loop_tahap._sematkan_konfig(berkas, {"hidden": 64})
        teks = berkas.read_text(encoding="utf-8")
        assert teks.index(tanda) < teks.index("_DARI_STAGING") < teks.rfind(tanda), "sisipan di guard terakhir"
        sebelum = berkas.read_text(encoding="utf-8")
        for buruk in ({"flag": True}, {"flag": None}, {"flag": [1]},
                      {"flag": math.nan}, {"flag": math.inf}, {"flag": -math.inf}):
            try:
                loop_tahap._sematkan_konfig(berkas, buruk)
            except SystemExit as e:
                assert "tak bisa" in str(e), f"pesan penolakan harus jelas: {e}"
                if isinstance(buruk["flag"], float):
                    assert "berhingga" in str(e), f"float tak berhingga harus disebut: {e}"
            else:
                raise AssertionError(f"nilai {buruk!r} harus ditolak")
        assert berkas.read_text(encoding="utf-8") == sebelum, "penolakan tak boleh mengubah skrip"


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
            assert all(f'"{k}": {json.dumps(v)}' in teks for k, v in
                       {"hidden": 64, "epoch": 10, "ste_epoch": 1, "lr": 0.02, "benih": 7,
                        "bentuk": 512, "label": "final-h128-lr02-ste1"}.items()), \
                "semua nilai argumen loop harus tersemat persis di skrip latih"
    finally:
        _pulihkan(asli)


def uji_link_kernel_libgcc() -> None:
    """_susun kernel: -lgcc setelah sumber, tautan persis lolos, nm -u kosong.

    Regresi Kaggle: popcountll x86_64 jadi libcall __popcountdi2 (libgcc).
    """
    sumber = AKAR_REPO / "tools" / "kaggle" / "buat_data_kernel.py"
    spec = importlib.util.spec_from_file_location("kernel_susun_uji", sumber)
    assert spec is not None and spec.loader is not None, "spec kernel harus termuat"
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    tercatat: list[list[str]] = []
    asli_run = modul.subprocess.run

    def _run(perintah: list[str], **kw: object) -> object:
        return tercatat.append(list(perintah)) or asli_run(perintah, **kw)

    modul.subprocess.run = _run
    try:
        with tempfile.TemporaryDirectory() as tmp:
            binari = Path(tmp) / "mesin-host"
            modul._susun(AKAR_REPO, binari)
            assert binari.is_file() and binari.stat().st_size > 0, "binari kernel harus terbentuk"
            perintah = tercatat[0]
            assert "-nostdlib" in perintah and "-lgcc" in perintah and \
                perintah.index("-lgcc") > min(i for i, a in enumerate(perintah) if a.endswith(".c")), \
                "-lgcc wajib setelah sumber (popcount x86_64)"
            nm = subprocess.run(["nm", "-u", str(binari)], capture_output=True, text=True)
            assert nm.returncode == 0 and not nm.stdout.strip(), f"simbol tak terdefinisi: {nm.stdout}"
    finally:
        modul.subprocess.run = asli_run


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
        ("sumber_mesin_akar", uji_sumber_mesin_dari_akar),
        ("config_tertanam", uji_config_tertanam_di_skrip),
        ("konfig_staging_data", uji_konfig_staging_menang_data),
        ("konfig_staging_latih", uji_konfig_staging_menang_latih),
        ("env_pekerja", uji_env_pekerja_ejaan_benar),
        ("sematkan_guard_akhir", uji_sematkan_guard_terakhir_dan_tipe_ketat),
        ("penyematan_latih", uji_penyematan_latih_di_staging),
        ("link_libgcc", uji_link_kernel_libgcc),
    ]
    lebar = _banner("Uji kernel Kaggle loop", "Tanpa pytest, tanpa Kaggle, tanpa jaringan")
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
