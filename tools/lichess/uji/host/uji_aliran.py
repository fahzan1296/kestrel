#!/usr/bin/env python3
"""Uji integrasi aliran satu permainan (tanpa pytest, tanpa jaringan).

Menguji loop ``aliran.putar_permainan`` sesungguhnya: gim kita putih dari
satu ``gameFull`` + beberapa ``gameState``, engine di-fake lewat
``mesin_palsu``. Mengunci invarian yang mencegah bug asli di lapangan: event
duplikat/basi TIDAK mengirim langkah kedua (HTTP 400 "Not your turn" hanya
bisa lahir dari pelanggaran ini), ``moves`` kosong di tengah gim memakai
papan terakhir alih-alih me-reset ke posisi awal, dan kegagalan kirim tidak
meninggalkan klaim palsu. Guard thread ada di ``uji_guard.py``, unit
watermark di ``uji_watermark.py``.

Jalankan: ``python3 tools/lichess/uji/host/uji_aliran.py`` (0 lulus, 1 gagal).
"""

import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

import chess  # noqa: E402

import aliran as modul_aliran  # noqa: E402

from types import SimpleNamespace  # noqa: E402

from uji.sokongan import (  # noqa: E402
    _SesiPalsu, _bot_kosong, _game_full, _state,
    lepas_penangkap, mesin_palsu, pasang_penangkap,
)


def uci_pertama(moves: str) -> str:
    """UCI langkah legal pertama dari posisi startpos + ``moves``."""
    papan = chess.Board()
    for mentah in (moves or "").split():
        papan.push_uci(mentah)
    return list(papan.legal_moves)[0].uci()


def _jalankan(bot, events, make_move_palsu):
    """Alirkan putar_permainan dengan klien+engine palsu; pulihkan log."""
    bot.klien = SimpleNamespace(bots=SimpleNamespace(
        stream_game_state=lambda _gid: iter(events),
        make_move=make_move_palsu,
    ))
    jumlah_awal = len(_SesiPalsu.dibuat)

    def langkah_palsu(sesi, papan, *_args, **_kwargs):
        """Engine palsu: langkah legal pertama, bemalas tanpa alasan."""
        return list(papan.legal_moves)[0].uci(), 1, None

    penangkap = pasang_penangkap()
    try:
        with mesin_palsu(langkah_palsu):
            modul_aliran.putar_permainan(bot, "g1")
    finally:
        lepas_penangkap(penangkap)
    assert len(_SesiPalsu.dibuat) > jumlah_awal  # sesi benar-benar dibuat
    return penangkap.records


def uji_event_basi_dan_ganda_tak_kirim_dua_kali() -> None:
    """Duplikat/basi/moves-kosong tengah gim tidak memicu langkah kedua."""
    bot = _bot_kosong()
    dikirim: list[str] = []
    events = [
        _game_full(moves=""),   # kita putih, giliran kita (ply 0)
        _state(""),             # sama: basi (watermark)
        _state("a2a3"),         # kita sudah jalan: giliran hitam, bukan kita
        _state("a2a3"),         # duplikat persis: basi
        _state(None),           # moves None: papan terakhir, giliran hitam
        _state("a2a3 b8a6"),    # giliran kita lagi (ply 2)
    ]
    records = _jalankan(bot, events, lambda _gid, uci: dikirim.append(uci))
    # dua giliran kita, masing-masing sekali — UCI boleh identik (ply beda)
    assert dikirim == [uci_pertama(""), uci_pertama("a2a3 b8a6")]
    assert any("basi" in r.getMessage() for r in records)
    # pemilik thread melepas guard, penanda, sesi di finally
    assert bot.permainan_aktif == set() and "g1" not in bot.penanda_air
    assert _SesiPalsu.dibuat[-1].tutup_jumlah == 1


