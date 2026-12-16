#!/usr/bin/env python3
"""Uji mesin keputusan pengawas bot (tanpa pytest, tanpa jaringan).

Yang diuji adalah :class:`pengawas.PelacakMacet` secara murni — daftar
``/api/account/playing`` palsu + waktu monotonic palsu → keputusan macet
atau tidak. Kontraknya: ``isMyTurn`` dengan FEN sama >= batas = macet;
FEN berubah/giliran lawan/gim hilang mereset hitungan; poll API gagal
(``None``) tidak pernah memicu restart dan tidak merusak hitungan;
``tandai_restart`` mencegah penekanan ulang sesudah restart.

Jalankan: ``python3 tools/lichess/pengawas/uji_pengawas.py`` (0 lulus, 1 gagal).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pengawas as modul_pengawas  # noqa: E402

FEN_A = "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"
FEN_B = "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 0 2"


def _entri(gid: str = "g1", fen: str = FEN_A, giliran_kita: bool = True) -> dict:
    """Satu entri nowPlaying palsu."""
    return {"gameId": gid, "fen": fen, "isMyTurn": giliran_kita}


def uji_macat_terdeteksi_sesudah_batas() -> None:
    """FEN diam + giliran kita: belum macet sebelum batas, macet sesudahnya."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    daftar = [_entri()]
    assert pelacak.periksa(daftar, 1000.0) is None  # timer mulai di sini
    assert pelacak.periksa(daftar, 1290.0) is None  # 290 dtk < 300
    assert pelacak.periksa(daftar, 1310.0) == "g1"  # 310 dtk >= 300


def uji_fen_berubah_mereset_hitungan() -> None:
    """FEN berubah di tengah jalan: hitungan mulai lagi dari nol."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    assert pelacak.periksa([_entri(fen=FEN_A)], 1000.0) is None
    assert pelacak.periksa([_entri(fen=FEN_B)], 1200.0) is None  # reset di 1200
    assert pelacak.periksa([_entri(fen=FEN_B)], 1450.0) is None  # baru 250 dtk
    assert pelacak.periksa([_entri(fen=FEN_B)], 1510.0) == "g1"  # 310 dtk


def uji_bukan_giliran_tak_pernah_macat() -> None:
    """Giliran lawan tak pernah macet, berapa lama pun menunggu."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    for kini in (1000.0, 2000.0, 9000.0):
        assert pelacak.periksa([_entri(giliran_kita=False)], kini) is None


