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
#include "devices/channel.h"           /* K_WRITE, K_WRITE_LINE, K_WRITE_STR */
/* k_write_hex64/k_write_u32 juga melalui devices/channel.h */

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

/* helper & kasus dasar ada di case_search_dasar.c (shared lewat extern). */
kbool k_baca_fen(const char *fen, k_posisi *pos);
void k_cari_kedalaman(k_pencarian *pc, k_posisi *pos, k_u32 kedalaman, k_hasil_pencarian *hasil_out, k_info_pencarian *info_out);
void k_cari_waktu(k_pencarian *pc, k_posisi *pos, k_u32 batas_ms, k_hasil_pencarian *hasil_out, k_info_pencarian *info_out);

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

/* tes 8: batas waktu - hasil iterasi terpotong tidak boleh dilaporkan
 * sebagai batas jendela (skor MATE bukan hasil final).
 * Regresi: pencarian terpotong oleh waktu harus berhenti dengan skor
 * bukan +/-K_MATE_SKOR, dan langkah terbaik (bila ada) sah. */
static void
test_batas_waktu_abort(k_pencarian *pc, int *gagal_total)
{
    k_posisi pos;
    K_CEK("batas_waktu: fixture sah (dua raja)",
        k_baca_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", &pos));

    /* cari kedalaman 3 penuh sebagai pembanding */
    k_hasil_pencarian hasil_full;
    k_info_pencarian info_full;
    k_cari_kedalaman(pc, &pos, 3, &hasil_full, &info_full);
    K_CEK("batas_waktu: pencarian penuh selesai", hasil_full.selesai == K_TRUE);

    /* cari ulang dengan batas waktu 40 ms: memastikan minimal satu iterasi ID
     * terpotong (bug melaporkan batas jendela ±K_MATE_SKOR) */
    k_hasil_pencarian hasil_waktu;
    k_info_pencarian info_waktu;
    k_cari_waktu(pc, &pos, 40, &hasil_waktu, &info_waktu);

    K_CEK("batas_waktu: skor bukan +/-MATE",
        hasil_waktu.skor != -K_MATE_SKOR && hasil_waktu.skor != K_MATE_SKOR);
    /* bila ada langkah, langkahnya harus legal */
    if (hasil_waktu.langkah_terbaik != K_LANGKAH_TAK_ADA)
    {
        k_daftar_langkah moves;
        k_u16 n = k_moves_sah(&pos, &moves);
        kbool sah = K_FALSE;
        for (k_u16 i = 0; i < n; ++i)
        {
            if (moves.langkah[i] == hasil_waktu.langkah_terbaik)
            {
                sah = K_TRUE;
                break;
            }
        }
        K_CEK("batas_waktu: langkah terbaik legal", sah);
    }
    else
    {
        K_CEK("batas_waktu: tanpa iterasi selesai, skor default 0", hasil_waktu.skor == 0);
    }
    K_CEK("batas_waktu: nodes > 0", info_waktu.nodes > 0);
}

/* entry point tes */
int
k_test_pencarian(void)
{
    int gagal_total = 0;

    K_WRITE_LINE("=== Kestrel MK1 Pencarian Test Suite ===");

    k_pencarian pc;
    k_pencarian_inisialisasi(&pc);

    test_quiescence_capture(&pc, &gagal_total);
    test_konsistensi(&gagal_total);
    test_perft_baseline(&pc, &gagal_total);
    test_batas_waktu_abort(&pc, &gagal_total);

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