def uji_moves_none_memakai_papan_terakhir() -> None:
    """Moves None/"" di tengah gim memakai papan terakhir, bukan posisi awal."""
    bot = _bot_kosong()
    dikirim: list[str] = []
    events = [
        _game_full(moves="a2a3 b8a6"),  # ply 2, giliran kita
        _state(None),                   # moves None: pakai papan terakhir
        _state(""),                     # moves kosong: sama
    ]
    records = _jalankan(bot, events, lambda _gid, uci: dikirim.append(uci))
    assert dikirim == [uci_pertama("a2a3 b8a6")]  # hanya satu kirim untuk ply 2
    # kegagalan memakai posisi awal akan me-reset papan dan kirim ganda lahir
    assert any("moves kosong" in r.getMessage() for r in records)
    assert bot.penanda_air.watermark("g1") == -1  # dibersihkan pemilik


def uji_kirim_gagal_tidak_meninggalkan_klaim() -> None:
    """Kirim selalu gagal: semua ulang dicoba, tanpa klaim palsu."""
    bot = _bot_kosong()
    dikirim: list[str] = []

    def make_move_palsu(_gid, uci):
        """Setiap kirim melempar, meniru jaringan mati."""
        dikirim.append(uci)
        raise RuntimeError("jaringan")

    jeda_lama = (modul_aliran.JEDA_ULANG_AWAL_DETIK, modul_aliran.JEDA_ULANG_MAKS_DETIK)
    modul_aliran.JEDA_ULANG_AWAL_DETIK = 0.001  # uji tak menunggu jeda nyata
    modul_aliran.JEDA_ULANG_MAKS_DETIK = 0.002
    try:
        records = _jalankan(bot, [_game_full(moves="")], make_move_palsu)
    finally:
        modul_aliran.JEDA_ULANG_AWAL_DETIK, modul_aliran.JEDA_ULANG_MAKS_DETIK = jeda_lama
    # ulang terbatas habis: kirim pertama + MAKS_ULANG_KIRIM ulang, UCI sama
    assert dikirim == [uci_pertama("")] * (modul_aliran.MAKS_ULANG_KIRIM + 1)
    assert any("gagal langkah" in r.getMessage() for r in records)
    # klaim tidak tercatat: giliran sama masih boleh dicoba bila event valid
    assert bot.penanda_air.watermark("g1") == -1
    assert bot.permainan_aktif == set()  # guard tetap dilepas pemilik


def uji_kirim_gagal_diulang_sampai_berhasil() -> None:
    """Kirim gagal sesaat (mis. 429) diulang di ply sama sampai berhasil."""
    bot = _bot_kosong()
    percobaan: list[str] = []

    def make_move_palsu(_gid, uci):
        """Gagal dua kali (seperti 429), ketiga berhasil."""
        percobaan.append(uci)
        if len(percobaan) < 3:
            raise RuntimeError("429 terlalu banyak permintaan")

    jeda_lama = (modul_aliran.JEDA_ULANG_AWAL_DETIK, modul_aliran.JEDA_ULANG_MAKS_DETIK)
    modul_aliran.JEDA_ULANG_AWAL_DETIK = 0.001  # uji tak menunggu jeda nyata
    modul_aliran.JEDA_ULANG_MAKS_DETIK = 0.002
    try:
        records = _jalankan(bot, [_game_full(moves="")], make_move_palsu)
    finally:
        modul_aliran.JEDA_ULANG_AWAL_DETIK, modul_aliran.JEDA_ULANG_MAKS_DETIK = jeda_lama
    # tiga percobaan, semua UCI sama: ply gagal tak ditinggalkan ke event berikut
    assert percobaan == [uci_pertama("")] * 3
    assert sum("gagal langkah" in r.getMessage() and "percobaan 1/" in r.getMessage()
               for r in records) == 1
    assert sum("gagal langkah" in r.getMessage() and "percobaan 2/" in r.getMessage()
               for r in records) == 1
    assert bot.penanda_air.watermark("g1") == -1  # pemilik melepas penanda


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_event_basi_dan_ganda_tak_kirim_dua_kali,
        uji_moves_none_memakai_papan_terakhir,
        uji_kirim_gagal_tidak_meninggalkan_klaim,
        uji_kirim_gagal_diulang_sampai_berhasil,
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