"""Kestrel MK1 — duel A/B antar-BINARI: dua proses mesin bermain game penuh.

Driver ini memasang dua binari mesin sebagai lawan: tiap ply ia menjalankan
``<binari> cari <fen> <kedalaman>`` pada proses sisi yang bergerak, membaca
``langkah-terbaik`` + ``fen-hasil``, lalu mengirim FEN baru itu ke proses
lawan. Biner lama (tanpa dua baris itu) tetap didukung lewat fallback:
``langkah: 0x<hex>`` didekode (dari 6 bit, ke 6 bit, jenis 4 bit; a1 = 0)
dan langkah diterapkan ke FEN di sini — castling, en-passant, promosi, hak
rokada, dan hitungan separuh/penuh ikut diperbarui. Skor tidak pernah
diambil dari mesin: pemenang ditentukan di sini (tak ada langkah + skak =
mate; tak ada langkah tanpa skak = stalemate; separuh >= 100 = seri;
batas ply = tak selesai). Warna ditukar tiap permainan supaya tak ada
keuntungan sisi yang sistematis, dan skor dilaporkan dari sudut pandang
binari pertama (A, ``--putih`` pada permainan pertama).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from fen_ab import dalam_skak, fen_setelah_langkah, kotak_ke_teks, urai_fen  # noqa: E402

# Posisi awal baku dan pembukaan bawaan (salinan daftar di devices/mesin).
FEN_AWAL = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
PEMBUKAAN = (
    FEN_AWAL,
    "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 4",
    "rnbqkb1r/pp1ppppp/5n2/2p5/4P3/2N5/PPPP1PPP/R1BQKBNR w KQkq - 2 4",
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
)
SEPARUH_REMIS = 100  # separuh-langkah >= ini berarti seri (aturan 50 langkah)
_PROMO = "nbrq"  # aksara promosi menurut jenis 5..8: kuda, gajah, benteng, ratu
_POLA_TERBAIK = re.compile(r"^langkah-terbaik:\s*(\S+)", re.M)
_POLA_FEN_HASIL = re.compile(r"^fen-hasil:\s*(.+)$", re.M)
_POLA_HEX = re.compile(r"^langkah:\s*0[xX]([0-9a-fA-F]+)", re.M)
_TAK_ADA = {"(tak-ada)", "tak-ada", "none", "-", "0000"}


@dataclass(frozen=True)
class HasilCari:
    """Satu jawaban ``cari``: langkah UCI (atau None), fen-hasil opsional."""

    langkah: str | None
    fen_hasil: str | None = None


@dataclass
class HasilGame:
    """Satu permainan selesai: urutan langkah UCI, hasil, dan alasannya."""

    fen_awal: str
    langkah: list[str] = field(default_factory=list)
    fen_akhir: str = ""
    pemenang: str = "tak-selesai"  # putih | hitam | seri | tak-selesai
    alasan: str = "batas-ply"


@dataclass
class Skor:
    """Skor duel dari sudut pandang A (binari pertama)."""

    poin_a: float = 0.0
    poin_b: float = 0.0
    menang: int = 0
    seri: int = 0
    kalah: int = 0
    tak_selesai: int = 0
    permainan: int = 0



def langkah_dari_hex(kode: int) -> str | None:
    """Kode langkah mentah 16-bit menjadi UCI; 0 (tak ada) menjadi None."""
    if kode == 0:
        return None
    uci = kotak_ke_teks(kode & 63) + kotak_ke_teks((kode >> 6) & 63)
    jenis = (kode >> 12) & 15
    return uci + _PROMO[jenis - 5] if jenis >= 5 else uci


def urai_keluaran(teks: str) -> HasilCari:
    """Baca jawaban ``cari``: format baru bila ada, selain itu hex lama."""
    cocok = _POLA_FEN_HASIL.search(teks)
    fen_hasil = cocok.group(1).strip() if cocok else None
    cocok = _POLA_TERBAIK.search(teks)
    if cocok:
        mentah = cocok.group(1).strip()
        return HasilCari(None if mentah in _TAK_ADA else mentah, fen_hasil)
    cocok = _POLA_HEX.search(teks)
    if cocok:
        return HasilCari(langkah_dari_hex(int(cocok.group(1), 16)), fen_hasil)
    raise ValueError("keluaran cari tak dikenali (langkah-terbaik/hex hilang)")



def jalankan_cari(binari: str, fen: str, kedalaman: int,
                  timeout: float | None = None) -> HasilCari:
    """Satu proses ``<binari> cari <fen> <kedalaman>``; keluaran diurai."""
    jalan = subprocess.run([binari, "cari", fen, str(kedalaman)],
                           capture_output=True, text=True, timeout=timeout,
                           check=False)
    if jalan.returncode != 0:
        potongan = (jalan.stderr or jalan.stdout or "").strip().splitlines()
        raise RuntimeError(f"{binari} cari gagal (rc={jalan.returncode})"
                           + (f": {potongan[0]}" if potongan else ""))
    return urai_keluaran(jalan.stdout)


def mainkan_satu(bin_putih: str, bin_hitam: str, fen_awal: str, kedalaman: int,
                 ply_maks: int = 300, timeout: float | None = None) -> HasilGame:
    """Mainkan satu permainan penuh; proses bergantian yang bergerak."""
    hasil = HasilGame(fen_awal=fen_awal)
    fen = fen_awal
    for _ in range(ply_maks):
        _, sisi, _, _, separuh, _ = urai_fen(fen)
        binari = bin_putih if sisi == "w" else bin_hitam
        lawan = "hitam" if sisi == "w" else "putih"
        try:
            jawaban = jalankan_cari(binari, fen, kedalaman, timeout)
        except Exception as galat:  # proses gagal/timeout: sisi itu kalah
            hasil.pemenang, hasil.alasan = lawan, f"gagal:{galat}"
            break
        if jawaban.langkah is None:  # terminal: mate bila skak, selain itu seri
            if dalam_skak(fen):
                hasil.pemenang, hasil.alasan = lawan, "mate"
            else:
                hasil.pemenang, hasil.alasan = "seri", "stalemate"
            break
        fen = jawaban.fen_hasil or fen_setelah_langkah(fen, jawaban.langkah)
        hasil.langkah.append(jawaban.langkah)
        if urai_fen(fen)[4] >= SEPARUH_REMIS:
            hasil.pemenang, hasil.alasan = "seri", "50-langkah"
            break
    hasil.fen_akhir = fen
    return hasil


def pasangan_warna(n: int, bin_a: str, bin_b: str) -> list[tuple[str, str, bool]]:
    """Jadwal warna: permainan 0 A putih, lalu bertukar tiap permainan."""
    return [(bin_a, bin_b, True) if i % 2 == 0 else (bin_b, bin_a, False)
            for i in range(n)]


def tambah_skor(skor: Skor, hasil: HasilGame, a_putih: bool) -> Skor:
    """Akumulasi poin A (1/0.5/0); tak-selesai tetap dihitung seri di poin."""
    skor.permainan += 1
    if hasil.pemenang == "tak-selesai":
        skor.tak_selesai += 1
        skor.poin_a += 0.5
        skor.poin_b += 0.5
    elif hasil.pemenang == "seri":
        skor.seri += 1
        skor.poin_a += 0.5
        skor.poin_b += 0.5
    elif (hasil.pemenang == "putih") == a_putih:
        skor.menang += 1
        skor.poin_a += 1
    else:
        skor.kalah += 1
        skor.poin_b += 1
    return skor


def baca_embryo(path: str) -> list[str]:
    """Baca daftar FEN awal: JSON (``fen``/``fens``) atau teks satu per baris."""
    teks = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(teks)
    except json.JSONDecodeError:
        data = [b for b in (baris.strip() for baris in teks.splitlines())
                if b and not b.startswith("#") and "/" in b.split()[0]]
    if isinstance(data, dict):
        isi = data.get("fens") or data.get("posisi") or data.get("fen")
        data = [isi] if isinstance(isi, str) else isi or []
    fens = []
    for item in data or []:
        fen = item.get("fen") if isinstance(item, dict) else item
        if isinstance(fen, str) and "/" in fen.split()[0]:
            fens.append(" ".join(fen.split()))
    if not fens:
        raise ValueError(f"embryo {path} tak memuat FEN yang sah")
    return fens


def fen_awal_untuk(indeks: int, benih: int, ply_acak: int,
                   embryo: list[str] | None) -> str:
    """FEN awal per permainan: embryo > pembukaan seeded > posisi awal."""
    if embryo:
        return embryo[(benih + indeks) % len(embryo)]
    if ply_acak > 0:
        acak = random.Random(benih * 2654435761 + indeks)
        return PEMBUKAAN[acak.randrange(len(PEMBUKAAN))]
    return FEN_AWAL


def tulis_pgn(path: str, daftar: list[tuple[str, str, HasilGame]],
              skor: Skor, bin_a: str, bin_b: str) -> None:
    """Tulis PGN semua permainan + ringkasan skor A di akhir berkas."""
    simbol = {"putih": "1-0", "hitam": "0-1"}
    baris = []
    for bin_putih, bin_hitam, hasil in daftar:
        _, sisi_awal, _, _, _, penuh_awal = urai_fen(hasil.fen_awal)
        baris += [f'[White "{bin_putih}"]', f'[Black "{bin_hitam}"]',
                  f'[Result "{simbol.get(hasil.pemenang, "1/2-1/2")}"]']
        if hasil.fen_awal != FEN_AWAL:
            baris.append(f'[FEN "{hasil.fen_awal}"]')
        nomor, giliran_w = penuh_awal, sisi_awal == "w"
        teks = []
        for uci in hasil.langkah:
            teks.append(f"{nomor}. {uci}" if giliran_w else f"{nomor}... {uci}")
            nomor, giliran_w = (nomor, False) if giliran_w else (nomor + 1, True)
        baris.append(" ".join(teks + [simbol.get(hasil.pemenang, "1/2-1/2")]))
        baris.append("")
    baris.append("{" + format_skor(skor, bin_a, bin_b) + "}")
    Path(path).write_text("\n".join(baris) + "\n", encoding="utf-8")


def format_skor(skor: Skor, bin_a: str, bin_b: str) -> str:
    """Satu baris ringkasan dari sudut pandang A."""
    return (f"skor: {bin_a} {skor.poin_a:g} - {skor.poin_b:g} {bin_b} "
            f"(menang {skor.menang}, seri {skor.seri}, kalah {skor.kalah}, "
            f"tak-selesai {skor.tak_selesai}, dari {skor.permainan} permainan)")


def main(argv: list[str] | None = None) -> int:
    """Titik masuk CLI duel dua binari (lihat ``--help``)."""
    parser = argparse.ArgumentParser(
        description="duel game-vs-game dua binari mesin (A/B)")
    parser.add_argument("--putih", required=True, help="binari A (putih di game 1)")
    parser.add_argument("--hitam", required=True, help="binari B (hitam di game 1)")
    parser.add_argument("--n", type=int, default=20, help="jumlah permainan")
    parser.add_argument("--kedalaman", type=int, default=4)
    parser.add_argument("--benih", type=int, default=7)
    parser.add_argument("--ply-acak", type=int, default=0,
                        help=">0: pembukaan awal dipilih seeded per permainan")
    parser.add_argument("--ply-maks", type=int, default=300)
    parser.add_argument("--embryo", help="berkas JSON/text berisi FEN awal")
    parser.add_argument("--keluaran", default="duel_ab.pgn", help="berkas PGN")
    parser.add_argument("--timeout", type=float, default=600,
                        help="batas detik per langkah (0 = tanpa batas)")
    args = parser.parse_args(argv)
    if args.n < 1 or args.kedalaman < 1 or args.ply_maks < 1:
        parser.error("--n/--kedalaman/--ply-maks harus >= 1")
    for binari in (args.putih, args.hitam):
        if not Path(binari).exists() and not _di_path(binari):
            print(f"gagal: binari tak ditemukan: {binari}", file=sys.stderr)
            return 1
    embryo = baca_embryo(args.embryo) if args.embryo else None
    timeout = None if args.timeout == 0 else args.timeout
    skor, daftar = Skor(), []
    jadwal = pasangan_warna(args.n, args.putih, args.hitam)
    for idx, (bin_putih, bin_hitam, a_putih) in enumerate(jadwal):
        fen0 = fen_awal_untuk(idx, args.benih, args.ply_acak, embryo)
        hasil = mainkan_satu(bin_putih, bin_hitam, fen0, args.kedalaman,
                             args.ply_maks, timeout)
        tambah_skor(skor, hasil, a_putih)
        daftar.append((bin_putih, bin_hitam, hasil))
        print(f"game {idx + 1}: putih={bin_putih} hitam={bin_hitam} "
              f"hasil={hasil.pemenang} ply={len(hasil.langkah)} "
              f"alasan={hasil.alasan} skorA={skor.poin_a:g}-{skor.poin_b:g}")
    tulis_pgn(args.keluaran, daftar, skor, args.putih, args.hitam)
    print(format_skor(skor, args.putih, args.hitam))
    print(f"keluaran: {args.keluaran}")
    return 0


def _di_path(nama: str) -> bool:
    """True bila ``nama`` bisa ditemukan di PATH (tanpa impor shutil)."""
    return any(Path(entri, nama).exists()
               for entri in os.environ.get("PATH", "").split(":"))


if __name__ == "__main__":
    raise SystemExit(main())
