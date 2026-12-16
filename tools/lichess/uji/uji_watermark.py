#!/usr/bin/env python3
"""Uji standalone watermark/dedup bot Lichess (tanpa pytest, tanpa jaringan).

Fokus uji: event basi tidak memicu langkah/cari, dua event untuk giliran
yang sama tidak mengirim dua ``make_move``, field ``moves`` kosong memakai
papan terakhir, dan ``gameFinish`` saat thread gim hidup tidak menghilangkan
gim itu dari guard sehingga rekonsiliasi tidak membuat thread kedua.

Jalankan: ``python3 tools/lichess/uji/uji_watermark.py`` (0 lulus, 1 gagal).
"""

import logging
import os
import sys
from types import SimpleNamespace

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)

import chess  # noqa: E402

import aliran  # noqa: E402
import bot as modul_bot  # noqa: E402
import kebijakan  # noqa: E402
import mesin  # noqa: E402


class _SesiPalsu:
    """Sesi mesin palsu: catat pembuatan + jumlah tutup."""

    dibuat: list = []

    def __init__(self, *args) -> None:
        self.tutup_jumlah = 0
        _SesiPalsu.dibuat.append(self)

    def tutup(self) -> None:
        self.tutup_jumlah += 1


class _UtasPalsu:
    """Thread palsu berstatus hidup terkontrol, untuk uji guard."""

    def __init__(self, hidup: bool) -> None:
        self._hidup = hidup

    def is_alive(self) -> bool:
        return self._hidup

    def start(self) -> None:
        pass  # tak pernah benar-benar jalan; status diatur uji


