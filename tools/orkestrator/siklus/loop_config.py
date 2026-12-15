"""Konfigurasi konstan loop tertutup Kestrel MK1."""
from __future__ import annotations

# Slug Kaggle generasi berjalan (gen3); ganti via argumen hanya untuk percobaan.
KERNEL_BUAT = "fahzandewantara/kestrel-buat-data-gen3"
KERNEL_LATIH = "fahzandewantara/kestrel-latih-gen3"
DATASET_GEN3 = "fahzandewantara/kestrel-data-gen3"
ENGINE_SRC = "fahzandewantara/kestrel-engine-src"
TRAINER = "fahzandewantara/kestrel-trainer"

KEDALAMAN_DATA_MAKS = 6  # guardrail bukti NPS
TAHAP_URUT = ("kode", "data", "dataset", "latih", "gate")
STATUS_SELESAI = ("COMPLETE",)
# CANCEL_ACKNOWLEDGED: status terminal nyata Kaggle untuk kernel yang
# dibatalkan eksternal (run2); tanpa ini loop menunggu sampai timeout.
STATUS_GAGAL = ("ERROR", "CANCELLED", "CANCEL_ACKNOWLEDGED", "FAILED")
