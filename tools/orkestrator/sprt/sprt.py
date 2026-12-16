"""Kestrel — gerbang SPRT: promosi kandidat hanya pada bukti sekuensial cukup.

SPRT Wald trinomial: tiap permainan unik menambah LLR untuk
``elo>=elo1`` melawan ``elo<=elo0`` (default 15 vs 0, alfa=beta=0.05):
terima_h1 bila LLR >= ln((1-beta)/alfa) DAN unik selesai >= min_unik_h1
(default 30); terima_h0 bila LLR <= ln(beta/(1-alfa)); di cap maks_game
putusan ``belum_terputus`` — tidak pernah mempromosikan. Model: skor
harapan p=1/(1+10^(-elo/400)), laju seri d diestimasi berjalan (jepit
[0.05, 0.85]); P(menang)=p-d/2, P(seri)=d, P(kalah)=1-p-d/2.

Tak-selesai (termasuk gagal/timeout proses) dan duplikat (kunci langkah+
warna kandidat) dikeluarkan dari LLR. Keluaran JSONL per permainan
(flush+fsync) dan JSON verdict (parameter, skor unik, LLR, Elo+CI95,
SHA-256 binari+suite) agar putusan dapat diaudit/direproduksi.
Kode keluar 0 HANYA pada terima_h1; selain itu 1.
Matematika inti (UjiSPRT) ada di sprt_inti.py satu folder ini.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "duel_ab"))
from duel_ab import HasilGame, baca_embryo, mainkan_satu  # noqa: E402
from sprt_inti import (BELUM, KALAH, LANJUT, MENANG, SERI, TAK_SELESAI,  # noqa: E402
                       TERIMA_H0, TERIMA_H1, UjiSPRT, kunci_unik)  # re-export


def klasifikasi(hasil: HasilGame, kandidat_putih: bool) -> str:
    """Petakan HasilGame duel_ab ke sudut pandang kandidat.

    Kegagalan proses (``gagal:...``, termasuk timeout per langkah) menjadi
    tak-selesai: mesin yang lambat sesaat bukan bukti kandidat lebih lemah.
    """
    if hasil.pemenang == "seri":
        return SERI
    if hasil.pemenang == "tak-selesai" or hasil.alasan.startswith("gagal:"):
        return TAK_SELESAI
    return MENANG if (hasil.pemenang == "putih") == kandidat_putih else KALAH


def sha256_berkas(path: str) -> str:
    """SHA-256 berkas binari/suite untuk audit reproduksi verdict."""
    jejak = hashlib.sha256()
    with open(path, "rb") as berkas:
        for blok in iter(lambda: berkas.read(65536), b""):
            jejak.update(blok)
    return jejak.hexdigest()


def _ada_binari(nama: str) -> bool:
    """True bila binari ada sebagai path atau di PATH."""
    return Path(nama).exists() or shutil.which(nama) is not None


def _sekarang() -> str:
    """Cap waktu UTC ISO-8601 untuk log/verdict."""
    return datetime.now(timezone.utc).isoformat()

def _sha256_suite(path: str, suite: list[str]) -> str:
    """SHA-256 suite: byte berkas bila terbaca, selain itu gabungan FEN."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return hashlib.sha256("\n".join(suite).encode()).hexdigest()


