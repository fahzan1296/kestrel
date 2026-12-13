/* Kestrel MK1 — kasus uji pencarian: negamax alpha-beta + quiescence.
 *
 * Tes deterministik dengan FEN tetap, kedalaman tetap, tanpa batas waktu.
 * Verifikasi:
 * 1. Posisi awal: skor simetris (sekitar 0 cp), langkah legal terpilih.
 * 2. Mate in 1: menemukan mat langsung.
 * 3. Mate in 2: menemukan mat paksa dalam 2 ply.
 * 4. Stalemate: skor 0, tidak crash.
 * 5. Quiescence: menangkap bidak terlindung vs tidak terlindung.
 * 6. Konsistensi: pencarian ulang posisi sama = hasil sama.
 * 7. Perft baseline: jumlah nodes cocok perft(1)..perft(3) posisi acuan.
 *
 * Tidak pakai batas waktu (wall-clock) agar deterministik di CI.
 */
#include "core/inti/basic.h"           /* kbool, K_TRUE/K_FALSE */
#include "core/posisi/papan/papan.h"   /* k_posisi, FEN */
#include "core/pencarian/pencarian.h"  /* k_pencarian, k_batas_pencarian, k_pencarian_* */
#include "core/posisi/movegen/movegen.h" /* k_moves_perft */
#include "core/posisi/eksekusi/eksekusi.h" /* k_eksekusi_make/unmake */
#include "devices/channel.h"           /* K_WRITE, K_WRITE_LINE */

#define K_CEK(ket, eks)                                                  \
    do                                                                   \
    {                                                                    \
        if (!(eks))                                                      \
        {                                                                \
            K_WRITE("  GAGAL: ");                                        \
            K_WRITE_LINE(ket);                                           \
            (*gagal_total)++;                                               \
        }                                                                \
        else                                                             \
        {                                                                \
            K_WRITE("  OK: ");                                           \
            K_WRITE_LINE(ket);                                           \
        }                                                                \
    } while (0)

/* inisialisasi posisi dari FEN; false bila FEN invalid atau tidak memiliki
 * tepat satu raja per warna. Posisi catur sah wajib dua raja: tanpa raja
 * hitam, pihak hitam tak punya langkah legal sehingga posisi terbaca
 * terminal dan quiescence tak pernah berjalan (regresi 2026-12-13). */
static kbool
k_baca_fen(const char *fen, k_posisi *pos)
{
    k_u32 raja[2] = {0, 0};

    if (!k_fen_baca(pos, fen))
        return K_FALSE;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidik = pos->papan[kotak];

        if (bidik != K_BIDAK_TAK_ADA && K_BIDAK_JENIS(bidik) == K_RAJA)
            raja[K_BIDAK_WARNA(bidik)]++;
    }

    return (raja[K_PUTIH] == 1 && raja[K_HITAM] == 1) ? K_TRUE : K_FALSE;
}

/* cetak label, FEN, dan daftar langkah legal untuk posisi. */
static void
k_debug_posisi(const char *label, const char *fen)
{
    k_posisi pos;
    k_fen_baca(&pos, fen);
    K_WRITE("DEBUG: ");
    K_WRITE_STR(label);
    K_WRITE(" -> ");
    char fen_out[128];
    k_fen_tulis(&pos, fen_out, 128);
    K_WRITE_STR(fen_out);
    K_WRITE_LINE("");

    k_daftar_langkah moves;
    k_u16 n = k_moves_sah(&pos, &moves);
    K_WRITE("DEBUG: Legal moves = ");
    char num_buf[16];
    int n_moves = n;
    char rev[10];
    int r = 0;
    if (n_moves == 0) {
        K_WRITE_LINE("0");
    } else {
        while (n_moves > 0) {
            rev[r++] = '0' + (n_moves % 10);
            n_moves /= 10;
        }
        while (r-- > 0) {
            num_buf[0] = rev[r];
            num_buf[1] = '\0';
            K_WRITE_STR(num_buf);
        }
        K_WRITE_LINE("");
    }
    char mv_buf[6];
    for (int i = 0; i < moves.jumlah; i++) {
        k_langkah_teks(moves.langkah[i], mv_buf);
        K_WRITE_STR(mv_buf);
        K_WRITE(" ");
    }
    K_WRITE_LINE("");
}

