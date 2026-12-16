#!/usr/bin/env python3
"""Uji guard thread per gim (tanpa pytest, tanpa jaringan).

Menegakkan kontrak lifecycle guard di ``bot.py``: gameFinish tidak merebut
guard dari thread yang masih hidup (pending-cleanup, bukan pelepasan),
pelepasan guard memakai watermark gim, serta ``mulai_permainan()`` berpasang
atomik sehingga rekonsiliasi tak pernah memunculkan thread kedua untuk satu
gim. Aliran handshake/watermark ada di ``uji_aliran.py``.

Jalankan: ``python3 tools/lichess/uji/host/uji_guard.py`` (0 lulus, 1 gagal).
"""

import os
import sys
import time

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

from types import SimpleNamespace  # noqa: E402

from uji.sokongan import _UtasPalsu, _bot_kosong  # noqa: E402


def uji_gamefinish_hidup_pending_then_lepas() -> None:
    """gameFinish saat thread hidup: guard menunggu, pemilik yang lepas."""
    bot = _bot_kosong()
    bot.permainan_aktif.add("g1")
    bot.thread_permainan["g1"] = _UtasPalsu(hidup=True)
    bot.penanda_air.adalah_baru_dan_tandai("g1", 4)
    bot.tangani_game_finish("g1")
    assert "g1" in bot.permainan_aktif and "g1" in bot.thread_permainan
    assert "g1" in bot.pending_cleanup and "g1" in bot.penanda_air
    # pemilik thread melepas di finally: guard, pending, dan watermark pergi
    bot._bersihkan_permainan("g1")
    assert "g1" not in bot.permainan_aktif and "g1" not in bot.thread_permainan
    assert "g1" not in bot.pending_cleanup and "g1" not in bot.penanda_air


def uji_gamefinish_thread_mati_pepas_guard() -> None:
    """Thread mati: gameFinish langsung lepas guard + watermark gim."""
    bot = _bot_kosong()
    bot.permainan_aktif.add("g1")
    bot.thread_permainan["g1"] = _UtasPalsu(hidup=False)
    bot.penanda_air.adalah_baru_dan_tandai("g1", 2)
    bot.tangani_game_finish("g1")
    assert "g1" not in bot.permainan_aktif and "g1" not in bot.thread_permainan
    assert "g1" not in bot.pending_cleanup
    assert "g1" not in bot.penanda_air


def uji_mulai_permainan_tak_buat_thread_kedua() -> None:
    """mulai_permainan menolak gim yang guard-nya masih aktif."""
    bot = _bot_kosong()
    utas_awal = _UtasPalsu(hidup=True)
    bot.permainan_aktif.add("g1")
    bot.thread_permainan["g1"] = utas_awal
    assert bot.mulai_permainan("g1") is False
    assert bot.thread_permainan["g1"] is utas_awal


def uji_rekonsiliasi_ambil_alih_dan_hormati_guard() -> None:
    """Rekonsiliasi memakai guard atomik: g1 hidup, g2 baru ambil alih."""
    bot = _bot_kosong()
    utas_awal = _UtasPalsu(hidup=True)
    bot.permainan_aktif.add("g1")
    bot.thread_permainan["g1"] = utas_awal
    # loop thread palsu no-op; guard mulai_permainan yang diuji
    bot.putar_permainan = lambda _gid: None
    bot.klien = SimpleNamespace(session=SimpleNamespace(get=lambda *_a, **_k: SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"nowPlaying": [{"gameId": "g1"}, {"gameId": "g2"}]},
    )))
    bot.rekonsiliasi()
    assert bot.thread_permainan["g1"] is utas_awal  # g1 tak dilipat ganda
    assert "g2" in bot.permainan_aktif  # g2 benar-benar ambil alih
    assert bot.thread_permainan["g2"] not in ("", None)


def uji_rekonsiliasi_cooldown_gim_mati_cepat() -> None:
    """Thread mati-cepat: adopsi ditahan cooldown; jeda minimum cegah storm."""
    bot = _bot_kosong()
    bot.putar_permainan = lambda _gid: None
    panggilan_api = {"n": 0}

    def get_palsu(*_a, **_k):
        """Pengganti sesi.get: hitung panggilan, laporkan gim gX bermain."""
        panggilan_api["n"] += 1
        return SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"nowPlaying": [{"gameId": "gX"}]},
        )

    bot.klien = SimpleNamespace(session=SimpleNamespace(get=get_palsu))
    # gim mati-cepat barusan: mulai_pada kini → cooldown adopsi terpasang
    bot.mulai_pada["gX"] = time.monotonic()
    bot._bersihkan_permainan("gX")
    assert bot.gagal_cepat["gX"] == 1
    assert bot.diabaikan_sampai["gX"] > time.monotonic()
    bot.rekonsiliasi()
    assert "gX" not in bot.permainan_aktif  # cooldown: tak diadopsi ulang
    assert panggilan_api["n"] == 1
    # jeda minimum rekonsiliasi: panggilan kedua tak menyentuh API sama sekali
    bot.rekonsiliasi()
    assert panggilan_api["n"] == 1
    # cooldown selesai + jeda lampau: gim sama boleh diadopsi lagi
    bot.diabaikan_sampai["gX"] = 0.0
    bot.rekonsiliasi_terakhir = 0.0
    bot.rekonsiliasi()
    assert "gX" in bot.permainan_aktif


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_gamefinish_hidup_pending_then_lepas,
        uji_gamefinish_thread_mati_pepas_guard,
        uji_mulai_permainan_tak_buat_thread_kedua,
        uji_rekonsiliasi_ambil_alih_dan_hormati_guard,
        uji_rekonsiliasi_cooldown_gim_mati_cepat,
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