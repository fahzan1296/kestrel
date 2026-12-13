/* Kestrel MK1 — driver pencarian: inisialisasi, time management, iterative
 * deepening dengan aspiration window.
 *
 * Desain:
 * - Modul ini adalah driver; algoritma inti (negamax, quiescence, penilaian
 *   terminal) ada di core/pencarian/inti/.
 * - Move ordering: MVV-LVA captures, killer moves (2/ply), history heuristic
 *   (butterfly).
 * - Iterative deepening: kedalaman 1..K_KEDALAMAN_MAKS, hentikan saat batas
 *   waktu/node.
 * - Time management: hard limit (waktu_ms) + soft limit (waktu_soft_ms).
 * - Tidak ada transposition table di fase ini (akan ditambah bersama NNUE).
 * - Stack safety: kedalaman dibatasi K_KEDALAMAN_MAKS (128 ply).
 *
 * Referensi algoritma:
 * - Stockfish Search.cpp (negamax, qsearch, iterative deepening)
 * - CPW-Engine "Alpha-Beta" & "Quiescence Search" pages
 */
#include "core/pencarian/pencarian.h"
#include "core/pencarian/inti/inti.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/langkah/langkah.h"
#include "core/inti/basic.h"
#include "devices/channel.h"
#include "devices/host/system.h"

/* ============================================================
 * inisialisasi & utilitas
 * ============================================================ */

void
k_pencarian_inisialisasi(k_pencarian *pc)
{
    /* kosongkan seluruh struct (memset = 0). */
    k_usize sz = sizeof(*pc);
    unsigned char *b = (unsigned char *)pc;
    for (k_usize i = 0; i < sz; ++i)
    {
        b[i] = 0;
    }

    /* default killer & history sudah 0 lewat memset.
     * pc->dihentikan = false (K_FALSE).
     * pc->kedalaman_root = 0. */
}

void
k_pencarian_hentikan(k_pencarian *pc)
{
    pc->dihentikan = K_TRUE;
}

kbool
k_pencarian_cek_henti(const k_pencarian *pc)
{
    if (pc->dihentikan)
    {
        return K_TRUE;
    }
    if (!pc->batas)
    {
        return K_FALSE;
    }

    k_u64 now = k_waktu_sekarang_ms();
    k_u64 elapsed = now - pc->waktu_mulai_ms;

    /* hard time limit */
    if (pc->batas->waktu_ms && elapsed >= pc->batas->waktu_ms)
    {
        return K_TRUE;
    }
    /* hard node limit */
    if (pc->batas->nodes_maks && pc->info.nodes >= pc->batas->nodes_maks)
    {
        return K_TRUE;
    }
    return K_FALSE;
}

/* ============================================================
 * iterative deepening driver
 * ============================================================ */

static inline k_i64
k_pencarian_aspirasi_window(k_i64 skor_sebelumnya, k_u32 kedalaman)
{
    (void)skor_sebelumnya; /* reservasi untuk future: adaptive window berdasarkan skor sebelumnya */
    /* aspiration window: widen dengan kedalaman.
     * kedalaman 1: +/- 50cp, kedalaman 2: +/- 100cp, dst. */
    k_i64 delta = (k_i64)kedalaman * 50;
    if (delta < 50)
        delta = 50;
    if (delta > 500)
        delta = 500;
    return delta;
}

