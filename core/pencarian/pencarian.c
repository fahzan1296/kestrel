/* Kestrel — driver pencarian: inisialisasi, time management, iterative
 * deepening dengan aspiration window.
 *
 * Desain:
 * - Modul ini adalah driver; algoritma inti (negamax, quiescence, penilaian
 *   terminal) ada di core/pencarian/inti/.
 * - Move ordering: MVV-LVA captures, killer moves (2/ply), history heuristic
 *   (butterfly).
 * - Iterative deepening: kedalaman 1..K_KEDALAMAN_MAKS, hentikan saat batas
 *   waktu/node.
 * - Time management: hard limit (waktu_ms) absolut + soft limit
 *   (waktu_soft_ms) yang ditegakkan di tengah iterasi.
 * - Transposition table 16 MiB (K_TT_LOG2 20) di core/pencarian/inti/tabel.c; probe untuk skor kedalaman > 0 dan selalu untuk move ordering.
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
#include "core/posisi/movegen/movegen.h"
#include "devices/channel.h"
#include "core/inti/basic.h"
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

/* soft efektif: diatur dan tidak mendahului batas keras. Soft >= hard
 * (bila hard diatur) dianggap tak konsisten dan diabaikan di sini;
 * hard tetap batas keras absolut yang memotong pencarian. */
static kbool
k_pencarian_soft_efektif(const k_batas_pencarian *batas)
{
    return (batas->waktu_soft_ms &&
            (!batas->waktu_ms ||
             batas->waktu_soft_ms < batas->waktu_ms))
               ? K_TRUE
               : K_FALSE;
}

