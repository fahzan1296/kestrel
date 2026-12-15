"""Uji notebook/config backend Colab — bagian dari uji_colab.py.

Dipisah agar ``uji_colab.py`` tetap ringkas sebagai runner: berkas ini
memegang uji JSON/sintaks/penanda notebook, kredensial, dan guardrail
config. Runner mengimpor fungsi-fungsi ``uji_*`` dari sini; jumlah uji
keseluruhan tetap 10 dan mode ``-m``/skrip langsung sama-sama jalan.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
for _jalur in (_DI_SINI, _DI_SINI.parent):
    if str(_jalur) not in sys.path:
        sys.path.insert(0, str(_jalur))

try:
    from ..backend import ColabBackend
    from ..catatan_colab import (
        PENANDA_WAJIB,
        REPO_URL,
        bangun_notebook,
        normalisasi_config,
        sumber_sel,
        teks_notebook,
        validasi_notebook,
    )
except ImportError:  # lewat runner skrip langsung (folder induk di sys.path)
    from backend import ColabBackend  # type: ignore[no-redef]
    from catatan_colab import (  # type: ignore[no-redef]
        PENANDA_WAJIB,
        REPO_URL,
        bangun_notebook,
        normalisasi_config,
        sumber_sel,
        teks_notebook,
        validasi_notebook,
    )

# Pola nilai kredensial asli yang tak boleh muncul di notebook hasil bangun.
_POLA_KREDENSIAL = re.compile(
    r"ghp_[A-Za-z0-9]+|github_pat_[A-Za-z0-9_]+|LICHESS_TOKEN|BEGIN [A-Z ]*PRIVATE KEY|"
    r"AKIA[0-9A-Z]{16}|password\s*=|api[_-]?key\s*=|token\s*=|secret\s*=", re.IGNORECASE)


def uji_notebook_valid_compile_dan_penanda() -> None:
    """Notebook: JSON pulih, struktur sel benar, kode ter-compile, penanda ada."""
    nb = bangun_notebook({"commit": "abc1234", "kedalaman": 4, "hidden": 128})
    pulih = json.loads(teks_notebook(nb))
    assert pulih["nbformat"] == 4 and isinstance(pulih["cells"], list)
    assert len(pulih["cells"]) >= 5
    assert validasi_notebook(pulih) == [], validasi_notebook(pulih)
    gabungan = "\n".join(sumber_sel(s) for s in pulih["cells"])
    for penanda in PENANDA_WAJIB:
        assert penanda in gabungan, f"penanda hilang: {penanda}"
    assert REPO_URL in gabungan and "KESTREL_COMMIT" in gabungan


def uji_notebook_tanpa_kredensial() -> None:
    """Tak ada nilai kredensial/secret tertulis apa pun di notebook."""
    for konfig in (None, {"commit": "deadbeef", "label": "uji"}):
        teks = teks_notebook(bangun_notebook(konfig))
        cocok = _POLA_KREDENSIAL.search(teks)
        assert cocok is None, f"kredensial tertulis terdeteksi: {cocok.group(0)!r}"


def uji_kedalaman_guardrail() -> None:
    """Kedalaman di luar 1..6 dan commit aneh ditolak normalisasi."""
    for buruk in ({"kedalaman": 12}, {"kedalaman": 0}, {"commit": "a b;c"},
                  {"commit": "../etc"}, {"commit": "abc/"}, {"commit": "a..b"}):
        try:
            normalisasi_config(buruk)
        except ValueError:
            continue
        raise AssertionError(f"config buruk harus ditolak: {buruk}")
    assert normalisasi_config({"total_permainan": 5})["permainan"] == 5


def uji_json_rusak_dan_sintaks_ditolak() -> None:
    """Sel kode rusak dilaporkan validasi; notebook bukan-JSON jadi SystemExit jelas."""
    nb = bangun_notebook()
    for sel in nb["cells"]:
        if sel["cell_type"] == "code":
            sel["source"] = ["def rusak(:\n"]
            break
    galat = validasi_notebook(nb)
    assert any("sintaks" in g for g in galat), galat
    with tempfile.TemporaryDirectory() as d:
        ColabBackend().siapkan(d)
        (Path(d) / "kestrel-colab.ipynb").write_text("{bukan json\n", "utf-8")
        try:
            ColabBackend(d).jalankan(kering=True)
        except SystemExit as e:
            assert "JSON" in str(e), e
            return
        raise AssertionError("notebook bukan JSON harus SystemExit")


def uji_konfig_berbahaya_sel_pertama_ditolak() -> None:
    """KONFIG jahat di sel mana pun ditolak, walau ada KONFIG bersih lain."""

    def _harus_ditolak(nb_mutasi: dict) -> None:
        with tempfile.TemporaryDirectory() as d:
            ColabBackend().siapkan(d)
            (Path(d) / "kestrel-colab.ipynb").write_text(
                teks_notebook(nb_mutasi), "utf-8")
            try:
                ColabBackend(d).jalankan(kering=True)
            except SystemExit:
                return
            raise AssertionError("notebook KONFIG berbahaya harus SystemExit")

    def _sel_konfig(commit: str) -> dict:
        return {"cell_type": "code", "execution_count": None, "metadata": {},
                "outputs": [], "source": [f'KONFIG = {{"commit": "{commit}"}}\n']}

    nb = bangun_notebook({"commit": "abc1234"})
    nb["cells"].insert(0, _sel_konfig("../jahat"))
    _harus_ditolak(nb)

    nb = bangun_notebook({"commit": "abc1234"})
    for sel in nb["cells"]:
        if "KONFIG = " in sumber_sel(sel):
            sel["source"] = [b.replace('"commit": "abc1234"', '"commit": "../jahat"')
                             for b in sel["source"]]
            break
    nb["cells"].insert(0, _sel_konfig("abc1234"))
    _harus_ditolak(nb)
