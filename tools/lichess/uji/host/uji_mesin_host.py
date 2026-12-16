#!/usr/bin/env python3
"""Uji standalone lapisan host mesin catur (tanpa pytest, tanpa jaringan).

Fokus: parsing keluaran engine (langkah terbaik, skor, kedalaman), bangun
papan dari FEN/UCI, heuristik batas waktu (time trouble, posisi kritis,
keunggulan), sesi mesin persisten yang pulih sendiri, konversi jam ke
milidetik, dan percobaan-ulang langkah sekali per sesi baru.

Jalankan: ``python3 tools/lichess/uji/host/uji_mesin_host.py`` — 0 bila
lulus, 1 bila gagal.
"""

import os
import sys
import tempfile
import time
from datetime import timedelta

sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
)

import chess  # noqa: E402

import mesin  # noqa: E402


class _SesiUji:
    """Sesi palsu: hasil cari berurutan + hitung panggilan cari/tutup."""

    def __init__(self, hasil):
        self.hasil, self.cari_jumlah, self.tutup_jumlah = list(hasil), 0, 0

    def cari(self, *args):
        self.cari_jumlah += 1
        return self.hasil.pop(0) if self.hasil else (None, None)

    def tutup(self):
        self.tutup_jumlah += 1


def uji_parse_langkah() -> None:
    """Baris langkah-terbaik diparsing; penanda terminal menjadi None."""
    contoh = "langkah: 0x.. \nskor cp (berjalan): 35\nlangkah-terbaik: e2e4\nfen-hasil: x\n"
    assert mesin.parse_langkah_terbaik(contoh) == "e2e4"
    assert mesin.parse_langkah_terbaik("langkah-terbaik: (tak-ada)\nfen-hasil: x") is None
    assert mesin.parse_langkah_terbaik("tanpa baris langkah") is None


def uji_papan_dari_fen_dan_langkah() -> None:
    """Papan dibangun dari startpos + UCI; cadangan mate adalah None."""
    papan = mesin.papan_dari(None, ["e2e4", "e7e5", "g1f3"])
    assert papan.turn == chess.BLACK
    assert papan.is_legal(chess.Move.from_uci("b8c6"))

    papan_awal = mesin.papan_dari("startpos", [])
    assert papan_awal.turn == chess.WHITE
    assert len(list(papan_awal.legal_moves)) == 20

    mate = mesin.papan_dari(
        "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3", []
    )
    assert mate.is_checkmate()
    assert mesin.langkah_cadangan(mate) is None


def uji_batas_waktu_time_trouble() -> None:
    """Time trouble: soft <= sisa/4; kap korespondensi 30 dtk; sisa 0 aman."""
    papan = chess.Board()
    soft, hard = mesin.batas_waktu(3000, 300000, 0, papan)
    assert 10 <= soft <= 750, (soft, hard)
    assert soft <= hard <= min(2 * soft, 2700), (soft, hard)
    soft2, hard2 = mesin.batas_waktu(900, 300000, 0, papan)
    assert soft2 <= 225 and hard2 <= 900, (soft2, hard2)
    assert mesin.batas_waktu(0, 0, 0, papan) == (10, 25)
    soft3, hard3 = mesin.batas_waktu(86_400_000, 86_400_000, 0, papan)
    assert soft3 <= hard3 <= 2 * soft3 and soft3 <= 30000, (soft3, hard3)


def uji_batas_waktu_kritis_dan_hemat() -> None:
    """Kena check menaikkan jatah; unggul/lawan-sekarat memangkasnya."""
    tenang = chess.Board()
    kritis = chess.Board(
        "rnbqkbnr/pppp1ppp/8/4p3/7q/5P2/PPPPP1PP/RNBQKBNR w KQkq - 0 2"
    )
    assert kritis.is_check() and not kritis.is_checkmate()
    s_kritis, _ = mesin.batas_waktu(300000, 300000, 0, kritis)
    s_tenang, _ = mesin.batas_waktu(300000, 300000, 0, tenang)
    assert s_kritis > s_tenang, (s_kritis, s_tenang)
    unggul = chess.Board("8/8/8/8/8/2k5/8/2KQ4 w - - 0 1")
    setara = chess.Board("8/8/8/8/8/2k1p3/8/2K1P3 w - - 0 1")
    s_unggul, _ = mesin.batas_waktu(300000, 300000, 0, unggul)
    s_setara, _ = mesin.batas_waktu(300000, 300000, 0, setara)
    assert s_unggul < s_setara, (s_unggul, s_setara)
    s_lawan, _ = mesin.batas_waktu(120000, 4000, 0, tenang)
    s_normal, _ = mesin.batas_waktu(120000, 120000, 0, tenang)
    assert s_lawan < s_normal, (s_lawan, s_normal)