def jalankan(args: argparse.Namespace) -> int:
    """Mainkan pasangan suite sampai status terminal atau budget habis."""
    suite = baca_embryo(args.suite)
    if not suite:
        print("gagal: suite kosong/tak terbaca", file=sys.stderr)
        return 1
    for binari in (args.kandidat, args.incumbent):
        if not _ada_binari(binari):
            print(f"gagal: binari tak ditemukan: {binari}", file=sys.stderr)
            return 1
    uji = UjiSPRT(args.elo0, args.elo1, args.alfa, args.beta,
                  args.maks_game, args.min_unik_h1)
    timeout = None if args.timeout_per_langkah == 0 else args.timeout_per_langkah
    cap_main = args.maks_main or args.maks_game * 3
    terlihat: set[tuple[tuple[str, ...], str]] = set()
    mulai = _sekarang()
    dimainkan = 0
    deret_tak_baru = 0  # rentetan gim tanpa bukti unik selesai baru
    with open(args.log, "a", encoding="utf-8") as log:
        while uji.status == LANJUT and dimainkan < cap_main:
            fen = suite[(dimainkan // 2) % len(suite)]
            kandidat_putih = dimainkan % 2 == 0  # pasangan: tiap FEN dua warna
            dimainkan += 1
            bin_putih, bin_hitam = ((args.kandidat, args.incumbent)
                                    if kandidat_putih
                                    else (args.incumbent, args.kandidat))
            hg = mainkan_satu(bin_putih, bin_hitam, fen, args.kedalaman,
                              300, timeout)
            hasil = klasifikasi(hg, kandidat_putih)
            warna = "putih" if kandidat_putih else "hitam"
            kunci = kunci_unik(hg.langkah, warna)
            dup = hasil != TAK_SELESAI and kunci in terlihat
            if hasil != TAK_SELESAI and not dup:
                terlihat.add(kunci)
            status = uji.perbarui(hasil, dup)
            deret_tak_baru = (0 if hasil != TAK_SELESAI and not dup
                              else deret_tak_baru + 1)
            rekor = {"idx": dimainkan, "fen": fen, "warna_kandidat": warna,
                     "langkah": hg.langkah, "hasil": hasil, "alasan": hg.alasan,
                     "unik": not dup, "llr": round(uji.llr, 6),
                     "status": status, "waktu_utc": _sekarang()}
            log.write(json.dumps(rekor, ensure_ascii=False) + "\n")
            log.flush()
            os.fsync(log.fileno())  # run yang mati tetap meninggalkan jejak
            print(f"game {dimainkan}: {hasil} llr={uji.llr:.3f} "
                  f"unik={uji.unik_selesai} status={status}", flush=True)
            if deret_tak_baru >= 2 * len(suite):
                print("suite habis: satu siklus penuh tanpa gim unik baru")
                break
    ci = uji.ci95_elo()
    verdict = {
        "status": BELUM if uji.status == LANJUT else uji.status, "llr": uji.llr,
        "batas_bawah": uji.batas_bawah, "batas_atas": uji.batas_atas,
        "params": {"elo0": args.elo0, "elo1": args.elo1, "alfa": args.alfa,
                   "beta": args.beta, "kedalaman": args.kedalaman,
                   "maks_game": args.maks_game,
                   "min_unik_h1": args.min_unik_h1, "maks_main": cap_main},
        "skor_unik": {"menang": uji.menang, "seri": uji.seri, "kalah": uji.kalah},
        "tak_selesai": uji.tak_selesai, "duplikat": uji.duplikat,
        "dimainkan": dimainkan,
        "elo_estimasi": uji.elo_estimasi(),
        "ci95_elo": list(ci) if ci else None,
        "sha256": {"kandidat": sha256_berkas(args.kandidat),
                   "incumbent": sha256_berkas(args.incumbent),
                   "suite": _sha256_suite(args.suite, suite)},
        "mulai_utc": mulai, "selesai_utc": _sekarang(),
    }
    teks = json.dumps(verdict, ensure_ascii=False, indent=2)
    if args.verdict:
        Path(args.verdict).write_text(teks + "\n", encoding="utf-8")
    print(teks)
    return 0 if uji.status == TERIMA_H1 else 1


def main(argv: list[str] | None = None) -> int:
    """Titik masuk CLI gerbang SPRT (lihat ``--help``)."""
    parser = argparse.ArgumentParser(
        description="gate SPRT dua binari: promosi hanya pada terima_h1")
    parser.add_argument("--kandidat", required=True, help="binari kandidat (A)")
    parser.add_argument("--incumbent", required=True, help="binari incumbent (B)")
    parser.add_argument("--suite", required=True,
                        help="berkas FEN awal (JSON/text, format baca_embryo)")
    parser.add_argument("--log", default="/tmp/gate-sprt.jsonl",
                        help="JSONL per permainan (append, fsync per baris)")
    parser.add_argument("--verdict", help="tulis JSON verdict ke berkas ini")
    parser.add_argument("--kedalaman", type=int, default=6)
    parser.add_argument("--elo0", type=float, default=0.0)
    parser.add_argument("--elo1", type=float, default=15.0)
    parser.add_argument("--alfa", type=float, default=0.05)
    parser.add_argument("--beta", type=float, default=0.05)
    parser.add_argument("--maks-game", type=int, default=400,
                        help="cap permainan unik selesai sebelum belum_terputus")
    parser.add_argument("--min-unik-h1", type=int, default=30)
    parser.add_argument("--maks-main", type=int, default=0,
                        help="cap total permainan dimainkan (0 = 3x maks-game)")
    parser.add_argument("--timeout-per-langkah", type=float, default=120,
                        help="detik per langkah (0 = tanpa batas); timeout=lari-tak-selesai")
    args = parser.parse_args(argv)
    if args.elo1 <= args.elo0 or args.kedalaman < 1 or args.maks_game < 1:
        parser.error("--elo1 harus > --elo0; kedalaman/maks-game >= 1")
    return jalankan(args)


if __name__ == "__main__":
    raise SystemExit(main())
