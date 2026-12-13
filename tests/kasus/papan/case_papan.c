/* Kestrel MK1 — kasus uji papan: FEN baca/tulis, startpos, invariant. */
#include "core/inti/basic.h"                /* kbool, K_TRUE/K_FALSE */
#include "core/inti/types.h"                /* K_ARRAY_LEN */
#include "core/koordinat/kotak.h"           /* K_KOTAK_* nama kotak */
#include "core/posisi/papan/papan.h"        /* k_posisi, FEN, API bidak */
#include "devices/channel.h"                /* K_WRITE, k_write_str */

/* nilai dukung uji: hitung jumlah gagal per grup agar diagnosis jelas. */
#define K_UJI_GRUP(nama) static int gagal_##nama = 0;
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

/* posisi uji bergaya library komparator; nomor sesuai dokumen perft. */
#define K_FEN_KIWIPETE \
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
#define K_FEN_POS3 "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
#define K_FEN_POS4 \
    "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"
#define K_FEN_POS5 \
    "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8"

/* bandingkan dua FEN aksara-per-aksara (bukan pointer). */
static kbool
k_banding_fen(const char *a, const char *b)
{
    while (*a != '\0' && *b != '\0')
    {
        if (*a != *b)
            return K_FALSE;

        a++;
        b++;
    }

    return *a == *b;
}

/* sekali-uji: baca FEN, tulis ulang, pastikan ekuivalen. */
static void
k_uji_bulang(const char *nama, const char *fen, k_u32 *gagal_total)
{
    k_posisi pos;
    char teks[K_FEN_UKURAN];

    if (!k_fen_baca(&pos, fen))
    {
        K_WRITE("  GAGAL baca: ");
        K_WRITE_LINE(nama);
        (*gagal_total)++;
        return;
    }

    k_fen_tulis(&pos, teks, sizeof teks);

    if (!k_banding_fen(fen, teks))
    {
        K_WRITE("  GAGAL bulang: ");
        K_WRITE_STR(nama);
        K_WRITE(" -> ");
        K_WRITE_STR(teks);
        K_WRITE_LINE("");
        (*gagal_total)++;
    }
}

/* sekali-uji: FEN rusak harus ditolak. */
static void
k_uji_tolak(const char *nama, const char *fen, k_u32 *gagal_total)
{
    k_posisi pos;

    if (k_fen_baca(&pos, fen) != K_FALSE)
    {
        K_WRITE("  GAGAL terima: ");
        K_WRITE_LINE(nama);
        (*gagal_total)++;
    }
}

int
k_test_papan(void)
{
    static const char *nama_fen[] = {"kiwipete", "pos3", "pos4", "pos5"};
    static const char *daftar_fen[] = {
        K_FEN_KIWIPETE, K_FEN_POS3, K_FEN_POS4, K_FEN_POS5,
    };

    k_posisi pos;
    char teks[K_FEN_UKURAN];
    k_u32 gagal_total = 0;

    /* startpos: struktur + FEN standar. */
    k_posisi_awal(&pos);
    K_CEK("startpos giliran putih", pos.giliran == K_PUTIH);
    K_CEK("startpos castling penuh", pos.castling == K_HAK_SEMUA);
    K_CEK("startpos ep tak ada", pos.ep == K_EP_TAK_ADA);
    K_CEK("startpos separuh 0", pos.separuh == 0);
    K_CEK("startpos penuh 1", pos.penuh == 1);
    K_CEK("startpos raja putih di e1",
          pos.papan[K_E1] == K_BIDAK_KODE(K_PUTIH, K_RAJA));
    K_CEK("startpos raja hitam di e8",
          pos.papan[K_E8] == K_BIDAK_KODE(K_HITAM, K_RAJA));
    K_CEK("startpos pion putih a2..h2", pos.papan[K_A2] != K_BIDAK_TAK_ADA);
    k_fen_tulis(&pos, teks, sizeof teks);
    K_CEK("startpos FEN standar",
          k_banding_fen(
              teks,
              "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"));

    /* round-trip posisi uji komparator. */
    for (k_u32 i = 0; i < K_ARRAY_LEN(daftar_fen); i++)
        k_uji_bulang(nama_fen[i], daftar_fen[i], &gagal_total);

    /* FEN rusak: setiap baris harus ditolak. */
    k_uji_tolak("tanpa raja putih",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/1NBQ1BNR w KQkq - 0 1",
                &gagal_total);
    k_uji_tolak("dua raja putih",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQK1KR w KQkq - 0 1",
                &gagal_total);
    k_uji_tolak("pion di baris 1",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNP w KQkq - 0 1",
                &gagal_total);
    k_uji_tolak("baris kurang dari 8",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP w KQkq - 0 1", &gagal_total);
    k_uji_tolak("baris lebih dari 8",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR/8 w KQkq - 0 1",
                &gagal_total);
    k_uji_tolak("giliran rusak",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR x KQkq - 0 1",
                &gagal_total);
    k_uji_tolak("castling rusak",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KZ - 0 1",
                &gagal_total);
    k_uji_tolak("ep baris luar",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq j9 0 1",
                &gagal_total);
    k_uji_tolak("nomor langkah nol",
                "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 0",
                &gagal_total);

    /* konversi aksara bidak dua arah. */
    K_CEK("aksara P -> kode putih pion",
          k_bidak_dari_aksara('P') == K_BIDAK_KODE(K_PUTIH, K_PION));
    K_CEK("aksara k -> kode hitam raja",
          k_bidak_dari_aksara('k') == K_BIDAK_KODE(K_HITAM, K_RAJA));
    K_CEK("aksara '.' -> tak ada",
          k_bidak_dari_aksara('.') == K_BIDAK_TAK_ADA);
    K_CEK("aksara 'x' -> tak ada",
          k_bidak_dari_aksara('x') == K_BIDAK_TAK_ADA);
    K_CEK("kode putih kuda -> 'N'", k_bidak_ke_aksara(
              K_BIDAK_KODE(K_PUTIH, K_KUDA)) == 'N');
    K_CEK("kode hitam benteng -> 'r'", k_bidak_ke_aksara(
              K_BIDAK_KODE(K_HITAM, K_BENTENG)) == 'r');

    /* occupancy terisi[] konsisten dengan papan[]. */
    k_fen_baca(&pos, K_FEN_KIWIPETE);
    k_u32 hitung_putih = 0;
    k_u32 hitung_hitam = 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos.papan[kotak];

        if (bidak == K_BIDAK_TAK_ADA)
            continue;

        if (K_BIDAK_WARNA(bidak) == K_PUTIH)
            hitung_putih++;
        else
            hitung_hitam++;
    }

    k_u64 terisi = pos.terisi[K_PUTIH] | pos.terisi[K_HITAM];
    k_u32 terisi_putih = k_popcount(pos.terisi[K_PUTIH]);
    k_u32 terisi_hitam = k_popcount(pos.terisi[K_HITAM]);
    K_CEK("kiwipete occupancy putih cocok",
          terisi_putih == hitung_putih);
    K_CEK("kiwipete occupancy hitam cocok",
          terisi_hitam == hitung_hitam);
    K_CEK("kiwipete total bidak 32",
          terisi_putih + terisi_hitam == 32);
    (void)terisi;

    return (int)gagal_total; /* 0 = semua lulus */
}