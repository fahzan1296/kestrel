/* Kestrel MK1 — kasus uji movegen: perft acuan + skenario pin/cek/ep.
 *
 * Angka perft acuan dihitung lewat mesin catur independen (python-chess 1.11)
 * pada pembuatan berkas ini, bukan dari kode Kestrel — cocok berarti
 * generator + make/unmake + penyaringan pin/cek bersama-sama benar.
 * Skenario kecil menutup kasus yang tak terlihat perft posisi awal:
 * pion terpin, raja diserang, castling dua sisi.
 */
#include "core/inti/basic.h"             /* k_u16/k_u64/k_u32, K_TRUE/K_FALSE */
#include "core/inti/types.h"             /* K_ARRAY_LEN */
#include "core/posisi/papan/papan.h"     /* k_posisi, k_fen_baca */
#include "core/posisi/langkah/langkah.h" /* k_langkah_teks */
#include "core/posisi/movegen/movegen.h"
#include "devices/channel.h" /* k_write_str, K_WRITE, K_WRITE_LINE */

/* penanda kegagalan assertion: satu counter bersama, cetak saat gagal. */
static k_u32 k_gagal = 0;

#define K_CEK(ket, eks)                                        \
    do                                                         \
    {                                                          \
        if (!(eks))                                            \
        {                                                      \
                       K_WRITE("  GAGAL: ");                     \
            K_WRITE_LINE(ket);                                 \
            k_gagal++;                                         \
        }                                                      \
    } while (0)

/* tulis teks + byte baru (nama variabel bukan literal: K_WRITE memakai
 * sizeof, yang pada pointer hanya mengukur panjang alamat). */
static void
k_tulis_baris(const char *teks)
{
    k_write_str(teks);
    k_write("\n", 1);
}

/* satu baris acuan perft: posisi, kedalaman, jumlah simpul yang diharap. */
typedef struct
{
    const char *nama;
    const char *fen;
    k_u32 kedalaman;
    k_u64 simpul;
} k_acuan;

/* posisi acuan baku komunitas catur. */
static const char k_fen_awal[] =
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
static const char k_fen_kiwipete[] =
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1";
static const char k_fen_notation[] =
    "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1";

static const k_acuan k_daftar_perft[] = {
    {"awal d1", k_fen_awal, 1, 20},
    {"awal d2", k_fen_awal, 2, 400},
    {"awal d3", k_fen_awal, 3, 8902},
    {"awal d4", k_fen_awal, 4, 197281},
    {"awal d5", k_fen_awal, 5, 4865609},
    {"kiwipete d1", k_fen_kiwipete, 1, 48},
    {"kiwipete d2", k_fen_kiwipete, 2, 2039},
    {"kiwipete d3", k_fen_kiwipete, 3, 97862},
    {"kiwipete d4", k_fen_kiwipete, 4, 4085603},
    {"notation d1", k_fen_notation, 1, 14},
    {"notation d2", k_fen_notation, 2, 191},
    {"notation d3", k_fen_notation, 3, 2812},
    {"notation d4", k_fen_notation, 4, 43238},
};

/* posisi kecil: jumlah langkah legal vs pseudo-legal yang diharap. */
typedef struct
{
    const char *nama;
    const char *fen;
    k_u16 legal;
    k_u16 pseudo;
} k_skenario;

static const k_skenario k_daftar_skenario[] = {
    /* biasa: 20 langkah awal, tak ada pin/cek. */
    {"awal", k_fen_awal, 20, 20},
    /* castling dua sisi tersedia: 26 legal (termasuk O-O dan O-O-O). */
    {"rok dua sisi", "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1", 26, 26},
    /* gajah e4 terpin benteng hitam e7: hanya raja yang boleh jalan,
     * pseudo-legal tetap menawarkan seluruh gerak gajah (18 > 5). */
    {"gajah terpin", "4k3/4r3/8/8/4B3/8/8/4K3 w - - 0 1", 5, 18},
    /* raja sedang dicek benteng e7: harus keluar dari serangan. */
    {"raja dicek", "4k3/4r3/8/8/8/8/8/4K3 w - - 0 1", 4, 5},
    /* raja + benteng tepi: 15 legal termasuk O-O. */
    {"rok sederhana", "4k3/8/8/8/8/8/8/4K2R w K - 0 1", 15, 15},
    /* en-passant benar-benar bisa ditangkap: 6 legal. */
    {"ep bisa tangkap", "4k3/8/8/8/3pP3/8/8/4K3 w - e3 0 1", 6, 6},
};

