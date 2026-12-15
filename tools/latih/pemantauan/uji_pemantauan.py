"""Kestrel — uji folder pemantauan (catatan, metrik, ringkas).

Dijalankan standalone (pytest tidak dipasang): `python3 uji_pemantauan.py`.
Keluar 0 bila semua `uji_*` lulus, 1 bila ada gagal.
"""
from __future__ import annotations

import sys
import contextlib
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path

_DI = Path(__file__).resolve().parent
for _jalur in (_DI, _DI.parent):
    if str(_jalur) not in sys.path:
        sys.path.insert(0, str(_jalur))

import catatan  # noqa: E402
import fitur  # noqa: E402
import jaringan  # noqa: E402
import metrik  # noqa: E402
import ringkas  # noqa: E402
import numpy as np  # noqa: E402

_FEN = [
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
    "8/8/8/8/8/8/8/K6k w - - 0 1",
    "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 4",
    "4k3/8/8/8/8/8/4P3/4K3 w - - 12 40",
]


def _siap(d: Path) -> tuple:
    """Bobot kecil determinis + idx (N,33) dari FEN + berkas `.knn` tersimpan di `d`."""
    w = jaringan.bangun(8, 3)
    w["bobot"] = 0.0
    idx = fitur.indeks_aktif(_FEN).astype(np.int32)
    berkas = Path(d) / "uji.knn"
    jaringan.simpan(str(berkas), w, cp_klip=400)
    return w, idx, str(berkas)


def uji_catatan_sha_shard() -> None:
    with tempfile.TemporaryDirectory() as d:
        f1 = Path(d) / "a.bin"
        isi = b"kestrel-mk1-uji-sha"
        f1.write_bytes(isi)
        assert catatan.sha256_berkas(f1) == hashlib.sha256(isi).hexdigest()
        sidik = catatan.sidik_shard([str(f1)])
        assert len(sidik) == 1 and sidik[0]["nama"] == "a.bin"
        assert sidik[0]["byte"] == len(isi)
        assert catatan.waktu_utc().endswith("Z")
        assert catatan.id_run("uji").startswith("run-")


def uji_catatan_run() -> None:
    with tempfile.TemporaryDirectory() as d:
        w, idx, berkas = _siap(Path(d))
        r = catatan.Run(d, konfigurasi={"hidden": 8, "epoch": 2},
                        shard=[berkas], label="uji")
        man = json.loads((r.dir / catatan.MANIFEST).read_text(encoding="utf-8"))
        assert man["status"] == "berjalan" and man["run"] == r.dir.name
        assert man["konfigurasi"]["hidden"] == 8 and man["shard"]
        assert man["commit"]
        met = metrik.semua(w, idx, np.zeros(idx.shape[0], np.float64), berkas)
        for e in (1, 2):
            r.epoch(e, 0.1 * e, 0.2 * e, "latih")
        baris = (r.dir / catatan.LOG).read_text(encoding="utf-8").splitlines()
        assert len(baris) == 2 and json.loads(baris[0])["epoch"] == 1
        assert json.loads(baris[0])["tahap"] == "latih"
        r.selesai(keluaran=berkas, metrik=met)
        man = json.loads((r.dir / catatan.MANIFEST).read_text(encoding="utf-8"))
        assert man["status"] == "selesai"
        assert man["keluaran"]["sha256"] == catatan.sha256_berkas(berkas)
        assert man["metrik"]["mae_cp"] >= 0.0 and man["epoch_dicatat"] == 2


def uji_catatan_gagal_dan_tabrakan() -> None:
    with tempfile.TemporaryDirectory() as d:
        a = catatan.Run._folder_baru(Path(d), "run-x")
        b = catatan.Run._folder_baru(Path(d), "run-x")
        assert a.name == "run-x" and b.name == "run-x-1"
        r = catatan.Run(d, konfigurasi={})
        r.epoch(1, 0.5, None, "latih")
        r.gagal("uji gagal")
        man = json.loads((r.dir / catatan.MANIFEST).read_text(encoding="utf-8"))
        assert man["status"] == "gagal" and man["galat"] == "uji gagal"


def uji_catatan_akar_default() -> None:
    lama = os.environ.get("KESTREL_HASIL")
    os.environ["KESTREL_HASIL"] = "/tmp/akar-uji"
    try:
        assert catatan.akar_default() == Path("/tmp/akar-uji")
    finally:
        if lama is None:
            os.environ.pop("KESTREL_HASIL", None)
        else:
            os.environ["KESTREL_HASIL"] = lama


def uji_metrik_bucket() -> None:
    cp = np.array([-600, -100, 0.0, 100, 600]) / jaringan.CP_UNIT
    assert metrik.bucket(cp).tolist() == [0, 1, 2, 3, 4]


