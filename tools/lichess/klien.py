#!/usr/bin/env python3
"""Klien Lichess: pemuatan token dan pembuatan klien berserk.

Urutan sumber token: variabel lingkungan ``LICHESS_TOKEN``, berkas
``./.env`` di direktori kerja, lalu ``$HOME/secrets/.env``. Nilai token
tidak pernah dicetak ke log maupun pesan kesalahan.
"""

import os
import sys

# modul ini hidup di tools/lichess/; paket berserk terpasang via pip.
try:
    import berserk
except ImportError as galat:  # pragma: no cover - dependensi hilang
    raise SystemExit(
        "berserk tidak terpasang; pasang dengan: pip install berserk"
    ) from galat

import logging
import time

try:
    import requests
except ImportError as galat:  # pragma: no cover - dependensi hilang
    raise SystemExit(
        "requests tidak terpasang; pasang dengan: pip install requests"
    ) from galat


NAMA_KUNCI_TOKEN = "LICHESS_TOKEN"
# nama kunci token di berkas .env (sama dengan variabel lingkungan)

LOG = logging.getLogger("bot-lichess")
# logger bersama agar pesan sambung-ulang tampil di alur log bot


def baca_token_bebas() -> str:
    """Muat token dari lingkungan atau berkas .env.

    Mengembalikan string kosong bila tak ditemukan di mana pun; pemanggil
    yang memutuskan apakah itu fatal.
    """
    token = os.environ.get(NAMA_KUNCI_TOKEN, "").strip()
    if token:
        return token
    kandidat = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.expanduser("~"), "secrets", ".env"),
    ]
    for berkas in kandidat:
        try:
            with open(berkas, "r", encoding="utf-8") as pegangan:
                for baris in pegangan:
                    baris = baris.strip()
                    if baris.startswith(NAMA_KUNCI_TOKEN + "="):
                        token = baris.split("=", 1)[1].strip().strip('"').strip("'")
                        if token:
                            return token
        except OSError:
            continue
    return ""


def buat_klien(token: str | None = None) -> berserk.Client:
    """Buat klien berserk; ``token`` kosong berarti muat dari sumber baku."""
    kunci = token if token else baca_token_bebas()
    if not kunci:
        raise SystemExit(
            "token Lichess tidak ditemukan (LICHESS_TOKEN, ./.env, "
            "~/secrets/.env)"
        )
    sesi = SesiBerserk()
    sesi.headers.update({"Authorization": f"Bearer {kunci}"})
    klien_baru = berserk.Client(session=sesi)
    # jamin akses sesi untuk panggilan API mentah (rekonsiliasi bot)
    klien_baru.session = sesi
    return klien_baru


# batas waktu default setiap panggilan API: (connect, baca). Baca 120 dtk
# membuat socket mati setengah-hangus memunculkan ReadTimeout alih-alih
# menggantung selamanya (gejala "bot diam" yang tak terdiagnosis).
BATAS_WAKTU_SESI = (10.0, 120.0)


class SesiBerserk(requests.Session):
    """Sesi requests dengan batas waktu baku untuk semua panggilan."""

    def request(self, *args, **kwargs):
        # timeout=None eksplisit (mis. klien berserk yang membatalkan timeout)
        # tetap ditimpa batas baku; timeout lain dipertahankan apa adanya.
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = BATAS_WAKTU_SESI
        return super().request(*args, **kwargs)


# galat jaringan/server yang layak dicoba ulang; token salah (401/403) tidak
# akan pernah sembuh dengan menunggu, jadi diteruskan ke pemanggil.
GALAT_ULANG = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    requests.exceptions.ChunkedEncodingError,
    requests.exceptions.ContentDecodingError,
    ConnectionError,
)
JEDA_AWAL_DETIK = 1.0
JEDA_MAKS_DETIK = 60.0
KODE_FATAL = frozenset({400, 401, 403})


def aliran_event(klien):
    """Alirkan event masuk dengan sambung-ulang otomatis.

    ``stream_incoming_events`` berserk meneruskan galat apa pun ke pemanggil:
    satu ``ChunkedEncodingError`` biasa (server menutup stream) dulu mematikan
    SELURUH proses bot tanpa penjaga eksternal, sehingga bot berhenti melayani
    sampai di-restart manual. Generator ini menelan galat jaringan, menunggu
    dengan backoff eksponensial (1 dtk naik ke 60 dtk), lalu membuka stream
    baru; event yang sama diulang server tidak masalah karena watermark per
    gim di ``aliran.py`` menyaringnya.

    Meneruskan tanpa coba ulang: ``KeyboardInterrupt``/``SystemExit`` dan
    ResponseError berstatus fatal (mis. token invalid).
    """
    jeda = JEDA_AWAL_DETIK
    while True:
        try:
            for kejadian in klien.bots.stream_incoming_events():
                jeda = JEDA_AWAL_DETIK  # satu event sehat: reset backoff
                yield kejadian
        except (KeyboardInterrupt, SystemExit):
            raise
        except berserk.exceptions.ResponseError as galat:
            kode = getattr(galat, "status_code", None)
            if kode in KODE_FATAL:
                raise
            jeda = _tunggu_kembali(jeda)
            LOG.warning("aliran event API error %s; sambung ulang", kode)
        except GALAT_ULANG as galat:
            jeda = _tunggu_kembali(jeda)
            LOG.warning("aliran event terputus (%s); sambung ulang", galat)
        except Exception as galat:  # noqa: BLE001 - tak dikenal: tetap bangun
            jeda = _tunggu_kembali(jeda)
            LOG.warning("aliran event error tak dikenal; sambung ulang: %s", galat)


def _tunggu_kembali(jeda: float) -> float:
    """Tunggu ``jeda`` detik lalu kembalikan nilai backoff berikutnya.

    Tidur dilakukan di generator (bukan di jalankan) supaya jeda tak
    menghitung sebagai waktu melayani event.
    """
    time.sleep(jeda)
    return min(jeda * 2, JEDA_MAKS_DETIK)


def nama_pengguna(klien: berserk.Client) -> str:
    """Ambil username akun bot dari API (huruf kecil untuk pencocokan)."""
    akun = klien.account.get()
    return str(akun.get("username", "")).lower()

def batas_laju(galat: BaseException) -> bool:
    """True bila galat adalah 429 Too Many Requests dari Lichess.

    Berserk ``ResponseError`` membawa ``status_code``; galat lain
    dikenali dari teks pesan (``HTTP 429: Too Many Requests: ...``).
    """
    if getattr(galat, "status_code", None) == 429:
        return True
    teks = str(galat).lower()
    return "429" in teks or "too many requests" in teks


def jeda_mundur(galat: BaseException, gagal_beruntun: int) -> float:
    """Jeda mundur seek sesudah 429/putus aliran, dalam detik.

    Hormati ``Retry-After`` server bila ada (dibatasi 5..3600 dtk);
    selain itu eksponensial 60 dtk mengganda sampai maks 3600 dtk (cap
    lama 600 dtk terlalu pendek: probe create tiap 600 dtk selama penalti
    429 justru memperpanjang penalti).
    """
    respons = getattr(galat, "response", None)
    kepala = getattr(respons, "headers", None)
    nilai = kepala.get("Retry-After") if kepala is not None else None
    if nilai:
        try:
            return max(5.0, min(float(nilai), 3600.0))
        except (TypeError, ValueError):
            pass
    return min(60.0 * (2 ** max(0, gagal_beruntun - 1)), 3600.0)


if __name__ == "__main__":  # pragma: no cover - gerbang impor module
    sys.exit(0)
