/* Kestrel MK1 — pembangkit acak determinis splitmix64. */
#include "core/dukungan/random.h"

/* ALASAN: splitmix64 memenuhi kebutuhan mesin catur (kunci Zobrist, tabel
 * rangsang uji) dengan keadaan 8 byte dan operasi penjumlah/pembagian saja —
 * ringan untuk target tanpa FPU, tetap stabil antar platform.
 */

#define K_GOLDEN K_U64(0x9E3779B97F4A7C15) /* konstanta rasio emas versi 64-bit */

/* tetapkan keadaan awal; benih 0 sah dan tidak menghasilkan deret kosong. */
void
k_random_seed(k_random *r, k_u64 benih)
{
    r->state = benih; /* simpan benih apa adanya */
}

/* ambil nilai 64-bit berikutnya lalu majukan keadaan satu langkah. */
k_u64
k_random_next(k_random *r)
{
    r->state += K_GOLDEN;    /* majukan keadaan dulu (modulo 2^64 implisit) */
    k_u64 z = r->state;      /* salin keadaan setelah maju */
    z = (z ^ (z >> 30)) * K_U64(0xBF58476D1CE4E5B9); /* pemaksaan pertama */
    z = (z ^ (z >> 27)) * K_U64(0x94D049BB133111EB); /* pemaksaan kedua */
    return z ^ (z >> 31);    /* finalisasi xor-shift */
}

/* isi `n` slot berurutan dengan angka acak, satu panggilan per slot. */
void
k_random_fill(k_random *r, k_u64 *kunci, k_usize n)
{
    for (k_usize i = 0; i < n; i++) /* tiap slot ... */
        kunci[i] = k_random_next(r); /* ... diisi satu angka acak baru */
}