def uji_batas_waktu_taper_pembuka() -> None:
    """Pembuka dipangkas: x0,2 (<=5 langkah), x0,4 (<=10); gim tanpa jam ikut."""
    awal = chess.Board()  # langkah 1: dasar 12000 -> 2400
    soft_awal, _ = mesin.batas_waktu(300000, 300000, 0, awal)
    assert soft_awal == 2400, soft_awal
    tengah = chess.Board("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 6")
    soft_tengah, _ = mesin.batas_waktu(300000, 300000, 0, tengah)
    assert soft_tengah == 4800, soft_tengah
    akhir = chess.Board("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 11")
    soft_akhir, _ = mesin.batas_waktu(300000, 300000, 0, akhir)
    assert soft_akhir == 12000, soft_akhir
    # gim tanpa jam (sentinel API 2^31-1): kap 30 dtk ikut terpangkas di pembuka
    soft_tanpa_jam, _ = mesin.batas_waktu(2147483647, 2147483647, 0, awal)
    assert soft_tanpa_jam == 6000, soft_tanpa_jam


def uji_mesin_persisten_skrip() -> None:
    """Sesi palsu: cari berurutan; yang tidur -> None lalu respawn sehat."""
    isi = (
        "#!/usr/bin/env python3\n"
        "import sys, time\n"
        "for baris in sys.stdin:\n"
        "    if 'TIDUR' in baris:\n"
        "        time.sleep(3)\n"
        "    for teks in ('langkah: 0x1', 'skor cp (berjalan): 10',\n"
        "                 'kedalaman: 7', 'node: 42',\n"
        "                 'langkah-terbaik: e2e4', 'fen-hasil: x',\n"
        "                 'sesi-selesai'):\n"
        "        print(teks, flush=True)\n"
    )
    with tempfile.TemporaryDirectory() as folder:
        skrip = os.path.join(folder, "sesi_palsu.py")
        with open(skrip, "w", encoding="utf-8") as berkas:
            berkas.write(isi)
        os.chmod(skrip, 0o755)
        sesi = mesin.MesinPersisten(skrip)
        assert sesi.cari("fen-normal", 100, 1000) == ("e2e4", 7)
        assert sesi.cari("fen-normal-2", 100, 1000) == ("e2e4", 7)
        mulai = time.monotonic()
        assert sesi.cari("TIDUR", 10, 50) == (None, None)
        assert time.monotonic() - mulai < 5.0
        assert sesi.cari("fen-normal-3", 100, 1000) == ("e2e4", 7)
        sesi.tutup()
    rusak = mesin.MesinPersisten("/tak/ada/biner-mesin")
    assert rusak.cari("x", 10, 10) == (None, None)


def uji_ke_milidetik() -> None:
    """Konversi jam: timedelta/int/None/float negatif -> int ms ≥ 0."""
    assert mesin.ke_milidetik(timedelta(seconds=1.5)) == 1500
    assert mesin.ke_milidetik(timedelta(milliseconds=250)) == 250
    assert mesin.ke_milidetik(None) == 0
    assert mesin.ke_milidetik(250) == 250
    assert mesin.ke_milidetik(-5) == 0
    assert mesin.ke_milidetik(timedelta(seconds=-2)) == 0
    assert mesin.ke_milidetik(2147483647) == 2147483647


def uji_langkah_dari_sesi_retry_sekali() -> None:
    """Gagal/ilegal: retry sekali sesi segar; cadangan beralasan hanya sesudahnya."""
    papan = chess.Board()
    sehat = _SesiUji([("e2e4", 5)])
    assert mesin.langkah_dari_sesi(sehat, papan, 10, 10) == ("e2e4", 5, None) and sehat.cari_jumlah == 1 and sehat.tutup_jumlah == 0
    pulih = _SesiUji([(None, None), ("d2d4", 3)])
    assert mesin.langkah_dari_sesi(pulih, papan, 10, 10) == ("d2d4", 3, None) and pulih.cari_jumlah == 2 and pulih.tutup_jumlah == 1
    ilegal = _SesiUji([("e2e5", 1), ("d2d4", 3)])
    assert mesin.langkah_dari_sesi(ilegal, papan, 10, 10) == ("d2d4", 3, None) and ilegal.cari_jumlah == 2 and ilegal.tutup_jumlah == 1
    gagal = _SesiUji([("e2e5", 1), (None, 2)])
    uci, dalam, alasan = mesin.langkah_dari_sesi(gagal, papan, 10, 10)
    assert alasan == "kedua percobaan sesi gagal" and uci == mesin.langkah_cadangan(papan) and dalam == 2 and gagal.cari_jumlah == 2 and gagal.tutup_jumlah == 1


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_parse_langkah,
        uji_papan_dari_fen_dan_langkah,
        uji_batas_waktu_time_trouble,
        uji_batas_waktu_kritis_dan_hemat,
        uji_batas_waktu_taper_pembuka,
        uji_mesin_persisten_skrip,
        uji_ke_milidetik,
        uji_langkah_dari_sesi_retry_sekali,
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