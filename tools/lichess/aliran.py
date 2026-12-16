#!/usr/bin/env python3
"""Aliran satu permainan Lichess: watermark, papan terakhir, dedup kirim.

Aliran ``stream_game_state`` dapat mengirim event yang sama dua kali atau
event lama sesudah posisi maju (sambung ulang, echo server). Tanpa penanda
per gim, bot dapat membangun papan dari state basi, me-reset papan ke
posisi awal saat field ``moves`` kosong, lalu mengirim ``make_move`` dua
kali untuk giliran yang sama — panggilan kedua ditolak server dengan
HTTP 400 "Not your turn" dan permainan bisa ter-abort.

Modul ini memusatkan tiga pertahanan itu dalam satu tempat:

- *Watermark per gim*: hanya event dengan ``jumlah_moves`` lebih besar
  dari yang sudah diproses yang membangun papan dan boleh memicu langkah.
  Event basi hanya dicatat pada level DEBUG agar log tidak banjir.
- *Papan terakhir*: bila ``moves`` kosong/None pada event sesudah
  permainan berjalan, papan terakhir yang diketahui dipakai apa adanya;
  papan tidak pernah di-reset diam-diam ke posisi awal di tengah gim.
- *Klaim kirim atomic*: pasangan (uci_terakhir, jumlah_moves) dicatat
  dalam satu giliran kunci SESUDAH ``make_move`` berhasil, sehingga dua
  event untuk state yang sama tidak dapat mengirim dua langkah, sedangkan
  kegagalan kirim tidak ikut tercatat supaya event yang sama masih bisa
  dicoba ulang.

Thread pemilik permainan (lihat ``bot.mulai_permainan``) adalah satu-satunya
pengirim langkah untuk gim itu; penanda ini thread-safe karena guard thread
di ``bot.py`` dan penanda di sini sama-sama memegang kunci masing-masing.
"""

import logging
import threading
import time
from dataclasses import dataclass

import chess

import mesin as modul_mesin

LOG = logging.getLogger("bot-lichess")
# nama logger sama dengan bot.py agar satu handler menangkap semuanya
# jeda ulang kirim langkah yang gagal sesaat (mis. 429/batas laju server):
# tanpa ulang di ply yang sama, bot menunggu event berikut yang tak pernah
# datang karena server menolak langkah sehingga keadaan tak berubah —
# gim macet di giliran kita padahal proses hidup (insiden JmMFatdq 04:07).
JEDA_ULANG_AWAL_DETIK = 1.0
JEDA_ULANG_MAKS_DETIK = 30.0
MAKS_ULANG_KIRIM = 5  # ulang sesudah kirim pertama: total maks 6 percobaan


def _kirim_dengan_ulang(bot, game_id: str, uci: str) -> bool:
    """Kirim satu langkah; ulangi kegagalan dengan jeda naik.

    Mengembalikan True hanya bila server menerima langkah. Kegagalan
    terakhir dicatat WARNING dan False dikembalikan agar pemanggil dapat
    melanjutkan konsumsi aliran tanpa mencatat klaim kirim.
    """
    jeda = JEDA_ULANG_AWAL_DETIK
    for percobaan in range(1, MAKS_ULANG_KIRIM + 2):
        try:
            bot.klien.bots.make_move(game_id, uci)
            return True
        except Exception as galat:  # noqa: BLE001 - galat jaringan bervariasi
            LOG.warning("gagal langkah %s (percobaan %d/%d): %s",
                        uci, percobaan, MAKS_ULANG_KIRIM + 1, galat)
            if percobaan > MAKS_ULANG_KIRIM:
                return False
            time.sleep(jeda)
            jeda = min(jeda * 2, JEDA_ULANG_MAKS_DETIK)
    return False


def urai_moves(mentah: object) -> list[str] | None:
    """Urai field ``moves`` Lichess menjadi daftar UCI; None bila kosong.

    None, string kosong, dan daftar kosong semuanya berarti "tidak ada
    daftar langkah pada event ini" — pemanggil lalu memakai papan
    terakhir, bukan menganggap permainan mulai dari awal.
    """
    if mentah is None:
        return None
    if isinstance(mentah, str):
        return mentah.split() or None
    if isinstance(mentah, (list, tuple)):
        daftar = [str(teks).strip() for teks in mentah if str(teks).strip()]
        return daftar or None
    return str(mentah).split() or None


@dataclass
class _EntriPenanda:
    """Keadaan satu gim yang dipegang PenandaAir di bawah kuncinya."""

    watermark: int = -1  # jumlah_moves terbesar yang sudah diproses
    uci_terakhir: str | None = None  # UCI terakhir yang kita kirim
    jumlah_terkirim: int | None = None  # jumlah_moves saat UCI itu dikirim
    papan: chess.Board | None = None  # papan terakhir yang diketahui


