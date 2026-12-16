/* Kestrel MK1 — kontrak adaptor tinyai.run (WASI preview1, perintah UCI).
 *
 * Memuat hanya dua janji antar-berkas adaptor: benih acak dari shim
 * sistem WASI, dan titik masuk loop protokol yang dipanggil main_wasi.
 * Kontrak pencarian/posisi tetap di header core masing-masing.
 */
#ifndef KESTREL_DEVICES_TINYAI_TINYAI_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_TINYAI_TINYAI_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/basic.h"   /* kbool, K_TRUE/K_FALSE, k_usize */
#include "core/inti/types.h"   /* k_u64, k_u32, k_i64, k_u16 */
#include "core/posisi/papan/papan.h" /* k_posisi (g_pos bersama antar berkas) */

/* baris perintah arena terpanjang: "position startpos moves" + riwayat
 * sampai seri 256 langkah ≈ 512 ply × 5 aksara token ≈ 2,6 KiB; 4096
 * menutup batas spek dengan sisa aman. */
#define K_BARIS_MAKS ((k_usize)4096)

/* benih 64-bit dari entropi arena WASI; 0 bila tak tersedia (pemanggil
 * memakai cadangan dari jam). Berbeda tiap proses baru. */
k_u64 k_wasi_benih(void);

/* loop protokol UCI tinyai: baca perintah dari stdin, jawab di stdout,
 * kembali hanya saat stdin EOF / quit; main yang mengakhiri proses. */
void k_tinyai_loop(void);

/* posisi berjalan bersama (didefinisikan di uci_wasi.c, dipakai
 * terap_token di util_wasi.c); satu proses = satu game. */
extern k_posisi g_pos;

/* --- utilitas adaptor (util_wasi.c) --- */

/* baca satu baris stdin (tanpa '\n') ke luaran; false bila EOF bersih. */
kbool baca_baris(char *luaran, k_usize maks);

/* salin token berikut ke tok; false bila baris habis. */
kbool token_berikut(const char **p, char *tok, k_usize maks);

/* true bila teks diawali awalan persis (klausa perintah UCI). */
kbool awalan_sama(const char *teks, const char *awalan);

/* uraikan awalan digit desimal tak-bertanda dari teks. */
k_u32 baca_u32(const char *teks);

/* tulis bilangan 64-bit desimal ke stdout arena. */
void tulis_u64(k_u64 nilai);

/* tulis skor pencarian sebagai "cp N" atau "mate ±N" gaya UCI. */
void tulis_skor(k_i64 skor);

/* jawab bestmove: teks UCI 4-5 aksara, atau (none) sebagai resign. */
void kirim_bestmove(k_u16 langkah);

/* terapkan satu token langkah UCI ke g_pos; token tak dikenal diabaikan. */
void terap_token(char *tok);

#endif /* KESTREL_DEVICES_TINYAI_TINYAI_H */
