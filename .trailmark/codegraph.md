# Kestrel MK1 — Codegraph (regenerasi 2026-12-14, pasca-merge #5)

Ringkasan: 427 node, 225 fungsi, 1242 call edge
(trailmark 0.10.0, bahasa c, preanalysis). Graph C tidak berubah sejak regenerasi itu; tambahan modul Python pelatih dicatat di bawah (trailmark 0.10.0 hanya mengindeks bahasa C).

## Call graph: k_selfplay_permainan (depth 3)

```mermaid
flowchart TB
    sp_k_selfplay_permainan["k_selfplay_permainan, function, CC=7"]
    sp_k_pencarian_inisialisasi["k_pencarian_inisialisasi, function, CC=2"]
    sp_k_selfplay_satu_permain["k_selfplay_satu_permain, function, CC=8"]
    sp_core.selfplay.selfplay\.c:k_selfplay_satu_permain.$indirect.(k_u16)["core.selfplay.selfplay\.c:k_selfplay_satu_permain.$indirect.(k_u16), function, CC=0"]
    sp_k_eksekusi_make["k_eksekusi_make, function, CC=13"]
    sp_core.posisi.eksekusi.eksekusi\.c:k_eksekusi_make.$indirect.(k_i8)["core.posisi.eksekusi.eksekusi\.c:k_eksekusi_make.$indirect.(k_i8), function, CC=0"]
    sp_k_zobrist_castling["k_zobrist_castling, function, CC=1"]
    sp_k_langkah_jenis["k_langkah_jenis, function, CC=1"]
    sp_k_langkah_dari["k_langkah_dari, function, CC=1"]
    sp_k_zobrist_giliran["k_zobrist_giliran, function, CC=1"]
    sp_core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN["core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN, function, CC=0"]
    sp_k_langkah_promo["k_langkah_promo, function, CC=2"]
    sp_k_zobrist_ep["k_zobrist_ep, function, CC=2"]
    sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS["core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS, function, CC=0"]
    sp_k_set_kotak["k_set_kotak, function, CC=4"]
    sp_k_langkah_rok["k_langkah_rok, function, CC=2"]
    sp_k_hak_hilang["k_hak_hilang, function, CC=13"]
    sp_k_jenis_promo["k_jenis_promo, function, CC=1"]
    sp_k_ep_bisa_ditangkap["k_ep_bisa_ditangkap, function, CC=5"]
    sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_KODE["core.posisi.eksekusi.eksekusi\.c:K_BIDAK_KODE, function, CC=0"]
    sp_k_kotak_lajur["k_kotak_lajur, function, CC=1"]
    sp_k_geser_benteng_rok["k_geser_benteng_rok, function, CC=7"]
    sp_k_langkah_ke["k_langkah_ke, function, CC=1"]
    sp_k_moves_sah["k_moves_sah, function, CC=3"]
    sp_k_raja_aman["k_raja_aman, function, CC=2"]
    sp_k_moves_pseudo["k_moves_pseudo, function, CC=3"]
    sp_k_random_next["k_random_next, function, CC=1"]
    sp_core.dukungan.random\.c:K_U64["core.dukungan.random\.c:K_U64, function, CC=0"]
    sp_k_pencarian_adalah_mate["k_pencarian_adalah_mate, function, CC=6"]
    sp_k_eksekusi_disorang["k_eksekusi_disorang, function, CC=6"]
    sp_core.pencarian.inti.terminal\.c:K_BIDAK_KODE["core.pencarian.inti.terminal\.c:K_BIDAK_KODE, function, CC=0"]
    sp_k_pencarian_mulai["k_pencarian_mulai, function, CC=16"]
    sp_k_waktu_sekarang_ms["k_waktu_sekarang_ms, function, CC=2"]
    sp_k_tt_bersihkan["k_tt_bersihkan, function, CC=2"]
    sp_k_pencarian_skor_terminal["k_pencarian_skor_terminal, function, CC=4"]
    sp_k_pencarian_aspirasi_window["k_pencarian_aspirasi_window, function, CC=3"]
    sp_core.pencarian.pencarian\.c:k_pencarian_mulai.$indirect.(k_u32)["core.pencarian.pencarian\.c:k_pencarian_mulai.$indirect.(k_u32), function, CC=0"]
    sp_k_pencarian_cek_henti["k_pencarian_cek_henti, function, CC=5"]
    sp_k_pencarian_lintasan_akar["k_pencarian_lintasan_akar, function, CC=5"]
    sp_k_dataset_rekam["k_dataset_rekam, function, CC=5"]
    sp_core.dataset.dataset\.c:k_dataset_rekam.$indirect.(k_u8)["core.dataset.dataset\.c:k_dataset_rekam.$indirect.(k_u8), function, CC=0"]
    sp_tulis_blok["tulis_blok, function, CC=3"]
    sp_k_sys_write["k_sys_write, function, CC=1"]
    sp_k_fen_tulis["k_fen_tulis, function, CC=23"]
    sp_k_kotak_buat["k_kotak_buat, function, CC=1"]
    sp_k_kotak_ke_teks["k_kotak_ke_teks, function, CC=2"]
    sp_k_ak_satu["k_ak_satu, function, CC=2"]
    sp_k_ak_u32["k_ak_u32, function, CC=1"]
    sp_k_bidak_ke_aksara["k_bidak_ke_aksara, function, CC=15"]
    sp_core.posisi.papan.papan_tulis\.c:K_ARRAY_LEN["core.posisi.papan.papan_tulis\.c:K_ARRAY_LEN, function, CC=0"]
    sp_k_eksekusi_kunci["k_eksekusi_kunci, function, CC=2"]
    sp_k_random_seed["k_random_seed, function, CC=1"]
    sp_k_selfplay_permainan -.-> sp_k_pencarian_inisialisasi
    sp_k_selfplay_permainan --> sp_k_selfplay_satu_permain
    sp_k_selfplay_permainan -.-> sp_k_dataset_rekam
    sp_k_selfplay_permainan -.-> sp_k_random_seed
    sp_k_selfplay_satu_permain -..-> sp_core.selfplay.selfplay\.c:k_selfplay_satu_permain.$indirect.(k_u16)
    sp_k_selfplay_satu_permain -.-> sp_k_eksekusi_make
    sp_k_selfplay_satu_permain -.-> sp_k_moves_sah
    sp_k_selfplay_satu_permain -.-> sp_k_random_next
    sp_k_selfplay_satu_permain -.-> sp_k_pencarian_adalah_mate
    sp_k_selfplay_satu_permain -.-> sp_k_pencarian_mulai
    sp_k_eksekusi_make -..-> sp_core.posisi.eksekusi.eksekusi\.c:k_eksekusi_make.$indirect.(k_i8)
    sp_k_eksekusi_make -.-> sp_k_zobrist_castling
    sp_k_eksekusi_make -.-> sp_k_langkah_jenis
    sp_k_eksekusi_make -.-> sp_k_langkah_dari
    sp_k_eksekusi_make -.-> sp_k_zobrist_giliran
    sp_k_eksekusi_make --> sp_core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN
    sp_k_eksekusi_make -.-> sp_k_langkah_promo
    sp_k_eksekusi_make -.-> sp_k_zobrist_ep
    sp_k_eksekusi_make --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS
    sp_k_eksekusi_make --> sp_k_set_kotak
    sp_k_eksekusi_make -.-> sp_k_langkah_rok
    sp_k_eksekusi_make --> sp_k_hak_hilang
    sp_k_eksekusi_make --> sp_k_jenis_promo
    sp_k_eksekusi_make --> sp_k_ep_bisa_ditangkap
    sp_k_eksekusi_make --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_KODE
    sp_k_eksekusi_make -.-> sp_k_kotak_lajur
    sp_k_eksekusi_make --> sp_k_geser_benteng_rok
    sp_k_eksekusi_make -.-> sp_k_langkah_ke
    sp_k_langkah_promo --> sp_k_langkah_jenis
    sp_k_set_kotak --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIT
    sp_k_set_kotak --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_WARNA
    sp_k_set_kotak -.-> sp_k_zobrist_bidak
    sp_k_langkah_rok --> sp_k_langkah_jenis
    sp_k_hak_hilang --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_WARNA
    sp_k_hak_hilang --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS
    sp_k_jenis_promo -..-> sp_core.posisi.eksekusi.eksekusi\.c:k_jenis_promo.$indirect.(k_u8)
    sp_k_ep_bisa_ditangkap --> sp_core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN
    sp_k_ep_bisa_ditangkap --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_WARNA
    sp_k_ep_bisa_ditangkap --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS
    sp_k_ep_bisa_ditangkap -.-> sp_k_ctz
    sp_k_ep_bisa_ditangkap --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIT
    sp_k_ep_bisa_ditangkap -.-> sp_k_kotak_lajur
    sp_k_geser_benteng_rok --> sp_k_set_kotak
    sp_k_geser_benteng_rok --> sp_core.posisi.eksekusi.eksekusi\.c:K_BIDAK_KODE
    sp_k_moves_sah --> sp_k_raja_aman
    sp_k_moves_sah -.-> sp_k_moves_pseudo
    sp_k_raja_aman --> sp_k_raja_kotak
    sp_k_raja_aman -.-> sp_k_eksekusi_make
    sp_k_raja_aman --> sp_core.posisi.movegen.legal\.c:K_WARNA_LAWAN
    sp_k_raja_aman -.-> sp_k_eksekusi_unmake
    sp_k_raja_aman -.-> sp_k_eksekusi_disorang
    sp_k_moves_pseudo --> sp_k_bidak_satu
    sp_k_moves_pseudo --> sp_core.posisi.movegen.pseudo\.c:K_BIDAK_JENIS
    sp_k_moves_pseudo -.-> sp_k_ctz
    sp_k_moves_pseudo --> sp_k_pion_satu
    sp_k_moves_pseudo --> sp_k_rok_satu
    sp_k_random_next --> sp_core.dukungan.random\.c:K_U64
    sp_k_pencarian_adalah_mate -.-> sp_k_eksekusi_disorang
    sp_k_pencarian_adalah_mate --> sp_core.pencarian.inti.terminal\.c:K_BIDAK_KODE
    sp_k_eksekusi_disorang --> sp_k_ada_penyerang
    sp_k_eksekusi_disorang -.-> sp_k_bb_serang_benteng
    sp_k_eksekusi_disorang -.-> sp_k_bb_serang_gajah
    sp_k_eksekusi_disorang --> sp_core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN
    sp_k_eksekusi_disorang -.-> sp_k_bb_serang_kuda
    sp_k_eksekusi_disorang -.-> sp_k_bb_serang_raja
    sp_k_eksekusi_disorang -.-> sp_k_bb_serang_pion
    sp_k_pencarian_mulai -.-> sp_k_waktu_sekarang_ms
    sp_k_pencarian_mulai -.-> sp_k_tt_bersihkan
    sp_k_pencarian_mulai -.-> sp_k_moves_sah
    sp_k_pencarian_mulai -.-> sp_k_pencarian_skor_terminal
    sp_k_pencarian_mulai --> sp_k_pencarian_aspirasi_window
    sp_k_pencarian_mulai -..-> sp_core.pencarian.pencarian\.c:k_pencarian_mulai.$indirect.(k_u32)
    sp_k_pencarian_mulai --> sp_k_pencarian_cek_henti
    sp_k_pencarian_mulai --> sp_k_pencarian_lintasan_akar
    sp_k_waktu_sekarang_ms -.-> sp_k_sys_clock_gettime
    sp_k_pencarian_skor_terminal --> sp_core.pencarian.inti.terminal\.c:K_MATE_DALAM
    sp_k_pencarian_skor_terminal --> sp_k_pencarian_adalah_mate
    sp_k_pencarian_cek_henti -.-> sp_k_waktu_sekarang_ms
    sp_k_pencarian_lintasan_akar --> sp_k_pencarian_cek_henti
    sp_k_pencarian_lintasan_akar -.-> sp_k_pencarian_negamax
    sp_k_pencarian_lintasan_akar -.-> sp_k_eksekusi_make
    sp_k_pencarian_lintasan_akar -.-> sp_k_eksekusi_unmake
    sp_k_dataset_rekam -..-> sp_core.dataset.dataset\.c:k_dataset_rekam.$indirect.(k_u8)
    sp_k_dataset_rekam --> sp_tulis_blok
    sp_k_dataset_rekam -.-> sp_k_fen_tulis
    sp_k_dataset_rekam -.-> sp_k_eksekusi_kunci
    sp_tulis_blok -.-> sp_k_sys_write
    sp_k_fen_tulis -.-> sp_k_kotak_buat
    sp_k_fen_tulis -.-> sp_k_kotak_ke_teks
    sp_k_fen_tulis --> sp_k_ak_satu
    sp_k_fen_tulis --> sp_k_ak_u32
    sp_k_fen_tulis -.-> sp_k_bidak_ke_aksara
    sp_k_fen_tulis --> sp_core.posisi.papan.papan_tulis\.c:K_ARRAY_LEN
    sp_k_kotak_ke_teks --> sp_k_kotak_baris
    sp_k_kotak_ke_teks --> sp_k_kotak_lajur
    sp_k_kotak_ke_teks --> sp_k_kotak_sah
    sp_k_ak_u32 --> sp_k_ak_teks
    sp_k_ak_u32 -.-> sp_k_fmt_u32
    sp_k_bidak_ke_aksara --> sp_core.posisi.papan.papan\.c:K_BIDAK_KODE
```

