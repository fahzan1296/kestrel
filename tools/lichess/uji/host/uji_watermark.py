#!/usr/bin/env python3
"""Uji unit PenandaAir + pemetaan event (tanpa pytest, tanpa jaringan).

Fokus uji (murni, tanpa bot): watermark monoton menolak event basi,
klaim kirim atomic per ply, ``urai_moves`` menangani bentuk moves yang
berbeda, dan ``selesaikan_papan`` memakai papan terakhir saat moves
kosong/None alih-alih me-reset ke posisi awal. Uji integrasi guard/thread
dan aliran penuh ada di ``uji_guard.py``.

Jalankan: ``python3 tools/lichess/uji/host/uji_watermark.py`` (0 lulus, 1 gagal).
"""

import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

import chess  # noqa: E402

import aliran  # noqa: E402


def uji_penanda_watermark_dan_klaim() -> None:
    """Watermark monoton: duplikat/basi ditolak; klaim kirim atomic per ply."""
    penanda = aliran.PenandaAir()
    assert penanda.watermark("g") == -1 and penanda.info("g") is None
    assert penanda.adalah_baru_dan_tandai("g", 0)
    assert not penanda.adalah_baru_dan_tandai("g", 0)  # duplikat persis
    assert penanda.adalah_baru_dan_tandai("g", 2)
    assert not penanda.adalah_baru_dan_tandai("g", 1)  # basi: mundur
    assert penanda.info("g") == (None, 2)
    # klaim pertama lolos; klaim kedua ply sama (uci apa pun) ditolak
    assert not penanda.sudah_terkirim("g", 2)
    assert penanda.klaim_kirim("g", 2, "d2d4")
    assert penanda.sudah_terkirim("g", 2) and penanda.sudah_terkirim("g", 1)
    assert not penanda.klaim_kirim("g", 2, "c2c3")  # ply sama, UCI beda
    assert not penanda.klaim_kirim("g", 1, "d2d4")  # ply lama
    assert penanda.info("g") == ("d2d4", 2)
    # UCI sama untuk ply baru adalah langkah sah yang berbeda
    assert penanda.klaim_kirim("g", 4, "d2d4")
    assert penanda.sudah_terkirim("g", 4) and not penanda.sudah_terkirim("g", 5)
    penanda.hapus("g")
    assert "g" not in penanda and penanda.watermark("g") == -1


def uji_urai_dan_fallback_papan_terakhir() -> None:
    """moves None/kosong memakai papan terakhir, bukan reset posisi awal."""
    assert aliran.urai_moves(None) is None
    assert aliran.urai_moves("") is None
    assert aliran.urai_moves("  ") is None
    assert aliran.urai_moves([]) is None
    assert aliran.urai_moves("e2e4 d7d5") == ["e2e4", "d7d5"]
    penanda = aliran.PenandaAir()
    papan, jumlah = aliran.selesaikan_papan(penanda, "g", "startpos", "e2e4 d7d5")
    assert jumlah == 2
    fen_terakhir = papan.fen()
    assert fen_terakhir != chess.STARTING_FEN
    # kedua bentuk moves kosong harus mengembalikan papan yang sama persis
    for mentah in (None, ""):
        cadangan, jumlah_cad = aliran.selesaikan_papan(penanda, "g", "startpos", mentah)
        assert jumlah_cad == 2 and cadangan.fen() == fen_terakhir
    # mengubah papan kembalian tidak merusak papan tersimpan (salinan)
    cadangan.push_uci("g1f3")
    assert penanda.papan_terakhir("g").fen() == fen_terakhir
    # event lama sesudah maju tetap basi walau moves-nya valid
    assert aliran.selesaikan_papan(penanda, "g", "startpos", "e2e4") is None
    assert penanda.info("g") == (None, 2)


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_penanda_watermark_dan_klaim,
        uji_urai_dan_fallback_papan_terakhir,
    ]
    gagal = 0
    for fungsi in uji:
        try:
            fungsi()
            print(f"LULUS {fungsi.__name__}")
        except AssertionError as galat:
            gagal += 1
            print(f"GAGAL {fungsi.__name__}: {galat}")
    print(f"ringkas: {len(uji) - gagal}/{len(uji)} lulus")
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())