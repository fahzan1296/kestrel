#!/usr/bin/env python3
"""Uji keandalan aliran event: sambung-ulang + batas waktu (tanpa jaringan).

Bug lapangan yang dikunci di sini: satu ``ChunkedEncodingError`` biasa
(server menutup stream) mematikan SELURUH proses bot karena
``stream_incoming_events`` berserk meneruskan galat ke pemanggil dan
``jalankan`` dulu tidak punya sambung-ulang. Di VM bot mati total
(``pgrep`` kosong) sampai di-restart manual. Uji ini menegakkan:

- galat jaringan ditelan, stream dibuka ulang, event sehat diteruskan;
- backoff eksponensial 1 dtk → 60 dtk dan reset sesudah event sehat;
- ResponseError fatal (token invalid: 400/401/403) diteruskan tanpa
  menunggu sia-sia, sedangkan galat server sementara (mis. 503) dicoba
  ulang;
- sesi klien punya batas waktu baca sehingga socket mati tidak
  menggantung selamanya;
- ``bot.jalankan`` selamat dari putusnya stream (wiring sambung-ulang).

Jalankan: ``python3 tools/lichess/uji/host/keandalan/uji_sambung_ulang.py``.
"""
import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))))
)

from types import SimpleNamespace  # noqa: E402

import berserk  # noqa: E402
import requests  # noqa: E402

import klien as modul_klien  # noqa: E402

from uji.sokongan import _bot_kosong  # noqa: E402


class _ResponsPalsu:
    """Respons HTTP minimal untuk membangun berserk ResponseError."""

    def __init__(self, kode: int, alasan: str = "Error") -> None:
        self.status_code = kode
        self.reason = alasan

    def raise_for_status(self) -> None:
        raise requests.exceptions.HTTPError(str(self.status_code))

    def json(self):  # noqa: ANN201 - galat memang disengaja
        raise ValueError("tanpa badan json")


class _BotsAlir:
    """Palsu ``client.bots``: perilaku daftar per panggilan stream.

    ``perilaku[i]`` bisa list event (stream sehat), atau BaseException
    (stream langsung gagal). Panggilan sesudah daftar habis memakai entri
    terakhir, sehingga uji tetap deterministik.
    """

    def __init__(self, perilaku) -> None:
        self.perilaku = list(perilaku)
        self.panggilan = 0

    def stream_incoming_events(self):
        indeks = min(self.panggilan, len(self.perilaku) - 1)
        self.panggilan += 1
        aksi = self.perilaku[indeks]
        if isinstance(aksi, BaseException):
            raise aksi
        return iter(aksi)

    def get_online_bots(self, limit: int = 60):
        return []


class _WaktuPalsu:
    """Pengganti modul time yang hanya mencatat jeda (tidak tidur)."""

    def __init__(self) -> None:
        self.jeda: list[float] = []

    def sleep(self, detik: float) -> None:
        self.jeda.append(detik)


def uji_sambung_ulang_setelah_galat_jaringan() -> None:
    """Stream putus sekali lalu sehat: event tetap diteruskan penuh."""
    palsu = SimpleNamespace(bots=_BotsAlir([
        requests.exceptions.ChunkedEncodingError("putus"),
        ["ev-1", "ev-2", "ev-3"],
    ]))
    waktu = _WaktuPalsu()
    asli = modul_klien.time
    modul_klien.time = waktu
    try:
        dapat = []
        for kejadian in modul_klien.aliran_event(palsu):
            dapat.append(kejadian)
            if len(dapat) == 3:
                break
    finally:
        modul_klien.time = asli
    assert dapat == ["ev-1", "ev-2", "ev-3"]
    assert waktu.jeda == [1.0]  # tepat satu kali backoff, tanpa tidur nyata
    assert palsu.bots.panggilan == 2


def uji_backoff_naik_lalu_reset() -> None:
    """Dua kegagalan berturut-turut: jeda 1 dtk lalu 2 dtk, stream dibuka 3x."""
    palsu = SimpleNamespace(bots=_BotsAlir([
        requests.exceptions.ConnectionError("gagal"),
        requests.exceptions.Timeout("lambat"),
        ["sehat"],
    ]))
    waktu = _WaktuPalsu()
    asli = modul_klien.time
    modul_klien.time = waktu
    try:
        for _ in modul_klien.aliran_event(palsu):
            break  # satu event sehat cukup
    finally:
        modul_klien.time = asli
    assert waktu.jeda == [1.0, 2.0]
    assert palsu.bots.panggilan == 3


