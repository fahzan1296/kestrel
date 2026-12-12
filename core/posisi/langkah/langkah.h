/* Kestrel MK1 — encoding langkah catur: 16-bit kompak.
 *
 * Susunan bit (k_u16):
 *   0..5   kotak asal     (0..63)
 *   6..11  kotak tujuan   (0..63)
 *   12..15 jenis langkah (kode K_LANGKAH_*)
 *
 * Dipakai bersama oleh movegen, eksekusi, search, dan harness self-play,
 * sehingga satu encoding saja berlaku untuk seluruh mesin.
 */
#ifndef KESTREL_CORE_POSISI_LANGKAH_H /* penjaga anti include-ganda */
#define KESTREL_CORE_POSISI_LANGKAH_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/basic.h"   /* k_u32/k_u16/kbool, K_TRUE/K_FALSE */
#include "core/koordinat/kotak.h" /* K_KOTAK_JUMLAH */

/* --- jenis langkah (4 bit) --- */
#define K_LANGKAH_BIASA ((k_u32)0)          /* gerak biasa, tanpa efek khusus */
#define K_LANGKAH_DOBEL ((k_u32)1)          /* pion maju dua kotak */
#define K_LANGKAH_EP ((k_u32)2)             /* tangkap en-passant */
#define K_LANGKAH_ROK_K ((k_u32)3)          /* castling sisi raja (O-O) */
#define K_LANGKAH_ROK_R ((k_u32)4)          /* castling sisi ratu (O-O-O) */
#define K_LANGKAH_PROMO_KUDA ((k_u32)5)     /* promosi jadi kuda */
#define K_LANGKAH_PROMO_GAJAH ((k_u32)6)    /* promosi jadi gajah */
#define K_LANGKAH_PROMO_BENTENG ((k_u32)7)  /* promosi jadi benteng */
#define K_LANGKAH_PROMO_RATU ((k_u32)8)     /* promosi jadi ratu */

/* geseran bit tiap medan encoding. */
#define K_LANGKAH_GESER_DARI ((k_u32)0)
#define K_LANGKAH_GESER_KE ((k_u32)6)
#define K_LANGKAH_GESER_JENIS ((k_u32)12)

/* mask medan kotak (6 bit) dan mask penuh. */
#define K_LANGKAH_MASK_KOTAK ((k_u32)63)
#define K_LANGKAH_MASK_JENIS ((k_u32)15)

/* bit indeks aktual dari kotak laid-out saat ini. */
#define K_LANGKAH_KIWIPETE ((k_u16)0) /* penanda tak terpakai: langkah 0 = tak ada */

/* nilai "langkah tak ada": tidak dapat dihasilkan encoding sah (kotak 0→0). */
#define K_LANGKAH_TAK_ADA ((k_u16)0)

/* --- accessor inline: tanpa akses memori, aman dipakai lintas modul --- */

/* rakam langkah dari komponen. */
static inline k_u16
k_langkah_buat(k_u32 dari, k_u32 ke, k_u32 jenis)
{
    return (k_u16)(((dari & K_LANGKAH_MASK_KOTAK) << K_LANGKAH_GESER_DARI)
                   | ((ke & K_LANGKAH_MASK_KOTAK) << K_LANGKAH_GESER_KE)
                   | ((jenis & K_LANGKAH_MASK_JENIS)
                      << K_LANGKAH_GESER_JENIS));
}

/* kotak asal langkah. */
static inline k_u32
k_langkah_dari(k_u16 langkah)
{
    return ((k_u32)langkah >> K_LANGKAH_GESER_DARI) & K_LANGKAH_MASK_KOTAK;
}

/* kotak tujuan langkah. */
static inline k_u32
k_langkah_ke(k_u16 langkah)
{
    return ((k_u32)langkah >> K_LANGKAH_GESER_KE) & K_LANGKAH_MASK_KOTAK;
}

/* kode jenis langkah (K_LANGKAH_*). */
static inline k_u32
k_langkah_jenis(k_u16 langkah)
{
    return ((k_u32)langkah >> K_LANGKAH_GESER_JENIS) & K_LANGKAH_MASK_JENIS;
}

/* true bila langkah promosi (jenis >= K_LANGKAH_PROMO_KUDA). */
static inline kbool
k_langkah_promo(k_u16 langkah)
{
    return k_langkah_jenis(langkah) >= K_LANGKAH_PROMO_KUDA ? K_TRUE : K_FALSE;
}

static inline kbool
k_langkah_rok(k_u16 langkah)
{
    k_u32 jenis = k_langkah_jenis(langkah);
    return (jenis == K_LANGKAH_ROK_K || jenis == K_LANGKAH_ROK_R) ? K_TRUE
                                                                 : K_FALSE;
}

/* true bila langkah sah secara encoding (bukan TAK_ADA dan dalam rentang). */
static inline kbool
k_langkah_sah(k_u16 langkah)
{
    if (langkah == K_LANGKAH_TAK_ADA)
        return K_FALSE;

    if (k_langkah_jenis(langkah) > K_LANGKAH_PROMO_RATU)
        return K_FALSE;

    /* promosi wajib ke baris terakhir (diperiksa pemakai sesuai warna). */
    return k_langkah_dari(langkah) < K_KOTAK_JUMLAH
                   && k_langkah_ke(langkah) < K_KOTAK_JUMLAH
               ? K_TRUE
               : K_FALSE;
}

/* --- konversi teks UCI: "e2e4", "e7e8q", "e1g1" (castling ditulis e1g1) --- */

/* tulis langkah ke buffer 6 byte (5 aksara + NUL). */
void k_langkah_teks(k_u16 langkah, char *keluaran);

/* baca langkah dari teks UCI 4..5 aksara; K_LANGKAH_TAK_ADA bila rusak. */
k_u16 k_langkah_baca(const char *teks);

#endif /* KESTREL_CORE_POSISI_LANGKAH_H */