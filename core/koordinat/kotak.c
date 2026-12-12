/* Kestrel MK1 — implementasi koordinat kotak (murni aritmetika, tanpa I/O). */
#include "core/koordinat/kotak.h"

k_u32
k_kotak_buat(k_u32 baris, k_u32 lajur)
{
    /* pemanggil wajib menjaga baris/lajur < 8; di luar itu hasil tak terdefinisi. */
    return (baris * K_BARIS_JUMLAH) + lajur;
}

k_u32
k_kotak_baris(k_u32 kotak)
{
    return kotak / K_BARIS_JUMLAH; /* 0 = rank 1, 7 = rank 8 */
}

k_u32
k_kotak_lajur(k_u32 kotak)
{
    return kotak % K_BARIS_JUMLAH; /* 0 = lajur a, 7 = lajur h */
}

kbool
k_kotak_sah(k_u32 kotak)
{
    return kotak < K_KOTAK_JUMLAH ? K_TRUE : K_FALSE;
}

k_u32
k_kotak_dari_karakter(char lajur, char baris)
{
    k_i32 l = (k_i32)lajur - 'a'; /* 'a' → 0 */
    k_i32 b = (k_i32)baris - '1'; /* '1' → 0 */

    if (l < 0 || l >= (k_i32)K_LAJUR_JUMLAH || b < 0 || b >= (k_i32)K_BARIS_JUMLAH)
        return K_KOTAK_TAK_SAH;

    return k_kotak_buat((k_u32)b, (k_u32)l);
}

k_u32
k_kotak_dari_teks(const char *teks)
{
    if (teks == K_NULL || teks[0] == '\0' || teks[1] == '\0')
        return K_KOTAK_TAK_SAH; /* format pendek: tolak tanpa membaca teks[2] */

    return k_kotak_dari_karakter(teks[0], teks[1]);
}

void
k_kotak_ke_teks(k_u32 kotak, char *keluaran)
{
    if (keluaran == K_NULL || !k_kotak_sah(kotak))
        return; /* diam daripada menulis ke penunjuk tak sah */

    keluaran[0] = (char)('a' + (int)k_kotak_lajur(kotak));
    keluaran[1] = (char)('1' + (int)k_kotak_baris(kotak));
    keluaran[2] = '\0';
}