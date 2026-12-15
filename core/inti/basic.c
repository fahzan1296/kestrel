/* Kestrel — implementasi primitif memori, bit, dan teks. */
#include "core/inti/basic.h"

K_STATIC_ASSERT(sizeof(k_u64) == 8); /* bitboard wajib 8 byte */
K_STATIC_ASSERT(sizeof(k_u32) == 4); /* kunci PSQT/move index wajib 4 byte */

/* CATATAN: GCC memanggil memcpy/memset/memcmp untuk menyalin agregat dan
 * menginisialisasi penampung statis meski targetnya freestanding, jadi
 * simbol ABI C-nya didefinisikan di sini dan ditautkan oleh `-nostdlib`
 * tanpa pustaka apa pun.
 */

/* salin n byte dari `sumber` ke `tujuan`, kembalikan `tujuan`. */
void *
memcpy(void *tujuan, const void *sumber, k_usize n)
{
    const k_u8 *s = (const k_u8 *)sumber; /* sumber dalam satuan byte */
    k_u8 *d = (k_u8 *)tujuan;            /* tujuan dalam satuan byte */
    k_usize i = 0;                       /* indeks byte yang sudah disalin */

    /* jalur cepat: blok >= 32 byte dan kedua alamat kelipatan 8. */
    if (n >= 32 && ((k_usize)s & 7) == 0 && ((k_usize)d & 7) == 0)
    {
        k_u64 *dd = (k_u64 *)(void *)d;            /* tujuan dalam satuan word */
        const k_u64 *ss = (const k_u64 *)(const void *)s; /* sumber dalam satuan word */

        for (k_usize j = 0; j < (k_usize)(n >> 3); j++) /* salin tiap word 8-byte */
            dd[j] = ss[j];
        i = n & ~(k_usize)7;                      /* sisa byte (< 8) ditangani di bawah */
    }

    for (; i < n; i++) /* salin sisa byte satu per satu */
        d[i] = s[i];

    return tujuan; /* kontrak ABI C */
}

/* isi n byte di `tujuan` dengan `nilai` (diambil byte rendahnya), kembalikan `tujuan`. */
void *
memset(void *tujuan, int nilai, k_usize n)
{
    k_u8 *d = (k_u8 *)tujuan; /* tujuan dalam satuan byte */

    for (k_usize i = 0; i < n; i++) /* isi tiap byte */
        d[i] = (k_u8)nilai;         /* potong ke 8 bit sesuai kontrak ABI C */

    return tujuan; /* kontrak ABI C */
}

/* bandingkan n byte; negatif bila a<b, 0 bila sama, positif bila a>b. */
int
memcmp(const void *a, const void *b, k_usize n)
{
    const k_u8 *ka = (const k_u8 *)a; /* operand kiri dalam satuan byte */
    const k_u8 *kb = (const k_u8 *)b; /* operand kanan dalam satuan byte */

    for (k_usize i = 0; i < n; i++) /* bandingkan byte demi byte */
    {
        if (ka[i] != kb[i])                 /* beda di posisi ini */
            return (ka[i] < kb[i]) ? -1 : 1; /* arah perbandingan unsigned */
    }
    return 0; /* n byte pertama identik */
}

/* salin `words` word 8-byte; alamat sumber dan tujuan wajib kelipatan 8. */
void *
k_memcpy_words(void *tujuan, const void *sumber, k_usize words)
{
    k_u64 *d = (k_u64 *)tujuan;            /* tujuan dalam satuan word */
    const k_u64 *s = (const k_u64 *)sumber; /* sumber dalam satuan word */

    for (k_usize i = 0; i < words; i++) /* salin word demi word */
        d[i] = s[i];

    return tujuan; /* konsisten dengan memcpy */
}

/* isi `words` word 8-byte dengan byte `nilai` yang direplikasi; kelipatan 8. */
void *
k_memset_words(void *tujuan, int nilai, k_usize words)
{
    k_u64 pola = 0;        /* word hasil replikasi byte */
    k_u8 *m = (k_u8 *)&pola; /* lihat pola sebagai 8 byte */

    for (k_u32 i = 0; i < 8; i++) /* replikasi byte ke tiap posisi */
        m[i] = (k_u8)nilai;

    k_u64 *d = (k_u64 *)tujuan; /* tujuan dalam satuan word */

    for (k_usize i = 0; i < words; i++) /* isi word demi word */
        d[i] = pola;

    return tujuan; /* konsisten dengan memset */
}

/* indeks bit 1 terendah (LSB pertama). */
k_u32
k_ctz(k_u64 x)
{
#if defined(__GNUC__) && ((__GNUC__ > 3) || (__GNUC__ == 3 && __GNUC_MINOR__ >= 4))
    return (k_u32)__builtin_ctzll(x); /* `rbit`/`bsf` asli di aarch64/x86_64 */
#else
    if (x == 0)         /* pemanggil tak boleh membawa 0 */
        return 64;      /* penjaga: nilai netral, bukan UB */
    k_u32 n = 0;        /* penghitung pergeseran */

    while ((x & 1u) == 0u) /* selama bit terendah masih 0 */
    {
        n++;      /* hitung geseran */
        x >>= 1; /* geser kanan satu bit */
    }
    return n; /* indeks bit 1 pertama */
#endif
}

