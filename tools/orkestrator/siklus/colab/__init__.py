"""Package marker untuk tools.orkestrator.siklus.colab.

Backend fallback Colab (GPU) bila Kaggle tidak tersedia:
- catatan_colab : konstanta, normalisasi config, pembangun notebook .ipynb
- sel_notebook  : pembangun sel-sel notebook (dipakai catatan_colab)
- backend       : ColabBackend (siapkan / jalankan / unduh)
- cli           : CLI backend (parser + dispatch; backend.py shim ke sini)
- uji/uji_colab   : runner uji mandiri tanpa pytest (`python3 .../colab/uji/uji_colab.py`)
- uji/uji_notebook: uji JSON/sintaks/kredensial notebook (dipakai runner)

Penghubung ke loop.py (sengaja belum dirangkai) direncanakan begini:

    from tools.orkestrator.siklus.colab.backend import ColabBackend
    backend = ColabBackend()
    backend.siapkan(staging, config_dict)   # tulis notebook + config.json
    backend.jalankan(kering=True)           # validasi lokal, tanpa jaringan
    # pengguna menjalankan notebook di Colab lalu mengunduh artefak manual
    hasil = backend.unduh("folder/hasil-manual")
"""
