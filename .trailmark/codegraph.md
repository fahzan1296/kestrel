# Kestrel MK1 — Codegraph (ringkasan diregenerasi 2026-12-16, tree `42437e8`)

Ringkasan: 510 node, 264 fungsi, 1580 call edge, 74 berkas sumber
(trailmark 0.10.0, bahasa c, preanalysis). Perintah:
`trailmark analyze . -l c --preanalysis --summary` dan `--json` ke
`.trailmark/codegraph.json` (ter-ignore git). Diagram di bawah dari
regenerasi 2026-12-15 (`e043ae4`); modul Python di luar graph (trailmark
hanya mengindeks bahasa C) dicatat terpisah di bawah.

## Call graph di sekitar k_selfplay_permainan (depth 3)

```mermaid
flowchart TB
    core_selfplay_selfplay__c_k_selfplay_permainan["k_selfplay_permainan, function, CC=7"]
    core_dukungan_random__c_k_random_seed["k_random_seed, function, CC=1"]
    core_pencarian_pencarian__c_k_pencarian_inisialisasi["k_pencarian_inisialisasi, function, CC=2"]
    core_selfplay_selfplay__c_k_selfplay_satu_permain["k_selfplay_satu_permain, function, CC=9"]
    core_dataset_dataset__c_k_dataset_rekam["k_dataset_rekam, function, CC=5"]
    devices_mesin_duel__c_k_perintah_duel["k_perintah_duel, function, CC=11"]
    devices_mesin_mesin__c_perintah_selfplay["perintah_selfplay, function, CC=9"]
    core_posisi_zobrist_zobrist__c_k_zobrist_init["k_zobrist_init, function, CC=2"]
    devices_mesin_mesin__c_posisi_awal_perm["posisi_awal_perm, function, CC=2"]
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif["k_uji_komparatif, function, CC=6"]
    tests_kasus_inti_case_basic__c_k_uji_acak["k_uji_acak, function, CC=7"]
    devices_mesin_mesin__c_perintah_cari["perintah_cari, function, CC=5"]
    tests_kasus_model_case_search__c_test_konsistensi["test_konsistensi, function, CC=1"]
    tests_kasus_model_case_search__c_k_test_pencarian["k_test_pencarian, function, CC=5"]
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar["k_test_pencarian_dasar, function, CC=2"]
    core_posisi_movegen_legal__c_k_moves_sah["k_moves_sah, function, CC=12"]
    core_pencarian_inti_terminal__c_k_pencarian_adalah_mate["k_pencarian_adalah_mate, function, CC=6"]
    proxy_unresolved_core_selfplay_selfplay__c_k_selfplay_satu_permain__indirect__k_u16_["core.selfplay.selfplay\.c:k_selfplay_satu_permain.$indirect.(k_u16), proxy"]
    core_dukungan_random__c_k_random_next["k_random_next, function, CC=1"]
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make["k_eksekusi_make, function, CC=13"]
    core_pencarian_pencarian__c_k_pencarian_mulai["k_pencarian_mulai, function, CC=16"]
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_kunci["k_eksekusi_kunci, function, CC=2"]
    proxy_unresolved_core_dataset_dataset__c_k_dataset_rekam__indirect__k_u8_["core.dataset.dataset\.c:k_dataset_rekam.$indirect.(k_u8), proxy"]
    core_posisi_papan_papan_tulis__c_k_fen_tulis["k_fen_tulis, function, CC=23"]
    core_dataset_dataset__c_tulis_blok["tulis_blok, function, CC=3"]
    devices_host_model_berkas__c_k_arg_posisional["k_arg_posisional, function, CC=5"]
    devices_mesin_mesin__c_lapor_gagal["lapor_gagal, function, CC=1"]
    devices_mesin_mesin__c_k_num_dari_teks["k_num_dari_teks, function, CC=4"]
    devices_mesin_duel__c_muat_pemain["muat_pemain, function, CC=1"]
    core_posisi_papan_papan__c_k_posisi_awal["k_posisi_awal, function, CC=3"]
    proxy_unresolved_devices_mesin_duel__c_K_WRITE["devices.mesin.duel\.c:K_WRITE, proxy"]
    devices_channel__c_k_write_u32["k_write_u32, function, CC=2"]
    devices_mesin_duel__c_tulis_permil["tulis_permil, function, CC=2"]
    devices_mesin_mesin__c_k_main["k_main, function, CC=7"]
    devices_mesin_mesin__c_k_num_u64_dari_teks["k_num_u64_dari_teks, function, CC=5"]
    devices_host_model_berkas__c_k_model_dari_arg["k_model_dari_arg, function, CC=3"]
    core_dataset_dataset__c_k_dataset_mulai["k_dataset_mulai, function, CC=7"]
    proxy_unresolved_devices_mesin_mesin__c_K_WRITE["devices.mesin.mesin\.c:K_WRITE, proxy"]
    core_dataset_dataset__c_k_dataset_selesai["k_dataset_selesai, function, CC=2"]
    core_dukungan_format__c_k_fmt_u32["k_fmt_u32, function, CC=2"]
    proxy_unresolved_devices_mesin_mesin__c_K_WRITE_STR["devices.mesin.mesin\.c:K_WRITE_STR, proxy"]
    devices_host_channel__c_k_write["k_write, function, CC=4"]
    core_dukungan_random__c_k_random_fill["k_random_fill, function, CC=2"]
    core_posisi_zobrist_zobrist__c_k_zobrist_siapkan["k_zobrist_siapkan, function, CC=2"]
    core_posisi_papan_papan_fen__c_k_fen_baca["k_fen_baca, function, CC=23"]
    proxy_unresolved_devices_mesin_mesin__c_K_ARRAY_LEN["devices.mesin.mesin\.c:K_ARRAY_LEN, proxy"]
    proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_U64["tests.kasus.bitboard.case_bitboard\.c:K_U64, proxy"]
    proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_BIT["tests.kasus.bitboard.case_bitboard\.c:K_BIT, proxy"]
    tests_kasus_bitboard_case_bitboard__c_k_periksa_u64["k_periksa_u64, function, CC=2"]
    core_posisi_bitboard_bitboard__c_k_bb_serang_kuda["k_bb_serang_kuda, function, CC=1"]
    tests_acuan_bitboard__h_k_ref_kuda["k_ref_kuda, function, CC=3"]
    core_posisi_bitboard_bitboard__c_k_bb_serang_raja["k_bb_serang_raja, function, CC=1"]
    tests_acuan_bitboard__h_k_ref_raja["k_ref_raja, function, CC=4"]
    core_posisi_bitboard_bitboard__c_k_bb_serang_pion["k_bb_serang_pion, function, CC=2"]
    tests_acuan_bitboard__h_k_ref_pion["k_ref_pion, function, CC=4"]
    core_posisi_bitboard_bitboard__c_k_bb_serang_benteng["k_bb_serang_benteng, function, CC=1"]
    tests_acuan_bitboard__h_k_ref_benteng["k_ref_benteng, function, CC=2"]
    core_posisi_bitboard_bitboard__c_k_bb_serang_gajah["k_bb_serang_gajah, function, CC=1"]
    tests_acuan_bitboard__h_k_ref_gajah["k_ref_gajah, function, CC=2"]
    core_posisi_bitboard_bitboard__c_k_bb_antara["k_bb_antara, function, CC=10"]
    tests_acuan_bitboard__h_k_ref_antara["k_ref_antara, function, CC=7"]
    tests_kasus_bitboard_case_bitboard__c_k_test_bitboard["k_test_bitboard, function, CC=1"]
    proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64["tests.kasus.inti.case_basic\.c:K_U64, proxy"]
    tests_kasus_inti_case_basic__c_k_periksa_u64["k_periksa_u64, function, CC=2"]
    tests_kasus_inti_case_basic__c_k_periksa["k_periksa, function, CC=2"]
    proxy_unresolved_tests_kasus_inti_case_basic__c_K_ARRAY_LEN["tests.kasus.inti.case_basic\.c:K_ARRAY_LEN, proxy"]
    tests_kasus_inti_case_basic__c_k_test_basic["k_test_basic, function, CC=1"]
    core_dukungan_format__c_k_fmt_hex64["k_fmt_hex64, function, CC=2"]
    devices_channel__c_k_write_i64["k_write_i64, function, CC=2"]
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari["k_cetak_hasil_cari, function, CC=3"]
    proxy_unresolved_tests_kasus_model_case_search__c_K_CEK["tests.kasus.model.case_search\.c:K_CEK, proxy"]
    tests_kasus_model_case_search_dasar__c_k_baca_fen["k_baca_fen, function, CC=5"]
    tests_kasus_model_case_search_dasar__c_k_cari_kedalaman["k_cari_kedalaman, function, CC=1"]
    proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_LINE["tests.kasus.model.case_search\.c:K_WRITE_LINE, proxy"]
    tests_kasus_model_case_search__c_test_quiescence_capture["test_quiescence_capture, function, CC=1"]
    tests_kasus_model_case_search__c_test_perft_baseline["test_perft_baseline, function, CC=1"]
    tests_kasus_model_case_search__c_test_batas_waktu_abort["test_batas_waktu_abort, function, CC=4"]
    proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE["tests.kasus.model.case_search\.c:K_WRITE, proxy"]
    proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_STR["tests.kasus.model.case_search\.c:K_WRITE_STR, proxy"]
    proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE_LINE["tests.kasus.model.case_search_dasar\.c:K_WRITE_LINE, proxy"]
    tests_kasus_model_case_search_dasar__c_test_posisi_awal["test_posisi_awal, function, CC=1"]
    tests_kasus_model_case_search_dasar__c_test_mate_in_1["test_mate_in_1, function, CC=1"]
    tests_kasus_model_case_search_dasar__c_test_mate_in_2["test_mate_in_2, function, CC=1"]
    tests_kasus_model_case_search_dasar__c_test_stalemate["test_stalemate, function, CC=1"]
    proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE["tests.kasus.model.case_search_dasar\.c:K_WRITE, proxy"]
    core_posisi_movegen_pseudo__c_k_moves_pseudo["k_moves_pseudo, function, CC=3"]
    proxy_unresolved_core_posisi_movegen_legal__c_K_BIDAK_KODE["core.posisi.movegen.legal\.c:K_BIDAK_KODE, proxy"]
    core_posisi_movegen_legal__c_k_raja_kotak["k_raja_kotak, function, CC=3"]
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_disorang["k_eksekusi_disorang, function, CC=6"]
    core_posisi_langkah_langkah__h_k_langkah_dari["k_langkah_dari, function, CC=1"]
    core_posisi_langkah_langkah__h_k_langkah_ke["k_langkah_ke, function, CC=1"]
    core_posisi_movegen_legal__c_k_raja_aman["k_raja_aman, function, CC=2"]
    core_posisi_movegen_legal__c_k_pin_hitung["k_pin_hitung, function, CC=10"]
    core_posisi_langkah_langkah__h_k_langkah_jenis["k_langkah_jenis, function, CC=1"]
    core_posisi_langkah_langkah__h_k_langkah_rok["k_langkah_rok, function, CC=2"]
    proxy_unresolved_core_posisi_movegen_legal__c_K_BIT["core.posisi.movegen.legal\.c:K_BIT, proxy"]
    core_pencarian_inti_negamax__c_k_pencarian_negamax["k_pencarian_negamax, function, CC=27"]
    core_pencarian_urut__c_k_pencarian_gen_urut["k_pencarian_gen_urut, function, CC=4"]
    core_posisi_movegen_movegen__c_k_moves_perft["k_moves_perft, function, CC=4"]
    tests_kasus_model_case_search_dasar__c_k_debug_posisi["k_debug_posisi, function, CC=5"]
    tests_kasus_movegen_case_movegen__c_k_test_movegen["k_test_movegen, function, CC=9"]
    proxy_unresolved_core_pencarian_inti_terminal__c_K_BIDAK_KODE["core.pencarian.inti.terminal\.c:K_BIDAK_KODE, proxy"]
    core_pencarian_inti_terminal__c_k_pencarian_skor_terminal["k_pencarian_skor_terminal, function, CC=4"]
    proxy_unresolved_core_dukungan_random__c_K_U64["core.dukungan.random\.c:K_U64, proxy"]
    proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_WARNA_LAWAN["core.posisi.eksekusi.eksekusi\.c:K_WARNA_LAWAN, proxy"]
    core_posisi_zobrist_zobrist__c_k_zobrist_castling["k_zobrist_castling, function, CC=1"]
    core_posisi_zobrist_zobrist__c_k_zobrist_ep["k_zobrist_ep, function, CC=2"]
    core_koordinat_kotak__c_k_kotak_lajur["k_kotak_lajur, function, CC=1"]
    core_posisi_eksekusi_eksekusi__c_k_set_kotak["k_set_kotak, function, CC=4"]
    core_posisi_langkah_langkah__h_k_langkah_promo["k_langkah_promo, function, CC=2"]
    proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_BIDAK_KODE["core.posisi.eksekusi.eksekusi\.c:K_BIDAK_KODE, proxy"]
    core_posisi_eksekusi_eksekusi__c_k_jenis_promo["k_jenis_promo, function, CC=1"]
    core_posisi_eksekusi_eksekusi__c_k_geser_benteng_rok["k_geser_benteng_rok, function, CC=7"]
    core_posisi_eksekusi_eksekusi__c_k_hak_hilang["k_hak_hilang, function, CC=13"]
    proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_BIDAK_JENIS["core.posisi.eksekusi.eksekusi\.c:K_BIDAK_JENIS, proxy"]
    core_posisi_eksekusi_eksekusi__c_k_ep_bisa_ditangkap["k_ep_bisa_ditangkap, function, CC=5"]
    proxy_unresolved_core_posisi_eksekusi_eksekusi__c_k_eksekusi_make__indirect__k_i8_["core.posisi.eksekusi.eksekusi\.c:k_eksekusi_make.$indirect.(k_i8), proxy"]
    core_posisi_zobrist_zobrist__c_k_zobrist_giliran["k_zobrist_giliran, function, CC=1"]
    core_pencarian_inti_kuiesens__c_k_pencarian_quiescence["k_pencarian_quiescence, function, CC=15"]
    core_pencarian_pencarian__c_k_pencarian_lintasan_akar["k_pencarian_lintasan_akar, function, CC=5"]
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_make["k_uji_make, function, CC=3"]
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_bulang["k_uji_bulang, function, CC=4"]
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_kunci_full["k_uji_kunci_full, function, CC=3"]
    core_pencarian_waktu__c_k_waktu_sekarang_ms["k_waktu_sekarang_ms, function, CC=2"]
    core_pencarian_inti_tabel__c_k_tt_bersihkan["k_tt_bersihkan, function, CC=2"]
    core_pencarian_pencarian__c_k_pencarian_cek_henti["k_pencarian_cek_henti, function, CC=6"]
    core_pencarian_pencarian__c_k_pencarian_aspirasi_window["k_pencarian_aspirasi_window, function, CC=3"]
    proxy_unresolved_core_pencarian_pencarian__c_k_pencarian_mulai__indirect__k_u32_["core.pencarian.pencarian\.c:k_pencarian_mulai.$indirect.(k_u32), proxy"]
    tests_kasus_model_case_search_dasar__c_k_cari_waktu["k_cari_waktu, function, CC=1"]
    core_koordinat_kotak__c_k_kotak_buat["k_kotak_buat, function, CC=1"]
    core_posisi_papan_papan_tulis__c_k_ak_satu["k_ak_satu, function, CC=2"]
    core_posisi_papan_papan__c_k_bidak_ke_aksara["k_bidak_ke_aksara, function, CC=15"]
    proxy_unresolved_core_posisi_papan_papan_tulis__c_K_ARRAY_LEN["core.posisi.papan.papan_tulis\.c:K_ARRAY_LEN, proxy"]
    core_koordinat_kotak__c_k_kotak_ke_teks["k_kotak_ke_teks, function, CC=2"]
    core_posisi_papan_papan_tulis__c_k_ak_u32["k_ak_u32, function, CC=1"]
    tests_kasus_papan_case_papan__c_k_uji_bulang["k_uji_bulang, function, CC=3"]
    tests_kasus_papan_case_papan__c_k_test_papan["k_test_papan, function, CC=5"]
    devices_host_system__c_k_sys_write["k_sys_write, function, CC=1"]
    core_inti_basic__c_k_streq["k_streq, function, CC=2"]
    devices_mesin_mesin__c_perintah_eval["perintah_eval, function, CC=6"]
    proxy_unresolved_devices_mesin_mesin__c_k_num_dari_teks__indirect__k_u32_["devices.mesin.mesin\.c:k_num_dari_teks.$indirect.(k_u32), proxy"]
    devices_host_model_berkas__c_k_model_opsi["k_model_opsi, function, CC=3"]
    core_posisi_papan_papan__c_k_posisi_kosong["k_posisi_kosong, function, CC=3"]
    proxy_unresolved_core_posisi_papan_papan__c_K_BIDAK_KODE["core.posisi.papan.papan\.c:K_BIDAK_KODE, proxy"]
    core_posisi_papan_papan__c_k_posisi_segarkan["k_posisi_segarkan, function, CC=4"]
    core_posisi_zobrist_zobrist__c_k_zobrist_kunci["k_zobrist_kunci, function, CC=6"]
    tests_kasus_bitboard_case_bitboard__c_k_periksa_u32["k_periksa_u32, function, CC=2"]
    tests_kasus_inti_case_basic__c_k_periksa_u32["k_periksa_u32, function, CC=2"]
    tests_main__c_k_main["k_main, function, CC=5"]
    proxy_unresolved_devices_mesin_duel__c_tulis_permil__indirect__k_u32_["devices.mesin.duel\.c:tulis_permil.$indirect.(k_u32), proxy"]
    proxy_unresolved_devices_mesin_mesin__c_K_WRITE_LINE["devices.mesin.mesin\.c:K_WRITE_LINE, proxy"]
    devices_mesin_mesin__c_perintah_versi["perintah_versi, function, CC=1"]
    proxy_unresolved_devices_mesin_mesin__c_k_num_u64_dari_teks__indirect__k_u64_["devices.mesin.mesin\.c:k_num_u64_dari_teks.$indirect.(k_u64), proxy"]
    devices_host_model_berkas__c_cari_nilai_opsi["cari_nilai_opsi, function, CC=3"]
    devices_host_model_berkas__c_k_model_muat["k_model_muat, function, CC=7"]
    proxy_unresolved_core_dataset_dataset__c_k_sys_open["core.dataset.dataset\.c:k_sys_open, proxy"]
    proxy_unresolved_core_dataset_dataset__c_k_dataset_mulai__indirect__k_u8_["core.dataset.dataset\.c:k_dataset_mulai.$indirect.(k_u8), proxy"]
    devices_host_system__c_k_sys_close["k_sys_close, function, CC=1"]
    core_dukungan_format__c_k_fmt_balik["k_fmt_balik, function, CC=2"]
    tests_kasus_inti_case_basic__c_k_uji_format["k_uji_format, function, CC=1"]
    devices_channel__c_k_write_str["k_write_str, function, CC=1"]
    devices_channel__c_k_write_hex64["k_write_hex64, function, CC=2"]
    tests_kasus_eksekusi_case_eksekusi__c_k_tulis_baris["k_tulis_baris, function, CC=1"]
    tests_kasus_inti_case_basic__c_k_periksa_teks["k_periksa_teks, function, CC=2"]
    tests_kasus_movegen_case_movegen__c_k_tulis_baris["k_tulis_baris, function, CC=1"]
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_dukungan_random__c_k_random_seed
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    core_selfplay_selfplay__c_k_selfplay_permainan --> core_selfplay_selfplay__c_k_selfplay_satu_permain
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_dataset_dataset__c_k_dataset_rekam
    devices_mesin_duel__c_k_perintah_duel -.-> core_selfplay_selfplay__c_k_selfplay_permainan
    devices_mesin_mesin__c_perintah_selfplay -.-> core_selfplay_selfplay__c_k_selfplay_permainan
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_seed
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_dukungan_random__c_k_random_seed
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_duel__c_k_perintah_duel -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_mesin__c_perintah_cari -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_mesin__c_perintah_selfplay -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_test_konsistensi -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_test_konsistensi -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_k_test_pencarian -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_pencarian_inti_terminal__c_k_pencarian_adalah_mate
    core_selfplay_selfplay__c_k_selfplay_satu_permain -..-> proxy_unresolved_core_selfplay_selfplay__c_k_selfplay_satu_permain__indirect__k_u16_
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_dukungan_random__c_k_random_next
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_selfplay_selfplay__c_k_selfplay_permainan --> core_selfplay_selfplay__c_k_selfplay_satu_permain
    core_dataset_dataset__c_k_dataset_rekam -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_kunci
    core_dataset_dataset__c_k_dataset_rekam -..-> proxy_unresolved_core_dataset_dataset__c_k_dataset_rekam__indirect__k_u8_
    core_dataset_dataset__c_k_dataset_rekam -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    core_dataset_dataset__c_k_dataset_rekam --> core_dataset_dataset__c_tulis_blok
    core_selfplay_selfplay__c_k_selfplay_permainan -.-> core_dataset_dataset__c_k_dataset_rekam
    devices_mesin_duel__c_k_perintah_duel -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_muat_pemain
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_muat_pemain
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_duel__c_k_perintah_duel -.-> core_posisi_papan_papan__c_k_posisi_awal
    devices_mesin_duel__c_k_perintah_duel -.-> core_selfplay_selfplay__c_k_selfplay_permainan
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_mesin__c_k_main -.-> devices_mesin_duel__c_k_perintah_duel
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_u64_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_model_berkas__c_k_model_dari_arg
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dataset_dataset__c_k_dataset_mulai
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_posisi_awal_perm
    devices_mesin_mesin__c_perintah_selfplay -.-> core_selfplay_selfplay__c_k_selfplay_permainan
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dataset_dataset__c_k_dataset_selesai
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dukungan_format__c_k_fmt_u32
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE_STR
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_selfplay
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_seed
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_fill
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_next
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_fill
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_fill
    core_posisi_zobrist_zobrist__c_k_zobrist_siapkan --> core_posisi_zobrist_zobrist__c_k_zobrist_init
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_dukungan_random__c_k_random_seed
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_dukungan_random__c_k_random_next
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_posisi_papan_papan_fen__c_k_fen_baca
    devices_mesin_mesin__c_posisi_awal_perm --> proxy_unresolved_devices_mesin_mesin__c_K_ARRAY_LEN
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_posisi_papan_papan__c_k_posisi_awal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_posisi_awal_perm
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_U64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_U64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_U64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_BIT
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> proxy_unresolved_tests_kasus_bitboard_case_bitboard__c_K_U64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_kuda
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_kuda
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_raja
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_raja
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_pion
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_pion
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_pion
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_pion
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_dukungan_random__c_k_random_next
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_benteng
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_benteng
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_serang_gajah
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_gajah
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif --> tests_kasus_bitboard_case_bitboard__c_k_periksa_u64
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_posisi_bitboard_bitboard__c_k_bb_antara
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> tests_acuan_bitboard__h_k_ref_antara
    tests_kasus_bitboard_case_bitboard__c_k_test_bitboard --> tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_U64
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak --> tests_kasus_inti_case_basic__c_k_periksa_u64
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak --> tests_kasus_inti_case_basic__c_k_periksa
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_fill
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_ARRAY_LEN
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_seed
    tests_kasus_inti_case_basic__c_k_uji_acak --> proxy_unresolved_tests_kasus_inti_case_basic__c_K_ARRAY_LEN
    tests_kasus_inti_case_basic__c_k_uji_acak --> tests_kasus_inti_case_basic__c_k_periksa_u64
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_test_basic --> tests_kasus_inti_case_basic__c_k_uji_acak
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari -.-> core_posisi_papan_papan_fen__c_k_fen_baca
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_model_berkas__c_k_model_dari_arg
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    devices_mesin_mesin__c_perintah_cari -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari -.-> core_dukungan_format__c_k_fmt_hex64
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari -.-> devices_channel__c_k_write_i64
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_cari -.-> devices_mesin_hasil_cari__c_k_cetak_hasil_cari
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_cari
    tests_kasus_model_case_search__c_test_konsistensi --> proxy_unresolved_tests_kasus_model_case_search__c_K_CEK
    tests_kasus_model_case_search__c_test_konsistensi -.-> tests_kasus_model_case_search_dasar__c_k_baca_fen
    tests_kasus_model_case_search__c_test_konsistensi -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_test_konsistensi -.-> tests_kasus_model_case_search_dasar__c_k_cari_kedalaman
    tests_kasus_model_case_search__c_test_konsistensi -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_test_konsistensi -.-> tests_kasus_model_case_search_dasar__c_k_cari_kedalaman
    tests_kasus_model_case_search__c_test_konsistensi --> proxy_unresolved_tests_kasus_model_case_search__c_K_CEK
    tests_kasus_model_case_search__c_test_konsistensi --> proxy_unresolved_tests_kasus_model_case_search__c_K_CEK
    tests_kasus_model_case_search__c_test_konsistensi --> proxy_unresolved_tests_kasus_model_case_search__c_K_CEK
    tests_kasus_model_case_search__c_k_test_pencarian --> tests_kasus_model_case_search__c_test_konsistensi
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_LINE
    tests_kasus_model_case_search__c_k_test_pencarian -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search__c_k_test_pencarian --> tests_kasus_model_case_search__c_test_quiescence_capture
    tests_kasus_model_case_search__c_k_test_pencarian --> tests_kasus_model_case_search__c_test_konsistensi
    tests_kasus_model_case_search__c_k_test_pencarian --> tests_kasus_model_case_search__c_test_perft_baseline
    tests_kasus_model_case_search__c_k_test_pencarian --> tests_kasus_model_case_search__c_test_batas_waktu_abort
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_LINE
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_STR
    tests_kasus_model_case_search__c_k_test_pencarian --> proxy_unresolved_tests_kasus_model_case_search__c_K_WRITE_LINE
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE_LINE
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar -.-> core_pencarian_pencarian__c_k_pencarian_inisialisasi
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> tests_kasus_model_case_search_dasar__c_test_posisi_awal
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> tests_kasus_model_case_search_dasar__c_test_mate_in_1
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> tests_kasus_model_case_search_dasar__c_test_mate_in_2
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> tests_kasus_model_case_search_dasar__c_test_stalemate
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE_LINE
    tests_kasus_model_case_search_dasar__c_k_test_pencarian_dasar --> proxy_unresolved_tests_kasus_model_case_search_dasar__c_K_WRITE_LINE
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_movegen_pseudo__c_k_moves_pseudo
    core_posisi_movegen_legal__c_k_moves_sah --> proxy_unresolved_core_posisi_movegen_legal__c_K_BIDAK_KODE
    core_posisi_movegen_legal__c_k_moves_sah --> core_posisi_movegen_legal__c_k_raja_kotak
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_disorang
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_dari
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_ke
    core_posisi_movegen_legal__c_k_moves_sah --> core_posisi_movegen_legal__c_k_raja_aman
    core_posisi_movegen_legal__c_k_moves_sah --> core_posisi_movegen_legal__c_k_pin_hitung
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_dari
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_ke
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_jenis
    core_posisi_movegen_legal__c_k_moves_sah -.-> core_posisi_langkah_langkah__h_k_langkah_rok
    core_posisi_movegen_legal__c_k_moves_sah --> core_posisi_movegen_legal__c_k_raja_aman
    core_posisi_movegen_legal__c_k_moves_sah --> proxy_unresolved_core_posisi_movegen_legal__c_K_BIT
    core_pencarian_inti_negamax__c_k_pencarian_negamax -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_pencarian_urut__c_k_pencarian_gen_urut -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_posisi_movegen_movegen__c_k_moves_perft -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_posisi_movegen_movegen__c_k_moves_perft -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_movegen_legal__c_k_moves_sah
    tests_kasus_model_case_search__c_test_batas_waktu_abort -.-> core_posisi_movegen_legal__c_k_moves_sah
    tests_kasus_model_case_search_dasar__c_k_debug_posisi -.-> core_posisi_movegen_legal__c_k_moves_sah
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_pencarian_inti_terminal__c_k_pencarian_adalah_mate --> proxy_unresolved_core_pencarian_inti_terminal__c_K_BIDAK_KODE
    core_pencarian_inti_terminal__c_k_pencarian_adalah_mate -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_disorang
    core_pencarian_inti_terminal__c_k_pencarian_skor_terminal --> core_pencarian_inti_terminal__c_k_pencarian_adalah_mate
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_pencarian_inti_terminal__c_k_pencarian_adalah_mate
    core_selfplay_selfplay__c_k_selfplay_satu_permain -..-> proxy_unresolved_core_selfplay_selfplay__c_k_selfplay_satu_permain__indirect__k_u16_
    core_dukungan_random__c_k_random_next --> proxy_unresolved_core_dukungan_random__c_K_U64
    core_dukungan_random__c_k_random_next --> proxy_unresolved_core_dukungan_random__c_K_U64
    core_dukungan_random__c_k_random_fill --> core_dukungan_random__c_k_random_next
    core_posisi_zobrist_zobrist__c_k_zobrist_init -.-> core_dukungan_random__c_k_random_next
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_dukungan_random__c_k_random_next
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_dukungan_random__c_k_random_next
    tests_kasus_bitboard_case_bitboard__c_k_uji_komparatif -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    tests_kasus_inti_case_basic__c_k_uji_acak -.-> core_dukungan_random__c_k_random_next
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_langkah_langkah__h_k_langkah_dari
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_langkah_langkah__h_k_langkah_ke
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_langkah_langkah__h_k_langkah_jenis
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_WARNA_LAWAN
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_zobrist_zobrist__c_k_zobrist_castling
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_zobrist_zobrist__c_k_zobrist_ep
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_koordinat_kotak__c_k_kotak_lajur
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_set_kotak
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_langkah_langkah__h_k_langkah_promo
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_set_kotak
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_BIDAK_KODE
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_jenis_promo
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_set_kotak
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_set_kotak
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_langkah_langkah__h_k_langkah_rok
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_geser_benteng_rok
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_hak_hilang
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> proxy_unresolved_core_posisi_eksekusi_eksekusi__c_K_BIDAK_JENIS
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make --> core_posisi_eksekusi_eksekusi__c_k_ep_bisa_ditangkap
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -..-> proxy_unresolved_core_posisi_eksekusi_eksekusi__c_k_eksekusi_make__indirect__k_i8_
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_zobrist_zobrist__c_k_zobrist_castling
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_zobrist_zobrist__c_k_zobrist_ep
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_koordinat_kotak__c_k_kotak_lajur
    core_posisi_eksekusi_eksekusi__c_k_eksekusi_make -.-> core_posisi_zobrist_zobrist__c_k_zobrist_giliran
    core_pencarian_inti_kuiesens__c_k_pencarian_quiescence -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_pencarian_inti_negamax__c_k_pencarian_negamax -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_pencarian_pencarian__c_k_pencarian_lintasan_akar -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_posisi_movegen_legal__c_k_raja_aman -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_posisi_movegen_movegen__c_k_moves_perft -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_make -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_bulang -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_kunci_full -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_make
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_pencarian_waktu__c_k_waktu_sekarang_ms
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_pencarian_inti_tabel__c_k_tt_bersihkan
    core_pencarian_pencarian__c_k_pencarian_mulai --> core_pencarian_pencarian__c_k_pencarian_cek_henti
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_pencarian_waktu__c_k_waktu_sekarang_ms
    core_pencarian_pencarian__c_k_pencarian_mulai --> core_pencarian_pencarian__c_k_pencarian_aspirasi_window
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_posisi_movegen_legal__c_k_moves_sah
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_pencarian_inti_terminal__c_k_pencarian_skor_terminal
    core_pencarian_pencarian__c_k_pencarian_mulai --> core_pencarian_pencarian__c_k_pencarian_lintasan_akar
    core_pencarian_pencarian__c_k_pencarian_mulai --> core_pencarian_pencarian__c_k_pencarian_lintasan_akar
    core_pencarian_pencarian__c_k_pencarian_mulai --> core_pencarian_pencarian__c_k_pencarian_cek_henti
    core_pencarian_pencarian__c_k_pencarian_mulai -..-> proxy_unresolved_core_pencarian_pencarian__c_k_pencarian_mulai__indirect__k_u32_
    core_pencarian_pencarian__c_k_pencarian_mulai -.-> core_pencarian_waktu__c_k_waktu_sekarang_ms
    core_selfplay_selfplay__c_k_selfplay_satu_permain -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    devices_mesin_mesin__c_perintah_cari -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    tests_kasus_model_case_search_dasar__c_k_cari_kedalaman -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    tests_kasus_model_case_search_dasar__c_k_cari_waktu -.-> core_pencarian_pencarian__c_k_pencarian_mulai
    core_dataset_dataset__c_k_dataset_rekam -.-> core_posisi_eksekusi_eksekusi__c_k_eksekusi_kunci
    core_dataset_dataset__c_k_dataset_rekam -..-> proxy_unresolved_core_dataset_dataset__c_k_dataset_rekam__indirect__k_u8_
    core_posisi_papan_papan_tulis__c_k_fen_tulis -.-> core_koordinat_kotak__c_k_kotak_buat
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis -.-> core_posisi_papan_papan__c_k_bidak_ke_aksara
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> proxy_unresolved_core_posisi_papan_papan_tulis__c_K_ARRAY_LEN
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis -.-> core_koordinat_kotak__c_k_kotak_ke_teks
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_u32
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_satu
    core_posisi_papan_papan_tulis__c_k_fen_tulis --> core_posisi_papan_papan_tulis__c_k_ak_u32
    core_dataset_dataset__c_k_dataset_rekam -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_make -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_bulang -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_eksekusi_case_eksekusi__c_k_uji_bulang -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_model_case_search_dasar__c_k_debug_posisi -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_papan_case_papan__c_k_uji_bulang -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    tests_kasus_papan_case_papan__c_k_test_papan -.-> core_posisi_papan_papan_tulis__c_k_fen_tulis
    core_dataset_dataset__c_tulis_blok -.-> devices_host_system__c_k_sys_write
    core_dataset_dataset__c_k_dataset_mulai --> core_dataset_dataset__c_tulis_blok
    core_dataset_dataset__c_k_dataset_rekam --> core_dataset_dataset__c_tulis_blok
    devices_host_model_berkas__c_k_arg_posisional -.-> core_inti_basic__c_k_streq
    devices_mesin_duel__c_k_perintah_duel -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_perintah_eval -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_model_berkas__c_k_arg_posisional
    devices_mesin_mesin__c_lapor_gagal --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_lapor_gagal --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE_STR
    devices_mesin_mesin__c_lapor_gagal -.-> devices_host_channel__c_k_write
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_eval --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_eval --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_eval --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_k_num_dari_teks -..-> proxy_unresolved_devices_mesin_mesin__c_k_num_dari_teks__indirect__k_u32_
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_duel__c_k_perintah_duel -.-> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_cari --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_dari_teks
    devices_mesin_duel__c_muat_pemain -.-> devices_host_model_berkas__c_k_model_opsi
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_muat_pemain
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_muat_pemain
    core_posisi_papan_papan__c_k_posisi_awal --> core_posisi_papan_papan__c_k_posisi_kosong
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_koordinat_kotak__c_k_kotak_buat
    core_posisi_papan_papan__c_k_posisi_awal --> proxy_unresolved_core_posisi_papan_papan__c_K_BIDAK_KODE
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_koordinat_kotak__c_k_kotak_buat
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_koordinat_kotak__c_k_kotak_buat
    core_posisi_papan_papan__c_k_posisi_awal --> proxy_unresolved_core_posisi_papan_papan__c_K_BIDAK_KODE
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_koordinat_kotak__c_k_kotak_buat
    core_posisi_papan_papan__c_k_posisi_awal --> core_posisi_papan_papan__c_k_posisi_segarkan
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_posisi_zobrist_zobrist__c_k_zobrist_siapkan
    core_posisi_papan_papan__c_k_posisi_awal -.-> core_posisi_zobrist_zobrist__c_k_zobrist_kunci
    devices_mesin_duel__c_k_perintah_duel -.-> core_posisi_papan_papan__c_k_posisi_awal
    devices_mesin_mesin__c_posisi_awal_perm -.-> core_posisi_papan_papan__c_k_posisi_awal
    tests_kasus_papan_case_papan__c_k_test_papan -.-> core_posisi_papan_papan__c_k_posisi_awal
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_channel__c_k_write_u32 -.-> core_dukungan_format__c_k_fmt_u32
    devices_channel__c_k_write_u32 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_u32 -.-> devices_host_channel__c_k_write
    devices_mesin_duel__c_tulis_permil -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_tulis_permil -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_k_perintah_duel -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_cari -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_cari -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_channel__c_k_write_u32
    tests_kasus_bitboard_case_bitboard__c_k_periksa_u32 -.-> devices_channel__c_k_write_u32
    tests_kasus_inti_case_basic__c_k_periksa_u32 -.-> devices_channel__c_k_write_u32
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_channel__c_k_write_u32
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_channel__c_k_write_u32
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_channel__c_k_write_u32
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_channel__c_k_write_u32
    tests_main__c_k_main -.-> devices_channel__c_k_write_u32
    tests_main__c_k_main -.-> devices_channel__c_k_write_u32
    tests_main__c_k_main -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil -..-> proxy_unresolved_devices_mesin_duel__c_tulis_permil__indirect__k_u32_
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_tulis_permil -.-> devices_channel__c_k_write_u32
    devices_mesin_duel__c_tulis_permil --> proxy_unresolved_devices_mesin_duel__c_K_WRITE
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_duel__c_k_perintah_duel --> devices_mesin_duel__c_tulis_permil
    devices_mesin_mesin__c_k_main --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE_LINE
    devices_mesin_mesin__c_k_main -.-> core_inti_basic__c_k_streq
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_versi
    devices_mesin_mesin__c_k_main -.-> core_inti_basic__c_k_streq
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_eval
    devices_mesin_mesin__c_k_main -.-> core_inti_basic__c_k_streq
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_selfplay
    devices_mesin_mesin__c_k_main -.-> core_inti_basic__c_k_streq
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_perintah_cari
    devices_mesin_mesin__c_k_main -.-> core_inti_basic__c_k_streq
    devices_mesin_mesin__c_k_main -.-> devices_mesin_duel__c_k_perintah_duel
    devices_mesin_mesin__c_k_main --> devices_mesin_mesin__c_lapor_gagal
    devices_mesin_mesin__c_k_num_u64_dari_teks -..-> proxy_unresolved_devices_mesin_mesin__c_k_num_u64_dari_teks__indirect__k_u64_
    devices_mesin_mesin__c_perintah_selfplay --> devices_mesin_mesin__c_k_num_u64_dari_teks
    devices_host_model_berkas__c_k_model_dari_arg --> devices_host_model_berkas__c_cari_nilai_opsi
    devices_host_model_berkas__c_k_model_dari_arg --> devices_host_model_berkas__c_k_model_muat
    devices_mesin_mesin__c_perintah_eval -.-> devices_host_model_berkas__c_k_model_dari_arg
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_model_berkas__c_k_model_dari_arg
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_model_berkas__c_k_model_dari_arg
    core_dataset_dataset__c_k_dataset_mulai -..-> proxy_unresolved_core_dataset_dataset__c_k_sys_open
    core_dataset_dataset__c_k_dataset_mulai -..-> proxy_unresolved_core_dataset_dataset__c_k_dataset_mulai__indirect__k_u8_
    core_dataset_dataset__c_k_dataset_mulai -..-> proxy_unresolved_core_dataset_dataset__c_k_dataset_mulai__indirect__k_u8_
    core_dataset_dataset__c_k_dataset_mulai --> core_dataset_dataset__c_tulis_blok
    core_dataset_dataset__c_k_dataset_mulai -.-> devices_host_system__c_k_sys_close
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dataset_dataset__c_k_dataset_mulai
    devices_mesin_mesin__c_lapor_gagal --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_eval --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_eval --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_cari --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE
    core_dataset_dataset__c_k_dataset_selesai -.-> devices_host_system__c_k_sys_close
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dataset_dataset__c_k_dataset_selesai
    core_dukungan_format__c_k_fmt_u32 --> core_dukungan_format__c_k_fmt_balik
    core_posisi_papan_papan_tulis__c_k_ak_u32 -.-> core_dukungan_format__c_k_fmt_u32
    devices_channel__c_k_write_u32 -.-> core_dukungan_format__c_k_fmt_u32
    devices_mesin_mesin__c_perintah_selfplay -.-> core_dukungan_format__c_k_fmt_u32
    tests_kasus_inti_case_basic__c_k_uji_format -.-> core_dukungan_format__c_k_fmt_u32
    tests_kasus_inti_case_basic__c_k_uji_format -.-> core_dukungan_format__c_k_fmt_u32
    tests_kasus_inti_case_basic__c_k_uji_format -.-> core_dukungan_format__c_k_fmt_u32
    devices_mesin_mesin__c_lapor_gagal --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE_STR
    devices_mesin_mesin__c_perintah_selfplay --> proxy_unresolved_devices_mesin_mesin__c_K_WRITE_STR
    devices_host_channel__c_k_write -.-> devices_host_system__c_k_sys_write
    devices_channel__c_k_write_str -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_u32 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_u32 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_i64 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_i64 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_hex64 -.-> devices_host_channel__c_k_write
    devices_channel__c_k_write_hex64 -.-> devices_host_channel__c_k_write
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> devices_host_channel__c_k_write
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> devices_host_channel__c_k_write
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> devices_host_channel__c_k_write
    devices_mesin_hasil_cari__c_k_cetak_hasil_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_lapor_gagal -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_eval -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_cari -.-> devices_host_channel__c_k_write
    devices_mesin_mesin__c_perintah_selfplay -.-> devices_host_channel__c_k_write
    tests_kasus_eksekusi_case_eksekusi__c_k_tulis_baris -.-> devices_host_channel__c_k_write
    tests_kasus_inti_case_basic__c_k_periksa_teks -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_tulis_baris -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
    tests_kasus_movegen_case_movegen__c_k_test_movegen -.-> devices_host_channel__c_k_write
```