kbool
k_pencarian_cek_henti(k_pencarian *pc)
{
    /* 1. Penghentian eksplisit dari luar (k_pencarian_hentikan) selalu menang. */
    if (pc->dihentikan)
    {
        return K_TRUE;
    }
    if (!pc->batas)
    {
        return K_FALSE;
    }

    /* 2. Batas node tidak perlu clock: hanya pencacah integer. */
    if (pc->batas->nodes_maks && pc->info.nodes >= pc->batas->nodes_maks)
    {
        pc->dihentikan = K_TRUE; /* kunci: unwinding antar frame memeriksa flag ini */
        return K_TRUE;
    }

    /* 3. Batas waktu hanya dibaca bila diatur (hard atau soft != 0):
     * panggilan clock adalah syscall yang mahal di jalur panas, jadi
     * sampel diambil hanya tiap 2048 node; overshoot waktu dibatasi
     * ~2048 node, sama untuk hard dan soft. */
    if ((pc->batas->waktu_ms || pc->batas->waktu_soft_ms) &&
        (pc->info.nodes & 2047) == 0)
    {
        k_u64 now = k_waktu_sekarang_ms();
        k_u64 elapsed = now - pc->waktu_mulai_ms;

        /* batas keras: absolut, selalu diperiksa lebih dulu */
        if (pc->batas->waktu_ms && elapsed >= pc->batas->waktu_ms)
        {
            pc->dihentikan = K_TRUE; /* kunci agar abort merambat ke semua frame */
            return K_TRUE;
        }

        /* batas lunak di TENGAH iterasi: flag dikunci sehingga semua
         * frame terurai; lintasan akar membuang iterasi berjalan dan
         * hasil iterasi paripurna sebelumnya tetap dilaporkan.
         * Iterasi pertama dikecualikan agar selalu ada langkah terbaik
         * dari satu iterasi utuh; soft tak konsisten (ditolak helper
         * efektif) tidak pernah mendahului hard di atas. */
        if (pc->kedalaman_root > 1 && k_pencarian_soft_efektif(pc->batas) &&
            k_waktu_cek_soft(pc->batas, elapsed))
        {
            pc->dihentikan = K_TRUE; /* kunci agar abort merambat ke semua frame */
            return K_TRUE;
        }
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

/* Jalankan satu lintasan penuh atas semua langkah root legal: make, cari
 * anak dengan kedalaman-1 pada ply 1, unmake. Alpha dinaikkan in-loop agar
 * cabang tak menjanjian dipotong lebih awal (root alpha-beta biasa).
 *
 * Best move dikembalikan sebagai INDEKS ke daftar root (bukan nilai di
 * struct bersama), sehingga selalu legal by construction dan tidak ada
 * tulisan lintas frame yang bisa dikorupsi.
 *
 * Balikkan K_FALSE bila pencarian dihentikan di tengah jalan: hasil
 * sebagian harus dibuang, iterasi sebelumnya tetap dilaporkan. */
static kbool
k_pencarian_lintasan_akar(k_pencarian *pc, k_posisi *posisi,
                         const k_daftar_langkah *root, k_u16 n_root, k_i64 alpha,
                         k_i64 beta, k_u32 kedalaman, k_i64 *skor_keluar,
                         k_u16 *idx_terbaik)
{
    k_i64 skor = -K_MATE_SKOR;
    k_u16 idx = 0;

    for (k_u16 i = 0; i < n_root; ++i)
    {
        k_undo undo;
        k_eksekusi_make(posisi, root->langkah[i], &undo);
        k_i64 s = -k_pencarian_negamax(pc, -beta, -alpha, kedalaman - 1, 1);
        k_eksekusi_unmake(posisi, root->langkah[i], &undo);

        if (k_pencarian_cek_henti(pc))
        {
            return K_FALSE;
        }
        if (s > skor)
        {
            skor = s;
            idx = i;
        }
        if (s > alpha)
        {
            alpha = s;
        }
    }

    *skor_keluar = skor;
    *idx_terbaik = idx;
    return K_TRUE;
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

        /* cek batas waktu/node di awal iterasi. */
        if (k_pencarian_cek_henti(pc))
        {
            break;
        }

        /* cek batas kedalaman maksimum */
        if (pc->batas->kedalaman_maks && kedalaman > pc->batas->kedalaman_maks)
        {
            break;
        }

        /* cek soft di batas iterasi (kecuali iterasi 1): sampel
         * 2048-node di cek_henti bisa melewatkan momen akhir iterasi,
         * jadi iterasi baru tidak dimulai bila soft efektif sudah
         * terlampaui; hasil iterasi sebelumnya tetap dilaporkan. */
        if (kedalaman > 1 && k_pencarian_soft_efektif(pc->batas) &&
            k_waktu_cek_soft(pc->batas,
                             k_waktu_sekarang_ms() - pc->waktu_mulai_ms))
        {
            break;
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

        /* root legal moves dibangkitkan driver ini sendiri: best move
         * selalu legal by construction (indeks ke daftar), tanpa kanal
         * mutable lintas frame. */
        k_daftar_langkah root;
        k_u16 n_root = k_moves_sah(posisi, &root);

        k_i64 skor = -K_MATE_SKOR;
        k_u16 idx_terbaik = 0;

        if (n_root == 0)
        {
            /* posisi terminal di root: mate (dalam cek) atau stalemate. */
            pc->hasil.langkah_terbaik = K_LANGKAH_TAK_ADA;
            pc->hasil.skor = k_pencarian_skor_terminal(posisi, &root, 0);
            pc->hasil.kedalaman = kedalaman;
            break;
        }

        if (!k_pencarian_lintasan_akar(pc, posisi, &root, n_root, alpha, beta,
                                       kedalaman, &skor, &idx_terbaik))
        {
            break; /* terpotong waktu/node: iterasi dibuang */
        }

        /* re-search dengan window penuh bila skor keluar aspiration
         * window (fail low / fail high). */
        if (skor <= alpha || skor >= beta)
        {
            if (!k_pencarian_lintasan_akar(pc, posisi, &root, n_root,
                                           -K_MATE_SKOR, K_MATE_SKOR,
                                           kedalaman, &skor, &idx_terbaik))
            {
                break;
            }
        }

        /* langkah terbaik: indeks dari lintasan akar (selalu legal). */
        skor_sebelumnya = skor;
        langkah_terbaik = root.langkah[idx_terbaik];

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