#!/usr/bin/env python3
"""Jembatan ke binari mesin Kestrel (devices/mesin) untuk satu langkah.

Kontrak CLI mesin: ``mesin-host sesi [--model <berkas.knn>]`` persisten —
satu baris ``<kedalaman> <soft_ms> <hard_ms> <fen>`` masuk, blok keluaran
``cari`` + ``sesi-selesai`` keluar (``cari`` satu-tembakan dipertahankan).
Posisi dipertahankan dengan python-chess dari FEN awal + daftar UCI.
"""

import re
import select
import subprocess
import time
from datetime import timedelta

import chess

# pola baris langkah terbaik pada keluaran `[mesin-host cari`
POLA_LANGKAH = re.compile(r"^langkah-terbaik:\s*(\S+)", re.MULTILINE)
# pola kedalaman tercapai iterative deepening pada blok keluaran
POLA_KEDALAMAN = re.compile(r"^kedalaman:\s*(\d+)", re.MULTILINE)
# penanda terminal mesin bila tak ada langkah legal
TANDA_TAK_ADA = "(tak-ada)"
# nilai bidak kasar (centipawn) untuk sinyal material batas_waktu
NILAI_BIDAK = {chess.PAWN: 100, chess.KNIGHT: 300, chess.BISHOP: 300, chess.ROOK: 500, chess.QUEEN: 900}


def papan_dari(
    fen_awal: str | None, langkah_uci: list[str]
) -> chess.Board:
    """Bangun papan dari FEN awal (``startpos`` = posisi awal baku)."""
    fen = chess.STARTING_FEN if fen_awal in (None, "", "startpos") else fen_awal
    papan = chess.Board(fen)
    for teks in langkah_uci:
        papan.push_uci(teks)
    return papan


