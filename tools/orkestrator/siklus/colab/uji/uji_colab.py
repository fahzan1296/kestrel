"""Uji mandiri backend Colab Kestrel — tanpa pytest, tanpa jaringan.

Jalankan: ``python3 tools/orkestrator/siklus/colab/uji/uji_colab.py``.
Memeriksa: JSON notebook valid + sintaks sel kode, tak ada kredensial
tertulis di notebook, mode kering jalan tanpa env Colab, gate env pada
mode nyata, baca artefak ``unduh``, dan struktur folder (<=5 file .py,
<=250 SLOC/file seperti tools/check-structure.sh).
Uji JSON/sintaks/kredensial tinggal di ``uji_notebook.py``; berkas ini runner-nya.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path
_DI_SINI = Path(__file__).resolve().parent
for _jalur in (_DI_SINI, _DI_SINI.parent):
    if str(_jalur) not in sys.path:
        sys.path.insert(0, str(_jalur))

try:
    from ..backend import ColabBackend
    from ..catatan_colab import AKAR_REPO, DEFAULT_CONFIG, KEDALAMAN_MAKS, validasi_notebook
    from ..cli import main as cli_main
    from .uji_notebook import (
        uji_json_rusak_dan_sintaks_ditolak,
        uji_kedalaman_guardrail,
        uji_konfig_berbahaya_sel_pertama_ditolak,
        uji_notebook_tanpa_kredensial,
        uji_notebook_valid_compile_dan_penanda,
    )
except ImportError:  # dijalankan sebagai skrip langsung
    from backend import ColabBackend  # type: ignore[no-redef]
    from catatan_colab import AKAR_REPO, DEFAULT_CONFIG, KEDALAMAN_MAKS, validasi_notebook  # type: ignore[no-redef]
    from cli import main as cli_main  # type: ignore[no-redef]
    from uji_notebook import (  # type: ignore[no-redef]
        uji_json_rusak_dan_sintaks_ditolak,
        uji_kedalaman_guardrail,
        uji_konfig_berbahaya_sel_pertama_ditolak,
        uji_notebook_tanpa_kredensial,
        uji_notebook_valid_compile_dan_penanda,
    )


def _tanpa_env_colab() -> str | None:
    """Copot COLAB_ENABLED sesaat; kembalikan nilai lama untuk dipulihkan."""
    lama = os.environ.pop("COLAB_ENABLED", None)
    return lama


def _pulihkan_env(lama: str | None) -> None:
    """Pulihkan COLAB_ENABLED dari _tanpa_env_colab."""
    if lama is not None:
        os.environ["COLAB_ENABLED"] = lama


def uji_siapkan_dan_mode_kering() -> None:
    """siapkan menulis notebook+config; kering lolos tanpa env, tanpa jaringan."""
    lama = _tanpa_env_colab()
    try:
        with tempfile.TemporaryDirectory() as d:
            backend = ColabBackend()
            jalur = backend.siapkan(
                d, {"commit": "abc1234", "permainan": 10, "kedalaman": 4}
            )
            assert jalur.is_file() and jalur.name.endswith(".ipynb")
            nb = json.loads(jalur.read_text(encoding="utf-8"))
            assert validasi_notebook(nb) == []
            konfig = json.loads((Path(d) / "config.json").read_text("utf-8"))
            diharapkan = dict(DEFAULT_CONFIG, commit="abc1234", permainan=10, kedalaman=4)
            assert konfig == diharapkan, f"config.json harus persis default+override: {konfig}"
            assert backend.jalankan(kering=True) == jalur
    finally:
        _pulihkan_env(lama)


def uji_gate_env_mode_nyata() -> None:
    """jalankan() tanpa COLAB_ENABLED=1 harus SystemExit menyebut Kaggle."""
    lama = _tanpa_env_colab()
    try:
        with tempfile.TemporaryDirectory() as d:
            backend = ColabBackend()
            backend.siapkan(d)
            try:
                backend.jalankan(kering=False)
            except SystemExit as e:
                assert "Kaggle" in str(e) and "COLAB_ENABLED" in str(e), e
                return
            raise AssertionError("jalankan() tanpa env harus SystemExit")
    finally:
        _pulihkan_env(lama)


def uji_unduh_artefak_lokal() -> None:
    """unduh membaca shard/.knn/manifest/epoch dari folder hasil lokal."""
    with tempfile.TemporaryDirectory() as d:
        run = Path(d) / "hasil" / "run-uji"
        run.mkdir(parents=True)
        (run / "manifest.json").write_text('{"status": "selesai"}\n', "utf-8")
        (run / "epoch.jsonl").write_text('{"epoch": 1}\n', "utf-8")
        (run / "gen-colab.knn").write_bytes(b"KNN1-palsu")
        (run / "shard-0.dat").write_bytes(b"KMRCDS01-palsu")
        ringkas = ColabBackend().unduh(Path(d) / "hasil")
        assert set(ringkas) == {"akar", "shard", "knn", "manifest", "epoch", "manifest_terbaru"}, \
            f"kunci ringkasan unduh tak persis: {sorted(ringkas)}"
        assert len(ringkas["knn"]) == 1 and len(ringkas["manifest"]) == 1
        assert len(ringkas["epoch"]) == 1
        assert len(ringkas["shard"]) == 1
        nama = tuple(Path(ringkas[k][0]).name for k in ("knn", "manifest", "epoch", "shard"))
        assert nama == ("gen-colab.knn", "manifest.json", "epoch.jsonl", "shard-0.dat"), \
            f"nama artefak tak persis: {nama}"
        assert ringkas["manifest_terbaru"].endswith("manifest.json")
        try:
            ColabBackend().unduh(Path(d) / "tak-ada")
        except SystemExit:
            return
        raise AssertionError("unduh folder hilang harus SystemExit")


_PETA_ARGUMEN_LOOP = {
    "--permainan": "permainan", "--kedalaman-data": "kedalaman",
    "--benih-data": "benih_data", "--ply-acak": "ply_acak",
    "--pekerja": "pekerja", "--hidden": "hidden", "--epoch": "epoch",
    "--ste-epoch": "ste_epoch", "--lr": "lr", "--benih": "benih",
    "--bentuk": "bentuk", "--label": "label",
}


def uji_paritas_default_loop() -> None:
    """DEFAULT_CONFIG harus identik dengan default argparse loop.py."""
    jalur = AKAR_REPO / "tools" / "orkestrator" / "siklus" / "loop.py"
    pohon = ast.parse(jalur.read_text(encoding="utf-8"))
    ditemukan: dict[str, object] = {}
    for node in ast.walk(pohon):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument" and node.args
                and isinstance(node.args[0], ast.Constant)):
            continue
        argumen = node.args[0].value
        if argumen not in _PETA_ARGUMEN_LOOP:
            continue
        for kw in node.keywords:
            if kw.arg == "default" and isinstance(kw.value, ast.Constant):
                ditemukan[argumen] = kw.value.value
    assert set(ditemukan) == set(_PETA_ARGUMEN_LOOP), \
        f"himpunan argumen loop tak persis: {sorted(ditemukan)}"
    for argumen, kunci in _PETA_ARGUMEN_LOOP.items():
        assert ditemukan.get(argumen) == DEFAULT_CONFIG[kunci], (
            f"drift/hilang default {argumen}: loop={ditemukan.get(argumen)!r} "
            f"colab={DEFAULT_CONFIG[kunci]!r}")
    spec = importlib.util.spec_from_file_location(
        "loop_config_paritas", jalur.parent / "loop_config.py")
    modul = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(modul)  # type: ignore[union-attr]
    assert modul.KEDALAMAN_DATA_MAKS == KEDALAMAN_MAKS, (
        f"drift KEDALAMAN_DATA_MAKS: loop={modul.KEDALAMAN_DATA_MAKS} colab={KEDALAMAN_MAKS}")


def uji_cli_tidak_menimpa_staging_lama() -> None:
    """CLI --kering/<staging> polos tak menimpa notebook+config staging lama."""
    lama = _tanpa_env_colab()
    try:
        with tempfile.TemporaryDirectory() as d:
            ColabBackend().siapkan(d, {"commit": "abc1234"})
            nb_awal = (Path(d) / "kestrel-colab.ipynb").read_text("utf-8")
            cfg_awal = (Path(d) / "config.json").read_text("utf-8")
            assert "abc1234" in cfg_awal
            assert cli_main([d, "--kering"]) == 0
            assert cli_main([d]) == 0
            assert cli_main(["--kering"]) == 0
            assert (Path(d) / "kestrel-colab.ipynb").read_text("utf-8") == nb_awal
            assert (Path(d) / "config.json").read_text("utf-8") == cfg_awal
            for isi in ("[1, 2]\n", '"teks"\n', "123\n"):
                (Path(d) / "config.json").write_text(isi, "utf-8")
                try:
                    cli_main([d, "--kering"])
                except SystemExit:
                    continue
                raise AssertionError(f"config.json non-dict harus SystemExit: {isi!r}")
            (Path(d) / "config.json").write_text(cfg_awal, "utf-8")
            kutip = chr(92) + '"'
            nb_edit = nb_awal.replace(f"{kutip}abc1234{kutip}", f"{kutip}../jahat{kutip}")
            assert nb_edit != nb_awal
            (Path(d) / "kestrel-colab.ipynb").write_text(nb_edit, "utf-8")
            try:
                cli_main([d, "--kering"])
            except SystemExit:
                pass
            else:
                raise AssertionError("commit tertanam ../ harus SystemExit")
    finally:
        _pulihkan_env(lama)


def _sloc(berkas: Path) -> int:
    """Hitung SLOC ala check-structure.sh: kosong dan baris '#' dilewati."""
    return sum(1 for b in berkas.read_text(encoding="utf-8").splitlines()
               if (t := b.strip()) and not t.startswith("#"))


def uji_struktur_folder() -> None:
    """Folder colab/ dan uji/ <=5 berkas .py, tiap berkas <=250 SLOC."""
    for folder in (_DI_SINI.parent, _DI_SINI):
        assert len(list(folder.glob("*.py"))) <= 5, f"{folder.name}/ melebihi 5 berkas .py"
    berkas = sorted(_DI_SINI.parent.glob("*.py")) + sorted(_DI_SINI.glob("*.py"))
    for f in berkas:
        assert _sloc(f) <= 250, f"{f.name} {_sloc(f)} SLOC > 250"
    assert len(list(_DI_SINI.parent.parent.glob("*.py"))) <= 5, "siklus/ melebihi 5 berkas .py"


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
    daftar = (
        uji_notebook_valid_compile_dan_penanda,
        uji_notebook_tanpa_kredensial,
        uji_kedalaman_guardrail,
        uji_siapkan_dan_mode_kering,
        uji_gate_env_mode_nyata,
        uji_unduh_artefak_lokal,
        uji_paritas_default_loop,
        uji_json_rusak_dan_sintaks_ditolak,
        uji_konfig_berbahaya_sel_pertama_ditolak,
        uji_cli_tidak_menimpa_staging_lama,
        uji_struktur_folder,
    )
    lebar = _banner("Uji backend Colab Kestrel", "Tanpa pytest, tanpa jaringan")
    lulus = gagal = 0
    for uji in daftar:
        nama = uji.__name__.removeprefix("uji_")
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
