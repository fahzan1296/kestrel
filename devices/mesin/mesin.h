/* Kestrel MK1 — kontrak internal CLI mesin host: helper bersama (arg,
 * angka, laporan) dan titik masuk per-perintah. Dipakai mesin.c (dispatch)
 * dan berkas perintah lain (duel.c) supaya helper tak diduplikasi. */
#ifndef KESTREL_DEVICES_MESIN_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_MESIN_H

#include "core/inti/types.h" /* k_u32, k_u64, k_i64 */

/* tulis pesan gagal ke stderr gaya satu baris "gagal: <pesan>". */
void lapor_gagal(const char *pesan);

/* uraikan desimal u32 sederhana dari teks (tanpa libc). */
k_u32 k_num_dari_teks(const char *teks);

/* uraikan desimal u64 sederhana dari teks (tanpa libc). */
k_u64 k_num_u64_dari_teks(const char *teks);

/* jalankan duel dua evaluator (opsi --model-putih/--model-hitam). */
int k_perintah_duel(int argc, char **argv);

#endif /* KESTREL_DEVICES_MESIN_H */