"""Kestrel MK1 — uji mandiri duel A/B antar-binari (parser, FEN, penjadwal)."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
if str(_DI_SINI) not in sys.path:
    sys.path.insert(0, str(_DI_SINI))

import duel_ab as mod  # noqa: E402
import fen_ab as mod_fen  # noqa: E402

_AWAL = mod.FEN_AWAL
_MATE_AWAL = "6k1/5ppp/8/8/8/8/8/R6K w - - 0 1"
_MATE_SESUDAH = "R5k1/5ppp/8/8/8/8/8/7K b - - 1 1"


def _bin_tiruan(folder: Path, nama: str, badan: str, log: Path) -> str:
    """Tulis binari tiruan yang bisa dieksekusi; log mencatat FEN masuk."""
    jalur = folder / nama
    isi = "#!/usr/bin/env python3\n" + badan.replace("__LOG__", repr(str(log)))
    jalur.write_text(isi, encoding="utf-8")
    jalur.chmod(0o755)
    return str(jalur)


_BINCUT_BARU = (
    "import sys\n"
    "fen = sys.argv[2]\n"
    "open(__LOG__, 'a').write(fen + '\\n')\n"
    "if ' w ' in fen:\n"
    "    print('langkah: 0x0000000000000e00')\n"
    "    print('langkah-terbaik: a1a8')\n"
    "    print('fen-hasil: " + _MATE_SESUDAH + "')\n"
    "else:\n"
    "    print('langkah: 0x0000000000000000')\n"
    "    print('langkah-terbaik: (tak-ada)')\n"
    "    print('fen-hasil: ' + fen)\n"
)
_BINCUT_LEGACY = (
    "import sys\n"
    "fen = sys.argv[2]\n"
    "open(__LOG__, 'a').write(fen + '\\n')\n"
    "if ' w ' in fen:\n"
    "    print('langkah: 0x0000000000000e00')\n"
    "else:\n"
    "    print('langkah: 0x0000000000000000')\n"
)


def uji_urai_format_baru() -> str:
    """Format baru: langkah-terbaik + fen-hasil menang atas fallback hex."""
    hasil = mod.urai_keluaran(
        "langkah: 0x0000000000000546\nskor cp (berjalan): 35\n"
        "langkah-terbaik: g1f3\nfen-hasil: rnbqkbnr/pppppppp/8/8/8/5N2/"
        "PPPPPPPP/RNBQKB1R b KQkq - 1 1\n")
    if hasil.langkah != "g1f3":
        return f"harap g1f3, dapat {hasil.langkah}"
    if not hasil.fen_hasil or "5N2" not in hasil.fen_hasil:
        return f"fen-hasil hilang: {hasil.fen_hasil}"
    return ""


def uji_urai_format_lama_dan_terminal() -> str:
    """Biner lama: hanya hex -> UCI; hex 0 dan (tak-ada) berarti terminal."""
    lama = mod.urai_keluaran("langkah: 0x0000000000000546\nnode: 1658\n")
    if lama.langkah != "g1f3" or lama.fen_hasil is not None:
        return f"fallback hex gagal: {lama}"
    term = mod.urai_keluaran(
        "langkah: 0x0000000000000000\nlangkah-terbaik: (tak-ada)\n"
        "fen-hasil: 7k/5Q2/7K/8/8/8/8/8 b - - 0 1\n")
    if term.langkah is not None:
        return f"terminal harus None: {term.langkah}"
    try:
        mod.urai_keluaran("sampah tanpa langkah\n")
    except ValueError:
        return ""
    return "keluaran sampah harus ValueError"


def uji_hex_promo_dan_rokada() -> str:
    """Dekode hex: promosi e7e8q (jenis 8), rokada e1g1, nol tak ada."""
    if mod.langkah_dari_hex(52 + (60 << 6) + (8 << 12)) != "e7e8q":
        return "dekode promosi gagal"
    if mod.langkah_dari_hex(4 + (6 << 6) + (3 << 12)) != "e1g1":
        return "dekode rokada gagal"
    if mod.langkah_dari_hex(0) is not None:
        return "kode 0 harus None"
    return ""


def uji_fen_biasa_ep_dan_promo() -> str:
    """Terapkan langkah: dobel pion (ep target), en-passant, promosi."""
    harap = ("rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/"
             "RNBQKBNR b KQkq e3 0 1")
    if mod_fen.fen_setelah_langkah(_AWAL, "e2e4") != harap:
        return "e2e4 salah"
    ep = mod_fen.fen_setelah_langkah(
        "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3",
        "e5d6")
    if ep != ("rnbqkbnr/ppp1pppp/3P4/8/8/8/PPPP1PPP/"
              "RNBQKBNR b KQkq - 0 3"):
        return f"en-passant salah: {ep}"
    promo = mod_fen.fen_setelah_langkah(
        "8/P7/8/8/8/8/k6K/8 w - - 0 1", "a7a8q")
    if promo != "Q7/8/8/8/8/8/k6K/8 b - - 0 1":
        return f"promosi salah: {promo}"
    return ""


def uji_fen_rokada_dan_hak() -> str:
    """Rokada menggeser benteng; hak hilang saat benteng bergerak/tertangkap."""
    fen = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    if mod_fen.fen_setelah_langkah(fen, "e1g1") != (
            "r3k2r/8/8/8/8/8/8/R4RK1 b kq - 1 1"):
        return "rokada salah"
    if mod_fen.fen_setelah_langkah(fen, "h1h8") != (
            "r3k2R/8/8/8/8/8/8/R3K3 b Qq - 0 1"):
        return "hak rokada setelah tangkap benteng salah"
    return ""


def uji_dalam_skak() -> str:
    """Skak terdeteksi (mate) dan tidak pada stalemate/awal."""
    skak = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
    if not mod_fen.dalam_skak(skak):
        return "fool-mate flat harus skak"
    if mod_fen.dalam_skak("7k/5Q2/7K/8/8/8/8/8 b - - 0 1"):
        return "stalemate tak boleh skak"
    if mod_fen.dalam_skak(_AWAL):
        return "posisi awal tak boleh skak"
    return ""


def uji_jadwal_dan_skor() -> str:
    """Warna bertukar tiap game; poin A 1/0.5/0 dari sudut pandang A."""
    jadwal = mod.pasangan_warna(4, "A", "B")
    if jadwal != [("A", "B", True), ("B", "A", False),
                  ("A", "B", True), ("B", "A", False)]:
        return f"jadwal warna salah: {jadwal}"
    skor = mod.Skor()
    for pemenang, a_putih in (("putih", True), ("hitam", True),
                              ("seri", False), ("tak-selesai", True)):
        mod.tambah_skor(skor, mod.HasilGame(_AWAL, pemenang=pemenang), a_putih)
    if (skor.poin_a, skor.poin_b) != (2.0, 2.0):
        return f"poin harus 2-2: {skor}"
    if (skor.menang, skor.seri, skor.kalah, skor.tak_selesai) != (1, 1, 1, 1):
        return f"rincian skor salah: {skor}"
    return ""


def uji_fen_awal_dan_embryo() -> str:
    """Embryo berputar deterministik (benih+indeks); ply-acak seeded."""
    embryo = ["fen_satu/x", "fen_dua/x"]
    if mod.fen_awal_untuk(0, 7, 0, embryo) != "fen_dua/x":
        return "embryo idx0 salah"
    if mod.fen_awal_untuk(1, 7, 0, embryo) != "fen_satu/x":
        return "embryo idx1 salah"
    if mod.fen_awal_untuk(3, 7, 0, None) != _AWAL:
        return "tanpa embryo/acak harus posisi awal"
    satu = mod.fen_awal_untuk(2, 7, 4, None)
    if satu != mod.fen_awal_untuk(2, 7, 4, None) or satu not in mod.PEMBUKAAN:
        return "ply-acak harus deterministik dari daftar pembukaan"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        jalur = folder / "e.json"
        jalur.write_text(json.dumps({"fens": embryo}), encoding="utf-8")
        if mod.baca_embryo(str(jalur)) != embryo:
            return "baca embryo JSON salah"
        jalur.write_text("# komentar\n\n" + embryo[0] + "\n", encoding="utf-8")
        if mod.baca_embryo(str(jalur)) != [embryo[0]]:
            return "baca embryo teks salah"
    return ""


def _uji_mainkan(badan: str, label: str) -> str:
    """Satu game mate-in-1 melawan binari tiruan; log membuktikan giliran."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        log = folder / "panggilan.log"
        binari = _bin_tiruan(folder, "tiruan", badan, log)
        hasil = mod.mainkan_satu(binari, binari, _MATE_AWAL, 3)
        masuk = log.read_text(encoding="utf-8").splitlines()
    if hasil.pemenang != "putih" or hasil.alasan != "mate":
        return f"{label}: harus putih/mate, dapat {hasil.pemenang}/{hasil.alasan}"
    if hasil.langkah != ["a1a8"]:
        return f"{label}: langkah harus [a1a8], dapat {hasil.langkah}"
    if masuk != [_MATE_AWAL, _MATE_SESUDAH]:
        return f"{label}: urutan FEN antar-proses salah: {masuk}"
    return ""


