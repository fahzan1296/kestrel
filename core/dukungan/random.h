/* Kestrel MK1 — pembangkit acak determinis splitmix64.
 *
 * Dipakai untuk menurunkan kunci Zobrist dan skenario uji non-regresi:
 * urutan deterministik lintas host dan firmware, tanpa pustaka.
 */
#ifndef KESTREL_CORE_DUKUNGAN_RANDOM_H /* penjaga anti include-ganda */
#define KESTREL_CORE_DUKUNGAN_RANDOM_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u64, k_usize */

typedef struct
{
    k_u64 state; /* keadaan internal 8 byte */
} k_random;

/* tetapkan benih; benih 0 menghasilkan deret tetap (nilai acuan di uji). */
void k_random_seed(k_random *r, k_u64 benih);

/* ambil angka acak 64-bit berikutnya dan majukan keadaan. */
k_u64 k_random_next(k_random *r);

/* isi `n` elemen `kunci` dengan angka acak berurutan (mis. tabel Zobrist). */
void k_random_fill(k_random *r, k_u64 *kunci, k_usize n);

#endif /* KESTREL_CORE_DUKUNGAN_RANDOM_H */