/* indeks bit 0 terdepan dari MSB. */
k_u32
k_clz(k_u64 x)
{
#if defined(__GNUC__) && ((__GNUC__ > 3) || (__GNUC__ == 3 && __GNUC_MINOR__ >= 4))
    return (k_u32)__builtin_clzll(x); /* `clz`/`bsr` asli */
#else
    if (x == 0)                                       /* pemanggil tak boleh membawa 0 */
        return 64;                                   /* penjaga: nilai netral */
    k_u32 n = 0;                                     /* penghitung pergeseran */

    while ((x & K_U64(0x8000000000000000)) == 0u)    /* selama MSB masih 0 */
    {
        n++;      /* hitung geseran */
        x <<= 1; /* geser kiri satu bit */
    }
    return n; /* indeks bit 0 terdepan */
#endif
}

/* banyaknya bit bernilai 1 (popcount).
 *
 * Builtin hanya dipakai bila target punya instruksi popcount di baseline:
 * aarch64 selalu punya `cnt` (bagian wajib ARMv8) dan x86 hanya dengan
 * `__POPCNT__` (SSE4.2, di luar baseline x86_64). Tanpa itu GCC me-lowering
 * `__builtin_popcountll` menjadi panggilan libgcc `__popcountdi2` yang tak
 * tersedia pada tautan `-nostdlib`, jadi dipakai SWAR portabel di sini.
 */
k_u32
k_popcount(k_u64 x)
{
#if defined(__GNUC__) && ((__GNUC__ > 3) || (__GNUC__ == 3 && __GNUC_MINOR__ >= 4)) \
    && (defined(__aarch64__) || defined(__POPCNT__))
    return (k_u32)__builtin_popcountll(x); /* `cnt`/`popcnt` inline, tanpa libcall */
#else
    x -= (x >> 1) & K_U64(0x5555555555555555);                                     /* jumlah per pasang 2 bit */
    x = (x & K_U64(0x3333333333333333)) + ((x >> 2) & K_U64(0x3333333333333333)); /* jumlah per 4 bit */
    x = (x + (x >> 4)) & K_U64(0x0F0F0F0F0F0F0F0F);                                /* jumlah per 8 bit */
    return (k_u32)((x * K_U64(0x0101010101010101)) >> 56);                         /* total di byte teratas; kali = satu `mul` pada target 64-bit */
#endif
}

/* ekstrak satu-satunya bit 1 terendah (mask, bukan indeks). */
k_u64
k_lsb(k_u64 x)
{
    return x & (~x + K_U64(1)); /* aritmetika dua-komplemen: bit 1 terendah */
}

/* balik urutan byte pada 32-bit. */
k_u32
k_bswap32(k_u32 x)
{
#if defined(__GNUC__) && ((__GNUC__ > 3) || (__GNUC__ == 3 && __GNUC_MINOR__ >= 4))
    return __builtin_bswap32(x); /* `rev`/`bswap` asli */
#else
    return ((x & 0x000000FFu) << 24) | ((x & 0x0000FF00u) << 8) /* tukar pasang byte */
        | ((x & 0x00FF0000u) >> 8) | ((x & 0xFF000000u) >> 24);
#endif
}

/* balik urutan byte pada 64-bit. */
k_u64
k_bswap64(k_u64 x)
{
#if defined(__GNUC__) && ((__GNUC__ > 3) || (__GNUC__ == 3 && __GNUC_MINOR__ >= 4))
    return __builtin_bswap64(x); /* `rev`/`bswap` asli */
#else
    x = ((x & K_U64(0x00000000FFFFFFFF)) << 32) | ((x & K_U64(0xFFFFFFFF00000000)) >> 32);
    x = ((x & K_U64(0x0000FFFF0000FFFF)) << 16) | ((x & K_U64(0xFFFF0000FFFF0000)) >> 16);
    x = ((x & K_U64(0x00FF00FF00FF00FF)) << 8) | ((x & K_U64(0xFF00FF00FF00FF00)) >> 8);
    return x; /* urutan byte dibalik penuh */
#endif
}

/* hitung panjang teks sampai karakter NUL. */
k_usize
k_strlen(const char *teks)
{
    k_usize n = 0; /* penghitung karakter */

    while (teks[n] != (char)0) /* berhenti pada NUL */
        n++;                   /* maju satu karakter */

    return n; /* panjang tanpa NUL */
}

/* bandingkan dua teks NUL-terminated; true bila identik. */
kbool
k_streq(const char *a, const char *b)
{
    while (*a != (char)0 && *a == *b) /* maju selama sama dan belum habis */
    {
        a++; /* langkah string kiri */
        b++; /* langkah string kanan */
    }
    return (kbool)(*a == *b); /* sama-sama NUL di posisi ini berarti identik */
}
