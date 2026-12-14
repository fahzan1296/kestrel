# ADR 0005: Pencarian Alpha-Beta dengan Transposition Table

- Status: diterima
- Tanggal: 2026-12-14
- Gantikan: —
- Terkait: 0004 (evaluator PSQT PeSTO) sebagai fungsi penilaian

## Konteks

Mesin perlu memilih langkah dari posisi yang sah. Alternatifnya minimax penuh
(eksponensial, tak layak untuk depth > 4) atau pencarian sederhana satu ply
(terlalu lemah untuk menghasilkan label latih bermutu). Tujuan generasi
pertama: self-play determinis dengan label skor yang stabil, bukan kekuatan
maksimal — tetapi arsitekturnya harus memuat peningkatan (NNUE, LMR) tanpa
rombak.

## Keputusan

Negamax alpha-beta full-width di `core/pencarian/inti/`, dengan:

1. **Quiescence search** sebagai horizon: hanya capture/promosi di node kedalaman
   0, mencegah horizon effect pada label.
2. **Transposition table** `k_tt` 16 MiB (`K_TT_LOG2 = 20` slot 16 byte),
   probe mengembalikan skor hanya pada `kedalaman > 0` agar skor mate tetap
   relatif ke node; hash move selalu dipakai untuk ordering bahkan saat
   kedalaman 0.
3. **Move ordering** MVV-LVA + killer (2/ply) + history (butterfly).
4. **Move ordering dari TT** diperlakukan sebagai kandidat pertama.
5. **Futility + null-move pruning** di node kedalaman rendah; null-move
   dilewati bila posisi cek atau pihak hanya punya pion (zugzwang).
6. **Iterative deepening** di driver `k_pencarian_lintasan_akar`; langkah root
   legal dibangkitkan sekali per iterasi.
7. **Batas keras ply** `K_PLY_MAKS` pada negamax dan quiescence untuk melindungi
   stack; konsistensi diuji membandingkan node/skor/langkah dua pencarian pada
   fixture sama.

## Konsekuensi

- Label self-play (skor `i32` cp) stabil: quiescence menutup horizon sehingga
  tak ada loncatan nilai tajam saat satu-satunya capture diambil/dibiarkan.
- Determinisme dijaga: tidak ada waktu nyata pada jalur default (`waktu_ms`
  dan `nodes_maks` boleh 0), sehingga dataset bitwise-reproducible — dibuktikan
  dengan dua run identik (`cmp` sama).
- Batas ply dicapai menjadi hasil permainan eksplisit (`K_HASIL_TAK_SELESAI`)
  yang menghentikan loop permainan; bug "hang saat batas ply" terjadi karena
  sentinel itu identik dengan nilai "belum ada keputusan" dan kini diperbaiki
  dengan status balik `kbool` dari satu langkah permainan.
- Ukuran: pencarian 1 ply per langkah cukup untuk dataset generasi pertama;
  kedalaman bisa dinaikkan tanpa mengubah format rekam.

## Hasil uji

Hasil uji: `tests/kasus/pencarian/case_quiescence.c` (qnodes > 0, nodes >
qnodes), `case_search_dasar.c` (pengecekan mate/stalemate), dan
`case_search.c` (hasil pencarian dan konsistensi).