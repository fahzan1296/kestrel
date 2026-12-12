/* Kestrel MK1 — konversi langkah ↔ teks (kompatibel UCI). */
#include "core/posisi/langkah/langkah.h" /* encoding + prototipe */
#include "core/koordinat/kotak.h"        /* k_kotak_teks, k_kotak_dari_teks */

/* aksara promosi: indeks = jenis - K_LANGKAH_PROMO_KUDA. */
static const char k_promo_aksara[4] = {'n', 'b', 'r', 'q'};

void
k_langkah_teks(k_u16 langkah, char *keluaran)
{
    char asal[3];
    char tujuan[3];

    if (keluaran == K_NULL)
        return;

    if (!k_langkah_sah(langkah)) /* penanda kosong: tulis string kosong */
    {
        keluaran[0] = '\0';
        return;
    }

    k_kotak_ke_teks(k_langkah_dari(langkah), asal);
    k_kotak_ke_teks(k_langkah_ke(langkah), tujuan);

    keluaran[0] = asal[0];
    keluaran[1] = asal[1];
    keluaran[2] = tujuan[0];
    keluaran[3] = tujuan[1];

    if (k_langkah_promo(langkah)) /* promosi tambah aksara bidak hasil */
    {
        keluaran[4] = k_promo_aksara[k_langkah_jenis(langkah)
                                     - K_LANGKAH_PROMO_KUDA];
        keluaran[5] = '\0';
        return;
    }

    keluaran[4] = '\0'; /* gerak biasa: empat aksara + NUL */
}

k_u16
k_langkah_baca(const char *teks)
{
    char asal[3];
    char tujuan[3];

    if (teks == K_NULL)
        return K_LANGKAH_TAK_ADA;

    asal[0] = teks[0];
    asal[1] = teks[1];
    asal[2] = '\0';
    tujuan[0] = teks[2];
    tujuan[1] = teks[3];
    tujuan[2] = '\0';

    if (teks[0] < 'a' || teks[0] > 'h' || teks[1] < '1' || teks[1] > '8')
        return K_LANGKAH_TAK_ADA;

    if (teks[2] < 'a' || teks[2] > 'h' || teks[3] < '1' || teks[3] > '8')
        return K_LANGKAH_TAK_ADA;

    switch (teks[4]) /* aksara kelima: promosi atau akhir string */
    {
    case '\0':
        return k_langkah_buat(k_kotak_dari_teks(asal),
                              k_kotak_dari_teks(tujuan), K_LANGKAH_BIASA);
    case 'n':
        return k_langkah_buat(k_kotak_dari_teks(asal), k_kotak_dari_teks(tujuan),
                              K_LANGKAH_PROMO_KUDA);
    case 'b':
        return k_langkah_buat(k_kotak_dari_teks(asal), k_kotak_dari_teks(tujuan),
                              K_LANGKAH_PROMO_GAJAH);
    case 'r':
        return k_langkah_buat(k_kotak_dari_teks(asal), k_kotak_dari_teks(tujuan),
                              K_LANGKAH_PROMO_BENTENG);
    case 'q':
        return k_langkah_buat(k_kotak_dari_teks(asal), k_kotak_dari_teks(tujuan),
                              K_LANGKAH_PROMO_RATU);
    default:
        return K_LANGKAH_TAK_ADA;
    }
}