## Hotspot kompleksitas (top 12 cyclomatic)

| Fungsi | CC | Berkas |
|---|---|---|
| `k_pencarian_negamax` | 29 | core/pencarian/inti/negamax.c |
| `k_pencarian_quiescence` | 28 | core/pencarian/qsearch/kuiesens.c |
| `k_fen_baca` | 23 | core/posisi/papan/papan_fen.c |
| `k_fen_tulis` | 23 | core/posisi/papan/papan_tulis.c |
| `k_qsearch_lihat_pertukaran` | 17 | core/pencarian/qsearch/see.c |
| `k_pencarian_mulai` | 16 | core/pencarian/pencarian.c |
| `k_bidak_ke_aksara` | 15 | core/posisi/papan/papan.c |
| `k_bidak_dari_aksara` | 14 | core/posisi/papan/papan.c |
| `k_pencarian_skor_langkah` | 14 | core/pencarian/urut.c |
| `k_rok_boleh` | 14 | core/posisi/eksekusi/castling.c |
| `k_eksekusi_make` | 13 | core/posisi/eksekusi/eksekusi.c |
| `k_hak_hilang` | 13 | core/posisi/eksekusi/eksekusi.c |

## Modul pelatih Python (di luar graph trailmark — bahasa C saja)

| Modul | SLOC | Peran |
|---|---|---|
| `tools/latih/dataset.py` | 77 | baca rekam `KMRCDS01`, hasil → z, mask rekam ilegal |
| `tools/latih/fitur.py` | 70 | FEN → indeks fitur satu-panas (770), kembaran `k_model_fitur` |
| `tools/latih/jaringan.py` | 161 | jaringan KNN1 (2 kepala), snap int8, `depan_kuant`, simpan/baca `.knn` |
| `tools/latih/latih.py` | 250 | pelatih: Adam + STE int8, ekspor, holdout, manifest/epoch log |
| `tools/latih/uji_peta.py` | 134 | uji pemetaan fitur lawan `core/model/model.c` |
| `tools/latih/pemantauan/catatan.py` | 165 | `Run`: `manifest.json` atomik + `epoch.jsonl` fsync per epoch |
| `tools/latih/pemantauan/metrik.py` | 59 | metrik holdout model int8 ter-ekspor |
| `tools/latih/pemantauan/ringkas.py` | 102 | CLI indeks run dari sebuah akar hasil + diff dua run terbaru |
| `tools/latih/pemantauan/uji_pemantauan.py` | 164 | uji paket pemantauan |

