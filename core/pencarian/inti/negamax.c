/* Kestrel MK1 — negamax alpha-beta dengan PVS, LMR minimal satu ply, dan
 * futility pruning depth rendah, memakai penilaian terminal bersama dan
 * quiescence untuk horizon.
 *
 * Transposition table (TT) aktif: probe setelah cek terminal (langkah dari
 * TT masuk move ordering) dan simpan di akhir node. Probe langsung
 * mengembalikan skor hanya pada kedalaman > 0 agar skor mate tetap relatif
 * ke node (qsearch adalah horizon stabilisasi, tanpa pembulatan ply).
 */
#include "core/pencarian/inti/inti.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/movegen/movegen.h"

/* futility pruning margin di depth rendah (cp). */
#define K_FUTILITY_MARGIN(base, depth) ((k_i64)((base) * (depth)))

/* dasar margin futility per ply (cp): kedalaman 1 = 100 cp, 2 = 200 cp. */
#define K_FUTILITY_DASAR ((k_i64)100)

/* margin futility dalam (cp) untuk kedalaman 3-4: tumbuh kuadratis
 * mengikuti kehilangan yang masih bisa dipulihkan dalam ply tersisa
 * (3 = 675 cp, 4 = 1200 cp). Lokal di berkas ini agar tak konflik
 * dengan header pencarian. */
#define K_FUTILITY_MARGIN_DALAM(depth) ((k_i64)(150 * (depth) * (depth) / 2))

/* pihak berjalan masih punya bidak selain pion: null-move pruning tak
 * dipakai pada zugzwang murni pion (zugzwang → false fail-high berbahaya). */
static kbool
k_punya_material_non_pion(const k_posisi *pos)
{
    k_u8 warna = pos->giliran;
    k_u32 kotak;

    for (kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];

        if (bidak != K_BIDAK_TAK_ADA && K_BIDAK_WARNA(bidak) == warna &&
            K_BIDAK_JENIS(bidak) != K_PION)
            return K_TRUE;
    }

    return K_FALSE;
}