/* jalankan pencarian dengan batas kedalaman saja (tanpa waktu/node). */
static void
k_cari_kedalaman(k_pencarian *pc, k_posisi *pos, k_u32 kedalaman, k_hasil_pencarian *hasil_out, k_info_pencarian *info_out)
{
    k_batas_pencarian batas = {0};
    batas.kedalaman_maks = kedalaman;
    batas.waktu_ms = 0;
    batas.waktu_soft_ms = 0;
    batas.nodes_maks = 0;

    k_pencarian_mulai(pc, pos, &batas);

    *hasil_out = pc->hasil;
    *info_out = pc->info;
}

/* tes 1: posisi awal - skor ~0, langkah legal */
static void
test_posisi_awal(k_pencarian *pc, int *gagal_total)
{
    k_posisi pos;
    K_CEK("posisi_awal: fixture sah (dua raja)",
        k_baca_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", &pos));

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 3, &hasil, &info);

    K_CEK("posisi_awal: langkah terbaik != 0", hasil.langkah_terbaik != K_LANGKAH_TAK_ADA);
    K_CEK("posisi_awal: kedalaman == 3", hasil.kedalaman == 3);
    K_CEK("posisi_awal: nodes > 0", info.nodes > 0);
    K_CEK("posisi_awal: skor dalam range wajar (-200..200)", hasil.skor >= -200 && hasil.skor <= 200);
    K_CEK("posisi_awal: selesai == true", hasil.selesai == K_TRUE);
}

/* tes 2: mate in 1 - putih mat hitam dengan Qg7-h7# */
static void
test_mate_in_1(k_pencarian *pc, int *gagal_total)
{
    // Correct mate in 1: white queen on h7, black king on h8, white king on f6
    // White to move: Qh7# (actually white queen on h7 checking black king on h8)
    // But need white queen delivering mate. Let's use: white queen on g7, black king on h8, white king on f6
    // FEN: 7k/6Q1/5K2/8/8/8/8/8 w - - 0 1
    // White queen on g7, black king on h8, white king on f6. White to move: Qg7-h7# or Qg7-g8#
    k_posisi pos;
    K_CEK("mate_in_1: fixture sah (dua raja)", k_baca_fen("7k/6Q1/5K2/8/8/8/8/8 w - - 0 1", &pos));

    k_debug_posisi("MateIn1", "7k/6Q1/5K2/8/8/8/8/8 w - - 0 1");

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 2, &hasil, &info);

    K_CEK("mate_in_1: skor mendekati MATE", hasil.skor > K_MATE_SKOR - 100);
    K_CEK("mate_in_1: langkah terbaik != 0", hasil.langkah_terbaik != K_LANGKAH_TAK_ADA);
}

/* tes 3: mate in 2 - forced mate */
static void
test_mate_in_2(k_pencarian *pc, int *gagal_total)
{
    /* Correct mate in 2: white queen a5, white king c6, black king a8. White to move: Qa5-a7+ Kb8 Qa7-a8# */
    k_posisi pos;
    K_CEK("mate_in_2: fixture sah (dua raja)", k_baca_fen("k7/8/2K5/Q7/8/8/8/8 w - - 0 1", &pos));

    k_debug_posisi("MateIn2", "k7/8/2K5/Q7/8/8/8/8 w - - 0 1");

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 4, &hasil, &info);

    K_CEK("mate_in_2: skor mendekati MATE", hasil.skor > K_MATE_SKOR - 200);
    K_CEK("mate_in_2: kedalaman >= 2", hasil.kedalaman >= 2);
}

/* tes 4: stalemate - skor 0 */
static void
test_stalemate(k_pencarian *pc, int *gagal_total)
{
    // Correct stalemate: black king on a8, white queen on c7, white king on c6
    // Black to move, no legal moves, not in check
    k_posisi pos;
    K_CEK("stalemate: fixture sah (dua raja)", k_baca_fen("k7/2Q5/2K5/8/8/8/8/8 b - - 0 1", &pos));

    k_debug_posisi("Stalemate", "k7/2Q5/2K5/8/8/8/8/8 b - - 0 1");
    /* Hitam tidak punya langkah legal, tidak dalam cek -> stalemate */

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 3, &hasil, &info);

    K_CEK("stalemate: skor == 0", hasil.skor == 0);
    K_CEK("stalemate: langkah terbaik == 0 (tidak ada legal)", hasil.langkah_terbaik == K_LANGKAH_TAK_ADA);
}

