"""Backend Colab fallback — siapkan notebook, gate env, dan baca artefak.

Kaggle tetap backend latih utama; backend ini hanya dipakai bila Kaggle
tidak tersedia. Ia sengaja TIDAK dirangkai ke ``loop.py`` dulu — cara
menghubungkannya nanti tertulis di docstring paket ``__init__`` modul ini
dan diringkas di ``ColabBackend``.

Tidak ada otomasi Colab jarak jauh di sini (itu butuh kredensial/sesi
browser): ``jalankan()`` non-kering hanya mencetak langkah manual membuka
notebook di runtime GPU Colab. Mode kering (``--kering``) berjalan penuh
tanpa jaringan: dengan staging, JSON notebook + folder staging lama
divalidasi apa adanya; tanpa staging, notebook hasil bangun divalidasi
di memori (tanpa menulis berkas) dan exit 0 bila valid.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Impor yang bekerja sebagai modul paket maupun skrip langsung.
try:
    from .catatan_colab import (
        NAMA_CONFIG,
        NAMA_NOTEBOOK,
        bangun_notebook,
        baca_json,
        jalur_di_repo,
        normalisasi_config,
        sumber_sel,
        teks_notebook,
        validasi_notebook,
    )
except ImportError:  # dijalankan langsung: `python3 .../colab/backend.py`
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from catatan_colab import (  # type: ignore[no-redef]
        NAMA_CONFIG,
        NAMA_NOTEBOOK,
        bangun_notebook,
        baca_json,
        jalur_di_repo,
        normalisasi_config,
        sumber_sel,
        teks_notebook,
        validasi_notebook,
    )

PESAN_GATE = (
    "COLAB_ENABLED belum 1: Kaggle adalah backend latih utama — pakai Kaggle bila tersedia. "
    "Fallback Colab hanya bila Kaggle tidak ada: siapkan sekali dengan "
    "`python3 .../colab/backend.py <staging>`, lalu `COLAB_ENABLED=1 python3 .../colab/backend.py "
    "<staging> --jalankan` dan buka notebook di runtime GPU Colab. Staging lama tidak ditimpa; "
    "--kering memvalidasinya apa adanya, dan tanpa staging --kering memvalidasi "
    "notebook hasil bangun di memori (tanpa menulis berkas).")


class ColabBackend:
    """Siapkan notebook Colab, validasi kering, lalu baca artefak hasil.

    Contoh pakai (setelah dirangkai ke loop nanti): ``siapkan`` menulis
    ``kestrel-colab.ipynb`` + ``config.json`` ke staging; pengguna membuka
    notebook itu di Colab GPU dan menjalankan semua sel; ``unduh`` membaca
    folder hasil lokal tempat artefak unduhan manual ditaruh.
    """

    def __init__(
        self, staging: str | Path | None = None, config: dict | None = None
    ) -> None:
        """Simpan staging dan config ternormalisasi (default loop Kaggle)."""
        self.staging = jalur_di_repo(staging) if staging is not None else None
        self.config = normalisasi_config(config)
        self.notebook: Path | None = None

    def siapkan(
        self, staging: str | Path, config: dict | None = None
    ) -> Path:
        """Tulis notebook + config.json ke staging; kembalikan path notebook."""
        akar = jalur_di_repo(staging)
        akar.mkdir(parents=True, exist_ok=True)
        self.config = normalisasi_config(
            config if config is not None else self.config
        )
        nb = bangun_notebook(self.config)
        galat = validasi_notebook(nb)
        if galat:
            raise ValueError("notebook hasil bangun tak valid: " + "; ".join(galat))
        jalur = akar / NAMA_NOTEBOOK
        jalur.write_text(teks_notebook(nb), encoding="utf-8")
        (akar / NAMA_CONFIG).write_text(
            json.dumps(self.config, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        self.staging = akar
        self.notebook = jalur
        print(f"[colab] notebook ditulis: {jalur} ({len(nb['cells'])} sel)")
        print(f"[colab] konfigurasi ditulis: {akar / NAMA_CONFIG}")
        return jalur

    def _validasi_lokal(self) -> Path:
        """Validasi JSON notebook + config.json di staging, tanpa jaringan."""
        if self.staging is None or not self.staging.is_dir():
            raise SystemExit(
                "backend colab: staging belum ada — panggil siapkan(staging, "
                "config) dulu (atau beri argumen staging di CLI)"
            )
        jalur = self.notebook or (self.staging / NAMA_NOTEBOOK)
        if not jalur.is_file():
            raise SystemExit(f"backend colab: notebook tak ditemukan: {jalur}")
        nb = baca_json(jalur, "notebook staging")
        galat = validasi_notebook(nb)
        self.notebook = jalur
        berkas_config = self.staging / NAMA_CONFIG
        if berkas_config.is_file():
            data = baca_json(berkas_config, "config.json staging")
            if not isinstance(data, dict):
                raise SystemExit(
                    f"backend colab: config.json staging bukan dict JSON "
                    f"(tipe {type(data).__name__}): {berkas_config}"
                )
            try:
                self.config = normalisasi_config(data)
            except ValueError as e:
                raise SystemExit(f"backend colab: config.json staging tak valid: {e}") from e
        if galat:
            raise SystemExit("backend colab: notebook tak valid: " + "; ".join(galat))
        self._validasi_commit_notebook(nb)
        return jalur

    def _validasi_commit_notebook(self, nb: dict) -> None:
        """Commit tertanam KONFIG notebook staging harus lolos guardrail host.

        Nilai inilah yang dipakai sel clone (`git checkout KOMIT`) di Colab;
        notebook staging dapat diedit tangan, jadi format commit-nya
        divalidasi ulang di host sebelum mode kering/nyata lolos — sama
        seperti commit dari CLI/config.json yang dinormalisasi. SEMUA
        kemunculan baris ``KONFIG =`` diperiksa (bukan hanya yang pertama):
        sel notebook menjalankan penetapan KONFIG terakhir, jadi satu saja
        KONFIG berisi commit tak valid membuat notebook ditolak.
        """
        ditemukan = False
        for sel in nb.get("cells", []):
            for baris in sumber_sel(sel).splitlines():
                teks = baris.strip()
                if not teks.startswith("KONFIG = "):
                    continue
                try:
                    konfig = json.loads(teks[len("KONFIG = "):])
                except json.JSONDecodeError as e:
                    raise SystemExit(
                        f"backend colab: KONFIG notebook staging tak terbaca: {e}") from e
                if not isinstance(konfig, dict):
                    raise SystemExit(
                        "backend colab: KONFIG notebook staging bukan dict JSON")
                nilai = konfig.get("commit", "")
                if not isinstance(nilai, str):
                    raise SystemExit(
                        "backend colab: commit tertanam notebook bukan string")
                try:
                    normalisasi_config({"commit": nilai})
                except ValueError as e:
                    raise SystemExit(
                        f"backend colab: commit tertanam notebook tak valid: {e}") from e
                ditemukan = True
        if not ditemukan:
            raise SystemExit("backend colab: KONFIG tak ditemukan di notebook staging")

    def jalankan(self, kering: bool = False) -> Path:
        """Mode kering: validasi lokal. Mode nyata: wajib COLAB_ENABLED=1.

        Tanpa env itu, raise SystemExit berisi alasan Kaggle-diutamakan.
        Dengan env itu pun eksekusi tetap manual di Colab (tak ada API
        Colab tanpa kredensial) — method mencetak langkahnya dan
        mengembalikan path notebook yang valid.
        """
        if kering:
            jalur = self._validasi_lokal()
            nb = baca_json(jalur, "notebook staging")
            print(f"[colab] kering OK: {jalur} ({len(nb['cells'])} sel, "
                  "tanpa jaringan, tanpa env Colab)")
            return jalur
        if os.environ.get("COLAB_ENABLED") != "1":
            raise SystemExit(PESAN_GATE)
        jalur = self._validasi_lokal()
        print("[colab] COLAB_ENABLED=1 — langkah manual di Colab:")
        print(f"  1. buka {jalur} di runtime GPU Colab (Runtime > GPU)")
        print("  2. jalankan semua sel berurutan (clone, make mesin, "
              "selfplay, latih, salin artefak ke Drive)")
        print("  3. unduh artefak, lalu baca dengan unduh(<folder-hasil>)")
        print("[colab] eksekusi Colab TIDAK dijalankan dari host ini")
        return jalur

    def unduh(self, hasil: str | Path) -> dict:
        """Baca artefak dari folder hasil lokal / path Drive bila ada.

        ``hasil`` adalah folder tempat artefak unduhan manual (atau salinan
        Drive yang sudah terpasang lokal) ditaruh. Mengembalikan ringkasan
        path shard/.knn/manifest/epoch.jsonl tanpa menyalin apa pun.
        """
        akar = jalur_di_repo(hasil)
        if akar.is_file():
            akar = akar.parent
        if not akar.is_dir():
            raise SystemExit(
                f"backend colab: folder hasil tak ditemukan: {akar} "
                "(unduh artefak dari Drive/output Colab ke folder lokal "
                "dulu, atau beri path Drive yang sudah ter-mount lokal)"
            )
        ringkas = {
            "akar": str(akar),
            "shard": sorted(str(p) for p in akar.rglob("*.dat")),
            "knn": sorted(str(p) for p in akar.rglob("*.knn")),
            "manifest": sorted(str(p) for p in akar.rglob("manifest.json")),
            "epoch": sorted(str(p) for p in akar.rglob("epoch.jsonl")),
        }
        ringkas["shard"] += sorted(str(p) for p in akar.rglob("*.bin"))
        ringkas["manifest_terbaru"] = (
            max(ringkas["manifest"],
                key=lambda p: Path(p).stat().st_mtime, default=None)
        )
        if not ringkas["knn"] and not ringkas["manifest"]:
            isi = sorted(str(p.relative_to(akar)) for p in akar.rglob("*"))
            raise SystemExit(
                f"backend colab: tak ada .knn/manifest.json di {akar}; isi: {isi}"
            )
        print(f"[colab] artefak di {akar}: shard={len(ringkas['shard'])} "
              f"knn={len(ringkas['knn'])} manifest={len(ringkas['manifest'])} "
              f"epoch={len(ringkas['epoch'])}")
        if ringkas["manifest_terbaru"]:
            print(f"[colab] manifest terbaru: {ringkas['manifest_terbaru']}")
        return ringkas


if __name__ == "__main__":
    # Entry point skrip langsung; dispatch CLI tinggal di cli.main.
    try:
        from .cli import main
    except ImportError:
        from cli import main  # type: ignore[no-redef]
    raise SystemExit(main())
