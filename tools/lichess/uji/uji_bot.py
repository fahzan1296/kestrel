#!/usr/bin/env python3
"""Uji standalone bot Lichess (tanpa pytest, tanpa jaringan).

Jalankan: ``python3 tools/lichess/uji/uji_bot.py`` — mengembalikan 0 bila
lulus, 1 bila gagal. Mencakup pemuatan token, matriks kebijakan
terima/tolak, parsing keluaran mesin, dan konstruksi papan.
"""

import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)

import chess  # noqa: E402

import klien  # noqa: E402
import kebijakan  # noqa: E402
import mesin  # noqa: E402


def tantangan_contoh(**ubah) -> dict:
    """Bangun payload tantangan baku, lalu terapkan perubahan kunci."""
    dasar = {
        "id": "uji123",
        "direction": "in",
        "rated": True,
        "speed": "blitz",
        "variant": {"key": "standard"},
        "timeControl": {"type": "clock", "limit": 300, "increment": 3},
        "challenger": {"id": "lawan", "username": "lawan", "title": "BOT"},
    }
    dasar.update(ubah)
    return dasar


def uji_token_dari_lingkungan() -> None:
    """Token dari variabel lingkungan menang atas berkas .env."""
    lama = os.environ.get("LICHESS_TOKEN")
    os.environ["LICHESS_TOKEN"] = "token-uji-lokal"
    try:
        assert klien.baca_token_bebas() == "token-uji-lokal"
    finally:
        if lama is None:
            os.environ.pop("LICHESS_TOKEN", None)
        else:
            os.environ["LICHESS_TOKEN"] = lama


def uji_kebijakan_hanya_bot() -> None:
    """Manusia ditolak onlyBot; bot baku diterima bersih."""
    konfig = kebijakan.KonfigurasiKebijakan()
    manusia = tantangan_contoh(
        challenger={"id": "manusia", "username": "manusia", "title": ""}
    )
    terima, alasan = kebijakan.keputusan(manusia, konfig)
    assert not terima and alasan == "onlyBot", (terima, alasan)

    terima, alasan = kebijakan.keputusan(tantangan_contoh(), konfig)
    assert terima and alasan == "", (terima, alasan)


def uji_kebijakan_varian_dan_laju() -> None:
    """Varian asing → variant; ultraBullet → tooFast; korespondensi → tooSlow."""
    konfig = kebijakan.KonfigurasiKebijakan()
    kasus = [
        (tantangan_contoh(variant={"key": "atomic"}), "variant"),
        (tantangan_contoh(speed="ultraBullet"), "tooFast"),
        (
            tantangan_contoh(
                speed="correspondence",
                timeControl={"type": "correspondence", "daysPerTurn": 2},
            ),
            "tooSlow",
        ),
    ]
    for payload, alasan_harap in kasus:
        terima, alasan = kebijakan.keputusan(payload, konfig)
        assert not terima and alasan == alasan_harap, (payload, alasan)


def uji_kebijakan_rating_dan_batas_jam() -> None:
    """Rating tak diinginkan → rated; jam di luar batas → timeControl."""
    tolak_rating = kebijakan.KonfigurasiKebijakan(terima_rated=False)
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), tolak_rating)
    assert not terima and alasan == "rated", (terima, alasan)

    batas = kebijakan.KonfigurasiKebijakan(jam_maksimum_dtk=180)
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), batas)
    assert not terima and alasan == "timeControl", (terima, alasan)


def uji_kebijakan_sibuk() -> None:
    """Permainan aktif membuat semua tantangan ditunda (later)."""
    konfig = kebijakan.KonfigurasiKebijakan()
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), konfig, sibuk=True)
    assert not terima and alasan == "later", (terima, alasan)


def uji_parse_langkah() -> None:
    """Baris langkah-terbaik diparsing; penanda terminal menjadi None."""
    contoh = "langkah: 0x.. \nskor cp (berjalan): 35\nlangkah-terbaik: e2e4\nfen-hasil: x\n"
    assert mesin.parse_langkah_terbaik(contoh) == "e2e4"
    assert mesin.parse_langkah_terbaik("langkah-terbaik: (tak-ada)\nfen-hasil: x") is None
    assert mesin.parse_langkah_terbaik("tanpa baris langkah") is None


def uji_papan_dari_fen_dan_langkah() -> None:
    """Papan dibangun dari startpos + UCI; cadangan mate adalah None."""
    papan = mesin.papan_dari(None, ["e2e4", "e7e5", "g1f3"])
    assert papan.turn == chess.BLACK
    assert papan.is_legal(chess.Move.from_uci("b8c6"))

    papan_awal = mesin.papan_dari("startpos", [])
    assert papan_awal.turn == chess.WHITE
    assert len(list(papan_awal.legal_moves)) == 20

    mate = mesin.papan_dari(
        "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", []
    )
    assert mate.is_checkmate()
    assert mesin.langkah_cadangan(mate) is None


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_token_dari_lingkungan,
        uji_kebijakan_hanya_bot,
        uji_kebijakan_varian_dan_laju,
        uji_kebijakan_rating_dan_batas_jam,
        uji_kebijakan_sibuk,
        uji_parse_langkah,
        uji_papan_dari_fen_dan_langkah,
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
    sys.exit(main())