class PenandaAir:
    """Watermark + papan terakhir + dedup kirim per ``game_id``.

    Semua baca-tulis yang menentukan keputusan kirim dilakukan dalam satu
    ``Lock``: cek "sudah terkirim untuk jumlah_moves ini?" dan pencatatan
    UCI-nya tidak dapat disela event/thread lain di tengah.
    """

    def __init__(self) -> None:
        self._kunci = threading.Lock()
        self._entri: dict[str, _EntriPenanda] = {}

    def _ambil(self, game_id: str) -> _EntriPenanda:
        """Entri gim, dibuat bila belum ada. Kunci harus sudah dipegang."""
        return self._entri.setdefault(game_id, _EntriPenanda())

    def info(self, game_id: str) -> tuple[str | None, int] | None:
        """Pasangan (uci_terakhir, jumlah_moves watermark); None bila baru."""
        with self._kunci:
            entri = self._entri.get(game_id)
            return None if entri is None else (entri.uci_terakhir, entri.watermark)

    def watermark(self, game_id: str) -> int:
        """Jumlah_moves terbesar yang sudah diproses; -1 bila belum ada."""
        with self._kunci:
            entri = self._entri.get(game_id)
            return -1 if entri is None else entri.watermark

    def adalah_baru_dan_tandai(self, game_id: str, jumlah_moves: int) -> bool:
        """True (sekalian tandai) bila jumlah_moves melampaui watermark.

        Inilah gerbang event basi: event duplikat atau lama yang
        jumlah_moves-nya tidak lebih besar ditolak atomically di sini.
        """
        with self._kunci:
            entri = self._ambil(game_id)
            if jumlah_moves <= entri.watermark:
                return False
            entri.watermark = jumlah_moves
            return True

    def sudah_terkirim(self, game_id: str, jumlah_moves: int) -> bool:
        """True bila langkah sudah dikirim untuk jumlah_moves ini/lebih baru."""
        with self._kunci:
            entri = self._entri.get(game_id)
            return bool(
                entri is not None
                and entri.jumlah_terkirim is not None
                and jumlah_moves <= entri.jumlah_terkirim
            )

    def klaim_kirim(self, game_id: str, jumlah_moves: int, uci: str) -> bool:
        """Catat (uci_terakhir, jumlah_moves) secara atomic; False bila ganda.

        Dipanggil TEPAT SETELAH ``make_move`` berhasil: hanya satu pemanggil
        untuk jumlah_moves yang sama yang memperoleh True, sisanya harus
        berhenti. Karena penandaan menyusul kirim, kegagalan ``make_move``
        tidak tercatat dan event yang sama masih boleh dicoba ulang.
        """
        if not uci:
            return False
        with self._kunci:
            entri = self._ambil(game_id)
            if (
                entri.jumlah_terkirim is not None
                and jumlah_moves <= entri.jumlah_terkirim
            ):
                return False
            entri.jumlah_terkirim = jumlah_moves
            entri.uci_terakhir = uci
            return True

    def simpan_papan(self, game_id: str, papan: chess.Board) -> None:
        """Simpan salinan papan sebagai papan terakhir yang diketahui."""
        with self._kunci:
            self._ambil(game_id).papan = papan.copy()

    def papan_terakhir(self, game_id: str) -> chess.Board | None:
        """Salinan papan terakhir gim itu; None bila belum pernah disimpan."""
        with self._kunci:
            entri = self._entri.get(game_id)
            return None if entri is None or entri.papan is None else entri.papan.copy()

    def hapus(self, game_id: str) -> None:
        """Buang keadaan satu gim (dipanggil cleanup pemilik thread)."""
        with self._kunci:
            self._entri.pop(game_id, None)

    def __contains__(self, game_id: str) -> bool:
        """True bila gim itu masih punya entri penanda."""
        with self._kunci:
            return game_id in self._entri


def selesaikan_papan(
    penanda: PenandaAir, game_id: str, fen_awal: str | None, mentah: object
) -> tuple[chess.Board, int] | None:
    """Bangun papan untuk satu event; None bila eventnya basi (watermark).

    Bila ``moves`` kosong/None tetapi papan terakhir sudah punya langkah,
    papan terakhir dipakai apa adanya dengan jumlah efektif sepanjang
    ``move_stack``-nya — papan tidak di-reset ke posisi awal dan watermark
    tidak dimundurkan. Mencegah langkah dari papan basi sesudahnya adalah
    tugas klaim kirim, bukan tugas fungsi ini.
    """
    moves = urai_moves(mentah)
    # moves kosong/None bukan berarti gim baru: cek papan terakhir dulu
    # sebelum memutuskan posisi awal sungguhan (move_stack masih kosong)
    if moves is None:
        papan_lama = penanda.papan_terakhir(game_id)
        if papan_lama is not None and papan_lama.move_stack:
            LOG.debug(
                "%s: moves kosong; pakai papan terakhir (%d ply)",
                game_id, len(papan_lama.move_stack),
            )
            return papan_lama, len(papan_lama.move_stack)
        moves = []  # gim sungguhan baru mulai: posisi awal memang benar
    jumlah = len(moves)
    # gerbang watermark untuk moves yang benar-benar ada pada event ini
    if not penanda.adalah_baru_dan_tandai(game_id, jumlah):
        return None  # event basi/duplikat — pemanggil hanya me-DEBUG
    papan = modul_mesin.papan_dari(fen_awal, moves)
    penanda.simpan_papan(game_id, papan)
    return papan, jumlah