def uji_metrik_semua() -> None:
    with tempfile.TemporaryDirectory() as d:
        w, idx, berkas = _siap(Path(d))
        target = jaringan.depan(w, idx).astype(np.float64)  # float master (s1=1)
        diri = metrik.semua(w, idx, target, berkas)
        for kunci in ("mae_cp", "rms_cp", "persetujuan", "akurasi_bucket",
                      "korelasi", "galat_int8_rerata_cp", "galat_int8_maks_cp"):
            assert kunci in diri
        assert 0.0 <= diri["persetujuan"] <= 1.0
        assert 0.0 <= diri["akurasi_bucket"] <= 1.0
        assert diri["mae_cp"] >= 0.0 and diri["galat_int8_maks_cp"] >= 0.0
        # target == prediksi float: galat int8 murni (kecil), korelasi tinggi.
        assert diri["mae_cp"] < 5.0 and diri["korelasi"] > 0.99
        # target diacak: korelasi jatuh jauh di bawah 1.
        acak = np.random.default_rng(1).permutation(target)
        assert metrik.semua(w, idx, acak, berkas)["korelasi"] < 0.99


def uji_metrik_bagi_dan_sha() -> None:
    """Split berbenih: reprodusibel, disjoint, menutup semua indeks."""
    latih1, valid1 = metrik.bagi_berbenih(100, 7)
    latih2, valid2 = metrik.bagi_berbenih(100, 7)
    assert np.array_equal(latih1, latih2) and np.array_equal(valid1, valid2)
    assert len(valid1) == 10 and len(latih1) == 90
    assert set(latih1.tolist()).isdisjoint(valid1.tolist())
    assert set(latih1.tolist()) | set(valid1.tolist()) == set(range(100))
    # alias teknis menunjuk implementasi yang sama persis.
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "x.bin"
        f.write_bytes(b"abc")
        harap = hashlib.sha256(b"abc").hexdigest()
        assert metrik.sha256_file(f) == harap == metrik.sha256_berkas(f)


def uji_catatan_rencana_keluaran() -> None:
    """Manifest menyebut berkas rencana sebelum latih/selesai dipanggil."""
    with tempfile.TemporaryDirectory() as d:
        r = catatan.Run(d, konfigurasi={"benih": 7})
        target = r.dir / "model.knn"
        r.rencanakan_keluaran(target)
        man = json.loads((r.dir / catatan.MANIFEST).read_text(encoding="utf-8"))
        assert man["status"] == "berjalan"
        assert man["keluaran_rencana"] == str(target)
        r.gagal("uji berhenti")


def _manifest_uji(akar: Path, nama: str, mae: float) -> None:
    (akar / nama).mkdir(parents=True, exist_ok=True)
    (akar / nama / catatan.MANIFEST).write_text(json.dumps({
        "run": nama, "waktu_mulai": "2026-12-14T00:00:00Z",
        "konfigurasi": {"hidden": 8, "epoch": 2}, "epoch_dicatat": 2,
        "commit": "abcdef1234567890", "status": "selesai",
        "keluaran": {"sha256": "0" * 64, "berkas": "/tmp/x.knn"},
        "metrik": {"posisi": 100, "mae_cp": mae, "akurasi_bucket": 0.5,
                   "korelasi": 0.9, "galat_int8_rerata_cp": 1.2},
    }), encoding="utf-8")


def uji_ringkas_indeks_tabel_delta() -> None:
    with tempfile.TemporaryDirectory() as d:
        akar = Path(d)
        _manifest_uji(akar, "run-20261214T000000Z", 100.0)
        _manifest_uji(akar, "run-20261215T000000Z", 120.0)
        daftar = ringkas.indeks(akar)
        assert len(daftar) == 2
        assert daftar[0]["run"] < daftar[1]["run"]
        baris = ringkas._baris(daftar[1])
        assert len(baris) == len(ringkas.JUDUL)
        assert baris[5] == "120.0" and baris[-1] == "selesai"
        _, x, y, de = [r for r in ringkas.delta(daftar[0], daftar[1])
                       if r[0] == "mae_cp"][0]
        assert x == 100.0 and y == 120.0 and abs(de - 20.0) < 1e-9
        keluaran = ringkas.cetak_delta(daftar[0], daftar[1])
        assert "mae_cp" in keluaran and "+20.000" in keluaran


def uji_ringkas_main() -> None:
    with tempfile.TemporaryDirectory() as d:
        akar = Path(d)
        _manifest_uji(akar, "run-20261214T000000Z", 100.0)
        _manifest_uji(akar, "run-20261215T000000Z", 120.0)
        teks = io.StringIO()
        with contextlib.redirect_stdout(teks):
            assert ringkas.main([str(akar)]) == 0
        assert "mae_cp" in teks.getvalue()
        j = io.StringIO()
        with contextlib.redirect_stdout(j):
            assert ringkas.main([str(akar), "--json"]) == 0
        muatan = json.loads(j.getvalue())
        assert len(muatan["run"]) == 2 and "delta" in muatan
        with tempfile.TemporaryDirectory() as kosong:
            assert ringkas.main([kosong]) == 1


def main() -> int:
    for uji in (
        uji_catatan_sha_shard, uji_catatan_run, uji_catatan_gagal_dan_tabrakan,
        uji_catatan_akar_default, uji_metrik_bucket, uji_metrik_semua,
        uji_metrik_bagi_dan_sha, uji_catatan_rencana_keluaran,
        uji_ringkas_indeks_tabel_delta, uji_ringkas_main,
    ):
        try:
            uji()
        except AssertionError as e:
            print(f"GAGAL {uji.__name__}: {e}")
            return 1
        print(f"ok   {uji.__name__}")
    print("SUKSES semua uji pemantauan lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())