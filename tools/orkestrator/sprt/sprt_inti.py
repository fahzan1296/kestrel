"""Kestrel — inti SPRT murni: matematika Wald trinomial tanpa proses mesin.

Dipakai sprt.py (runner) dan uji_sprt.py; pisah dari runner agar logika
promosi dapat diuji deterministik dari aliran hasil.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MENANG, SERI, KALAH, TAK_SELESAI = "menang", "seri", "kalah", "tak-selesai"
TERIMA_H1, TERIMA_H0, BELUM, LANJUT = (
    "terima_h1", "terima_h0", "belum_terputus", "lanjut")


def _skor_elo(elo: float) -> float:
    """Skor harapan (poin per permainan) untuk selisih Elo tertentu."""
    return 1.0 / (1.0 + 10.0 ** (-elo / 400.0))


def _jepit(x: float, bawah: float, atas: float) -> float:
    """Jepit x ke [bawah, atas] (estimasi laju seri tak boleh ekstrem)."""
    return bawah if x < bawah else atas if x > atas else x


@dataclass
class UjiSPRT:
    """Inti SPRT murni: tanpa proses mesin, dapat diuji dari aliran hasil."""

    elo0: float = 0.0
    elo1: float = 15.0
    alfa: float = 0.05
    beta: float = 0.05
    maks_game: int = 400        # cap permainan unik selesai
    min_unik_h1: int = 30       # lantai sampel sebelum h1 boleh diterima
    llr: float = 0.0
    menang: int = 0
    seri: int = 0
    kalah: int = 0
    tak_selesai: int = 0
    duplikat: int = 0

    def __post_init__(self) -> None:
        if not self.elo1 > self.elo0:
            raise ValueError("elo1 harus > elo0")
        if not (0.0 < self.alfa < 0.5 and 0.0 < self.beta < 0.5):
            raise ValueError("alfa/beta harus di (0, 0.5)")
        if self.maks_game < 1 or self.min_unik_h1 < 1:
            raise ValueError("maks_game/min_unik_h1 harus >= 1")
        # Batas Wald: terima h1 di atas, terima h0 di bawah.
        self.batas_atas = math.log((1.0 - self.beta) / self.alfa)
        self.batas_bawah = math.log(self.beta / (1.0 - self.alfa))

    @property
    def unik_selesai(self) -> int:
        """Permainan unik yang selesai (menang+seri+kalah) — dasar LLR."""
        return self.menang + self.seri + self.kalah

    def _laju_seri(self) -> float:
        """Estimasi laju seri berjalan; sebelum data ada pakai 0.5 netral."""
        n = self.unik_selesai
        return 0.5 if n == 0 else _jepit(self.seri / n, 0.05, 0.85)

    def _peluang(self, elo: float, d: float) -> tuple[float, float, float]:
        """(P(menang), P(seri), P(kalah)) untuk elo dan laju seri d."""
        p = _skor_elo(elo)
        pw = max(p - d / 2, 1e-9)
        pd = max(d, 1e-9)
        pl = max(1.0 - p - d / 2, 1e-9)
        total = pw + pd + pl
        return pw / total, pd / total, pl / total

    def perbarui(self, hasil: str, duplikat: bool = False) -> str:
        """Masukkan satu hasil sudut pandang kandidat; kembalikan status.

        Duplikat dan tak-selesai hanya dicatat — tidak menggerakkan LLR,
        karena keduanya bukan bukti kekuatan relatif.
        """
        if duplikat:
            self.duplikat += 1
            return self.status
        if hasil == TAK_SELESAI:
            self.tak_selesai += 1
            return self.status
        # Laju seri dari data SEBELUM permainan ini (bukan termasuk dia).
        d = self._laju_seri()
        idx = {MENANG: 0, SERI: 1, KALAH: 2}[hasil]
        self.llr += math.log(self._peluang(self.elo1, d)[idx]
                             / self._peluang(self.elo0, d)[idx])
        if hasil == MENANG:
            self.menang += 1
        elif hasil == SERI:
            self.seri += 1
        else:
            self.kalah += 1
        return self.status

    @property
    def status(self) -> str:
        """Status terkini; h1 mensyaratkan lantai sampel unik terpenuhi."""
        if self.llr >= self.batas_atas and self.unik_selesai >= self.min_unik_h1:
            return TERIMA_H1
        if self.llr <= self.batas_bawah:
            return TERIMA_H0
        if self.unik_selesai >= self.maks_game:
            return BELUM
        return LANJUT

    def elo_estimasi(self) -> float:
        """Estimasi Elo dari skor unik: 400*log10(p/(1-p)), p=skor rata-rata."""
        n = self.unik_selesai
        if n == 0:
            return 0.0
        p = _jepit((self.menang + 0.5 * self.seri) / n, 1e-6, 1 - 1e-6)
        return 400.0 * math.log10(p / (1.0 - p))

    def ci95_elo(self) -> tuple[float, float] | None:
        """CI95 aproksimasi normal atas skor, ditransformasi ke Elo."""
        n = self.unik_selesai
        if n == 0:
            return None
        p = (self.menang + 0.5 * self.seri) / n
        ragam = max((self.menang + 0.25 * self.seri) / n - p * p, 0.0)
        galat = math.sqrt(ragam / n)

        def ke_elo(pp: float) -> float:
            pp = _jepit(pp, 1e-6, 1 - 1e-6)
            return 400.0 * math.log10(pp / (1.0 - pp))

        return ke_elo(p - 1.96 * galat), ke_elo(p + 1.96 * galat)


def kunci_unik(langkah: list[str], warna_kandidat: str) -> tuple[tuple[str, ...], str]:
    """Kunci dedupe: urutan langkah persis + warna kandidat di permainan itu."""
    return tuple(langkah), warna_kandidat