def batas_waktu(
    sisa_kita_ms: int, sisa_lawan_ms: int, increment_ms: int, papan: chess.Board
) -> tuple[int, int]:
    """Batas lunak/keras pencarian dari jam + sinyal posisi (murni).

    Dasar = sisa_kita/25 + 3/4 increment, dikali pengali posisi (0,5..2):
    posisi forcing (kita kena check, >=3 langkah tangkap, atau <=4 langkah
    legal) dan fase akhir (<=6 bidak non-pion) menaikkan jatah; unggul
    >=300cp tanpa check menguranginya (0,5 tenang, 0,75 bila ada
    tangkapan); lawan sekarat (<5 dtk) saat kita kaya (>30 dtk) memangkas
    0,8. Soft di-clamp [10 ms, 30 dtk] (kap korespondensi), tak pernah
    melebihi sisa-300 ms bila sisa >1000 ms, dan <= sisa/4 saat time
    trouble (sisa <=1000 ms) — jangan sampai flag. Hard = min(2*soft,
    sisa-300 ms) namun tak pernah di bawah soft.
    Fase pembuka dipangkas (x0,2 <=5 langkah, x0,4 <=10): ``sisa/25``
    mengandaikan 25 langkah tersisa, padahal awal gim puluhan langkah.
    Pondering sengaja absen: tak ada PV dari mesin, dan proses sesi yang
    dipersisten akan memblokir giliran sendiri saat lawan membalas cepat
    — waktu hanya dipakai di giliran sendiri.
    """
    if sisa_kita_ms <= 0:
        return (10, 25)
    dasar = sisa_kita_ms // 25 + max(0, increment_ms or 0) * 3 // 4
    sah = list(papan.legal_moves)
    n_tangkap = sum(1 for langkah in sah if papan.is_capture(langkah))
    kena_check = papan.is_check()
    selisih = 0
    non_pion = 0
    for bidak in papan.piece_map().values():
        selisih += NILAI_BIDAK.get(bidak.piece_type, 0) * (
            1 if bidak.color == papan.turn else -1
        )
        if bidak.piece_type not in (chess.PAWN, chess.KING):
            non_pion += 1
    pengali = 1.0
    if kena_check or n_tangkap >= 3 or len(sah) <= 4:
        pengali *= 1.5
    if non_pion <= 6:
        pengali *= 1.2
    if selisih >= 300 and not kena_check:
        pengali *= 0.75 if n_tangkap else 0.5
    if 0 < sisa_lawan_ms < 5000 and sisa_kita_ms > 30000:
        pengali *= 0.8
    pengali = min(2.0, max(0.5, pengali))
    soft = max(10, min(int(dasar * pengali), 30000))
    # taper pembuka multiplikatif: awal gim masih puluhan langkah
    soft = max(10, int(soft * (0.2 if papan.fullmove_number <= 5 else 0.4 if papan.fullmove_number <= 10 else 1.0)))
    if sisa_kita_ms <= 1000:
        soft = min(soft, max(10, sisa_kita_ms // 4))
        hard = max(soft, min(soft * 2, max(soft, sisa_kita_ms // 2)))
    else:
        soft = min(soft, max(10, sisa_kita_ms - 300))
        hard = max(soft, min(soft * 2, sisa_kita_ms - 300))
    return (soft, hard)

def ke_milidetik(nilai: int | float | timedelta | None) -> int:
    """Ubah nilai jam Lichess (int ms / timedelta / None) ke int ms ≥ 0."""
    if nilai is None:
        return 0
    if isinstance(nilai, timedelta):
        return max(0, int(nilai.total_seconds() * 1000))
    return max(0, int(nilai))


def parse_langkah_terbaik(keluaran: str) -> str | None:
    """Ekstrak UCI dari keluaran mesin; None bila penanda terminal/kosong."""
    cocok = POLA_LANGKAH.search(keluaran)
    if not cocok:
        return None
    teks = cocok.group(1)
    return None if teks == TANDA_TAK_ADA else teks


def cari_langkah(
    biner: str,
    model: str | None,
    fen: str,
    kedalaman: int,
    batas_detik: float = 30.0,
) -> str | None:
    """Jalankan satu pencarian kedalaman-tetap; kembalikan UCI terbaik.

    ``model`` None berarti mesin memakai evaluasi PSQT bawaan tanpa file
    bobot. Kegagalan proses/timeout menghasilkan None — pemanggil wajib
    punya cadangan (mis. langkah legal pertama).
    """
    perintah = [biner, "cari"]
    if model:
        perintah += ["--model", model]
    perintah += [fen, str(kedalaman)]
    try:
        hasil = subprocess.run(
            perintah,
            capture_output=True,
            text=True,
            timeout=batas_detik,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if hasil.returncode != 0:
        return None
    return parse_langkah_terbaik(hasil.stdout)


def langkah_cadangan(papan: chess.Board) -> str | None:
    """Langkah legal pertama (determinis) sebagai cadangan; None bila mate."""
    for langkah in papan.legal_moves:
        return langkah.uci()
    return None


class MesinPersisten:
    """Proses ``mesin-host sesi`` persisten; satu instance per permainan.

    Model dimuat sekali saat spawn; tiap ``cari`` menulis satu baris
    ``<kedalaman> <soft_ms> <hard_ms> <fen>`` dan membaca blok keluaran
    sampai baris ``sesi-selesai``. Stdout biner tanpa buffer + select
    berdeadline (hard + 2 dtk toleransi) mencegah macet: timeout/EOF/
    tulis-gagal mematikan proses dan panggilan berikut me-respawn —
    kegagalan menghasilkan (None, None), pemanggil memakai cadangan.
    """

    def __init__(self, biner: str, model: str | None = None) -> None:
        self.biner = biner
        self.model = model
        self.proses: subprocess.Popen[bytes] | None = None

    def _pastikan(self) -> subprocess.Popen[bytes] | None:
        """Spawn sesi bila belum hidup; None bila spawn gagal (OSError)."""
        if self.proses is not None and self.proses.poll() is None:
            return self.proses
        perintah = [self.biner, "sesi"]
        if self.model:
            perintah += ["--model", self.model]
        try:
            self.proses = subprocess.Popen(
                perintah,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                bufsize=0,
            )
        except OSError:
            self.proses = None
        return self.proses

    def tutup(self) -> None:
        """Akhiri proses sesi (EOF stdin); paksa kill bila tak mau mati."""
        proses, self.proses = self.proses, None
        if proses is None:
            return
        try:
            if proses.poll() is None:
                if proses.stdin is not None:
                    proses.stdin.close()
                proses.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired, ValueError):
            proses.kill()

    def cari(
        self, fen: str, soft_ms: int, hard_ms: int, kedalaman: int = 128
    ) -> tuple[str | None, int | None]:
        """Satu pencarian sesi; (UCI, kedalaman tercapai) atau (None, None)."""
        proses = self._pastikan()
        if proses is None or proses.stdin is None or proses.stdout is None:
            return (None, None)
        try:
            proses.stdin.write(
                f"{kedalaman} {soft_ms} {hard_ms} {fen}\n".encode()
            )
            proses.stdin.flush()
        except (OSError, ValueError):
            self.tutup()
            return (None, None)
        tenggat = time.monotonic() + hard_ms / 1000 + 2.0
        baris: list[str] = []
        while True:
            sisa = tenggat - time.monotonic()
            if sisa <= 0:
                self.tutup()
                return (None, None)
            siap, _, _ = select.select([proses.stdout], [], [], sisa)
            if not siap:
                self.tutup()
                return (None, None)
            mentah = proses.stdout.readline()
            if mentah == b"":
                self.tutup()
                return (None, None)
            teks = mentah.decode("utf-8", "replace").strip()
            if teks == "sesi-selesai":
                break
            baris.append(teks)
        keluar = "\n".join(baris)
        cocok = POLA_KEDALAMAN.search(keluar)
        dalam = int(cocok.group(1)) if cocok else None
        return (parse_langkah_terbaik(keluar), dalam)


def langkah_dari_sesi(
    sesi: MesinPersisten,
    papan: chess.Board,
    soft_ms: int,
    hard_ms: int,
    kedalaman: int = 128,
) -> tuple[str | None, int | None, str | None]:
    """Langkah sesi sehat; retry sekali sesi segar, lalu cadangan legal pertama.
    Mengembalikan ``(uci, kedalaman, alasan_cadangan)``; alasan hanya bila kedua
    percobaan sesi gagal; langkah legal pertama dipakai — pemanggil wajib menandainya di log."""
    uci: str | None = None
    dalam: int | None = None
    for percobaan in range(2):
        uci, dalam = sesi.cari(papan.fen(), soft_ms, hard_ms, kedalaman)
        if uci is not None:
            try:
                if papan.is_legal(chess.Move.from_uci(uci)):
                    return uci, dalam, None
            except ValueError:
                pass
        if percobaan == 0:
            tutup = getattr(sesi, "tutup", None)
            if callable(tutup):
                try:
                    tutup()
                except Exception:  # noqa: BLE001 - sesi segar best effort
                    pass
    return (langkah_cadangan(papan), dalam, "kedua percobaan sesi gagal")


def pilih_langkah(
    papan: chess.Board,
    biner: str,
    model: str | None,
    kedalaman: int,
    batas_detik: float = 30.0,
) -> str | None:
    """Langkah mesin bila legal pada papan, jika tidak langkah cadangan."""
    uci = cari_langkah(biner, model, papan.fen(), kedalaman, batas_detik)
    if uci is not None:
        try:
            if papan.is_legal(chess.Move.from_uci(uci)):
                return uci
        except ValueError:
            pass
    return langkah_cadangan(papan)
