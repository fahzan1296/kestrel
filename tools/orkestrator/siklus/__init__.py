"""Package marker untuk tools.orkestrator.siklus.

Modul loop tertutup Kestrel MK1:
- loop_config  : konstanta slug Kaggle, urutan tahap, guardrail
- loop_kernel  : snapshot dataset + utilitas push/poll/unduh/unggah Kaggle, tahap_kode
- loop_tahap   : tahap data, dataset, latih, gate (tahap_kode diimpor dari loop_kernel)
- loop         : CLI entry point slim (argparse + dispatch)
"""