k_i64
k_pencarian_negamax(k_pencarian *pc, k_i64 alpha, k_i64 beta, k_u32 kedalaman, k_u32 ply)
{
    pc->info.nodes++;

    /* guard pertahanan: kedalaman root sudah dibatasi K_KEDALAMAN_MAKS,
     * tetapi ply tidak boleh pernah melewati batas ini agar recursion
     * tidak membengkak tak terbatas. */
    if (ply >= K_PLY_MAKS)
    {
        return k_pencarian_evaluasi_giliran(pc, pc->posisi);
    }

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

    /* terminal / draw check: daftar legal dihitung sekali dan dipakai ulang
     * untuk ordering (tanpa movegen kedua); skor hanya bergantung
     * jumlah == 0 / separuhnya. */
    k_daftar_langkah daftar;
    k_u16 jumlah_legal = k_moves_sah(pc->posisi, &daftar);
    k_i64 skor_terminal = k_pencarian_skor_terminal(pc->posisi, &daftar, ply);
    if (skor_terminal <= K_MATE_SKOR)
    {
        return skor_terminal;
    }

    const k_i64 alpha_asli = alpha;
    k_u16 hash_move = K_LANGKAH_TAK_ADA;

    /* probe TT: hit dipakai untuk skor (depth > 0) dan selalu untuk ordering. */
    k_entri_tabel tt;
    if (k_tt_cari(pc->posisi->kunci, ply, &tt))
    {
        ++pc->info.tbhits;

        if (kedalaman > 0 && (k_u32)tt.kedalaman >= kedalaman)
        {
            if (tt.flag == K_TT_EXAK)
            {
                return tt.skor;
            }
            if (tt.flag == K_TT_LOWER && tt.skor >= beta)
            {
                return tt.skor;
            }
            if (tt.flag == K_TT_ATAS && tt.skor <= alpha)
            {
                return tt.skor;
            }
        }

        if (tt.langkah != K_LANGKAH_TAK_ADA)
        {
            hash_move = tt.langkah;
        }
    }

    /* kedalaman habis -> lanjutkan ke quiescence (static eval + captures) */
    if (kedalaman == 0)
    {
        return k_pencarian_quiescence(pc, alpha, beta, ply);
    }

    /* IIR (internal iterative reduction): tanpa hash move dari TT pada
     * kedalaman >= 5, node ini dicari satu ply lebih dangkal. Kedalaman
     * variabel dipakai konsisten untuk anak, NMP, futility, dan simpan
     * TT; semua langkah legal anak tetap dicari (loop tak berubah).
     * Node dalam cek tak dikurangi agar evasi tetap penuh. */
    if (hash_move == K_LANGKAH_TAK_ADA && kedalaman >= 5 &&
        !k_posisi_dicek(pc->posisi))
    {
        kedalaman--;
    }

    /* null-move pruning: jika tidak dalam cek, ada material non-pion, dan
     * evaluasi statis >= beta, lawan diberi "pass" satu langkah dengan
     * kedalaman dikurangi. Fail-high berarti ancaman kita tak tergugurkan
     * oleh satu langkah lawan — node bisa dipotong (zugzwang selalu sempat:
     * pengecualian cek & hanya-pion). */
    if (ply > 0 && kedalaman >= 3 && !k_posisi_dicek(pc->posisi))
    {
        k_i64 eval_stat = k_pencarian_evaluasi_giliran(pc, pc->posisi);

        if (eval_stat >= beta && k_punya_material_non_pion(pc->posisi))
        {
            k_u32 reduksi = 2 + kedalaman / 6;

            if (kedalaman > 1 + reduksi)
            {
                k_undo undo_null;
                k_i64 skor;

                k_eksekusi_null(pc->posisi, &undo_null);
                skor = -k_pencarian_negamax(pc, -beta, -beta + 1,
                                            kedalaman - 1 - reduksi, ply + 1);
                k_eksekusi_unmake(pc->posisi, K_LANGKAH_TAK_ADA, &undo_null);

                if (skor >= beta)
                {
                    if (skor >= K_MATE_SKOR)
                        return skor; /* mate temuan null tetap dilaporkan */
                    return beta;
                }
            }
        }
    }

    /* generate & order all moves */
    k_pencarian_urutkan(pc, pc->posisi, &daftar, ply, hash_move);
    k_u16 jumlah = jumlah_legal;

    /* futility pruning aktif (bukan root, tak-dalam-cek) memakai margin
     * kedalaman: kedalaman 1-2 tetap K_FUTILITY_MARGIN lama, 3-4 memakai
     * K_FUTILITY_MARGIN_DALAM kuadratis. Langkah tenang yang tak mungkin
     * mengangkat alpha dilewati; di dalam cek semua evasi wajib dicari.
     * Langkah tangkapan/promo, TT, dan killer dikecualikan agar bukti
     * TT/history tidak dibuang oleh satu evaluasi statis. Pada kedalaman
     * 3-4 pruning hanya aktif bila hash move tak tersedia: jangan prune
     * bila hash move ada. */
    kbool futility_aktif = K_FALSE;
    k_i64 eval_futility = 0;
    k_i64 margin_futility = 0;
    if (ply > 0 && kedalaman <= 4 && jumlah > 1 && !k_posisi_dicek(pc->posisi) &&
        (kedalaman <= 2 || hash_move == K_LANGKAH_TAK_ADA))
    {
        futility_aktif = K_TRUE;
        eval_futility = k_pencarian_evaluasi_giliran(pc, pc->posisi);
        margin_futility = (kedalaman <= 2)
                              ? K_FUTILITY_MARGIN(K_FUTILITY_DASAR, kedalaman)
                              : K_FUTILITY_MARGIN_DALAM(kedalaman);
    }

    /* loop langkah */
    k_u16 langkah_terbaik = K_LANGKAH_TAK_ADA;

    for (k_u16 i = 0; i < jumlah; ++i)
    {
        k_u16 mv = daftar.langkah[i];

        /* klasifikasi langkah pada posisi sebelum make: tangkapan, promo
         * (termasuk en-passant yang kotak tujuannya kosong), killer, dan
         * langkah TT menentukan pengecualian futility. */
        k_u32 jenis_langkah = k_langkah_jenis(mv);
        kbool tangkap_promo = (k_posisi_bidak_di(pc->posisi, k_langkah_ke(mv)) != K_BIDAK_TAK_ADA ||
                               jenis_langkah == K_LANGKAH_EP ||
                               k_langkah_promo(mv))
                                  ? K_TRUE
                                  : K_FALSE;
        kbool langkah_killer = K_FALSE;
        if (ply < K_KEDALAMAN_MAKS)
        {
            langkah_killer = (pc->killer[ply][0] == mv || pc->killer[ply][1] == mv) ? K_TRUE : K_FALSE;
        }
        kbool langkah_tt = (hash_move != K_LANGKAH_TAK_ADA && mv == hash_move) ? K_TRUE : K_FALSE;

        /* futility: evaluasi statis ditambah margin kedalaman ini tetap
         * tidak melewati alpha, jadi langkah tenang ini dilewati. */
        if (futility_aktif && !tangkap_promo && !langkah_killer && !langkah_tt &&
            eval_futility + margin_futility <= alpha)
        {
            continue;
        }

        k_undo undo;
        k_eksekusi_make(pc->posisi, mv, &undo);

        /* jendela penuh untuk semua langkah: tanpa PVS/LMR, skor eksak
         * yang dilaporkan mesin dasar dipertahankan untuk langkah aman. */
        k_i64 skor = -k_pencarian_negamax(pc, -beta, -alpha, kedalaman - 1, ply + 1);

        k_eksekusi_unmake(pc->posisi, mv, &undo);

        if (skor >= beta)
        {
            /* beta cutoff: update killer & history, simpan batas bawah. */
            k_pencarian_killer_update(pc, mv, ply);
            k_pencarian_history_update(pc, pc->posisi, mv, (k_i32)(kedalaman * kedalaman), ply);
            k_tt_simpan(pc->posisi->kunci, mv, beta, kedalaman, K_TT_LOWER, ply);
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

        /* fail-soft past alpha_asli: skor eksak dari node ini. */
        k_tt_simpan(pc->posisi->kunci, langkah_terbaik, alpha, kedalaman, K_TT_EXAK, ply);
    }
    else
    {
        /* bukan cutoff dan tak ada yang melewati alpha_asli: batas atas.
         * Simpan hint dari entri TT lama bila ada (langkah berpotensi baik). */
        k_u16 hint = hash_move;
        k_tt_simpan(pc->posisi->kunci, hint, alpha_asli, kedalaman, K_TT_ATAS, ply);
    }

    return alpha;
}