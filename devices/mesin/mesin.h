/* Kestrel — kontrak internal CLI mesin host: helper bersama (arg,
 * angka, laporan) dan titik masuk per-perintah. Dipakai mesin.c (dispatch)
 * dan berkas perintah lain (duel.c) supaya helper tak diduplikasi. */
#ifndef KESTREL_DEVICES_MESIN_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_MESIN_H

#include "core/inti/types.h" /* k_u32, k_u64, k_i64 */
#include "core/pencarian/pencarian.h" /* k_pencarian (parameter blok cari) */
#include "core/posisi/papan/papan.h" /* k_posisi (parameter helper hasil cari) */

/* tulis pesan gagal ke stderr gaya satu baris "gagal: <pesan>". */
void lapor_gagal(const char *pesan);

/* uraikan desimal u32 sederhana dari teks (tanpa libc). */
k_u32 k_num_dari_teks(const char *teks);

/* uraikan desimal u64 sederhana dari teks (tanpa libc). */
k_u64 k_num_u64_dari_teks(const char *teks);

/* jalankan duel dua evaluator (opsi --model-putih/--model-hitam). */
int k_perintah_duel(int argc, char **argv);

/* cetak langkah-terbaik (UCI) + fen-hasil untuk perintah cari. */
void k_cetak_hasil_cari(k_posisi *pos, k_u16 langkah_terbaik);

/* titik masuk sub-perintah `sesi`: mesin persisten baris-per-baris. */
int k_perintah_sesi(int argc, char **argv);

/* cetak blok keluaran penuh satu pencarian (dipakai `cari` dan `sesi`). */
void k_cetak_blok_cari(k_pencarian *pc, k_posisi *pos);

#endif /* KESTREL_DEVICES_MESIN_H */