"""Kestrel — pencatat run latih: manifest JSON + log JSONL per epoch.

Satu run latih menghasilkan satu folder berisi:

- ``manifest.json``: sidik jari shard (SHA-256), konfigurasi, commit repo,
  SHA-256 berkas ``.knn`` hasil, dan metrik holdout. Ditulis SEBELUM latih
  (status ``berjalan``) lalu diperbarui di akhir, sehingga run yang mati di
  tengah tetap meninggalkan jejak.
- ``epoch.jsonl``: satu baris JSON per epoch, di-flush + fsync setiap baris —
  sesi Kaggle yang dibunun tetap meninggalkan catatan sampai epoch terakhir.

Modul ini hanya memakai pustaka standar Python (tanpa numpy): pencatatan
harus tetap jalan walau latih sendiri gagal.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import subprocess
from pathlib import Path

MANIFEST = "manifest.json"
LOG = "epoch.jsonl"
POTONG_SHA = 1 << 20          # baca berkas per 1 MiB saat menghitung sidik jari


def sha256_berkas(berkas: str | Path) -> str:
    """SHA-256 heksadesimal satu berkas, dibaca bertahap (tak memuat penuh)."""
    h = hashlib.sha256()
    with open(berkas, "rb") as f:
        for potong in iter(lambda: f.read(POTONG_SHA), b""):
            h.update(potong)
    return h.hexdigest()


def sidik_shard(berkas: list[str]) -> list[dict]:
    """Daftar {nama, sha256, byte} untuk setiap berkas dataset masukan."""
    return [
        {
            "nama": Path(b).name,
            "sha256": sha256_berkas(b),
            "byte": os.path.getsize(b),
        }
        for b in berkas
    ]


def commit_repo() -> str:
    """SHA commit aktif, dengan urutan prioritas: env ``KESTREL_COMMIT`` →
    berkas ``.commit`` di samping root trainer (ditulis langkah staging
    snapshot Kaggle) → git ``HEAD`` (akar repo). Bila ketiganya tak tersedia,
    ``tak-diketahui``."""
    jika_env = os.environ.get("KESTREL_COMMIT")
    if jika_env:
        return jika_env.strip()
    snapshot = Path(__file__).parent.parent / ".commit"
    try:
        berkas = snapshot.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        berkas = ""
    if berkas:
        return berkas
    akar = Path(__file__).resolve().parents[3]   # tools/latih/pemantauan → akar repo
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=akar, capture_output=True,
            text=True, timeout=15, check=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "tak-diketahui"


def waktu_utc() -> str:
    """Stempel waktu UTC ISO-8601 (detik), dipakai untuk id run dan manifest."""
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def akar_default() -> Path:
    """Akar folder run: ``$KESTREL_HASIL``, lalu ``/kaggle/working/hasil``
    bila direktori itu ada (kernel Kaggle), jika tidak ``hasil/``."""
    if env := os.environ.get("KESTREL_HASIL"):
        return Path(env)
    if Path("/kaggle/working").is_dir():
        return Path("/kaggle/working/hasil")
    return Path("hasil")


def id_run(label: str = "") -> str:
    """Id run stabil-urut: ``run-<waktu>[-label]`` (waktu UTC, tanpa tanda pisah)."""
    waktu = waktu_utc().replace("-", "").replace(":", "")
    return f"run-{waktu}" + (f"-{label}" if label else "")


class Run:
    """Satu run latih: manifest awal sebelum latih, log per epoch, manifest
    final berisi metrik holdout + sidik jari berkas keluaran."""

    def __init__(
        self,
        akar: str | Path,
        konfigurasi: dict,
        shard: list[str] | None = None,
        label: str = "",
    ) -> None:
        akar = Path(akar)
        akar.mkdir(parents=True, exist_ok=True)
        self.dir = self._folder_baru(akar, id_run(label))
        self._n_epoch = 0
        self.data: dict = {
            "run": self.dir.name,
            "waktu_mulai": waktu_utc(),
            "commit": commit_repo(),
            "konfigurasi": konfigurasi,
            "shard": sidik_shard(shard or []),
            "status": "berjalan",
        }
        self._tulis()
        self._aliran = open(self.dir / LOG, "a", encoding="utf-8")

    @staticmethod
    def _folder_baru(akar: Path, nama: str) -> Path:
        """Folder run unik; tabrakan id (detik yang sama) diberi sufiks angka."""
        kandidat = akar / nama
        for sambung in range(1, 10):
            try:
                kandidat.mkdir(parents=True, exist_ok=False)
                return kandidat
            except FileExistsError:
                kandidat = akar / f"{nama}-{sambung}"
        raise OSError(f"tak bisa membuat folder run di {akar}")

    def epoch(
        self, nomor: int, loss: float, validasi: float | None = None,
        tahap: str = "latih",
    ) -> None:
        """Satu baris JSONL per epoch; flush + fsync agar tahan mati sesi."""
        baris = {
            "waktu": waktu_utc(),
            "tahap": tahap,
            "epoch": int(nomor),
            "loss": float(loss),
        }
        if validasi is not None:
            baris["validasi"] = float(validasi)
        self._aliran.write(
            json.dumps(baris, ensure_ascii=False, sort_keys=True) + "\n"
        )
        self._aliran.flush()
        os.fsync(self._aliran.fileno())
        self._n_epoch += 1

    def rencanakan_keluaran(self, jalur: str | Path) -> dict:
        """Catat berkas `.knn` rencana di manifest SEBELUM latih mulai.

        Dipakai bila keluaran default berada di folder run ini: jejak awal
        tetap menyebut berkas yang akan ditulis, bukan jalur bawaan lama.
        """
        self.data["keluaran_rencana"] = str(jalur)
        return self._tulis()

    def selesai(
        self, keluaran: str | None = None, metrik: dict | None = None
    ) -> dict:
        """Tutup run: catat SHA-256 berkas keluaran + metrik holdout final."""
        if keluaran is not None:
            self.data["keluaran"] = {
                "berkas": str(keluaran),
                "sha256": sha256_berkas(keluaran),
                "byte": os.path.getsize(keluaran),
            }
        if metrik is not None:
            self.data["metrik"] = metrik
        self.data["epoch_dicatat"] = self._n_epoch
        self.data["status"] = "selesai"
        self.data["waktu_selesai"] = waktu_utc()
        self._aliran.close()
        return self._tulis()

    def gagal(self, pesan: str) -> dict:
        """Run mati di tengah: manifest tetap ditulis dengan penanda gagal."""
        self.data["epoch_dicatat"] = self._n_epoch
        self.data["status"] = "gagal"
        self.data["galat"] = pesan
        self.data["waktu_selesai"] = waktu_utc()
        self._aliran.close()
        return self._tulis()

    def _tulis(self) -> dict:
        """Tulis manifest JSON atomik: berkas sementara lalu rename."""
        sementara = self.dir / (MANIFEST + ".tmp")
        with open(sementara, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(sementara, self.dir / MANIFEST)
        return self.data