/* muat FEN; gagal baca memecah assertion di pemakai. */
static void
k_muat(k_posisi *pos, const char *fen)
{
    if (!k_fen_baca(pos, fen))
    {
        K_WRITE("  GAGAL: FEN tak terbaca: ");
        k_tulis_baris(fen);
        k_gagal++;
    }
}

int
k_test_movegen(void)
{
    k_posisi pos;
    k_daftar_langkah daftar;
    k_u16 pseudo;
    k_usize i;

    /* --- perft: cocokkan jumlah simpul dengan acuan independen --- */
    for (i = 0; i < K_ARRAY_LEN(k_daftar_perft); i++)
    {
        const k_acuan *a = &k_daftar_perft[i];
        k_u64 simpul;

        k_muat(&pos, a->fen);
        simpul = k_moves_perft(&pos, a->kedalaman);

        if (simpul != a->simpul)
        {
            K_WRITE("  GAGAL: perft ");
            k_write_str(a->nama);
            k_write(" = ", 3);
            k_write_hex64(simpul, K_FALSE);
            k_write(" (acuan ", 8);
            k_write_hex64(a->simpul, K_FALSE);
            K_WRITE_LINE(")");
            k_gagal++;
        }
    }

    /* --- skenario kecil: jumlah legal vs pseudo-legal --- */
    for (i = 0; i < K_ARRAY_LEN(k_daftar_skenario); i++)
    {
        const k_skenario *s = &k_daftar_skenario[i];
        k_u16 legal;

        k_muat(&pos, s->fen);

        k_moves_pseudo(&pos, &daftar);
        pseudo = daftar.jumlah;

        legal = k_moves_sah(&pos, &daftar);

        if (legal != s->legal)
        {
            K_WRITE("  GAGAL: legal ");
            k_write_str(s->nama);
            k_write(" = ", 3);
            k_write_u32((k_u32)legal, K_FALSE);
            k_write(" (acuan ", 8);
            k_write_u32((k_u32)s->legal, K_FALSE);
            K_WRITE_LINE(")");
            k_gagal++;
        }

        if (pseudo != s->pseudo)
        {
            K_WRITE("  GAGAL: pseudo ");
            k_write_str(s->nama);
            k_write(" = ", 3);
            k_write_u32((k_u32)pseudo, K_FALSE);
            k_write(" (acuan ", 8);
            k_write_u32((k_u32)s->pseudo, K_FALSE);
            K_WRITE_LINE(")");
            k_gagal++;
        }
    }

    /* --- deteksi cek: raja diserang oleh ratu/ratu hitam di file/baris --- */
    struct { const char *nama; const char *fen; kbool dicek; } skenario_dicek[] = {
        {"aman_awal", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", K_FALSE},
        {"hitam_diskak", "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 0 1", K_TRUE},
        {"dalam_cek_evasi", "rnbqkbnr/ppp1pppp/8/3p4/6P1/2N5/PPPPPP1P/R1BQKBNR b KQkq - 0 1", K_FALSE},
    };

    for (i = 0; i < K_ARRAY_LEN(skenario_dicek); i++)
    {
        kbool hasil;

        k_muat(&pos, skenario_dicek[i].fen);
        hasil = k_posisi_dicek(&pos);

        if (hasil != skenario_dicek[i].dicek)
        {
            K_WRITE("  GAGAL: dicek ");
            k_write_str(skenario_dicek[i].nama);
            K_WRITE_LINE(hasil ? " (true, seharusnya false)" : " (false, seharusnya true)");
            k_gagal++;
        }
    }

    return (int)k_gagal;
}