## Hotspot kompleksitas (top 12 cyclomatic)

| Fungsi | CC | Berkas |
|---|---|---|
| `k_fen_baca` | 23 | core/posisi/papan/papan_fen.c |
| `k_fen_tulis` | 23 | core/posisi/papan/papan_tulis.c |
| `k_pencarian_negamax` | 21 | core/pencarian/inti/negamax.c |
| `k_pencarian_mulai` | 16 | core/pencarian/pencarian.c |
| `k_pencarian_quiescence` | 15 | core/pencarian/inti/kuiesens.c |
| `k_bidak_ke_aksara` | 15 | core/posisi/papan/papan.c |
| `k_pencarian_skor_langkah` | 14 | core/pencarian/urut.c |
| `k_rok_boleh` | 14 | core/posisi/eksekusi/castling.c |
| `k_bidak_dari_aksara` | 14 | core/posisi/papan/papan.c |
| `k_hak_hilang` | 13 | core/posisi/eksekusi/eksekusi.c |
| `k_eksekusi_make` | 13 | core/posisi/eksekusi/eksekusi.c |
| `k_bb_antara` | 10 | core/posisi/bitboard/bitboard.c |

## Modul pelatih Python (di luar graph trailmark — bahasa C saja)

| Modul | SLOC | Peran |
|---|---|---|
| `tools/latih/dataset.py` | 77 | baca rekam `KMRCDS01`, hasil → z, mask rekam ilegal |
| `tools/latih/fitur.py` | 70 | FEN → indeks fitur satu-panas (770), kembaran `k_model_fitur` |
| `tools/latih/jaringan.py` | 161 | jaringan KNN1 (2 kepala), snap int8, `depan_kuant`, simpan/baca `.knn` |
| `tools/latih/latih.py` | 249 | pelatih: Adam + STE int8, ekspor, holdout, manifest/epoch log |
| `tools/latih/uji_peta.py` | 134 | uji pemetaan fitur lawan `core/model/model.c` |
| `tools/latih/pemantauan/catatan.py` | 152 | `Run`: `manifest.json` atomik + `epoch.jsonl` fsync per epoch |
| `tools/latih/pemantauan/metrik.py` | 59 | metrik holdout model int8 ter-ekspor |
| `tools/latih/pemantauan/ringkas.py` | 102 | CLI indeks run dari sebuah akar hasil + diff dua run terbaru |
| `tools/latih/pemantauan/uji_pemantauan.py` | 164 | uji paket pemantauan |