Uji: `python3 tools/latih/pemantauan/uji_pemantauan.py` (tanpa pytest);
uji peta fitur: `python3 tools/latih/uji_peta.py`.

## Modul Kaggle (perantara latih jarak-jauh — juga di luar graph; C murni)

| Modul | SLOC | Peran |
|---|---|---|
| `tools/kaggle/buat_data_kernel.py` | 152 | kernel Kaggle pembuat dataset selfplay (CPU) |
| `tools/kaggle/latih_kernel.py` | 103 | kernel Kaggle: mount dataset → rekonstruksi `pemantauan/` → jalankan `tools/latih/latih.py`, tulis ke `/kaggle/working` |
| `tools/kaggle/kernel-metadata.json` | — | metadata push kernel (id, sumber dataset, CPU-only) |
| `tools/kaggle/siapkan_dataset.py` | 114 | staging + `kaggle datasets create` (data shard flat + snapshot pelatih) |
| `tools/kaggle/unduh_hasil.py` | 53 | `kaggle kernels output` + `sha256` + ringkas `manifest.json` |

## Modul orkestrator (loop tertutup — juga di luar graph)

| Modul | SLOC | Peran |
|---|---|---|
| `tools/orkestrator/bukti.py` | 109 | bukti determinisme: provenance run + uji reproduksibilitas |
| `tools/orkestrator/duel.py` | 91 | lapis duel: uji tanda eksak dua sisi + pembacaan skor mesin |
| `tools/orkestrator/gate.py` | 80 | gate regresi holdout: bandingkan kandidat terhadap incumbent |
| `tools/orkestrator/pemilih.py` | 165 | pemilih: seleksi kandidat, putuskan promosi, simpan bukti |
| `tools/orkestrator/uji_pemilih.py` | 146 | uji mandiri seleksi: gate, uji tanda duel, skor, bukti |
| `tools/orkestrator/siklus/loop_config.py` | 11 | konstanta konfigurasi loop tertutup |
| `tools/orkestrator/siklus/loop.py` | 106 | CLI loop tertutup (versi slim): train → duel → selfplay → latih ulang |
| `tools/orkestrator/siklus/loop_tahap.py` | 240 | implementasi 5 tahap loop tertutup |
| `tools/orkestrator/siklus/loop_kernel.py` | 92 | utilitas kernel Kaggle: push, poll, unduh output, unggah dataset |
| `tools/orkestrator/siklus/colab/backend.py` | 219 | backend Colab fallback: siapkan notebook, gate env, baca artefak |
| `tools/orkestrator/siklus/colab/cli.py` | 115 | CLI backend Colab: siapkan/kering/jalankan |
| `tools/orkestrator/siklus/colab/catatan_colab.py` | 144 | konstanta + pembangun notebook fallback Colab |
| `tools/orkestrator/siklus/colab/sel_notebook.py` | 147 | pembangun sel-sel notebook fallback Colab |
| `tools/orkestrator/siklus/colab/uji/uji_colab.py` | 208 | uji mandiri backend Colab (tanpa pytest, tanpa jaringan) |
| `tools/orkestrator/siklus/colab/uji/uji_notebook.py` | 112 | uji notebook/config backend Colab |

