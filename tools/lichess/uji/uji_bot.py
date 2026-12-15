#!/usr/bin/env python3
"""Uji standalone bot Lichess (tanpa pytest, tanpa jaringan).

Jalankan: ``python3 tools/lichess/uji/uji_bot.py`` — mengembalikan 0 bila
lulus, 1 bila gagal. Mencakup pemuatan token, matriks kebijakan
terima/tolak, parsing keluaran mesin, dan konstruksi papan.
"""

import os
import sys
import tempfile
import time
from datetime import timedelta

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
)

import chess  # noqa: E402

import klien  # noqa: E402
import kebijakan  # noqa: E402
import mesin  # noqa: E402


def tantangan_contoh(**ubah) -> dict:
    """Bangun payload tantangan baku, lalu terapkan perubahan kunci."""
    dasar = {
        "id": "uji123",
        "direction": "in",
        "rated": True,
        "speed": "blitz",
        "variant": {"key": "standard"},
        "timeControl": {"type": "clock", "limit": 300, "increment": 3},
        "challenger": {"id": "lawan", "username": "lawan", "title": "BOT"},
    }
    dasar.update(ubah)
    return dasar


def uji_token_dari_lingkungan() -> None:
    """Token dari variabel lingkungan menang atas berkas .env."""
    lama = os.environ.get("LICHESS_TOKEN")
    os.environ["LICHESS_TOKEN"] = "token-uji-lokal"
    try:
        assert klien.baca_token_bebas() == "token-uji-lokal"
    finally:
        if lama is None:
            os.environ.pop("LICHESS_TOKEN", None)
        else:
            os.environ["LICHESS_TOKEN"] = lama


def uji_kebijakan_hanya_bot() -> None:
    """Manusia ditolak onlyBot; bot baku diterima bersih."""
    konfig = kebijakan.KonfigurasiKebijakan()
    manusia = tantangan_contoh(
        challenger={"id": "manusia", "username": "manusia", "title": ""}
    )
    terima, alasan = kebijakan.keputusan(manusia, konfig)
    assert not terima and alasan == "onlyBot", (terima, alasan)

    terima, alasan = kebijakan.keputusan(tantangan_contoh(), konfig)
    assert terima and alasan == "", (terima, alasan)


def uji_kebijakan_varian_dan_laju() -> None:
    """Varian asing → variant; ultraBullet → tooFast; korespondensi → tooSlow."""
    konfig = kebijakan.KonfigurasiKebijakan()
    kasus = [
        (tantangan_contoh(variant={"key": "atomic"}), "variant"),
        (tantangan_contoh(speed="ultraBullet"), "tooFast"),
        (
            tantangan_contoh(
                speed="correspondence",
                timeControl={"type": "correspondence", "daysPerTurn": 2},
            ),
            "tooSlow",
        ),
    ]
    for payload, alasan_harap in kasus:
        terima, alasan = kebijakan.keputusan(payload, konfig)
        assert not terima and alasan == alasan_harap, (payload, alasan)


def uji_kebijakan_rating_dan_batas_jam() -> None:
    """Rating tak diinginkan → rated; jam di luar batas → timeControl."""
    tolak_rating = kebijakan.KonfigurasiKebijakan(terima_rated=False)
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), tolak_rating)
    assert not terima and alasan == "rated", (terima, alasan)

    batas = kebijakan.KonfigurasiKebijakan(jam_maksimum_dtk=180)
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), batas)
    assert not terima and alasan == "timeControl", (terima, alasan)


def uji_kebijakan_sibuk() -> None:
    """Permainan aktif membuat semua tantangan ditunda (later)."""
    konfig = kebijakan.KonfigurasiKebijakan()
    terima, alasan = kebijakan.keputusan(tantangan_contoh(), konfig, sibuk=True)
    assert not terima and alasan == "later", (terima, alasan)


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

def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_token_dari_lingkungan,
        uji_kebijakan_hanya_bot,
        uji_kebijakan_varian_dan_laju,
        uji_kebijakan_rating_dan_batas_jam,
        uji_kebijakan_sibuk,
        uji_parse_langkah,
        uji_papan_dari_fen_dan_langkah,
        uji_batas_waktu_time_trouble,
        uji_batas_waktu_kritis_dan_hemat,
        uji_mesin_persisten_skrip,
        uji_ke_milidetik,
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