Uji: `python3 tools/latih/pemantauan/uji_pemantauan.py` (tanpa pytest);
uji peta fitur: `python3 tools/latih/uji_peta.py`.

## Modul Kaggle (perantara latih jarak-jauh — juga di luar graph; C murni)

| Modul | SLOC | Peran |
|---|---|---|
| `tools/kaggle/latih_kernel.py` | 69 | kernel Kaggle: mount dataset → rekonstruksi `pemantauan/` → jalankan `tools/latih/latih.py`, tulis ke `/kaggle/working` |
| `tools/kaggle/kernel-metadata.json` | — | metadata push kernel (id, sumber dataset, CPU-only) |
| `tools/kaggle/siapkan_dataset.py` | 84 | staging + `kaggle datasets create` (data shard flat + snapshot pelatih) |
| `tools/kaggle/unduh_hasil.py` | 53 | `kaggle kernels output` + `sha256` + ringkas `manifest.json` |

Catatan: node `proxy` = panggilan tak terpecahkan (makro/IO host); bukan fungsi
sumber, dipakai untuk melihat celah resolusi panggilan. Entri Kaggle/manual ditulis
tangan (CLI trailmark 0.10.0 tidak terpasang → tak bisa regenerasi angka; angka SLOC
di atas diukur dengan gate `tools/check-structure.sh`).
