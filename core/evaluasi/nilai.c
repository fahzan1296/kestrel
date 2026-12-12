/* Kestrel MK1 — evaluasi PeSTO: material + PSQT per fase, tanpa alokasi.
 *
 * Satu lintasan atas 64 kotak `papan[]` (deterministik, bebas tabel besar
 * runtime); bidak hitam dibalik baris agar tabel putih bisa dipakai langsung.
 * Fasa permainan = jumlah kontribusi jenis bidak non-paon, dijepit ke
 * K_EVAL_FASE_MAKS; interpolasi (mg*fasa + eg*(24-fasa)) / 24.
 */
#include "core/evaluasi/nilai.h"
#include "core/evaluasi/tabel.h"

k_i64
k_evaluasi_putih(const k_posisi *pos)
{
    k_i64 mg[2] = {0, 0};
    k_i64 eg[2] = {0, 0};
    k_u32 fase = 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];

        if (bidak == K_BIDAK_TAK_ADA)
            continue;

        k_u8 warna = K_BIDAK_WARNA(bidak);
        k_u8 jenis = K_BIDAK_JENIS(bidak);
        k_u32 kotak_t = warna == K_PUTIH ? kotak : K_EVAL_BALIK(kotak);

        mg[warna] += k_eval_mg_materi[jenis] + k_eval_psqt_mg[jenis][kotak_t];
        eg[warna] += k_eval_eg_materi[jenis] + k_eval_psqt_eg[jenis][kotak_t];
        fase += k_eval_fase_naik[jenis];
    }

    if (fase > K_EVAL_FASE_MAKS)
        fase = K_EVAL_FASE_MAKS;

    k_i64 mg_sisi = mg[K_PUTIH] - mg[K_HITAM];
    k_i64 eg_sisi = eg[K_PUTIH] - eg[K_HITAM];

    return (mg_sisi * (k_i64)fase +
            eg_sisi * (k_i64)(K_EVAL_FASE_MAKS - fase)) /
           (k_i64)K_EVAL_FASE_MAKS;
}