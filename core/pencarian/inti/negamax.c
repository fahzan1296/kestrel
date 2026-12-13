/* Kestrel MK1 — negamax alpha-beta full width, memakai penilaian terminal
 * bersama dan quiescence untuk horizon.
 *
 * Tidak ada transposition table/null-move di fase ini: keduanya direncanakan
 * bersama NNUE agar tidak ada tuning dua lapis sekaligus.
 */
#include "core/pencarian/inti/inti.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/movegen/movegen.h"

/* futility pruning margin di depth rendah (cp). */
#define K_FUTILITY_MARGIN(base, depth) ((k_i64)((base) * (depth)))

k_i64
k_pencarian_negamax(k_pencarian *pc, k_i64 alpha, k_i64 beta, k_u32 kedalaman, k_u32 ply)
{
    pc->info.nodes++;

    /* cek penghentian */
    if (k_pencarian_cek_henti(pc))
    {
        return alpha;
    }

    /* update seldepth */
    if (ply > pc->info.seldepth)
    {
        pc->info.seldepth = ply;
    }

    /* terminal / draw check */
    k_daftar_langkah daftar_cek;
    (void)k_moves_sah(pc->posisi, &daftar_cek);
    k_i64 skor_terminal = k_pencarian_skor_terminal(pc->posisi, &daftar_cek, ply);
    if (skor_terminal <= K_MATE_SKOR)
    {
        return skor_terminal;
    }

    /* kedalaman habis -> lanjutkan ke quiescence (static eval + captures) */
    if (kedalaman == 0)
    {
        return k_pencarian_quiescence(pc, alpha, beta, ply);
    }

    /* generate & order all moves */
    k_daftar_langkah daftar;
    k_u16 jumlah = k_pencarian_gen_urut(pc, pc->posisi, &daftar, K_FALSE, ply);

    /* futility pruning (depth 1-2, bukan root) memakai K_FUTILITY_MARGIN:
     * DISEDIAKAN tetapi DINONAKTIFKAN di fase ini agar tuning tidak terjadi
     * bersama perubahan quiescence. */

    /* loop langkah */
    k_u16 langkah_terbaik = K_LANGKAH_TAK_ADA;
    (void)alpha; /* alpha_asli tidak dipakai di fase ini; reservasi untuk TT */

    for (k_u16 i = 0; i < jumlah; ++i)
    {
        k_u16 mv = daftar.langkah[i];
        k_undo undo;
        k_eksekusi_make(pc->posisi, mv, &undo);

        k_i64 skor = -k_pencarian_negamax(pc, -beta, -alpha, kedalaman - 1, ply + 1);

        k_eksekusi_unmake(pc->posisi, mv, &undo);

        if (skor >= beta)
        {
            /* beta cutoff: update killer & history */
            k_pencarian_killer_update(pc, mv, ply);
            k_pencarian_history_update(pc, pc->posisi, mv, (k_i32)(kedalaman * kedalaman), ply);
            return beta;
        }

        if (skor > alpha)
        {
            alpha = skor;
            langkah_terbaik = mv;
        }
    }

    /* update history untuk best move (jika tidak cutoff) */
    if (langkah_terbaik != K_LANGKAH_TAK_ADA)
    {
        k_pencarian_history_update(pc, pc->posisi, langkah_terbaik,
                                   (k_i32)(kedalaman * kedalaman / 2), ply);
    }

    return alpha;
}