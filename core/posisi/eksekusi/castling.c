/* Kestrel MK1 — kebersanan castling: hak, raja+benteng ada, kotak transit kosong & aman. */
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/koordinat/kotak.h"
#include "core/posisi/bitboard/bitboard.h"

static const k_u32 k_raja_awal[2] = {K_E1, K_E8};
static const k_u32 k_rok_k_awal[2] = {K_H1, K_H8}; /* sudut sisi raja */
static const k_u32 k_rok_r_awal[2] = {K_A1, K_A8}; /* sudut sisi ratu */

static kbool
k_rok_boleh(const k_posisi *pos, k_u32 warna, kbool sisi_raja)
{
    k_u8 hak = (warna == K_PUTIH) ? (sisi_raja ? K_HAK_PUTIH_K : K_HAK_PUTIH_R)
                                  : (sisi_raja ? K_HAK_HITAM_K : K_HAK_HITAM_R);
    k_u32 raja = k_raja_awal[warna];
    k_u32 benteng = sisi_raja ? k_rok_k_awal[warna] : k_rok_r_awal[warna];
    k_u32 baris = 56 * warna; /* hitam: baris 8 = offbaris 56 */
    k_u32 transit = sisi_raja ? K_F1 + baris : K_D1 + baris;
    k_u32 akhir = sisi_raja ? K_G1 + baris : K_C1 + baris;

    if ((pos->castling & hak) == 0) /* hak harus masih ada */
        return K_FALSE;

    if (pos->papan[raja] != K_BIDAK_KODE((k_u8)warna, K_RAJA))
        return K_FALSE;

    if (pos->papan[benteng] != K_BIDAK_KODE((k_u8)warna, K_BENTENG))
        return K_FALSE;

    /* kotak di antara raja dan benteng wajib kosong (benteng termasuk). */
    if (sisi_raja)
    {
        if (pos->papan[K_F1 + baris] != K_BIDAK_TAK_ADA
            || pos->papan[K_G1 + baris] != K_BIDAK_TAK_ADA)
            return K_FALSE;
    }
    else
    {
        if (pos->papan[K_B1 + baris] != K_BIDAK_TAK_ADA
            || pos->papan[K_C1 + baris] != K_BIDAK_TAK_ADA
            || pos->papan[K_D1 + baris] != K_BIDAK_TAK_ADA)
            return K_FALSE;
    }

    /* keamanan kotak: raja di tempat, kotak transit, kotak akhir. */
    if (k_eksekusi_disorang(pos, raja) || k_eksekusi_disorang(pos, transit)
        || k_eksekusi_disorang(pos, akhir))
        return K_FALSE;

    return K_TRUE;
}

kbool
k_eksekusi_boleh_rok_k(const k_posisi *pos)
{
    return k_rok_boleh(pos, pos->giliran, K_TRUE);
}

kbool
k_eksekusi_boleh_rok_r(const k_posisi *pos)
{
    return k_rok_boleh(pos, pos->giliran, K_FALSE);
}