class _PenangkapLog(logging.Handler):
    """Handler log in-memory untuk menegaskan level catatan basi."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def _bot_kosong():
    """BotLichess tanpa __init__ (pola uji_bot.py) + keadaan guard segar."""
    bot = object.__new__(modul_bot.BotLichess)
    bot.username = "kita"
    bot.argumen = SimpleNamespace(mesin="mesin-palsu", kedalaman=2)
    bot.model = None
    bot.pelacak_seek = kebijakan.PelacakSeek()
    bot.klien = SimpleNamespace()
    bot._pastikan_keadaan()
    return bot


def _keadaan(**ubah) -> dict:
    """State Lichess started baku (jam 300s+3), kunci dapat diubah uji."""
    keadaan = {
        "status": "started", "moves": "",
        "wtime": 300000, "btime": 300000, "winc": 3000, "binc": 3000,
    }
    keadaan.update(ubah)
    return keadaan


def _game_full(moves: str = "") -> dict:
    """Event gameFull: kita putih melawan bot lawan, posisi awal baku."""
    return {
        "type": "gameFull", "initialFen": "startpos",
        "white": {"id": "kita"}, "black": {"id": "lawan"},
        "state": _keadaan(moves=moves),
    }


def _state(moves) -> dict:
    """Event gameState started dengan daftar moves UCI string/None."""
    return {"type": "gameState", **_keadaan(moves=moves)}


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


def uji_aliran_event_basi_dan_ganda_tak_kirim_dua_kali() -> None:
    """Integrasi putar_permainan: basi/ganda/fallback tak mengirim langkah."""
    gid = "gimUji1"
    terkirim: list[tuple[str, str]] = []
    fens_cari: list[str] = []
    # Urutan event meniru kegagalan VM: duplikat, moves hilang, lalu basi lama
    events = [
        _game_full(""),  # ply0 giliran kita -> kirim 1
        _state("e2e4"),  # ply1 giliran lawan -> simpan papan saja
        _state("e2e4"),  # duplikat persis -> basi
        _state("e2e4 d7d5"),  # ply2 giliran kita -> kirim 2
        _state("e2e4 d7d5"),  # duplikat giliran sama -> tak kirim lagi
        _state(None),  # moves hilang -> papan terakhir, sudah terkirim
        _state(""),  # moves kosong -> sama, tak cari ulang
        _state("e2e4 d7d5 g1f3"),  # ply3 lawan -> simpan saja
        _state("e2e4 d7d5"),  # basi lama sesudah maju -> lewati
        _state("e2e4 d7d5 g1f3 b8c6"),  # ply4 kita -> kirim 3
        {"type": "gameState", **_keadaan(status="finished", moves="e2e4 d7d5 g1f3 b8c6")},
    ]
    bot = _bot_kosong()
    bot.klien = SimpleNamespace(bots=SimpleNamespace(
        stream_game_state=lambda _gid: iter(events),
        make_move=lambda _gid, uci: terkirim.append((_gid, uci)),
    ))
    bot.permainan_aktif.add(gid)

    def langkah_palsu(_sesi, papan, _soft, _hard, _dalam):
        fens_cari.append(papan.fen())
        return (next(iter(papan.legal_moves)).uci(), 2, None)

    penangkap = _PenangkapLog()
    log = logging.getLogger("bot-lichess")
    level_lama = log.level
    log.setLevel(logging.DEBUG)
    log.addHandler(penangkap)
    sesi_lama, langkah_lama = mesin.MesinPersisten, mesin.langkah_dari_sesi
    _SesiPalsu.dibuat = []
    mesin.MesinPersisten, mesin.langkah_dari_sesi = _SesiPalsu, langkah_palsu
    try:
        bot.putar_permainan(gid)
    finally:
        mesin.MesinPersisten, mesin.langkah_dari_sesi = sesi_lama, langkah_lama
        log.removeHandler(penangkap)
        log.setLevel(level_lama)
    # tepat 3 langkah: awal, ply2, ply4 — tak ada make_move ganda
    assert len(terkirim) == 3 and [g for g, _u in terkirim] == [gid] * 3
    # mesin hanya dicari untuk 3 state sah itu, dengan papan yang benar
    harap = [
        chess.STARTING_FEN,
        mesin.papan_dari("startpos", ["e2e4", "d7d5"]).fen(),
        mesin.papan_dari("startpos", ["e2e4", "d7d5", "g1f3", "b8c6"]).fen(),
    ]
    assert fens_cari == harap, fens_cari
    assert _SesiPalsu.dibuat[-1].tutup_jumlah == 1
    # cleanup pemilik thread melepas guard + penanda sesudah aliran selesai
    assert gid not in bot.permainan_aktif and gid not in bot.penanda_air
    # catatan basi/fallback wajib DEBUG, dan tak pernah naik ke INFO
    debug = [r.getMessage() for r in penangkap.records if r.levelno == logging.DEBUG]
    assert any("event basi" in pesan for pesan in debug)
    assert any("moves kosong" in pesan for pesan in debug)
    assert not any(
        "event basi" in r.getMessage() or "moves kosong" in r.getMessage()
        for r in penangkap.records if r.levelno >= logging.INFO
    )


def uji_gamefinish_thread_hidup_tak_hilang_dari_guard() -> None:
    """gameFinish: thread hidup -> pending-cleanup; thread mati -> lepas."""
    bot = _bot_kosong()
    utas_hidup = _UtasPalsu(True)
    bot.permainan_aktif.add("g1")
    bot.thread_permainan["g1"] = utas_hidup
    assert bot.penanda_air.klaim_kirim("g1", 0, "e2e4")
    bot.tangani_game_finish("g1")
    # guard tidak hilang selagi thread pemilik masih hidup
    assert "g1" in bot.permainan_aktif and "g1" in bot.thread_permainan
    assert "g1" in bot.pending_cleanup and "g1" in bot.penanda_air
    # pemilik thread yang membersihkan di finally miliknya
    bot._bersihkan_permainan("g1")
    assert "g1" not in bot.permainan_aktif and "g1" not in bot.thread_permainan
    assert "g1" not in bot.pending_cleanup and "g1" not in bot.penanda_air
    # thread sudah mati: gameFinish boleh melepas guard seketika
    bot.permainan_aktif.add("g2")
    bot.thread_permainan["g2"] = _UtasPalsu(False)
    bot.tangani_game_finish("g2")
    assert "g2" not in bot.permainan_aktif and "g2" not in bot.thread_permainan
    assert "g2" not in bot.pending_cleanup
    # gim tak dikenal / id kosong tetap aman (jalankan tak boleh mati)
    bot.tangani_game_finish("takada")
    bot.tangani_game_finish("")


def uji_mulai_dan_rekonsiliasi_tak_buat_thread_kedua() -> None:
    """mulai_permainan kedua + rekonsiliasi gim hidup tidak membuat thread."""
    bot = _bot_kosong()
    dimulai: list[str] = []
    # rekaman pengganti putar: thread asli tetap berjalan via mulai_permainan
    bot.putar_permainan = lambda gid: dimulai.append(gid)
    assert bot.mulai_permainan("g9") is True
    bot.thread_permainan["g9"].join(2)
    assert bot.mulai_permainan("g9") is False  # guard g9 masih tercatat
    assert bot.mulai_permainan("g10") is True
    bot.thread_permainan["g10"].join(2)
    assert dimulai == ["g9", "g10"]
    # rekonsiliasi: g1 sudah punya thread palsu hidup, g2 baru dari API
    bot2 = _bot_kosong()
    dimulai2: list[str] = []
    bot2.putar_permainan = lambda gid: dimulai2.append(gid)
    utas_lama = _UtasPalsu(True)
    bot2.permainan_aktif.add("g1")
    bot2.thread_permainan["g1"] = utas_lama
    respons = SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"nowPlaying": [{"gameId": "g1"}, {"gameId": "g2"}]},
    )
    bot2.klien = SimpleNamespace(
        session=SimpleNamespace(get=lambda _url, timeout=15: respons)
    )
    bot2.rekonsiliasi()
    utas_baru = bot2.thread_permainan.get("g2")
    assert utas_baru is not None and utas_baru is not utas_lama
    utas_baru.join(2)
    assert bot2.thread_permainan["g1"] is utas_lama  # tak diganti thread kedua
    assert dimulai2 == ["g2"]  # g1 tidak pernah dimulai ulang
    bot2.rekonsiliasi()  # panggilan berikut: semua sudah di guard
    assert dimulai2 == ["g2"]


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_penanda_watermark_dan_klaim,
        uji_urai_dan_fallback_papan_terakhir,
        uji_aliran_event_basi_dan_ganda_tak_kirim_dua_kali,
        uji_gamefinish_thread_hidup_tak_hilang_dari_guard,
        uji_mulai_dan_rekonsiliasi_tak_buat_thread_kedua,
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