def uji_mainkan_format_baru() -> str:
    """Penjadwal turn format baru: putih jalan, lalu hitam menerima fen-hasil."""
    return _uji_mainkan(_BINCUT_BARU, "format baru")


def uji_mainkan_legacy() -> str:
    """Penjadwal turn legacy: hex saja cukup, driver menerapkan langkah."""
    return _uji_mainkan(_BINCUT_LEGACY, "legacy")


def uji_main_cli_dua_game() -> str:
    """CLI 2 game: rc 0, warna tertukar di PGN, skor A-B seimbang 1-1."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        log = folder / "panggilan.log"
        bin_a = _bin_tiruan(folder, "bin_a", _BINCUT_BARU, log)
        bin_b = _bin_tiruan(folder, "bin_b", _BINCUT_BARU, log)
        embryo = folder / "e.json"
        embryo.write_text(json.dumps([_MATE_AWAL]), encoding="utf-8")
        pgn = folder / "hasil.pgn"
        tangkap = io.StringIO()
        with contextlib.redirect_stdout(tangkap):
            rc = mod.main(["--putih", bin_a, "--hitam", bin_b, "--n", "2",
                           "--kedalaman", "3", "--benih", "7",
                           "--ply-acak", "0", "--embryo", str(embryo),
                           "--keluaran", str(pgn)])
        isi = pgn.read_text(encoding="utf-8")
    if rc != 0:
        return f"main harus rc 0: {rc}"
    if f'[White "{bin_a}"]' not in isi or f'[White "{bin_b}"]' not in isi:
        return "PGN tak memuat pertukaran warna"
    if isi.count("a1a8") != 2 or "1 - 1" not in isi:
        return f"PGN/skor salah:\n{isi}"
    return ""


SEMUA_UJI = (
    uji_urai_format_baru, uji_urai_format_lama_dan_terminal,
    uji_hex_promo_dan_rokada, uji_fen_biasa_ep_dan_promo,
    uji_fen_rokada_dan_hak, uji_dalam_skak, uji_jadwal_dan_skor,
    uji_fen_awal_dan_embryo, uji_mainkan_format_baru, uji_mainkan_legacy,
    uji_main_cli_dua_game,
)


def main() -> int:
    gagal = 0
    for uji in SEMUA_UJI:
        pesan = uji()
        if pesan:
            gagal += 1
            print(f"GAGAL {uji.__name__}: {pesan}")
        else:
            print(f"ok   {uji.__name__}")
    print(f"{'GAGAL' if gagal else 'OK'}: {len(SEMUA_UJI)} uji, {gagal} gagal")
    return 1 if gagal else 0


if __name__ == "__main__":
    raise SystemExit(main())
