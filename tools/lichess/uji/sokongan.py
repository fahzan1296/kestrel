#!/usr/bin/env python3
"""Fixture bersama untuk uji bot Lichess (tanpa pytest, tanpa jaringan).

Menyediakan objek palsu yang dipakai beberapa berkas uji: sesi mesin,
thread berstatus terkontrol, penangkap log, bot tanpa ``__init__``, dan
pembangkit event Lichess (``gameFull``/``gameState``). Berkas uji lain
di folder ini mengimpornya langsung; tidak ada kode produksi di sini.
"""

import logging
from contextlib import contextmanager
from types import SimpleNamespace

import bot as modul_bot  # noqa: E402
import kebijakan  # noqa: E402
import mesin  # noqa: E402


@contextmanager
def mesin_palsu(langkah_palsu):
    """Patch MesinPersisten + langkah_dari_sesi selama blok with."""
    sesi_lama, langkah_lama = mesin.MesinPersisten, mesin.langkah_dari_sesi
    mesin.MesinPersisten = _SesiPalsu
    mesin.langkah_dari_sesi = langkah_palsu
    try:
        yield
    finally:
        mesin.MesinPersisten, mesin.langkah_dari_sesi = sesi_lama, langkah_lama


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
    """Handler log in-memory untuk menegakkan level catatan basi."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def pasang_penangkap() -> _PenangkapLog:
    """Pasang penangkap log pada logger bot; tetap ada sesudah blok."""
    penangkap = _PenangkapLog()
    pencatat = logging.getLogger("bot-lichess")
    pencatat.addHandler(penangkap)
    pencatat.setLevel(logging.DEBUG)  # DEBUG tak lolos bila level WARNING
    return penangkap


def lepas_penangkap(penangkap: _PenangkapLog) -> None:
    """Lepas penangkap log yang dipasang ``pasang_penangkap``."""
    logging.getLogger("bot-lichess").removeHandler(penangkap)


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