def putar_permainan(bot, game_id: str) -> None:
    """Alirkan satu permainan sampai selesai; kirim langkah kita sekali.

    ``bot`` adalah BotLichess (duck-typed): loop ini satu-satunya pengirim
    ``make_move`` untuk gim ini, dan ``bot._bersihkan_permainan`` di
    ``finally`` adalah cleanup pemilik guard thread.
    """
    LOG.info("permainan %s dimulai", game_id)
    sesi = modul_mesin.MesinPersisten(bot.argumen.mesin, bot.model)
    warna_kita: chess.Color | None = None
    fen_awal: str | None = None
    try:
        for kejadian in bot.klien.bots.stream_game_state(game_id):
            tipe = kejadian.get("type", "")
            if tipe == "gameFull":
                fen_awal = kejadian.get("initialFen")
                putih = str((kejadian.get("white") or {}).get("id", "")).lower()
                warna_kita = chess.WHITE if putih == bot.username else chess.BLACK
                lawan = str((kejadian.get("black" if warna_kita == chess.WHITE else "white") or {}).get("id", "")).lower()
                if lawan: bot.pelacak_seek.catat_diterima(lawan)
                keadaan = kejadian.get("state") or {}
            elif tipe == "gameState":
                keadaan = kejadian
            else:
                continue  # opponentGone dan tipe lain tak mengubah papan
            status = str(keadaan.get("status", "started"))
            if status != "started":
                LOG.info("permainan %s selesai (%s)", game_id, status)
                return
            if warna_kita is None:
                continue
            hasil = selesaikan_papan(
                bot.penanda_air, game_id, fen_awal, keadaan.get("moves")
            )
            if hasil is None:
                # event basi: cukup DEBUG, jangan memicu cari/kirim langkah
                LOG.debug("%s: event basi dilewati (moves=%r)", game_id, keadaan.get("moves"))
                continue
            papan, jumlah = hasil
            # papan sudah final untuk ply ini; kirim hanya bila giliran kita
            # dan ply ini belum pernah memakai klaim kirim sebelumnya
            if papan.turn != warna_kita or papan.is_game_over():
                continue
            if bot.penanda_air.sudah_terkirim(game_id, jumlah):
                LOG.debug("%s: ply=%d sudah pernah dikirim; lewati", game_id, jumlah)
                continue
            putih = warna_kita == chess.WHITE
            sisa_kita = modul_mesin.ke_milidetik(keadaan.get("wtime" if putih else "btime"))
            sisa_lawan = modul_mesin.ke_milidetik(keadaan.get("btime" if putih else "wtime"))
            inc_kita = modul_mesin.ke_milidetik(keadaan.get("winc" if putih else "binc"))
            soft, hard = modul_mesin.batas_waktu(sisa_kita, sisa_lawan, inc_kita, papan)
            uci, dalam, alasan_cadangan = modul_mesin.langkah_dari_sesi(
                sesi, papan, soft, hard, bot.argumen.kedalaman
            )
            if uci is None:
                LOG.warning("%s: tak ada langkah tersedia", game_id)
                continue
            if alasan_cadangan:
                LOG.warning("[CADANGAN] %s: %s — langkah legal pertama %s dalam=%s", game_id, alasan_cadangan, uci, dalam)
            else:
                LOG.info("%s: langkah %s soft=%dms hard=%dms sisa=%dms dalam=%s",
                         game_id, uci, soft, hard, sisa_kita, dalam)
            # kirim dengan ulang terbatas: kegagalan sesaat (429/jaringan)
            # tak boleh menunggu event berikut — server menolak langkah
            # sehingga keadaan tak berubah dan event itu tak pernah datang
            if not _kirim_dengan_ulang(bot, game_id, uci):
                continue  # klaim belum dicatat; dicoba dari event valid berikut
            # klaim atomic HANYA setelah kirim berhasil: event ganda untuk
            # ply yang sama tak lolos lagi, sedangkan kegagalan kirim lolos
            if not bot.penanda_air.klaim_kirim(game_id, jumlah, uci):
                LOG.debug("%s: klaim kirim ply=%d ditolak; cegah ganda", game_id, jumlah)
    except Exception as galat:  # noqa: BLE001 - aliran putus
        LOG.warning("aliran permainan %s putus: %s", game_id, galat)
    finally:
        # pemilik thread menutup sesi lalu melepas guard lewat bot (finally)
        try:
            sesi.tutup()
        finally:
            bot._bersihkan_permainan(game_id)
