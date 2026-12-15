"""Kestrel — gate promosi model: duel dua warna + holdout, baru salin.

Kandidat hanya dipromosikan bila SEMUA syarat terpenuhi:

1. Duel kandidat-vs-incumbent menang pada kedua penugasan warna nominal:
   run pertama kandidat memegang ``--model-putih``, run kedua posisinya
   ditukar. Skor per run dibaca dari baris permil ``skor (putih)`` mesin dan
   diubah ke sudut pandang kandidat (menang + seri/2); keduanya harus
   melebihi ambang (bawaan 500 permil = skor seri). Dua run bertukar warna
   membuat keunggulan warna semata tak bisa meloloskan model yang sama.
2. Metrik holdout kandidat tercatat lebih baik dari incumbent: ``mae_cp``
   lebih kecil DAN ``korelasi`` lebih besar pada manifest masing-masing.
3. Sidik berkas kandidat cocok dengan manifestnya: SHA-256 berkas ``.knn``
   di tangan sama dengan ``keluaran.sha256`` tercatat (``catatan.sha256_berkas``);
   berbeda atau tak tercatat berarti berkas di tangan bukan yang diukur
   holdoutnya — promosi ditolak tanpa memandang skor duel.

Bila lulus, berkas ``.knn`` kandidat disalin ke folder tujuan (bawaan
``/tmp/models``) dan kode keluar 0; bila tidak, tak ada yang disalin dan
kode keluar bukan-nol — skrip pemanggil wajib membaca kode itu sebagai
penolakan, bukan sebagai galat yang boleh diabaikan.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

_PEMANTAUAN = Path(__file__).resolve().parent.parent / "pemantauan"
if str(_PEMANTAUAN) not in sys.path:
    sys.path.insert(0, str(_PEMANTAUAN))

import catatan  # noqa: E402

AMBANG_BAKU = 500        # permil: tepat skor seri; menang berarti melebihi ini
BATAS_DUEL_DETIK = 900   # batas keras satu run duel (depth 4 jauh di bawahnya)

# Baris akhir mesin: "skor (putih): menang  60.0%, seri 20.0%, kalah ..."
BARIS_SKOR = re.compile(
    r"skor\s*\(putih\):\s*menang\s+([\d.]+)%,\s*seri\s+([\d.]+)%,"
    r"\s*kalah\s+([\d.]+)%,\s*tak selesai\s+([\d.]+)%"
)


@dataclass(frozen=True)
class SkorPermil:
    """Skor satu run duel dari sudut pandang putih, satuan permil (0..1000)."""

    menang: float
    seri: float
    kalah: float
    tak_selesai: float


@dataclass(frozen=True)
class Keputusan:
    """Vonis gate: lulus atau tidak, dengan semua skor/alasan untuk audit."""

    lulus: bool
    alasan: str
    skor_kandidat_putih: float
    skor_kandidat_hitam: float
    holdout_lulus: bool
    holdout_alasan: str


def urai_skor(teks: str) -> SkorPermil | None:
    """Urai baris ``skor (putih)`` menjadi permil; ``None`` bila tak ada."""
    cocok = BARIS_SKOR.search(teks)
    if not cocok:
        return None
    # Mesin menulis persen dengan satu desimal; permil = persen * 10.
    return SkorPermil(*[round(float(x) * 10) for x in cocok.groups()])


def skor_kandidat(skor: SkorPermil, kandidat_putih: bool) -> float:
    """Skor kandidat (permil): menang + seri/2, sesuai warna nominal run."""
    menang = skor.menang if kandidat_putih else skor.kalah
    return menang + skor.seri / 2


def holdout_lebih_baik(metrik_kandidat: dict, metrik_incumbent: dict) -> tuple[bool, str]:
    """True hanya bila mae_cp kandidat lebih kecil DAN korelasi lebih besar.

    Metrik hilang pada salah satu sisi berarti bukti tak lengkap: ditolak,
    bukan dianggap setara — promosi tanpa bukti holdout tak pernah sah.
    """
    wajib = ("mae_cp", "korelasi")
    for nama, metrik in (("kandidat", metrik_kandidat), ("incumbent", metrik_incumbent)):
        hilang = [k for k in wajib if k not in metrik]
        if hilang:
            return False, f"holdout {nama} tak lengkap (hilang: {', '.join(hilang)})"
    mae_ok = metrik_kandidat["mae_cp"] < metrik_incumbent["mae_cp"]
    kor_ok = metrik_kandidat["korelasi"] > metrik_incumbent["korelasi"]
    alasan = (f"mae_cp kandidat={metrik_kandidat['mae_cp']:.1f} incumbent="
              f"{metrik_incumbent['mae_cp']:.1f}; korelasi kandidat="
              f"{metrik_kandidat['korelasi']:.4f} incumbent="
              f"{metrik_incumbent['korelasi']:.4f}")
    return bool(mae_ok and kor_ok), alasan


def putuskan(skor_jalan_putih: SkorPermil, skor_jalan_hitam: SkorPermil,
             metrik_kandidat: dict, metrik_incumbent: dict,
             ambang: float = AMBANG_BAKU) -> Keputusan:
    """Vonis murni atas dua skor duel + dua metrik holdout (tanpa IO).

    ``skor_jalan_putih`` adalah run dengan kandidat sebagai
    ``--model-putih``; ``skor_jalan_hitam`` run tertukarnya. Keduanya wajib
    menang melebihi ``ambang`` permil dari sudut pandang kandidat.
    """
    skor_p = skor_kandidat(skor_jalan_putih, kandidat_putih=True)
    skor_h = skor_kandidat(skor_jalan_hitam, kandidat_putih=False)
    holdout_ok, holdout_alasan = holdout_lebih_baik(metrik_kandidat, metrik_incumbent)
    duel_ok = skor_p > ambang and skor_h > ambang
    alasan_duel = (f"skor kandidat putih={skor_p:.0f} hitam={skor_h:.0f} "
                   f"permil (ambang >{ambang:.0f} pada kedua warna)")
    if duel_ok and holdout_ok:
        return Keputusan(True, f"duel dua warna menang; holdout lebih baik. {alasan_duel}",
                         skor_p, skor_h, True, holdout_alasan)
    sebab = []
    if not duel_ok:
        sebab.append(f"duel dua warna tak menang ({alasan_duel})")
    if not holdout_ok:
        sebab.append(f"holdout tak lebih baik ({holdout_alasan})")
    return Keputusan(False, "; ".join(sebab), skor_p, skor_h, holdout_ok, holdout_alasan)


def jalankan_duel(mesin: str, jumlah: int, kedalaman: int,
                  putih: str | Path, hitam: str | Path) -> str:
    """Jalankan satu run ``duel`` mesin; kembalikan stdout mentahnya."""
    perintah = [mesin, "duel", str(jumlah), str(kedalaman),
                "--model-putih", str(putih), "--model-hitam", str(hitam)]
    hasil = subprocess.run(perintah, capture_output=True, text=True,
                           timeout=BATAS_DUEL_DETIK)
    if hasil.returncode != 0:
        ekor = (hasil.stderr or hasil.stdout).strip()[-300:]
        raise RuntimeError(f"duel gagal (rc={hasil.returncode}): {ekor}")
    return hasil.stdout


def _manifest_dari(sumber: str | Path) -> dict:
    """Baca manifest dari berkas JSON itu sendiri atau folder run."""
    jalur = Path(sumber)
    # Berkas JSON apa pun namanya (manifest.json atau metrik langsung) dibaca
    # apa adanya; hanya folder yang dicari manifest.json di dalamnya.
    kandidat = jalur if jalur.is_file() else jalur / "manifest.json"
    return json.loads(kandidat.read_text(encoding="utf-8"))


def metrik_dari(sumber: str | Path) -> dict:
    """Ambil dict metrik holdout dari manifest/folder run atau dict metrik."""
    muatan = _manifest_dari(sumber)
    if "metrik" in muatan:
        return dict(muatan["metrik"])
    return dict(muatan)  # berkas JSON yang isinya metrik langsung


def knn_dari(sumber: str | Path, eksplisit: str | None = None) -> Path:
    """Jalur `.knn`: eksplisit, berkas itu sendiri, atau catatan manifest."""
    if eksplisit:
        return Path(eksplisit)
    jalur = Path(sumber)
    if jalur.suffix == ".knn":
        return jalur
    manifest = _manifest_dari(jalur)
    berkas = (manifest.get("keluaran") or {}).get("berkas")
    if berkas:
        return Path(berkas)
    return jalur / "model.knn"  # keluaran default di dalam folder run


def verifikasi_manifest_kandidat(sumber: str | Path, jalur_knn: Path) -> str | None:
    """None bila SHA-256 berkas cocok manifest; pesan alasan bila tidak.

    Field ``keluaran.sha256`` hilang pun ditolak: tanpa sidik tercatat tak ada
    bukti berkas yang diduelkan adalah berkas yang melahirkan metrik holdout.
    """
    try:
        manifest = _manifest_dari(sumber)
        tercatat = (manifest.get("keluaran") or {}).get("sha256")
        if not tercatat:
            return "manifest kandidat tak memuat keluaran.sha256"
        aktual = catatan.sha256_berkas(jalur_knn)
    except (OSError, ValueError) as e:
        return f"manifest kandidat tak terbaca: {e}"
    if aktual != tercatat:
        return (f"sha256 kandidat berbeda dari manifest "
                f"(aktual {aktual[:12]}…, tercatat {str(tercatat)[:12]}…)")
    return None


def main(argv: list[str] | None = None) -> int:
    """Gate promosi CLI; 0 hanya bila kandidat disalin ke folder tujuan."""
    p = argparse.ArgumentParser(
        description="Promosikan kandidat hanya bila duel dua warna + holdout menang.")
    p.add_argument("--kandidat", required=True,
                   help=".knn kandidat, folder run, atau manifest.json-nya")
    p.add_argument("--incumbent", required=True,
                   help="berkas .knn incumbent (petahana)")
    p.add_argument("--metrik-kandidat", required=True,
                   help="manifest/folder run kandidat (sumber metrik holdout)")
    p.add_argument("--metrik-incumbent", required=True,
                   help="manifest incumbent (sumber metrik holdout)")
    p.add_argument("--dest", default="/tmp/models",
                   help="folder tujuan salinan promosi (bawaan /tmp/models)")
    p.add_argument("--mesin", default="build/mesin-host", help="binari mesin")
    p.add_argument("--duel", type=int, default=20, help="permainan per run duel")
    p.add_argument("--kedalaman", type=int, default=4, help="kedalaman duel")
    p.add_argument("--ambang", type=float, default=AMBANG_BAKU,
                   help="ambang skor kandidat per mil pada kedua warna")
    p.add_argument("--knn-kandidat", default=None,
                   help="jalur .knn kandidat bila berbeda dari manifest")
    a = p.parse_args(argv)

    knn_kandidat = knn_dari(a.kandidat, a.knn_kandidat)
    knn_incumbent = Path(a.incumbent)
    for nama, jalur in (("kandidat", knn_kandidat), ("incumbent", knn_incumbent)):
        if not jalur.is_file():
            print(f"TOLAK: berkas .knn {nama} tak ada: {jalur}")
            return 1
    alasan_sha = verifikasi_manifest_kandidat(a.metrik_kandidat, knn_kandidat)
    if alasan_sha is not None:
        print(f"TOLAK: {alasan_sha}; tak ada berkas yang disalin")
        return 1
    try:
        # Dua run bertukar penugasan warna nominal --model-putih/--model-hitam.
        teks_putih = jalankan_duel(a.mesin, a.duel, a.kedalaman, knn_kandidat, knn_incumbent)
        teks_hitam = jalankan_duel(a.mesin, a.duel, a.kedalaman, knn_incumbent, knn_kandidat)
    except (RuntimeError, subprocess.SubprocessError, OSError) as e:
        print(f"TOLAK: duel tak bisa dijalankan: {e}")
        return 1
    skor_putih, skor_hitam = urai_skor(teks_putih), urai_skor(teks_hitam)
    if skor_putih is None or skor_hitam is None:
        print("TOLAK: keluaran duel tak memuat baris skor (putih) yang bisa diurai")
        return 1

    vonis = putuskan(skor_putih, skor_hitam,
                     metrik_dari(a.metrik_kandidat), metrik_dari(a.metrik_incumbent),
                     ambang=a.ambang)
    print(vonis.alasan)
    print(f"holdout: {vonis.holdout_alasan}")
    if not vonis.lulus:
        print("putusan: TOLAK — tak ada berkas yang disalin")
        return 1
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    tujuan = dest / knn_kandidat.name
    shutil.copyfile(knn_kandidat, tujuan)
    print(f"putusan: PROMOSI — {knn_kandidat} -> {tujuan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
