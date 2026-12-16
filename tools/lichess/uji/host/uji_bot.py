#!/usr/bin/env python3
"""Uji standalone bot Lichess: host token/kebijakan/seek (tanpa pytest).

Fokus berkas ini lapisan host: pemuatan token, matriks kebijakan
terima/tolak tantangan, dan perilaku seek sekali lewat pelacak seek.
Uji parsing keluaran mesin, papan, dan batas waktu ada di
``uji_mesin_host.py``; aliran gim di ``uji_aliran.py``/``uji_guard.py``.

Jalankan: ``python3 tools/lichess/uji/host/uji_bot.py`` — 0 bila lulus,
1 bila gagal.
"""

import os
import sys
from types import SimpleNamespace

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

import bot as modul_bot  # noqa: E402

import klien  # noqa: E402
import kebijakan  # noqa: E402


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


def uji_pelacak_seek_backoff_dan_blacklist() -> None:
    """Backoff naik terkap, interval global, blacklist lalu segar lagi."""
    pelacak = kebijakan.PelacakSeek(jeda_dasar_dtk=100, jeda_maksimum_dtk=250,
        ambang_blacklist=3, durasi_blacklist_dtk=1000, interval_global_dtk=10)
    assert [kebijakan.jeda_backoff(n, 100, 250) for n in (0, 1, 2, 3, 9)] == [0, 100, 200, 250, 250]
    assert pelacak.pilih(["Kita", "BotA"], 0, "kita") == "bota"
    assert pelacak.catat_seek("BotA", 0) and not pelacak.boleh("botb", 5)
    assert pelacak.boleh("botb", 10) and not pelacak.boleh("bota", 99)
    assert pelacak.boleh("bota", 100) and pelacak.catat_seek("bota", 100)
    assert not pelacak.boleh("bota", 299) and pelacak.boleh("bota", 300)
    assert pelacak.catat_seek("bota", 300) and not pelacak.boleh("bota", 1299)
    assert pelacak.boleh("bota", 1300) and pelacak.catat_seek("bota", 1300)
    assert pelacak.sisa_jeda("bota", 1350) == 50 and not pelacak.boleh("bota", 1399)
    pelacak.catat_diterima("BOTA")
    assert pelacak.boleh("bota", 1350)


def uji_seek_bot_pakai_pelacak() -> None:
    """seek_sekali: interval global menahan, lawan backoff dilewati."""
    bot = object.__new__(modul_bot.BotLichess)
    bot.username = "kita"
    bot.argumen = SimpleNamespace(tak_berrating=False, jam=300, increment=3)
    bot.pelacak_seek = kebijakan.PelacakSeek(jeda_dasar_dtk=100, interval_global_dtk=50)
    terkirim = []
    daftar = [{"username": "Kita"}, {"username": "BotA"}, {"username": "BotB"}]
    bot.klien = SimpleNamespace(
        bots=SimpleNamespace(get_online_bots=lambda limit=60: daftar),
        challenges=SimpleNamespace(create=lambda nama, **kw: terkirim.append(nama) or {"id": "c1"}))
    assert bot.seek_sekali(0) and terkirim == ["BotA"]
    assert not bot.seek_sekali(10) and terkirim == ["BotA"]
    assert bot.seek_sekali(50) and terkirim == ["BotA", "BotB"]


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_token_dari_lingkungan,
        uji_kebijakan_hanya_bot,
        uji_kebijakan_varian_dan_laju,
        uji_kebijakan_rating_dan_batas_jam,
        uji_kebijakan_sibuk,
        uji_pelacak_seek_backoff_dan_blacklist,
        uji_seek_bot_pakai_pelacak,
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