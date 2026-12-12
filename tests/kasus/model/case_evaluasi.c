/* Kestrel MK1 — kasus uji evaluasi: PeSTO material+PSQT, properti, nilai
 * acuan.
 *
 * Nilai acuan dihitung tangan dari tabel acuan (material + PSQT pada kotak
 * terkait, ditaper fase) lalu ditulis sebagai literal — tabel yang berubah
 * tanpa disengaja akan memecahkan tes ini.
 *
 * Catatan: evaluator memakai tabel putih; bidak hitam dibalik baris kotak
 * (kotak ^ 56) sebelum indeks, jadi kesetaraan skor putih = skor hitam
 * tergantung simetri tabel, bukan properti yang diuji di sini.
 */
#include "core/inti/basic.h"           /* kbool, K_TRUE/K_FALSE */
#include "core/koordinat/kotak.h"      /* K_KOTAK_JUMLAH */
#include "core/posisi/papan/papan.h"   /* k_posisi, FEN */
#include "core/evaluasi/nilai.h"       /* k_evaluasi_putih, k_evaluasi_giliran */
#include "devices/channel.h"           /* K_WRITE, K_WRITE_LINE */

#define K_CEK(ket, eks)                                                  \
    do                                                                   \
    {                                                                    \
        if (!(eks))                                                      \
        {                                                                \
            K_WRITE("  GAGAL: ");                                        \
            K_WRITE_LINE(ket);                                           \
            gagal_total++;                                               \
        }                                                                \
    } while (0)

#define K_FEN_AWAL \
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

/* baca FEN; posisi isi penuh, false hanya untuk FEN tak sah (log uji). */
static kbool
k_baca(const char *fen, k_posisi *pos)
{
    return k_fen_baca(pos, fen);
}

int
k_test_evaluasi(void)
{
    k_u32 gagal_total = 0;
    k_posisi pos;
    k_i64 skor_putih;
    k_i64 skor_giliran;

    /* 1. posisi awal penuh simetris: material dan PSQT pasar, fasa penuh. */
    if (!k_baca(K_FEN_AWAL, &pos))
    {
        K_WRITE("  GAGAL baca awal\n");
        gagal_total++;
    }

    K_CEK("awal: nilai putih bukan 0", k_evaluasi_putih(&pos) == 0);

    pos.giliran = 1;
    K_CEK("awal: nilai giliran bukan 0", k_evaluasi_giliran(&pos) == 0);

    /* 2. raja vs raja simetris (e1/e8 membalik ke kotak sama): 0, fasa 0. */
    if (!k_baca("4k3/8/8/8/8/8/8/4K3 w - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca raja\n");
        gagal_total++;
    }

    K_CEK("raja simetris: bukan 0", k_evaluasi_putih(&pos) == 0);

    /* 3. ratu putih a8, raja hitam e7, raja putih e1:
     *    mg = (1025-28) + 8 - (-43) = 1048
     *    eg = (936-9) - 28 - 14 = 885; fasa 4
     *    -> (1048*4 + 885*20)/24 = 912. */
    if (!k_baca("Q7/4k3/8/8/8/8/8/4K3 w - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca ratu\n");
        gagal_total++;
    }

    K_CEK("ratu a8: skor != 912", k_evaluasi_putih(&pos) == 912);

    /* 4. benteng putih h1, raja hitam e8, raja putih e1:
     *    mg = (477-26) + 8 - 8 = 451
     *    eg = (520-28) - 28 - (-28) = 492; fasa 2
     *    -> (451*2 + 492*22)/24 = 488. */
    if (!k_baca("4k3/8/8/8/8/8/8/4K2R w - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca benteng\n");
        gagal_total++;
    }

    K_CEK("benteng h1: skor != 488", k_evaluasi_putih(&pos) == 488);

    /* 5. pion putih e2, raja hitam e8, raja putih e1:
     *    mg = (82-15) + 8 - 8 = 67
     *    eg = 107 - 28 - (-28) = 107; fasa 0 -> 107. */
    if (!k_baca("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca pion\n");
        gagal_total++;
    }

    K_CEK("pion e2: skor != 107", k_evaluasi_putih(&pos) == 107);

    /* 6. kuda hitam a8 (dibalik ke a1), raja hitam e7, raja putih e1:
     *    mg = 8 - (232 - 43) = -181
     *    eg = -28 - 266 = -294; fasa 1
     *    -> (-181*1 + -294*23)/24 = -289. */
    if (!k_baca("n7/4k3/8/8/8/8/8/4K3 w - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca kuda\n");
        gagal_total++;
    }

    K_CEK("kuda hitam a8: skor != -289", k_evaluasi_putih(&pos) == -289);

    /* 7. tempo: skor papan tak berubah oleh giliran; arah giliran negasi. */
    if (!k_baca("Q7/4k3/8/8/8/8/8/4K3 w - - 0 1", &pos)
        || !k_baca("Q7/4k3/8/8/8/8/8/4K3 b - - 0 1", &pos))
    {
        K_WRITE("  GAGAL baca tempo\n");
        gagal_total++;
    }

    skor_putih = k_evaluasi_putih(&pos);
    skor_giliran = k_evaluasi_giliran(&pos);

    k_baca("Q7/4k3/8/8/8/8/8/4K3 w - - 0 1", &pos);

    K_CEK("tempo: skor papan berubah", k_evaluasi_putih(&pos) == skor_putih);
    K_CEK("tempo: skor giliran terbalik", k_evaluasi_giliran(&pos) == -skor_giliran);

    return (int)gagal_total; /* 0 = lulus, sesuai kontrak registry */
}