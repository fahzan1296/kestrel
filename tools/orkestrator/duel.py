"""Kestrel MK1 — lapis duel: uji tanda eksak dua sisi + pembacaan skor mesin.

Duel adalah pengukur kekuatan yang diterima, tapi mahal: di host ini duel depth
5 butuh ~30 detik per permainan (terukur: 4 permainan > 60 s), sehingga SPRT
1500 permainan tak layak sebagai gate tiap iterasi. Jadi modul ini memisahkan
bagian MURNI — uji statistik dan pembacaan skor — dari pelaksanaannya, supaya
keputusannya dapat diuji tanpa menjalankan mesin dan supaya ambang keyakinan
(``alfa``) eksplisit, bukan selera.

Skor dihitung dari sudut pandang KANDIDAT, bukan putih: ``duel`` menukar warna
tiap permainan, jadi hitungan absolut putih/hitam saja tidak cukup memutuskan,
dan akan bias ke sisi yang kebetulan jadi putih.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from math import comb

# Baris per permainan: "duel 3: ply 46, hasil 2" (hasil = K_HASIL_* absolut).
BARIS_GAME = re.compile(r"duel\s+(\d+):\s+ply\s+(\d+),\s+hasil\s+(\d+)")
# Baris persentase (fallback): menang/seri/kalah/tak selesai, presisi 0.1%.
BARIS_PERSEN = re.compile(
    r"menang\s+([\d.]+)%.*?seri\s+([\d.]+)%.*?kalah\s+([\d.]+)%"
    r".*?tak selesai\s+([\d.]+)%", re.S
)

HASIL_PUTIH, HASIL_HITAM, HASIL_SERI, HASIL_TAK_SELESAI = 1, 2, 3, 0


@dataclass(frozen=True)
class Skor:
    """Skor duel dari sudut pandang kandidat."""

    menang: int
    kalah: int
    seri: int
    tak_selesai: int
    permainan: int

    @property
    def menentukan(self) -> int:
        """Permainan non-seri + non-batas-ply: dasar uji statistik."""
        return self.menang + self.kalah


def baca_skor(teks: str, permainan: int = 0) -> Skor:
    """Hitung skor duel dari keluaran mesin, sudut pandang kandidat.

    Baris per permainan dipakai lebih dulu karena persis; hanya bila tak ada
    satu pun, persentase permil dari baris ``skor (putih)`` dipakai — dengan
    presisi 0.1% hitungannya hanya perkiraan (±1 permainan), itu dicatat.

    ``permainan`` adalah jumlah permainan yang diminta pemanggil; dibutuhkan
    di jalur persentase karena persentase selalu berjumlah 100 sehingga tidak
    dapat memperlihatkan ukuran sampel. Bila ``permainan <= 0``,
    jalur persentase mengembalikan Skor kosong.
    """
    game = [(int(a), int(b), int(c)) for a, b, c in BARIS_GAME.findall(teks)]
    if game:
        # kandidat putih pada game genap, hitam pada game ganjil (warna ditukar)
        menang = sum(
            1 for i, _p, h in game if h == HASIL_PUTIH and i % 2 == 0
        ) + sum(1 for i, _p, h in game if h == HASIL_HITAM and i % 2 == 1)
        seri = sum(1 for _i, _p, h in game if h == HASIL_SERI)
        tak_selesai = sum(1 for _i, _p, h in game if h == HASIL_TAK_SELESAI)
        kalah = len(game) - seri - tak_selesai - menang
        return Skor(menang, kalah, seri, tak_selesai, len(game))

    cocok = BARIS_PERSEN.search(teks)
    if not cocok:
        return Skor(0, 0, 0, 0, 0)
    persen = [float(x) for x in cocok.groups()]
    # persentase selalu berjumlah 100, jadi tak memuat ukuran sampel: jumlah
    # permainan harus dikirim pemanggil.
    total = permainan
    if total <= 0:
        return Skor(0, 0, 0, 0, 0)
    # warna ditukar tiap permainan, jadi skor putih adalah perkiraan tak-bias
    # untuk skor kandidat — tapi presisi 0,1% membuatnya perkiraan (±1 permainan),
    # itu dicatat.
    return Skor(
        round(persen[0] / 100 * total), round(persen[2] / 100 * total),
        round(persen[1] / 100 * total), round(persen[3] / 100 * total),
        total,
    )


def p_tanda(menang: int, kalah: int) -> float:
    """p-value dua sisi tepat untuk hipotesis "sering menang > 50%".

    Eksak (``comb``) bukan aproksimasi normal: jumlah permainan gate kecil,
    aproksimasi normal melonggar pada p diagonal dan bisa salah terima. Dihitung
    dengan bilangan bulat supaya tak kena pembulatan float permutasi besar.
    """
    n = menang + kalah
    if n == 0:
        return 1.0
    pengamat = comb(n, menang)
    ekstrem = sum(comb(n, k) for k in range(n + 1) if comb(n, k) <= pengamat)
    return min(1.0, ekstrem / (1 << n))


def putuskan(skor: Skor, alfa: float = 0.05) -> tuple[bool, str]:
    """Duel lulus bila selisih signifikan pada ``alfa`` dan kandidat unggul.

    Tak signifikan berarti TOLAK, bukan "ragu": tanpa selisih jelas tak ada
    dasar mempromosikan, dan mempromosikan karena itikad adalah persis
    penyebab model melemah tanpa yang menyadari.
    """
    n = skor.menentukan
    if n == 0:
        return False, "tak ada permainan menentukan (semua seri/batas ply)"
    p = p_tanda(skor.menang, skor.kalah)
    if skor.menang <= skor.kalah:
        return False, f"tak unggul {skor.menang}-{skor.kalah} (p={p:.4g})"
    if p < alfa:
        return True, f"unggul {skor.menang}-{skor.kalah} (p={p:.4g} < {alfa})"
    return False, f"unggul {skor.menang}-{skor.kalah} tapi p={p:.4g} >= {alfa}"