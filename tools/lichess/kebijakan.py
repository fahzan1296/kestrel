#!/usr/bin/env python3
"""Kebijakan terima/tolak tantangan Lichess.

Aturan utama bot Kestrel: auto-seek hanya untuk akun bot — tantangan dari
manusia ditolak dengan alasan ``onlyBot`` kecuali operator mengaktifkan
``terima_manusia``. Penolakan lain memetakan ke enum resmi Lichess:
``generic``, ``later``, ``tooFast``, ``tooSlow``, ``timeControl``,
``rated``, ``casual``, ``standard``, ``variant``, ``noBot``, ``onlyBot``.
"""

from dataclasses import dataclass, field


@dataclass
class KonfigurasiKebijakan:
    """Pengaturan kebijakan yang diatur dari baris perintah bot."""

    hanya_bot: bool = True  # True: tolak semua manusia (auto-seek bot saja)
    varian_diterima: frozenset = field(default_factory=lambda: frozenset({"standard"}))
    # kunci varian yang boleh dimainkan
    terima_rated: bool = True  # terima tantangan ber-rating
    terima_kasual: bool = True  # terima tantangan tak ber-rating
    kecepatan_ditolak: frozenset = field(
        default_factory=lambda: frozenset({"ultraBullet", "correspondence"})
    )
    # laju permainan yang selalu ditolak apa pun lengkapnya
    jam_minimum_dtk: int = 0  # batas bawah clock.limit (0 = tanpa batas)
    jam_maksimum_dtk: int = 0  # batas atas clock.limit (0 = tanpa batas)


def keputusan(
    tantangan: dict, konfig: KonfigurasiKebijakan, sibuk: bool = False
) -> tuple[bool, str]:
    """Putuskan satu tantangan masuk.

    Mengembalikan ``(terima, alasan_tolak)``; ``alasan_tolak`` string kosong
    bila diterima. Urutan pemeriksaan: sibuk, varian, kecepatan, lawan bot,
    rating, lalu batas jam.
    """
    if sibuk:
        return False, "later"

    varian = str((tantangan.get("variant") or {}).get("key", "standard"))
    if varian not in konfig.varian_diterima:
        return False, "variant"

    kecepatan = str(tantangan.get("speed", ""))
    if kecepatan in ("ultraBullet",):
        return False, "tooFast"
    if kecepatan in ("correspondence",) or not tantangan.get("timeControl"):
        return False, "tooSlow"
    if kecepatan in konfig.kecepatan_ditolak:
        return False, "tooSlow" if kecepatan == "correspondence" else "tooFast"

    penantang = tantangan.get("challenger") or {}
    # penantang bot membawa title "BOT" pada payload tantangan Lichess
    lawan_bot = str(penantang.get("title", "")) == "BOT"
    if konfig.hanya_bot and not lawan_bot:
        return False, "onlyBot"

    rated = bool(tantangan.get("rated", False))
    if rated and not konfig.terima_rated:
        return False, "rated"
    if not rated and not konfig.terima_kasual:
        return False, "casual"

    kontrol = tantangan.get("timeControl") or {}
    limit = kontrol.get("limit")
    if isinstance(limit, (int, float)):
        if konfig.jam_minimum_dtk and limit < konfig.jam_minimum_dtk:
            return False, "timeControl"
        if konfig.jam_maksimum_dtk and limit > konfig.jam_maksimum_dtk:
            return False, "timeControl"

    return True, ""