void
k_pencarian_mulai(k_pencarian *pc, k_posisi *posisi, const k_batas_pencarian *batas)
{
    /* reset info & state */
    pc->posisi = posisi;
    pc->batas = batas ? batas : &(k_batas_pencarian){0};
    pc->dihentikan = K_FALSE;
    pc->waktu_mulai_ms = k_waktu_sekarang_ms();
    pc->kedalaman_root = 0;

    /* kosongkan info */
    pc->info.nodes = 0;
    pc->info.qnodes = 0;
    pc->info.seldepth = 0;
    pc->info.waktu_ms = 0;
    pc->info.nps = 0;
    pc->info.tbhits = 0;

    /* kosongkan hasil */
    pc->hasil.langkah_terbaik = K_LANGKAH_TAK_ADA;
    pc->hasil.skor = 0;
    pc->hasil.kedalaman = 0;
    pc->hasil.selesai = K_FALSE;

    /* transposition table dibersihkan per sesi (16 MiB .bss, kosongkan agar
     * pencarian deterministik; inkremental TT antar sesi ditolak agar hasil
     * tidak bergantung urutan game sebelumnya di CLI). */
    k_tt_bersihkan();

    /* killer & history sudah di-inisialisasi di k_pencarian_inisialisasi.
     * BISA dipakai ulang antar sesi untuk learning (persistent). */

    k_i64 skor_sebelumnya = 0;
    k_u16 langkah_terbaik = K_LANGKAH_TAK_ADA;

    /* iterative deepening loop */
    for (k_u32 kedalaman = 1; kedalaman <= K_KEDALAMAN_MAKS; ++kedalaman)
    {
        pc->kedalaman_root = kedalaman;

        /* cek batas kedalaman maksimum */
        if (pc->batas->kedalaman_maks && kedalaman > pc->batas->kedalaman_maks)
        {
            break;
        }

        /* cek soft time limit di awal iterasi (kecuali iterasi 1) */
        if (kedalaman > 1 && pc->batas->waktu_soft_ms)
        {
            k_u64 now = k_waktu_sekarang_ms();
            if (now - pc->waktu_mulai_ms >= pc->batas->waktu_soft_ms)
            {
                break; /* hentikan di akhir iterasi sebelumnya */
            }
        }

        /* aspiration window (kecuali iterasi 1) */
        k_i64 alpha, beta;
        if (kedalaman == 1)
        {
            alpha = -K_MATE_SKOR;
            beta = K_MATE_SKOR;
        }
        else
        {
            k_i64 delta = k_pencarian_aspirasi_window(skor_sebelumnya, kedalaman);
            alpha = skor_sebelumnya - delta;
            beta = skor_sebelumnya + delta;

            /* clamp ke batas absolut */
            if (alpha < -K_MATE_SKOR)
                alpha = -K_MATE_SKOR;
            if (beta > K_MATE_SKOR)
                beta = K_MATE_SKOR;
        }

        /* ricerca dengan window */
        k_i64 skor = k_pencarian_negamax(pc, alpha, beta, kedalaman, 0);

        /* re-search jika skor keluar window (aspiration fail) */
        if (skor <= alpha || skor >= beta)
        {
            /* widen window & re-search */
            alpha = -K_MATE_SKOR;
            beta = K_MATE_SKOR;
            skor = k_pencarian_negamax(pc, alpha, beta, kedalaman, 0);
        }

        /* update best */
        skor_sebelumnya = skor;

        /* ambil best move dari root (harus di-track di negamax root).
         * SEDERHANA: re-generate & urutkan di root, pakai score dari iterasi ini.
         * Implementasi penuh: track best move di root loop. */
        k_daftar_langkah daftar_root;
        k_entri_tabel tt_root;
        k_u16 hash_root = K_LANGKAH_TAK_ADA;
        if (k_tt_cari(pc->posisi->kunci, 0, &tt_root) &&
            tt_root.langkah != K_LANGKAH_TAK_ADA)
        {
            hash_root = tt_root.langkah;
        }
        k_u16 jml_root = k_pencarian_gen_urut(pc, pc->posisi, &daftar_root,
                                              K_FALSE, 0, hash_root);

        k_i64 best_score = -K_MATE_SKOR;
        k_u16 best_move = K_LANGKAH_TAK_ADA;

        for (k_u16 i = 0; i < jml_root; ++i)
        {
            k_u16 mv = daftar_root.langkah[i];
            k_undo undo;
            k_eksekusi_make(pc->posisi, mv, &undo);

            k_i64 s = -k_pencarian_negamax(pc, -K_MATE_SKOR, -best_score, kedalaman - 1, 1);

            k_eksekusi_unmake(pc->posisi, mv, &undo);

            if (s > best_score)
            {
                best_score = s;
                best_move = mv;
            }
        }

        if (best_move != K_LANGKAH_TAK_ADA)
        {
            langkah_terbaik = best_move;
        }

        /* update hasil */
        pc->hasil.langkah_terbaik = langkah_terbaik;
        pc->hasil.skor = skor_sebelumnya;
        pc->hasil.kedalaman = kedalaman;

        /* cek hard limit setelah iterasi */
        if (k_pencarian_cek_henti(pc))
        {
            break;
        }
    }

    /* finalisasi info */
    pc->info.waktu_ms = (k_u32)(k_waktu_sekarang_ms() - pc->waktu_mulai_ms);
    if (pc->info.waktu_ms > 0)
    {
        pc->info.nps = pc->info.nodes * 1000 / pc->info.waktu_ms;
    }
    pc->hasil.selesai = !pc->dihentikan;
}