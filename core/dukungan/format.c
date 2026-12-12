/* Kestrel MK1 — pemformat angka ke teks (pengganti snprintf/printf libc). */
#include "core/dukungan/format.h"

static const char k_angka[] = "0123456789"; /* digit desimal */
static const char k_hex[] = "0123456789abcdef"; /* digit hex huruf kecil */

/* balik urutan karakter pada rentang [0, n) di `buf`, kembalikan n. */
static k_usize
k_fmt_balik(char *buf, k_usize n)
{
    for (k_usize i = 0, j = n - 1; i < j; i++, j--) /* dua penunjuk saling mendekat */
        K_SWAP(buf[i], buf[j]);                     /* tukar ujung */

    return n; /* panjang tidak berubah, isinya benar urut */
}

/* tulis unsigned 32-bit dalam desimal, tanpa tanda, tanpa NUL. */
k_usize
k_fmt_u32(char *buf, k_u32 nilai)
{
    k_usize n = 0; /* jumlah digit yang sudah ditulis */

    do
    {
        buf[n++] = k_angka[nilai % 10u]; /* ambil digit terendah */
        nilai /= 10u;                   /* buang digit terendah */
    } while (nilai != 0u);               /* berhenti saat magnitudo habis */

    return k_fmt_balik(buf, n); /* digit terbit terbalik, balik di tempat */
}

/* tulis signed 64-bit dalam desimal, termasuk INT64_MIN. */
k_usize
k_fmt_i64(char *buf, k_i64 nilai)
{
    k_usize n = 0;                     /* jumlah karakter yang sudah ditulis */
    kbool negatif = (nilai < 0);       /* true bila perlu tanda minus */

    /* ambil magnitudo sebagai unsigned agar -9223372036854775808 tidak luput. */
    k_u64 mag = negatif ? (k_u64)(-(nilai + 1)) + K_U64(1) : (k_u64)nilai;

    if (negatif)         /* tulis tanda minus lebih dulu ... */
        buf[n++] = (char)'-'; /* ... urutan akhirnya "-<angka>" */

    k_usize awal_angka = n; /* posisi awal magnitudo di `buf` */

    do
    {
        buf[n++] = k_angka[mag % 10u]; /* ambil digit terendah */
        mag /= 10u;                   /* buang digit terendah */
    } while (mag != 0u);               /* berhenti saat magnitudo habis */

    for (k_usize i = awal_angka, j = n - 1; i < j; i++, j--) /* magnitudo terbit terbalik */
        K_SWAP(buf[i], buf[j]);                             /* tukar pangkal dan puncak */

    return n; /* panjang hasil, tanpa NUL akhir */
}

/* tulis unsigned 64-bit sebagai "0x" + 16 digit hex. */
k_usize
k_fmt_hex64(char *buf, k_u64 nilai)
{
    buf[0] = (char)'0'; /* prefiks "0x" ... */
    buf[1] = (char)'x'; /* ... dua karakter tetap */

    for (k_u32 i = 0; i < 16u; i++) /* ambil nibble dari MSB ke LSB */
        buf[2u + i] = k_hex[(nilai >> (60u - 4u * i)) & 0xFu];

    return 18u; /* panjang tetap: 2 prefiks + 16 digit */
}