def uji_api_gagal_none_tak_macat_dan_tak_mereset() -> None:
    """Poll gagal (None): tak ada restart, hitungan lama utuh sesudahnya."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    daftar = [_entri()]
    assert pelacak.periksa(daftar, 1000.0) is None
    assert pelacak.periksa(None, 5000.0) is None  # API mati: diam, bukan macet
    # hitungan sejak 1000 masih berlaku: API pulih di 1310 → macet
    assert pelacak.periksa(daftar, 1310.0) == "g1"


def uji_tandai_restart_cegah_penekan_ulang() -> None:
    """Sesudah restart, gim sama ditekan 2x batas (backoff restart#1)."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    daftar = [_entri()]
    assert pelacak.periksa(daftar, 1000.0) is None
    assert pelacak.periksa(daftar, 1310.0) == "g1"
    pelacak.tandai_restart("g1", 1310.0)  # tekan sampai 1310 + 600 = 1910
    assert pelacak.periksa(daftar, 1400.0) is None  # timer baru mulai
    assert pelacak.periksa(daftar, 1710.0) is None  # diam 310 tapi ditekan
    assert pelacak.periksa(daftar, 1920.0) == "g1"  # penekanan lewat


def uji_backoff_restart_mengganda_per_gim() -> None:
    """Restart ke-n menekan 2**n x batas; gim beracun tak memicu restart terus."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=100.0)
    daftar = [_entri(gid="racun", fen=FEN_A)]
    assert pelacak.periksa(daftar, 1000.0) is None
    assert pelacak.periksa(daftar, 1110.0) == "racun"
    pelacak.tandai_restart("racun", 1110.0)  # n=1: tekan sampai 1310
    assert pelacak.ditekan("racun", 1300.0)
    assert pelacak.sisa_tekan("racun", 1210.0) == 100.0
    assert pelacak.gim_ditekan(1300.0) == ["racun"]
    assert pelacak.periksa(daftar, 1200.0) is None  # timer mulai lagi
    assert pelacak.periksa(daftar, 1300.0) is None  # diam 100 tapi ditekan
    assert pelacak.periksa(daftar, 1320.0) == "racun"  # penekanan lewat
    pelacak.tandai_restart("racun", 1320.0)  # n=2: tekan sampai 1720
    assert pelacak.periksa(daftar, 1400.0) is None  # timer mulai lagi
    assert pelacak.periksa(daftar, 1600.0) is None  # diam 200 tapi ditekan
    assert pelacak.periksa(daftar, 1730.0) == "racun"  # penekanan ke-2 lewat


def uji_fen_berubah_membersihkan_backoff() -> None:
    """FEN bergerak: penekanan + hitungan restart dibuang seketika."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=100.0)
    assert pelacak.periksa([_entri(fen=FEN_A)], 1000.0) is None
    assert pelacak.periksa([_entri(fen=FEN_A)], 1110.0) == "g1"
    pelacak.tandai_restart("g1", 1110.0)  # tekan sampai 1310
    assert pelacak.periksa([_entri(fen=FEN_B)], 1200.0) is None
    assert not pelacak.ditekan("g1", 1250.0)
    # FEN baru diam 100 dtk → macet lagi meski penekanan lama s/d 1310
    assert pelacak.periksa([_entri(fen=FEN_B)], 1300.0) == "g1"


def uji_gim_hilang_membersihkan_backoff() -> None:
    """Gim hilang dari daftar: penekanan + hitungan restart ikut dibuang."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=100.0)
    assert pelacak.periksa([_entri()], 1000.0) is None
    assert pelacak.periksa([_entri()], 1110.0) == "g1"
    pelacak.tandai_restart("g1", 1110.0)
    assert pelacak.periksa([], 1200.0) is None  # gim hilang
    assert not pelacak.ditekan("g1", 1200.0)
    assert pelacak.jumlah_restart.get("g1", 0) == 0


def uji_gim_hilang_membersihkan_hitungan() -> None:
    """Gim yang hilang dari daftar dibuang; muncul lagi mulai dari nol."""
    pelacak = modul_pengawas.PelacakMacet(batas_macat_detik=300.0)
    assert pelacak.periksa([_entri()], 1000.0) is None
    assert pelacak.periksa([], 1100.0) is None  # gim selesai/hilang
    assert pelacak.periksa([_entri()], 5000.0) is None  # hitungan baru di 5000
    assert pelacak.periksa([_entri()], 5290.0) is None
    assert pelacak.periksa([_entri()], 5310.0) == "g1"


class _ResponsPalsu:
    """Respons urlopen palsu: json.load membaca lewat read()."""

    def __init__(self, teks: str) -> None:
        self.teks = teks

    def __enter__(self):
        """Masuk konteks ``with`` seperti respons asli."""
        return self

    def __exit__(self, *_abal) -> bool:
        """Keluar konteks tanpa menelan eksepsi."""
        return False

    def read(self) -> str:
        """Isi respons JSON palsu."""
        return self.teks


def uji_ambil_bermain_mengurai_respons_dict() -> None:
    """Respons API dict {nowPlaying} terurai; non-dict/token kosong → None.

    Regresi yang dicegah: pemeriksaan tipe pada respons JSON harus
    ``dict`` — respons API selalu objek JSON, bukan list.
    """
    import pelacak as modul_pelacak

    def urlopen_palsu(isi: str):
        """Callable urlopen palsu yang mengembalikan _ResponsPalsu(isi)."""
        def _palsu(*_abal, **_kw):
            return _ResponsPalsu(isi)

        return _palsu

    asli = modul_pelacak.urllib.request.urlopen
    try:
        modul_pelacak.urllib.request.urlopen = urlopen_palsu(
            '{"nowPlaying": [{"gameId": "g1"}]}')
        assert modul_pelacak.ambil_bermain("token-palsu") == [{"gameId": "g1"}]
        modul_pelacak.urllib.request.urlopen = urlopen_palsu("[1, 2]")
        assert modul_pelacak.ambil_bermain("token-palsu") is None
    finally:
        modul_pelacak.urllib.request.urlopen = asli
    assert modul_pelacak.ambil_bermain("") is None


def uji_perintah_bot_selalu_termasuk_bot_py():
    """Argumen teruskan adalah argumen bot, bukan perintah bebas.

    Regresi blocker deploy: sisa ``['--mesin', ...]`` tanpa ``bot.py``
    membuat Popen mengeksekusi ``--mesin`` sebagai program.
    """
    import os
    import sys

    from pengawas import argumen_baris, perintah_bot

    penuh = perintah_bot([])
    assert penuh[0] == sys.executable
    assert penuh[1] == "-u"  # log anak tak ter-buffer penuh di berkas (bot diam semu)
    assert penuh[2].endswith(os.path.join("lichess", "bot.py"))
    assert len(penuh) == 3
    terus = perintah_bot(["--mesin", "/m", "--model", "/k"])
    assert terus[:3] == penuh
    assert terus[3:] == ["--mesin", "/m", "--model", "/k"]
    _, sisa = argumen_baris(["--dry-run", "--", "--mesin", "/m"])
    assert sisa == ["--mesin", "/m"]
    _, sisa_kosong = argumen_baris(["--batas-macat", "60"])
    assert sisa_kosong == []


def main() -> int:
    """Jalankan semua fungsi uji_*; 0 lulus, 1 gagal."""
    uji = [
        uji_macat_terdeteksi_sesudah_batas,
        uji_fen_berubah_mereset_hitungan,
        uji_bukan_giliran_tak_pernah_macat,
        uji_api_gagal_none_tak_macat_dan_tak_mereset,
        uji_tandai_restart_cegah_penekan_ulang,
        uji_gim_hilang_membersihkan_hitungan,
        uji_perintah_bot_selalu_termasuk_bot_py,
        uji_backoff_restart_mengganda_per_gim,
        uji_fen_berubah_membersihkan_backoff,
        uji_gim_hilang_membersihkan_backoff,
        uji_ambil_bermain_mengurai_respons_dict,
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
