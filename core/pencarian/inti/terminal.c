/* Kestrel MK1 — penilaian posisi terminal: mate, stalemate, dan draw.
 *
 * Pemisahan dari pencarian.c memenuhi batas 250 SLOC per file dan menjaga
 * aturan skoring (mate dihitung dari ply) tetap terpusat.
 */
#include "core/pencarian/inti/inti.h"
#include "core/posisi/movegen/movegen.h"
#include "core/posisi/eksekusi/eksekusi.h"

kbool
k_pencarian_adalah_mate(const k_posisi *pos, const k_daftar_langkah *moves)
{
    /* tidak ada langkah legal -> apakah dalam cek? */
    if (moves->jumlah == 0)
    {
        /* cari raja pihak berjalan */
        k_u8 kode_raja = K_BIDAK_KODE(pos->giliran, K_RAJA);
        k_u32 raja_kotak = K_KOTAK_TAK_SAH;
        for (k_u32 i = 0; i < K_KOTAK_JUMLAH; ++i)
        {
            if (pos->papan[i] == kode_raja)
            {
                raja_kotak = i;
                break;
            }
        }
        if (raja_kotak != K_KOTAK_TAK_SAH)
        {
            return k_eksekusi_disorang(pos, raja_kotak) ? K_TRUE : K_FALSE;
        }
    }
    return K_FALSE;
}

k_i64
k_pencarian_skor_terminal(const k_posisi *pos, const k_daftar_langkah *moves, k_u32 ply)
{
    if (moves->jumlah == 0)
    {
        if (k_pencarian_adalah_mate(pos, moves))
        {
            /* pihak berjalan di-mate: skor negatif besar (dari sudut pandangnya) */
            return -K_MATE_DALAM(ply);
        }
        /* stalemate / draw */
        return K_DRAW_SKOR;
    }
    /* draw by 50-move rule (pos->separuh >= 100) */
    if (pos->separuh >= 100)
    {
        return K_DRAW_SKOR;
    }
    /* draw by insufficient material TIDAK diimplementasikan di fase ini
     * (akan ditambah bersama material key & NNUE). */
    return K_MATE_SKOR + 1; /* sentinel: bukan terminal */
}