def uji_ResponseError_fatal_diteruskan() -> None:
    """401/403 tak akan sembuh dengan menunggu: diteruskan, tak diulang."""
    for kode in (400, 401, 403):
        galat = berserk.exceptions.ResponseError(_ResponsPalsu(kode, "No such token"))
        palsu = SimpleNamespace(bots=_BotsAlir([galat]))
        waktu = _WaktuPalsu()
        asli = modul_klien.time
        modul_klien.time = waktu
        try:
            for _ in modul_klien.aliran_event(palsu):
                raise AssertionError("stream fatal tak boleh mengirim event")
        except berserk.exceptions.ResponseError:
            pass  # yang diharapkan
        finally:
            modul_klien.time = asli
        assert waktu.jeda == []  # tak ada tidur sia-sia
        assert palsu.bots.panggilan == 1  # tak dicoba ulang


def uji_ResponseError_sementara_dicoba_ulang() -> None:
    """503 (server sibuk) dicoba ulang sampai stream sehat."""
    palsu = SimpleNamespace(bots=_BotsAlir([
        berserk.exceptions.ResponseError(_ResponsPalsu(503, "Unavailable")),
        ["ev"],
    ]))
    waktu = _WaktuPalsu()
    asli = modul_klien.time
    modul_klien.time = waktu
    try:
        for _ in modul_klien.aliran_event(palsu):
            break
    finally:
        modul_klien.time = asli
    assert waktu.jeda == [1.0]
    assert palsu.bots.panggilan == 2


def uji_sesi_punya_batas_waktu() -> None:
    """Klien memakai SesiBerserk: setiap panggilan punya batas connect/baca."""
    os.environ["LICHESS_TOKEN"] = "token-palsu-uji"
    try:
        klien = modul_klien.buat_klien()
    finally:
        del os.environ["LICHESS_TOKEN"]
    assert isinstance(klien.session, modul_klien.SesiBerserk)
    assert modul_klien.BATAS_WAKTU_SESI == (10.0, 120.0)
    # Kita tidak boleh nyasar: pastikan timeout yang diberikan ke requests
    # sama dengan batas sesi; timeout eksplisit non-None tetap dipertahankan.
    asli_request = requests.Session.request
    panggilan = []

    def _penangkap(self, *args, **kwargs):
        panggilan.append(kwargs)
        return "ok"

    requests.Session.request = _penangkap
    try:
        hasil = klien.session.request(
            "GET", "https://contoh", timeout=None)
        assert hasil == "ok"
        assert panggilan[-1]["timeout"] == modul_klien.BATAS_WAKTU_SESI

        panggilan.clear()
        hasil = klien.session.request(
            "GET", "https://contoh", timeout=5)
        assert hasil == "ok"
        assert panggilan[-1]["timeout"] == 5
    finally:
        requests.Session.request = asli_request


def uji_jeda_mundur_cap_panjang() -> None:
    """Cap jeda mundur 1 jam (3600 dtk) untuk kode 429 tanpa header."""
    galat = RuntimeError("HTTP 429: Too Many Requests")
    assert modul_klien.jeda_mundur(galat, 1) == 60.0
    assert modul_klien.jeda_mundur(galat, 5) == 960.0
    assert modul_klien.jeda_mundur(galat, 7) == 3600.0
    assert modul_klien.jeda_mundur(galat, 20) == 3600.0


def uji_jalankan_selamat_dari_stream_putus() -> None:
    """bot.jalankan memproses event sesudah satu putus stream (wiring)."""
    bot = _bot_kosong()
    bot.klien = SimpleNamespace(bots=_BotsAlir([
        requests.exceptions.ChunkedEncodingError("putus"),
        [SimpleNamespace(type="gameFinish", content={"id": "g1"})],
        SystemExit(0),  # penanda uji: stream dibuka ketiga kali
    ]), session=None)
    bot.argumen = SimpleNamespace(
        mesin="mesin-palsu", model=None, kedalaman=2, jam=300, increment=3,
        tak_berrating=False, semua_manusia=False, jeda_seek=45)
    waktu = _WaktuPalsu()
    asli = modul_klien.time
    modul_klien.time = waktu
    keluar = False
    try:
        bot.jalankan()
    except SystemExit:
        keluar = True  # stream ketiga dibuka → dua kegagalan tertangani
    finally:
        modul_klien.time = asli
    assert keluar
    assert waktu.jeda == [1.0]
    assert "g1" not in bot.pending_cleanup  # gameFinish diproses bersih


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_sambung_ulang_setelah_galat_jaringan,
        uji_backoff_naik_lalu_reset,
        uji_ResponseError_fatal_diteruskan,
        uji_ResponseError_sementara_dicoba_ulang,
        uji_sesi_punya_batas_waktu,
        uji_jeda_mundur_cap_panjang,
        uji_jalankan_selamat_dari_stream_putus,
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