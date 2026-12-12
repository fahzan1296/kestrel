/* Kestrel MK1 — primitif memori, bit, dan teks freestanding. */
#ifndef KESTREL_CORE_BASIC_H /* penjaga anti include-ganda */
#define KESTREL_CORE_BASIC_H /* didefinisikan sekali saja per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u8, k_u64, k_usize, dst. */

/* Prototipe ABI C: GCC tetap memanggil fungsi-fungusi ini untuk menyalin
 * agregat (mis. penugasan struct) dan menginisialisasi penampung statis,
 * bahkan pada kompilasi freestanding. Deklarasi wajib ada agar panggilan
 * yang dihasilkan compiler cocok dengan definisi di kita.
 */
void *memcpy(void *tujuan, const void *sumber, k_usize n); /* salin n byte */
void *memset(void *tujuan, int nilai, k_usize n);           /* isi n byte bernilai `nilai` */
int memcmp(const void *a, const void *b, k_usize n);        /* bandingkan n byte */

/* Salin/nolkan dalam satuan word 8-byte untuk blok bergerak besar; alamat
 * harus kelipatan 8 (dijaga pemakai). */
void *k_memcpy_words(void *tujuan, const void *sumber, k_usize words);
void *k_memset_words(void *tujuan, int nilai, k_usize words);

/* posisi bit dibaca dari LSB (kotak a1 = bit 0), sesuai notasi bitboard. */
k_u32 k_ctz(k_u64 x);          /* indeks bit 1 terendah; x == 0 tidak terdefinisi */
k_u32 k_clz(k_u64 x);          /* indeks bit 0 terdepan; x == 0 tidak terdefinisi */
k_u32 k_popcount(k_u64 x);     /* banyaknya bit bernilai 1 */
k_u64 k_lsb(k_u64 x);          /* ekstrak bit 1 terendah; x == 0 menghasilkan 0 */

/* balik urutan byte (x86/aarch64: `bswap`); dipakai saat baca/tulis FEN. */
k_u32 k_bswap32(k_u32 x);
k_u64 k_bswap64(k_u64 x);

/* teks: panjang + banding (pengganti strlen/memcmp pustaka). */
k_usize k_strlen(const char *teks);            /* jumlah karakter sampai NUL */
kbool k_streq(const char *a, const char *b);   /* true bila kedua teks identik */

#endif /* KESTREL_CORE_BASIC_H */
