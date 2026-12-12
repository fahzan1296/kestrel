/* Kestrel MK1 — paket tipe dasar bebas pustaka standar (freestanding).
 *
 * Header ini hanya memakai makro bawaan kompilator (`__UINT64_TYPE__` dan
 * kawan-kawan) agar seluruh turunannya bisa dikompilasi dengan
 * `-ffreestanding -nostdlib`, baik di host pengembangan maupun target embedded.
 * Tidak ada <stdint.h>, <stddef.h>, maupun pustaka libc/newlib lain.
 */
#ifndef KESTREL_CORE_TYPES_H /* penjaga anti include-ganda */
#define KESTREL_CORE_TYPES_H /* didefinisikan sekali saja per unit terjemahan */

typedef __UINT8_TYPE__ k_u8;    /* unsigned 8-bit: byte register, offset kotak */
typedef __INT8_TYPE__ k_i8;     /* signed 8-bit: nilai akumulator NNUE (fase nanti) */
typedef __UINT16_TYPE__ k_u16;  /* unsigned 16-bit: entri tabel kecil, MLPD */
typedef __INT16_TYPE__ k_i16;   /* signed 16-bit: bobot PeSTO */
typedef __UINT32_TYPE__ k_u32;  /* unsigned 32-bit: penghitung node, skor PSQT */
typedef __INT32_TYPE__ k_i32;   /* signed 32-bit: selisih material ringkas */
typedef __UINT64_TYPE__ k_u64;  /* unsigned 64-bit: bitboard (64 kotak) */
typedef __INT64_TYPE__ k_i64;   /* signed 64-bit: nilai evaluasi penuh (cp) */
typedef __UINTPTR_TYPE__ k_usize; /* ukuran/indeks pointer, selebar arsitektur */
typedef __INTPTR_TYPE__ k_isize;  /* selisih pointer, bisa bernilai negatif */

/* `_Bool` adalah kata kunci inti C, jadi <stdbool.h> tidak diperlukan. */
typedef _Bool kbool;                  /* boolean hasil perbandingan/prasyarat */
enum { K_FALSE = 0, K_TRUE = 1 };     /* nilai pembanding kbool yang dibaca manusia */

#define K_NULL ((void *)0)            /* penunjuk nol bertipe void* */
#define K_U64(nilai) ((k_u64)(nilai)) /* paksa literal menjadi unsigned 64-bit */

/* ukuran array statik dalam elemen (bukan byte). */
#define K_ARRAY_LEN(arr) (sizeof(arr) / sizeof((arr)[0]))

/* Assertion waktu kompilasi; `_Static_assert` milik inti C11. */
#define K_STATIC_ASSERT(e) _Static_assert((e), #e)

#define K_NORETURN __attribute__((__noreturn__)) /* makro prefix: diletakkan sebelum tipe kembalian, makro ini TIDAK memuat tipe karena pemakainya menulis `K_NORETURN void nama(...)` sendiri */
#define K_UNUSED __attribute__((__unused__))          /* setelan yang disengaja tak dipakai */
#define K_ALWAYS_INLINE __attribute__((__always_inline__)) static inline /* inline wajib */

/* tukar dua nilai bertipe sama (memakai __typeof__ milik GCC/Clang). */
#define K_SWAP(a, b)                     \
    do {                                 \
        __typeof__(a) k_swap_sementara_; \
        k_swap_sementara_ = (a);         \
        (a) = (b);                       \
        (b) = k_swap_sementara_;         \
    } while (0)

/* penanda argumen/parametrik yang sengaja tak dipakai, tanpa warning -Wextra. */
#define K_IGNORE(nama) ((void)(nama))

#endif /* KESTREL_CORE_TYPES_H */
