/* Kestrel MK1 — kasus uji pencarian dasar: posisi awal, mate, stalemate.
 *
 * Berbagi helper (k_baca_fen, k_cari_kedalaman, k_cari_waktu) dengan
 * case_search.c melalui deklarasi extern; nama tsb tanpa static.
 *
 * Verifikasi:
 * 1. Posisi awal: skor simetris (sekitar 0 cp), langkah legal terpilih.
 * 2. Mate in 1: menemukan mat langsung.
 * 3. Mate in 2: menemukan mat paksa dalam 2 ply.
 * 4. Stalemate: skor 0, tidak crash.
 */
#include "core/inti/basic.h"              /* kbool, K_TRUE/K_FALSE */
#include "core/posisi/papan/papan.h"      /* k_posisi, FEN */
#include "core/pencarian/pencarian.h"     /* k_pencarian, k_batas_pencarian */
#include "core/posisi/movegen/movegen.h"  /* k_moves_sah */
#include "core/posisi/langkah/langkah.h" /* k_langkah_teks */
#include "devices/channel.h"              /* K_WRITE, K_WRITE_LINE */

#define K_CEK(ket, eks)                                                  \
    do                                                                   \
    {                                                                    \
        if (!(eks))                                                      \
        {                                                                \
            K_WRITE("  GAGAL: ");                                        \
            K_WRITE_LINE(ket);                                           \
            (*gagal_total)++;                                            \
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
kbool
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

/* jalankan pencarian dengan batas kedalaman saja (tanpa waktu/node). */
void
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

/* jalankan pencarian dengan batas waktu keras (kedalaman tak dibatasi). */
void
k_cari_waktu(k_pencarian *pc, k_posisi *pos, k_u32 batas_ms, k_hasil_pencarian *hasil_out, k_info_pencarian *info_out)
{
    k_batas_pencarian batas = {0};
    batas.kedalaman_maks = 0;
    batas.waktu_ms = batas_ms;
    batas.waktu_soft_ms = 0;
    batas.nodes_maks = 0;

    k_pencarian_mulai(pc, pos, &batas);

    *hasil_out = pc->hasil;
    *info_out = pc->info;
}

/* cetak label, FEN kembali, dan daftar langkah legal untuk posisi. */
void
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
    if (n_moves == 0)
    {
        K_WRITE_LINE("0");
    }
    else
    {
        while (n_moves > 0)
        {
            rev[r++] = '0' + (n_moves % 10);
            n_moves /= 10;
        }
        while (r-- > 0)
        {
            num_buf[0] = rev[r];
            num_buf[1] = '\0';
            K_WRITE_STR(num_buf);
        }
        K_WRITE_LINE("");
    }
    char mv_buf[6];
    for (int i = 0; i < moves.jumlah; i++)
    {
        k_langkah_teks(moves.langkah[i], mv_buf);
        K_WRITE_STR(mv_buf);
        K_WRITE(" ");
    }
    K_WRITE_LINE("");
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
    /* ratu putih g7, raja hitam h8, raja putih f6: Qh7# atau Qg8#. */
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
    k_posisi pos;
    K_CEK("mate_in_2: fixture sah (dua raja)", k_baca_fen("k7/8/2K5/Q7/8/8/8/8 w - - 0 1", &pos));
    k_debug_posisi("MateIn2", "k7/8/2K5/Q7/8/8/8/8 w - - 0 1");

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 4, &hasil, &info);

    K_CEK("mate_in_2: skor mendekati MATE", hasil.skor > K_MATE_SKOR - 200);
    K_CEK("mate_in_2: kedalaman >= 2", hasil.kedalaman >= 2);
    K_CEK("mate_in_2: langkah terbaik != 0", hasil.langkah_terbaik != K_LANGKAH_TAK_ADA);
}

/* tes 4: stalemate - skor 0 */
static void
test_stalemate(k_pencarian *pc, int *gagal_total)
{
    k_posisi pos;
    K_CEK("stalemate: fixture sah (dua raja)",
        k_baca_fen("k7/2Q5/2K5/8/8/8/8/8 b - - 0 1", &pos));
    k_debug_posisi("Stalemate", "k7/2Q5/2K5/8/8/8/8/8 b - - 0 1");

    k_hasil_pencarian hasil;
    k_info_pencarian info;
    k_cari_kedalaman(pc, &pos, 2, &hasil, &info);

    K_CEK("stalemate: skor == 0", hasil.skor == 0);
    K_CEK("stalemate: langkah terbaik == 0 (tidak ada legal)", hasil.langkah_terbaik == K_LANGKAH_TAK_ADA);
}

/* entry point kasus */
int
k_test_pencarian_dasar(void)
{
    int gagal_total = 0;

    K_WRITE_LINE("=== Kestrel MK1 Pencarian Dasar Test Suite ===");

    k_pencarian pc;
    k_pencarian_inisialisasi(&pc);

    test_posisi_awal(&pc, &gagal_total);
    test_mate_in_1(&pc, &gagal_total);
    test_mate_in_2(&pc, &gagal_total);
    test_stalemate(&pc, &gagal_total);

    K_WRITE("=== HASIL: ");
    if (gagal_total == 0)
    {
        K_WRITE_LINE("SEMUA LULUS ===");
    }
    else
    {
        K_WRITE_LINE("GAGAL ===");
    }

    return gagal_total;
}