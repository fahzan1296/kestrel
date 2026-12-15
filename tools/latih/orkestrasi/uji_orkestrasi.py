"""Kestrel — uji orkestrasi shard (kedalaman tetap, sidik, determinisme).

Berkas uji standalone: jalankan ``python3 uji_orkestrasi.py`` tanpa pytest;
setiap fungsi ``uji_*`` melempar AssertionError bila melanggar, dan
``main()`` mengembalikan 0 (lulus) / 1 (gagal). Mesin sungguhan tak dipakai:
``penjalan`` palsu menulis bytes deterministik per perintah.
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

_DI = Path(__file__).resolve().parent
if str(_DI) not in sys.path:
    sys.path.insert(0, str(_DI))

import shard  # noqa: E402


def uji_kedalaman_tetap_12() -> None:
    """Kedalaman data adalah konstanta 12, bukan argumen pemanggil."""
    assert shard.KEDALAMAN == 12
    cmd = shard.perintah_selfplay("build/mesin-host", "s.dat", 2, 42, 8)
    assert cmd == ["build/mesin-host", "selfplay", "s.dat", "2", "12", "42", "8"]


def _penjalan_palsu(tercatat: list[list[str]]):
    """Penjalan deterministik: isi berkas dari perintah tanpa jalur berkas.

    Jalur tujuan sengaja dibuang agar isi tetap identik lintas folder uji.
    """
    def jalan(cmd: list[str]) -> None:
        tercatat.append(list(cmd))
        Path(cmd[2]).write_bytes(("\n".join(cmd[:2] + cmd[3:])).encode("utf-8"))
    return jalan


def uji_buat_shard_dan_indeks() -> None:
    """Shard dibuat urut berbenih tetap; indeks memuat SHA-256 yang benar."""
    with tempfile.TemporaryDirectory() as d:
        tercatat: list[list[str]] = []
        paths = shard.buat_shard(d, 2, 2, 42, penjalan=_penjalan_palsu(tercatat))
        assert [p.name for p in paths] == ["shard-0.dat", "shard-1.dat"]
        # Benih shard kedua berjarak LANGKAH_BENIH dari yang pertama.
        assert tercatat[0][5] == "42"
        assert tercatat[1][5] == str(42 + shard.LANGKAH_BENIH)
        assert all(c[4] == "12" for c in tercatat)
        indeks = shard.tulis_indeks(d, paths)
        muatan = json.loads(indeks.read_text(encoding="utf-8"))
        assert muatan["kedalaman"] == 12 and len(muatan["shard"]) == 2
        for entri, p in zip(muatan["shard"], paths):
            isi = p.read_bytes()
            assert entri["sha256"] == hashlib.sha256(isi).hexdigest()
            assert entri["byte"] == len(isi)
            assert shard.sidik_sha_lokal(isi) == entri["sha256"]


def uji_deterministik_sidik() -> None:
    """Perintah sama menghasilkan bytes + sidik sama pada run kedua."""
    with tempfile.TemporaryDirectory() as d:
        a = shard.buat_shard(Path(d) / "a", 1, 1, 7,
                             penjalan=_penjalan_palsu([]))
        b = shard.buat_shard(Path(d) / "b", 1, 1, 7,
                             penjalan=_penjalan_palsu([]))
        assert a[0].read_bytes() == b[0].read_bytes()
        assert shard.sidik(a) == shard.sidik(b)


def main() -> int:
    for uji in (uji_kedalaman_tetap_12, uji_buat_shard_dan_indeks,
                uji_deterministik_sidik):
        try:
            uji()
        except AssertionError as e:
            print(f"GAGAL {uji.__name__}: {e}")
            return 1
        print(f"ok   {uji.__name__}")
    print("SUKSES semua uji orkestrasi lulus")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
