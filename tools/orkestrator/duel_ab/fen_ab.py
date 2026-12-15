"""Kestrel MK1 — utilitas FEN untuk duel A/B antar-binari.

Bagian murni dari driver ``duel_ab``: uraian FEN, penerapan satu langkah
UCI ke FEN (fallback untuk binari lama tanpa ``fen-hasil``), dan deteksi
skak untuk membedakan mate dari stalemate. Tanpa efek samping, tanpa
proses — semua dapat diuji langsung. Konvensi kotak mengikuti mesin:
a1 = 0 … h8 = 63.
"""
from __future__ import annotations

_BENTENG_ROK = {6: (7, 5), 2: (0, 3), 62: (63, 61), 58: (56, 59)}  # ke -> (benteng asal, tujuan)
_HAK_KOTAK = {0: "Q", 7: "K", 56: "q", 63: "k"}  # kotak benteng asal -> hak rokada


def kotak_ke_teks(kotak: int) -> str:
    """Indeks kotak (a1 = 0 … h8 = 63) menjadi nama kotak, mis. ``e4``."""
    return "abcdefgh"[kotak % 8] + str(kotak // 8 + 1)


def teks_ke_kotak(teks: str) -> int:
    """Nama kotak ``e4`` menjadi indeks a1 = 0 … h8 = 63."""
    return (int(teks[1]) - 1) * 8 + "abcdefgh".index(teks[0])


def urai_fen(fen: str) -> tuple[list[str], str, str, str, int, int]:
    """FEN menjadi (papan 64 kotak a1=0, sisi, rokada, ep, separuh, penuh)."""
    bagian = fen.split()
    papan = ["."] * 64
    for idx_baris, baris in enumerate(bagian[0].split("/")):
        rank, lajur = 7 - idx_baris, 0
        for aksara in baris:
            if aksara.isdigit():
                lajur += int(aksara)
            else:
                papan[rank * 8 + lajur] = aksara
                lajur += 1
    sisi = bagian[1] if len(bagian) > 1 else "w"
    rokada = bagian[2] if len(bagian) > 2 else "-"
    ep = bagian[3] if len(bagian) > 3 else "-"
    separuh = int(bagian[4]) if len(bagian) > 4 else 0
    penuh = int(bagian[5]) if len(bagian) > 5 else 1
    return papan, sisi, rokada, ep, separuh, penuh


def susun_fen(papan: list[str], sisi: str, rokada: str, ep: str,
              separuh: int, penuh: int) -> str:
    """Kebalikan ``urai_fen``: papan 64 kotak menjadi teks FEN enam medan."""
    baris_teks = []
    for rank in range(7, -1, -1):
        baris, kosong = "", 0
        for lajur in range(8):
            bidak = papan[rank * 8 + lajur]
            if bidak == ".":
                kosong += 1
            else:
                baris += (str(kosong) if kosong else "") + bidak
                kosong = 0
        baris_teks.append(baris + (str(kosong) if kosong else ""))
    return "/".join(baris_teks) + f" {sisi} {rokada} {ep} {separuh} {penuh}"


def fen_setelah_langkah(fen: str, uci: str) -> str:
    """FEN sesudah ``uci`` dimainkan (dipakai hanya untuk biner lama)."""
    papan, sisi, rokada, ep, separuh, penuh = urai_fen(fen)
    dari, ke = teks_ke_kotak(uci[:2]), teks_ke_kotak(uci[2:4])
    bidak = papan[dari]
    if bidak == ".":
        raise ValueError(f"tak ada bidak di {uci[:2]} pada {fen}")
    tertangkap = papan[ke] != "." or (
        bidak.lower() == "p" and ep != "-" and ke == teks_ke_kotak(ep)
        and dari % 8 != ke % 8)
    if bidak.lower() == "p" and tertangkap and papan[ke] == ".":
        papan[(dari // 8) * 8 + ke % 8] = "."  # tangkapan en-passant
    papan[ke] = (uci[4].upper() if sisi == "w" else uci[4]) if len(uci) > 4 else bidak
    papan[dari] = "."
    if bidak.lower() == "k" and ke in _BENTENG_ROK:  # rokada: geser benteng
        asal_b, ke_b = _BENTENG_ROK[ke]
        papan[ke_b], papan[asal_b] = papan[asal_b], "."
    hak = set() if rokada == "-" else set(rokada)
    if bidak == "K":
        hak -= {"K", "Q"}
    elif bidak == "k":
        hak -= {"k", "q"}
    for kotak, huruf in _HAK_KOTAK.items():  # benteng bergerak / tertangkap
        if dari == kotak or ke == kotak:
            hak.discard(huruf)
    ep_baru = kotak_ke_teks((dari + ke) // 2) if (
        bidak.lower() == "p" and abs(ke - dari) == 16) else "-"
    separuh = 0 if bidak.lower() == "p" or tertangkap else separuh + 1
    penuh += 1 if sisi == "b" else 0
    return susun_fen(papan, "b" if sisi == "w" else "w",
                     "".join(sorted(hak)) or "-", ep_baru, separuh, penuh)


def kotak_diserang(papan: list[str], target: int, oleh_putih: bool) -> bool:
    """True bila kotak ``target`` diserang pihak ``oleh_putih``."""
    lajur, rank = target % 8, target // 8

    def bidak_di(lj: int, rk: int) -> str:
        return papan[rk * 8 + lj] if 0 <= lj < 8 and 0 <= rk < 8 else " "

    def milik(ch: str, jenis: str) -> bool:
        return ch.upper() == jenis and ch.isupper() == oleh_putih

    pion = "P" if oleh_putih else "p"  # pion penyerang satu baris di belakang
    for d_lajur in (-1, 1):
        if bidak_di(lajur + d_lajur, rank - 1 if oleh_putih else rank + 1) == pion:
            return True
    for d_lajur, d_rank in ((1, 2), (2, 1), (-1, 2), (-2, 1),
                            (1, -2), (2, -1), (-1, -2), (-2, -1)):
        if milik(bidak_di(lajur + d_lajur, rank + d_rank), "N"):
            return True
    for d_lajur in (-1, 0, 1):
        for d_rank in (-1, 0, 1):
            if (d_lajur or d_rank) and milik(
                    bidak_di(lajur + d_lajur, rank + d_rank), "K"):
                return True
    for arah_lajur, arah_rank, jenis in (
            (1, 0, "RQ"), (-1, 0, "RQ"), (0, 1, "RQ"), (0, -1, "RQ"),
            (1, 1, "BQ"), (1, -1, "BQ"), (-1, 1, "BQ"), (-1, -1, "BQ")):
        lj, rk = lajur + arah_lajur, rank + arah_rank
        while 0 <= lj < 8 and 0 <= rk < 8:
            ch = papan[rk * 8 + lj]
            if ch != ".":
                if ch.isupper() == oleh_putih and ch.upper() in jenis:
                    return True
                break
            lj += arah_lajur
            rk += arah_rank
    return False


def dalam_skak(fen: str) -> bool:
    """True bila raja pihak yang bergerak sedang diserang lawan."""
    papan, sisi, _, _, _, _ = urai_fen(fen)
    raja = "K" if sisi == "w" else "k"
    if raja not in papan:
        return False
    return kotak_diserang(papan, papan.index(raja), sisi == "b")