Catatan: node `proxy` = panggilan tak terpecahkan (makro/IO host); bukan fungsi
sumber, dipakai untuk melihat celah resolusi panggilan. Graph C + diagram +
hotspot diregenerasi dengan CLI trailmark 0.10.0 (`analyze` preanalysis untuk
ringkasan/hotspot, `diagram` call-graph fokus `k_selfplay_permainan` depth 3);
entri Python/Kaggle/orkestrator ditulis tangan dan angka SLOC di atas diukur
dengan gate `tools/check-structure.sh`.

## Delta 2026-12-16 (branch feat/bot-waktu-ply-cepat, belum merge)

Perubahan struktural pasca-regenerasi (index utuh menunggu regenerasi
sesudah merge):

| Item | Detail |
|---|---|
| Node baru `k_pencarian_soft_efektif` | `core/pencarian/pencarian.h`, inline; satu pemanggil `k_pencarian_mulai` (racik batas waktu). CC=2 |
| Node baru `k_pencarian_cek_henti` | `core/pencarian/waktu.c`, pin; tiga pemanggil: `k_pencarian_mulai` (loop iterasi), `k_pencarian_negamax` (node check), `k_pencarian_quiescence` (node check) |
| `k_waktu_cek_soft` | `core/pencarian/waktu.h`, inline; sebelumnya dead-code (nol pemanggil) — kini pemanggil `k_pencarian_cek_henti` |
| `k_pencarian_mulai` | CC turun; pintu masuk soft mid-iteration, soft diabaikan bila `soft >= hard` atau soft=0 |
| Tools Python | `tools/lichess/aliran.py` (baru): kelas `PenandaAir` (watermark + klaim kirim setelah `make_move` sukses), fungsi `selesaikan_papan`, mapping basi acara Lichess `GameFull`/`GameState` |
| `tools/lichess/bot.py` | guard `thread_permainan`, `pending_cleanup`; `mulai_permainan` cek-tambah atomik; `_bersihkan_permainan` pemilik cleanup |
| Uji Python baru | `tools/lichess/uji/sokongan.py` (fixture bersama, tanpa pytest), `uji_aliran.py` (integrasi `putar_permainan`: basi/duplikat/moves-kosong tak kirim ganda, kirim gagal tak tinggalkan klaim), `uji_guard.py` (guard thread: gameFinish hidup->pending, mati->lepas; `mulai_permainan`/`rekonsiliasi` tak buat thread kedua); `uji_watermark.py` dipangkas jadi unit-only |
| Uji host dipecah | uji_bot.py (294 SLOC) dipisah jadi `uji/host/uji_bot.py` (token/kebijakan/seek, 7/7) dan `uji/host/uji_mesin_host.py` (parsing/papan/batas-waktu/sesi/retry, 7/7); empat berkas uji host dipindah ke `tools/lichess/uji/host/` agar folder `uji/` tetap ≤5 file (sokongan.py saja) |
| `tools/lichess/klien.py` | kini: `SesiBerserk(requests.Session)` (timeout sesi 10 dtk sambung / 120 dtk baca) + generator `aliran_event()` (retry backoff 1→60 dtk untuk network/5xx; 400/401/403 dan interrupt diteruskan); `bot.jalankan()` memakainya — penutup bug "bot mati total" (satu `ChunkedEncodingError` membunuh proses) |
| `tools/lichess/mesin.py` `batas_waktu` | taper pembuka multiplikatif: x0,2 fullmove<=5, x0,4 <=10, sesudahnya utuh (gim tanpa jam: soft 30000→6000 ms); terverifikasi live di log VM 2026-12-16 (`soft=6000ms hard=12000ms`) |
| Uji Python baru | `uji/host/keandalan/uji_sambung_ulang.py` (6/6): retry sesudah ChunkedEncodingError, backoff 1→2 dtk, passthrough 401, retry 503, timeout sesi, `bot.jalankan` selamat; `uji_mesin_host.py` kini 8/8 (+`uji_batas_waktu_taper_pembuka`) |

Hotspot tidak berubah (12 teratas); tidak ada file >250 SLOC,
folder `tools/lichess/` tepat 5 berkas (uji/ di subfolder).

## Delta 2026-12-16 (branch feat/gate-sprt, belum merge)

Graph C tidak berubah (tidak ada sumber C disentuh); modul Python baru di
folder `tools/orkestrator/sprt/` (di luar graph trailmark bahasa C):

| Item | Detail |
|---|---|
| `sprt_inti.py` (baru) | inti murni `UjiSPRT`: LLR Wald trinomial (elo0/elo1, alfa/beta), lantai unik h1, estimasi Elo+CI95, kunci dedupe |
| `sprt.py` (baru) | runner gerbang: pasangan warna per FEN suite, klasifikasi tak-selesai, JSONL fsync, verdict JSON+SHA-256, berhenti saat suite habis; exit 0 hanya pada `terima_h1` |
| `uji_sprt.py` (baru) | 10 uji standalone tanpa pytest/mesin |

`trailmark analyze . -l c --preanalysis --summary --json` pada tree ini:
507 node, 266 fungsi, 1583 call edge, 74 berkas sumber C.
