"""Kestrel MK1 — pemilih: seleksi kandidat, putuskan promosi, simpan bukti.

Lapis seleksi/regresi gate untuk setiap ``.knn`` baru. Dua lapis, yang murah
lebih dulu, karena duel mahal:

1. gate holdout (``gate``) — murni manifest, tak menjalankan mesin;
2. duel (``duel``) — hanya bila diminta, dan hasilnya dari sudut pandang
   kandidat dengan warna yang ditukar mesin.

Putusan ditulis ke ``putusan.jsonl`` (riwayat, jangan pernah ditimpa) dan
pemimpin ke ``pemimpin.json``/``pemimpin.knn`` sehingga incumbent berikutnya
punya pembanding stabil yang tak ikut terhapus bersama folder run. Setiap
putusan membawa bukti determinisme: komit, benih, SHA-256 shard, dan SHA-256
``.knn`` — itu yang membuat "perubahan X menaikkan Elo" bisa dipercaya.

Contoh::

    python3 tools/orkestrator/pemilih.py hasil/run-2026.../ --duel 8 --kedalaman 4
    python3 tools/orkestrator/pemilih.py hasil/run-.../ --kering   # tanpa duel
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
for _jalur in (
    str(_DI_SINI.parent / "latih" / "pemantauan"),
    str(_DI_SINI),
):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import bukti as mod_bukti  # noqa: E402  — provenance + sidik jari masukan
import catatan  # noqa: E402  — nama manifest, waktu, SHA-256
import duel as mod_duel  # noqa: E402  — pembacaan skor + uji tanda
import gate as mod_gate  # noqa: E402  — gate metrik holdout

PEMIMPIN = "pemimpin.json"
PEMIMPIN_KNN = "pemimpin.knn"
PUTUSAN = "putusan.jsonl"
BATAS_DUEL_DETIK = 900  # duel depth 4 ~9 s/permainan: 100 permainan ~15 menit


def _baca_json(jalur: Path) -> dict | None:
    """Baca JSON; ``None`` bila berkas tidak ada (bukan galat)."""
    return json.loads(jalur.read_text(encoding="utf-8")) if jalur.is_file() else None


def _folder_manifest(kandidat: str) -> tuple[Path, dict]:
    """Ambil (folder run, manifest) dari berkas manifest atau folder run."""
    jalur = Path(kandidat)
    if jalur.is_dir():
        jalur = jalur / catatan.MANIFEST
    if not jalur.is_file():
        raise SystemExit(f"manifest kandidat tak ditemukan: {jalur}")
    return jalur.parent, json.loads(jalur.read_text(encoding="utf-8"))


def _knn_kandidat(manifest: dict, paksaan: str) -> Path:
    """Jalur ``.knn`` kandidat: opsi eksplisit, lalu catatan manifest."""
    jalur = Path(paksaan or (manifest.get("keluaran") or {}).get("berkas") or "")
    if not str(jalur) or not jalur.is_file():
        raise SystemExit(f"berkas .knn kandidat tak ditemukan: {jalur}")
    return jalur


def _knn_incumbent(incumbent: dict | None, akar: Path) -> Path:
    """Jalur ``.knn`` incumbent; pemimpin selalu punya salinan sendiri."""
    if incumbent is None:
        raise SystemExit("belum ada incumbent: tak ada lawan untuk duel")
    jalur = Path(incumbent.get("knn") or akar / PEMIMPIN_KNN)
    if not jalur.is_file():
        raise SystemExit(f"berkas .knn incumbent tak ditemukan: {jalur}")
    return jalur


def _jalankan_duel(
    mesin: str, kedalaman: int, jumlah: int, kan: Path, inc: Path
) -> subprocess.CompletedProcess[str]:
    """Jalankan mesin duel; kembalikan proses mentah (skor dihitung pemanggil)."""
    perintah = [
        mesin, "duel", str(jumlah), str(kedalaman),
        "--model-putih", str(kan), "--model-hitam", str(inc),
    ]
    hasil = subprocess.run(
        perintah, capture_output=True, text=True, timeout=BATAS_DUEL_DETIK
    )
    if hasil.returncode != 0:
        raise SystemExit(f"duel gagal: {(hasil.stderr or hasil.stdout).strip()[-200:]}")
    # Proses mentah dikembalikan supaya pemanggil bisa meneruskan jumlah
    # permainan yang diminta ke ``baca_skor``; fallback persentase tanpa
    # jumlah sampel tidak dapat dipakai untuk uji tanda.
    return hasil


def main() -> int:
    p = argparse.ArgumentParser(
        description="Seleksi model: gate holdout lalu duel, promosi hanya bila menang."
    )
    p.add_argument("kandidat", help="folder run atau manifest.json kandidat")
    p.add_argument("--incumbent", default=None,
                   help=f"berkas pemimpin (default: <hasil>/{PEMIMPIN})")
    p.add_argument("--hasil", default="hasil", help="akar berkas status seleksi")
    p.add_argument("--knn", default=None,
                   help="jalur .knn kandidat bila berbeda dari manifest")
    p.add_argument("--duel", type=int, default=0,
                   help="banyaknya permainan duel; 0 = tanpa duel (gate saja)")
    p.add_argument("--kedalaman", type=int, default=4, help="kedalaman duel")
    p.add_argument("--mesin", default="build/mesin-host", help="binari mesin")
    p.add_argument("--margin", type=float, default=0.02,
                   help="kenaikan relatif metrik minimal untuk dianggap membaik")
    p.add_argument("--toleransi", type=float, default=0.02,
                   help="penurunan relatif metrik yang langsung ditolak")
    p.add_argument("--alfa", type=float, default=0.05, help="ambang signifikansi duel")
    p.add_argument("--kering", action="store_true",
                   help="putus tanpa menulis pemimpin/putusan/bukti")
    a = p.parse_args()

    akar = Path(a.hasil)
    folder, kan = _folder_manifest(a.kandidat)
    jalur_pemimpin = Path(a.incumbent) if a.incumbent else akar / PEMIMPIN
    inc = _baca_json(jalur_pemimpin)

    lapis: dict = {}
    putusan = mod_gate.putuskan(kan, inc, a.margin, a.toleransi)
    lapis["holdout"] = {
        "lulus": putusan.lulus,
        "alasan": putusan.alasan,
        "nilai": [vars(n) for n in putusan.nilai],
        "margin": a.margin,
        "toleransi": a.toleransi,
    }
    lulus = putusan.lulus

    if a.duel and lulus:
        # duel hanya mungkin bila ada incumbent DAN berkas .knn kandidat ada.
        try:
            knn_kan = _knn_kandidat(kan, a.knn)
            knn_inc = _knn_incumbent(inc, akar)
        except SystemExit as galat:
            print(f"duel dilewati: {galat}")
        else:
            proses = _jalankan_duel(a.mesin, a.kedalaman, a.duel, knn_kan, knn_inc)
            skor = mod_duel.baca_skor(proses.stdout, a.duel)
            d_ok, d_alasan = mod_duel.putuskan(skor, a.alfa)
            lapis["duel"] = {
                "lulus": d_ok, "alasan": d_alasan, **vars(skor),
                "kedalaman": a.kedalaman, "alfa": a.alfa,
            }
            lulus = d_ok

    catat = {
        "waktu": catatan.waktu_utc(),
        "kandidat": kan.get("run"),
        "incumbent": (inc or {}).get("run"),
        "lapis": lapis,
        "lulus": lulus,
        "promosi": False,
    }

    if lulus and not a.kering:
        akar.mkdir(parents=True, exist_ok=True)
        knn_kan = _knn_kandidat(kan, a.knn)
        shutil.copyfile(knn_kan, akar / PEMIMPIN_KNN)
        berkas_bukti = mod_bukti.rekam(folder)
        catat["promosi"] = True
        catat["bukti"] = str(berkas_bukti)
        (akar / PEMIMPIN).write_text(json.dumps({
            "run": kan.get("run"),
            "knn": str(akar / PEMIMPIN_KNN),
            "knn_sha256": catatan.sha256_berkas(akar / PEMIMPIN_KNN),
            "id_masukan": mod_bukti.id_masukan(kan),
            "metrik": kan.get("metrik"),
            "waktu": catat["waktu"],
        }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        with open(akar / PUTUSAN, "a", encoding="utf-8") as aliran:
            aliran.write(json.dumps(catat, ensure_ascii=False, sort_keys=True) + "\n")
    elif not a.kering:
        akar.mkdir(parents=True, exist_ok=True)
        with open(akar / PUTUSAN, "a", encoding="utf-8") as aliran:
            aliran.write(json.dumps(catat, ensure_ascii=False, sort_keys=True) + "\n")

    print(f"bukti: commit={kan.get('commit')} id_masukan={mod_bukti.id_masukan(kan)[:16]} "
          f"knn_sha={(kan.get('keluaran') or {}).get('sha256', '-')[:16]}")
    print(f"putusan: {'TINGKATKAN' if lulus else 'TOLAK'} "
          f"(kandidat {kan.get('run')} vs incumbent {(inc or {}).get('run') or '-'})")
    for nama, isi in lapis.items():
        print(f"  {nama}: {'lulus' if isi['lulus'] else 'gagal'} — {isi['alasan']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())