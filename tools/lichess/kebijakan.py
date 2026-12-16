#!/usr/bin/env python3
"""Kebijakan terima/tolak tantangan Lichess.

Aturan utama bot Kestrel: auto-seek hanya untuk akun bot — tantangan dari
manusia ditolak dengan alasan ``onlyBot`` kecuali operator mengaktifkan
``terima_manusia``. Penolakan lain memetakan ke enum resmi Lichess:
``generic``, ``later``, ``tooFast``, ``tooSlow``, ``timeControl``,
``rated``, ``casual``, ``standard``, ``variant``, ``noBot``, ``onlyBot``.
"""

import os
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


def jeda_backoff(jumlah: int, dasar_dtk: float = 300.0,
                 maksimum_dtk: float = 3600.0) -> float:
    """Jeda per-lawan sesudah ``jumlah`` seek tak berbalas (eksponensial terkap)."""
    if jumlah <= 0:
        return 0.0
    return min(maksimum_dtk, dasar_dtk * 2 ** (jumlah - 1))


# redam loop rekonsiliasi: gim yang alirannya mati-cepat (mis. tak bisa
# dimainkan via Bot API) jangan diadopsi ulang tiap detik — storm semacam
# itu memicu 429 yang lalu menolak langkah gim sehat lain (insiden VM).
JEDA_REKONSILIASI_MIN_DETIK = 15.0
UMUR_MATI_CEPAT_DETIK = 20.0
COOLDOWN_AWAL_DETIK = 60.0
COOLDOWN_MAKS_DETIK = 900.0


def cooldown_mati_cepat(
    umur_detik: float, hitung_lalu: int, kini: float
) -> tuple[int, float] | None:
    """Cooldown adopsi gim yang thread-nya mati cepat; None bila umur wajar.

    Umur di bawah ``UMUR_MATI_CEPAT_DETIK`` menaikkan hitungan beruntun
    dan jeda cooldown dua kali lipat tiap mati-cepat (mulai
    ``COOLDOWN_AWAL_DETIK``, terkap ``COOLDOWN_MAKS_DETIK``); hasil berupa
    (hitung baru, waktu monotonic akhir cooldown).
    """
    if umur_detik >= UMUR_MATI_CEPAT_DETIK:
        return None
    hitung = hitung_lalu + 1
    jeda = min(COOLDOWN_AWAL_DETIK * 2 ** (hitung - 1), COOLDOWN_MAKS_DETIK)
    return hitung, kini + jeda


def model_default(model_arg: str) -> str | None:
    """Pilih berkas bobot: argumen, lalu lokasi artefak, lalu repo."""
    if model_arg:
        return model_arg if os.path.isfile(model_arg) else None
    for kandidat in (
        "/tmp/models/kestrel-1.knn",
        os.path.join(os.getcwd(), "models", "kestrel-1.knn"),
    ):
        if os.path.isfile(kandidat):
            return kandidat
    return None


@dataclass
class PelacakSeek:
    """Keadaan seek in-memory: backoff per bot + interval global minimum.

    Tiap seek terkirim menaikkan jumlah tak berbalas lawan itu; jeda sesudah
    seek ke-n adalah ``jeda_backoff(n)``. Sesudah ``ambang_blacklist`` seek,
    lawan diblacklist selama ``durasi_blacklist_dtk`` lalu hitungannya segar.
    ``catat_diterima`` menghapus catatan bila tantangan berbalas (permainan
    dimulai melawan bot itu). Tak ada yang disimpan lintas proses.
    """

    jeda_dasar_dtk: float = 300.0  # jeda sesudah seek tak berbalas pertama
    jeda_maksimum_dtk: float = 3600.0  # kap jeda biasa (sebelum blacklist)
    ambang_blacklist: int = 5  # seek tak berbalas sebelum blacklist
    durasi_blacklist_dtk: float = 21600.0  # lama blacklist (6 jam)
    interval_global_dtk: float = 45.0  # jarak minimum dua seek terkirim
    _catatan: dict = field(default_factory=dict)  # nama -> (jumlah, sampai_dtk)
    _global_terakhir: float | None = None  # waktu seek terkirim terakhir

    @staticmethod
    def _normal(nama: str) -> str:
        """Nama pengguna ternormalisasi (huruf kecil, tanpa spasi)."""
        return str(nama or "").strip().lower()

    def _segar(self, nama: str, kini: float) -> None:
        """Hapus catatan blacklist yang sudah kedaluwarsa agar mulai segar."""
        catatan = self._catatan.get(nama)
        if catatan and catatan[0] >= self.ambang_blacklist and kini >= catatan[1]:
            del self._catatan[nama]

    def _catatan_aktif(self, nama: str, kini: float):
        """Catatan efektif tanpa mutasi; blacklist kedaluwarsa = tak ada."""
        catatan = self._catatan.get(nama)
        if catatan and catatan[0] >= self.ambang_blacklist and kini >= catatan[1]:
            return None
        return catatan

    def _sisa_global(self, kini: float) -> float:
        """Sisa interval global; 0 bila seek baru boleh dikirim sekarang."""
        if self._global_terakhir is None:
            return 0.0
        return max(0.0, self.interval_global_dtk - (kini - self._global_terakhir))

    def boleh(self, nama: str, kini: float) -> bool:
        """True bila ``nama`` boleh ditantang pada ``kini`` (global + per-lawan)."""
        nama = self._normal(nama)
        if not nama or self._sisa_global(kini) > 0:
            return False
        catatan = self._catatan_aktif(nama, kini)
        return catatan is None or kini >= catatan[1]

    def sisa_jeda(self, nama: str, kini: float) -> float:
        """Detik tersisa sebelum ``nama`` boleh ditantang lagi (0 = boleh)."""
        nama = self._normal(nama)
        catatan = self._catatan_aktif(nama, kini)
        sisa_lawan = max(0.0, catatan[1] - kini) if catatan else 0.0
        return max(sisa_lawan, self._sisa_global(kini))

    def catat_seek(self, nama: str, kini: float) -> bool:
        """Catat seek terkirim ke ``nama``; False bila belum boleh."""
        if not self.boleh(nama, kini):
            return False
        nama = self._normal(nama)
        self._segar(nama, kini)
        catatan = self._catatan.get(nama)
        jumlah = (catatan[0] + 1) if catatan else 1
        if jumlah >= self.ambang_blacklist:
            sampai = kini + self.durasi_blacklist_dtk
        else:
            sampai = kini + jeda_backoff(jumlah, self.jeda_dasar_dtk, self.jeda_maksimum_dtk)
        self._catatan[nama] = (jumlah, sampai)
        self._global_terakhir = kini
        return True

    def catat_diterima(self, nama: str) -> None:
        """Hapus catatan lawan yang tantangannya berbalas (permainan mulai)."""
        self._catatan.pop(self._normal(nama), None)

    def pilih(self, kandidat, kini: float, nama_sendiri: str = "") -> str | None:
        """Nama ternormalisasi dari kandidat pertama yang boleh ditantang."""
        sendiri = self._normal(nama_sendiri)
        for mentah in kandidat:
            nama = self._normal(str(mentah))
            if nama and nama != sendiri and self.boleh(nama, kini):
                return nama
        return None
