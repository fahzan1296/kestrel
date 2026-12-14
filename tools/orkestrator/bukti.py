"""Kestrel MK1 — bukti determinisme: provenance run + uji reproduksibilitas.

Klaim "perubahan X menaikkan Elo" hanya bisa dipercaya bila satu-satunya
perbedaan antara dua run adalah perubahan itu: shard, benih, dan komit sama,
dan pelatih bit-deterministik. Modul ini merekam provenance tiap run
(``bukti.json``) dan membuktikan trainer memang deterministik lewat uji kecil —
dua kali latih dengan masukan identik menghasilkan SHA-256 ``.knn`` identik.

Uji determinisme adalah VERIFIKASI, bukan latih: bentuk kecil dan epoch sedikit,
tujuannya membuktikan sifat reproduksibel pipa (inilah yang membuat A/B dua run
bisa dibandingkan), bukan menghasilkan model. Latih sebenarnya hanya di Kaggle.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

_DI_SINI = Path(__file__).resolve().parent
for _jalur in (
    str(_DI_SINI.parent / "latih" / "pemantauan"),
    str(_DI_SINI.parent / "latih"),
):
    if _jalur not in sys.path:
        sys.path.insert(0, _jalur)

import catatan  # noqa: E402  — SHA-256 berkas + nama manifest

BERKAS = "bukti.json"
# bagian konfigurasi yang menentukan keluaran (bukan cuma deskripsi run).
KUNCI_DETERMINISTIK = (
    "benih", "epoch", "hidden", "lr", "bentuk", "ste_epoch",
    "decay", "cp_klip", "keluaran",
)


def id_masukan(manifest: dict) -> str:
    """Sidik jari masukan: komit + benih + konfig + SHA-256 shard.

    Dua run dengan ``id_masukan`` sama seharusnya menghasilkan ``.knn`` yang
    sama; kalau tidak, pembanding Elo keduanya tidak menunjukkan apa pun
    selain ketidakstabilan.
    """
    h = catatan.hashlib.sha256()
    h.update(manifest.get("commit", "?").encode())
    konfig = manifest.get("konfigurasi", {})
    h.update(json.dumps(
        {k: konfig.get(k) for k in KUNCI_DETERMINISTIK},
        sort_keys=True, ensure_ascii=False).encode())
    for shard in manifest.get("shard", []):  # urut sesuai berkas masukan
        h.update(f"{shard.get('nama')}:{shard.get('sha256')}".encode())
    return h.hexdigest()


def rekam(dir_run: str | Path) -> Path:
    """Tulis ``bukti.json`` di folder run: provenance + sidik jari masukan.

    Return jalur berkas bukti. Manifest yang belum ``selesai`` tetap direkam:
    run gagal juga bukti (komit mana yang rusak).
    """
    folder = Path(dir_run)
    manifest = json.loads((folder / catatan.MANIFEST).read_text(encoding="utf-8"))
    bukti = {
        "run": manifest.get("run"),
        "waktu": catatan.waktu_utc(),
        "commit": manifest.get("commit"),
        "id_masukan": id_masukan(manifest),
        "konfigurasi": manifest.get("konfigurasi"),
        "shard": manifest.get("shard"),
        "keluaran_sha256": (manifest.get("keluaran") or {}).get("sha256"),
        "metrik": manifest.get("metrik"),
        "status": manifest.get("status"),
        "mesin": {
            "python": sys.version.split()[0],
            "numpy": _versi_numpy(),
        },
    }
    berkas = folder / BERKAS
    berkas.write_text(
        json.dumps(bukti, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return berkas


def _versi_numpy() -> str:
    try:
        import numpy  # noqa: PLC0415  — hanya saat merekam, bukan impor wajib

        return numpy.__version__
    except ImportError:
        return "tak-ada"


def uji_determinisme(
    berkas: str,
    latih: str = "tools/latih/latih.py",
    benih: int = 7,
    hidden: int = 16,
    epoch: int = 2,
    bentuk: int = 64,
) -> tuple[bool, str]:
    """Latih dua kali dengan masukan identik; ``.knn`` harus bit-identik.

    Bentuk sengaja kecil (murah) dan ``ste_epoch=0`` (deterministik ekspor int8
    tetap teruji: pembulatan adalah bagian pipa, bukan tahap terpisah).
    """
    with tempfile.TemporaryDirectory(prefix="kestrel-bukti-") as tmp:
        sidik = []
        for ulang in (1, 2):
            keluaran = Path(tmp) / f"determinisme-{ulang}.knn"
            perintah = [
                sys.executable, latih, berkas,
                "--hidden", str(hidden), "--epoch", str(epoch),
                "--benih", str(benih), "--bentuk", str(bentuk),
                "--ste-epoch", "0", "--keluaran", str(keluaran),
                "--hasil", str(Path(tmp) / "catatan"),
            ]
            hasil = subprocess.run(perintah, capture_output=True, text=True)
            if hasil.returncode != 0:
                galat = (hasil.stderr or hasil.stdout).strip().splitlines()[-1:]
                return False, f"latih gagal (ulang {ulang}): {galat}"
            sidik.append(catatan.sha256_berkas(keluaran))
    if sidik[0] == sidik[1]:
        return True, f"reproduksibel: {sidik[0][:16]} (bentuk={bentuk}, benih={benih})"
    return False, f"tak deterministik: {sidik[0][:16]} vs {sidik[1][:16]}"