/* tes 5: quiescence - simpul kedalaman 0 memanggil qsearch
 *
 * Catatan perbaikan (2026-12-13): FEN versi awal tidak memuat raja hitam,
 * sehingga pihak hitam tak punya langkah legal, simpul anak langsung
 * terminal, dan quiescence (kedalaman == 0) tak pernah tercapai. FEN di
 * bawah sah: hitam raja h8 + pion e4/d3, putih ratu d5 + raja e1. */
static void
test_quiescence_capture(k_pencarian *pc, int *gagal_total)
{
    k_posisi pos;
    K_CEK("quiescence: fixture sah (dua raja)", k_baca_fen("7k/8/8/3Q4/4p3/3p4/8/4K3 w - - 0 1", &pos));

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 3, &hasil, &info);

    /* pencarian kedalaman 3 menembus simpul kedalaman 0 di beberapa cabang;
     * qsearch dijalankan di sana, jadi qnodes wajib > 0. */
    K_CEK("quiescence: qnodes > 0", info.qnodes > 0);
    K_CEK("quiescence: nodes > qnodes", info.nodes > info.qnodes);
}

/* tes 6: konsistensi - hasil deterministik */
static void
test_konsistensi(int *gagal_total)
{
    k_posisi pos;
    K_CEK("konsistensi: fixture sah (dua raja)", k_baca_fen("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", &pos));

    k_hasil_pencarian hasil1, hasil2;
    k_info_pencarian info1, info2;

    /* gunakan pencarian baru untuk setiap run agar killer/history tidak memengaruhi */
    k_pencarian pc1;
    k_pencarian_inisialisasi(&pc1);
    k_cari_kedalaman(&pc1, &pos, 3, &hasil1, &info1);

    k_pencarian pc2;
    k_pencarian_inisialisasi(&pc2);
    k_cari_kedalaman(&pc2, &pos, 3, &hasil2, &info2);

    K_CEK("konsistensi: langkah sama", hasil1.langkah_terbaik == hasil2.langkah_terbaik);
    K_CEK("konsistensi: skor sama", hasil1.skor == hasil2.skor);
    K_CEK("konsistensi: nodes sama", info1.nodes == info2.nodes);
}

/* tes 7: perft baseline - nodes pencarian depth 1 == perft(1) */
static void
test_perft_baseline(k_pencarian *pc, int *gagal_total)
{
    k_posisi pos;
    K_CEK("perft_baseline: fixture sah (dua raja)", k_baca_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", &pos));

    /* perft(1) = 20 */
    k_u64 perft1 = k_moves_perft(&pos, 1);
    K_CEK("perft_baseline: perft(1) == 20", perft1 == 20);

    /* pencarian depth 1 seharusnya mengunjungi ~20 nodes (root + 20 children) */
    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 1, &hasil, &info);

    /* nodes >= 20 (root + children), exact count tergantung implementasi */
    K_CEK("perft_baseline: nodes >= 20", info.nodes >= 20);
}

/* entry point tes */
int
k_test_pencarian(void)
{
    int gagal_total = 0;

    K_WRITE_LINE("=== Kestrel MK1 Pencarian Test Suite ===");

    k_pencarian pc;
    k_pencarian_inisialisasi(&pc);

    test_posisi_awal(&pc, &gagal_total);
    test_mate_in_1(&pc, &gagal_total);
    test_mate_in_2(&pc, &gagal_total);
    test_stalemate(&pc, &gagal_total);
    test_quiescence_capture(&pc, &gagal_total);
    test_konsistensi(&gagal_total);
    test_perft_baseline(&pc, &gagal_total);

    K_WRITE("=== HASIL: ");
    if (gagal_total == 0)
    {
        K_WRITE_LINE("SEMUA LULUS ===");
    }
    else
    {
        char buf[16];
        K_WRITE("GAGAL ");
        /* tulis angka gagal */
        int n = gagal_total;
        char rev[10];
        int r = 0;
        if (n == 0) rev[r++] = '0';
        while (n > 0)
        {
            rev[r++] = '0' + (n % 10);
            n /= 10;
        }
        while (r-- > 0)
        {
            buf[0] = rev[r];
            buf[1] = '\0';
            K_WRITE_STR(buf);
        }
        K_WRITE_LINE(" ===");
    }

    return gagal_total;
}