/* Kestrel MK1 — kasus uji eksekusi: make/unmake, kunci Zobrist, ep, promo,
 * castling, serta deteksi serang. Tiap skenario satu langkah eksplisit
 * (jenis dict langsung) agar tidak bergantung pada penebak teks UCI. */
#include "core/inti/basic.h"             /* kbool, K_TRUE/K_FALSE, k_u* */
#include "core/inti/types.h"             /* K_ARRAY_LEN */
#include "core/koordinat/kotak.h"        /* K_E1...K_H8 */
#include "core/posisi/papan/papan.h"     /* k_posisi, FEN, kode bidak */
#include "core/posisi/langkah/langkah.h" /* k_langkah_*, jenis langkah */
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/zobrist/zobrist.h"
#include "devices/channel.h" /* k_write_str, K_WRITE, K_WRITE_LINE */

/* penanda kegagalan assertion: satu counter bersama, cetak saat gagal. */
static k_u32 k_gagal = 0;

#define K_CEK(ket, eks)                                        \
    do                                                         \
    {                                                          \
        if (!(eks))                                            \
        {                                                      \
            K_WRITE("  GAGAL: ");                              \
            K_WRITE_LINE(ket);                                 \
            k_gagal++;                                         \
        }                                                      \
    } while (0)

/* tulis teks + byte baru (nama skenario bukan literal: K_WRITE memakai
 * sizeof, yang pada pointer hanya mengukur panjang alamat). */
static void
k_tulis_baris(const char *teks)
{
    k_write_str(teks);
    k_write("\n", 1);
}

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

    return *a == '\0' && *b == '\0';
}

/* satu skenario: FEN awal, satu langkah eksplisit, FEN akhir yang diharap. */
typedef struct
{
    const char *nama;
    const char *awal;
    k_u32 dari;
    k_u32 ke;
    k_u8 jenis;
    const char *akhir;
} k_skenario;

/* posisi uji bergaya library komparator; nomor sesuai dokumen perft. */
static const k_skenario k_daftar[] = {
    {"pion dobel tanpa penangkap",
     "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
     K_E2, K_E4, K_LANGKAH_DOBEL,
     "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1"},
    {"pion dobel ep bisa ditangkap",
     "4k3/8/8/8/3p4/8/4PP2/4K3 w - - 0 1",
     K_E2, K_E4, K_LANGKAH_DOBEL,
     "4k3/8/8/8/3pP3/8/5P2/4K3 b - e3 0 1"},
    {"pion dobel tetangga non-pion",
     "4k3/8/8/8/3n4/8/4PP2/4K3 w - - 0 1",
     K_E2, K_E4, K_LANGKAH_DOBEL,
     "4k3/8/8/8/3nP3/8/5P2/4K3 b - - 0 1"},
    {"pion majuk clear ep",
     "4k3/8/8/8/3pP3/8/4PP2/4K3 b - e3 0 1",
     K_D4, K_D3, K_LANGKAH_BIASA,
     "4k3/8/8/8/4P3/3p4/4PP2/4K3 w - - 0 2"},
    {"hitam dobel naik penuh",
     "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1",
     K_E7, K_E5, K_LANGKAH_DOBEL,
     "rnbqkbnr/pppp1ppp/8/4p3/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 2"},
    {"hitam dobel ep bisa ditangkap",
     "4k3/4p3/8/8/3P4/8/8/4K3 b - - 0 1",
     K_E7, K_E5, K_LANGKAH_DOBEL,
     "4k3/8/8/4p3/3P4/8/8/4K3 w - - 0 2"},
    {"hitam dobel tetangga non-pion",
     "4k3/4p3/8/8/3N4/8/8/4K3 b - - 0 1",
     K_E7, K_E5, K_LANGKAH_DOBEL,
     "4k3/8/8/4p3/3N4/8/8/4K3 w - - 0 2"},
    {"putih O-O (raja)",
     "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
     K_E1, K_G1, K_LANGKAH_ROK_K,
     "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R4RK1 b kq - 1 1"},
    {"putih O-O-O (ratu)",
     "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
     K_E1, K_C1, K_LANGKAH_ROK_R,
     "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/2KR3R b kq - 1 1"},
    {"hitam O-O",
     "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R b KQkq - 0 1",
     K_E8, K_G8, K_LANGKAH_ROK_K,
     "r4rk1/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQ - 1 2"},
    {"promosi jadi ratu",
     "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 0 1",
     K_D7, K_C8, K_LANGKAH_PROMO_RATU,
     "rnQq1k1r/pp2bppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R b KQ - 0 1"},
    {"promosi jadi gajah (underpromo)",
     "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 0 1",
     K_D7, K_C8, K_LANGKAH_PROMO_GAJAH,
     "rnBq1k1r/pp2bppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R b KQ - 0 1"},
    {"en-passant putih",
     "4k3/8/8/Pp6/8/8/8/4K3 w - b6 0 1",
     K_A5, K_B6, K_LANGKAH_EP,
     "4k3/8/1P6/8/8/8/8/4K3 b - - 0 1"},
    {"en-passant hitam",
     "4k3/8/8/8/6Pp/8/8/4K3 b - g3 0 1",
     K_H4, K_G3, K_LANGKAH_EP,
     "4k3/8/8/8/8/6p1/8/4K3 w - - 0 2"},
    {"raja jalan: separuh++",
     "4k3/q7/8/8/8/8/8/4K3 w - - 9 9",
     K_E1, K_F1, K_LANGKAH_BIASA,
     "4k3/q7/8/8/8/8/8/5K2 b - - 10 9"},
    {"raja hitam jalan: separuh++",
     "4k3/8/8/7q/8/8/8/4K3 b - - 4 5",
     K_E8, K_E7, K_LANGKAH_BIASA,
     "8/4k3/8/7q/8/8/8/4K3 w - - 5 6"},
    {"benteng tangkap: separuh=0",
     "4k3/8/8/8/3q4/8/8/3RK3 w - - 9 9",
     K_D1, K_D4, K_LANGKAH_BIASA,
     "4k3/8/8/8/3R4/8/8/4K3 b - - 0 9"},
    {"benteng h1 tertangkap: hak hilang",
     "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",
     K_H8, K_H1, K_LANGKAH_BIASA,
     "r3k3/8/8/8/8/8/8/R3K2r w Qq - 0 2"},
    {"raja jalan f1: hak rok terpakai",
     "4k2r/8/8/8/8/8/8/R3K2R w KQ - 0 1",
     K_E1, K_F1, K_LANGKAH_BIASA,
     "4k2r/8/8/8/8/8/8/R4K1R b - - 1 1"},
};

/* jalankan satu skenario: make urut, cocokkan FEN akhir. */
static void
k_uji_make(const k_skenario *s)
{
    k_posisi pos;
    k_undo undo;
    char teks[K_FEN_UKURAN];

    if (!k_fen_baca(&pos, s->awal))
    {
        K_WRITE("  GAGAL baca: ");
        k_tulis_baris(s->nama);
        k_gagal++;
        return;
    }

    /* make perlu undo nyata: parameter ketiga pointer struct k_undo. */
    k_eksekusi_make(&pos, k_langkah_buat(s->dari, s->ke, s->jenis), &undo);
    k_fen_tulis(&pos, teks, sizeof teks);

    if (!k_banding_fen(s->akhir, teks))
    {
        K_WRITE("  GAGAL make: ");
        k_tulis_baris(s->nama);
        K_WRITE("    dapat : ");
        k_tulis_baris(teks);
        K_WRITE("    harap : ");
        k_tulis_baris(s->akhir);
        k_gagal++;
    }
}

/* ulang tiap skenario: make lalu unmake, semua state harus kembali ke FEN
 * awal dan kunci identik. */
static void
k_uji_bulang(const k_skenario *s)
{
    k_posisi pos;
    char asal[K_FEN_UKURAN];
    char teks[K_FEN_UKURAN];
    k_u16 langkah;
    k_undo undo;
    k_u64 kunci_awal;

    if (!k_fen_baca(&pos, s->awal))
    {
        K_WRITE("  GAGAL baca: ");
        k_tulis_baris(s->nama);
        k_gagal++;
        return;
    }

    kunci_awal = pos.kunci;
    k_fen_tulis(&pos, asal, sizeof asal);
    langkah = k_langkah_buat(s->dari, s->ke, s->jenis);

    k_eksekusi_make(&pos, langkah, &undo);
    k_eksekusi_unmake(&pos, langkah, &undo);
    k_fen_tulis(&pos, teks, sizeof teks);

    if (!k_banding_fen(asal, teks))
    {
        K_WRITE("  GAGAL bulang: ");
        k_tulis_baris(s->nama);
        K_WRITE("    dapat : ");
        k_tulis_baris(teks);
        k_gagal++;
    }

    if (pos.kunci != kunci_awal)
    {
        K_WRITE("  GAGAL kunci bulang: ");
        k_tulis_baris(s->nama);
        k_gagal++;
    }
}

/* kunci inkremental harus sama dengan kunci penuh yang dihitung ulang dari
 * posisi HASIL (inkremental diuji terhadap hitungan penuh setelah make). */
static void
k_uji_kunci_full(const k_skenario *s)
{
    k_posisi pos;
    k_undo undo;
    k_u64 inkremental;

    if (!k_fen_baca(&pos, s->awal))
    {
        K_WRITE("  GAGAL baca: ");
        k_tulis_baris(s->nama);
        k_gagal++;
        return;
    }

    k_eksekusi_make(&pos, k_langkah_buat(s->dari, s->ke, s->jenis), &undo);
    inkremental = pos.kunci;

    if (k_zobrist_kunci(&pos) != inkremental)
    {
        K_WRITE("  GAGAL kunci full: ");
        k_tulis_baris(s->nama);
        k_gagal++;
    }
}

/* null move: hanya berganti giliran + hapus ep; kunci & state pulih
     * utuh setelah unmake — syarat null-move pruning aman. */
static void
k_uji_null(void)
{
    k_posisi pos;
    k_undo undo;
    k_u64 kunci_awal;

    k_fen_baca(&pos, "rnbqkbnr/pppppppp/8/8/4p3/8/PPPPPPPP/RNBQKBNR b KQkq e3 0 1");

    K_CEK("null: giliran berubah", pos.giliran == K_HITAM);
    kunci_awal = pos.kunci;
    k_eksekusi_null(&pos, &undo);
    K_CEK("null: giliran putih setelah null", pos.giliran == K_PUTIH);
    K_CEK("null: ep dibuang", pos.ep == K_EP_TAK_ADA);
    K_CEK("null: separuh maju", pos.separuh == 1);
    K_CEK("null: kunci berubah", pos.kunci != kunci_awal);
    K_CEK("null: kunci valid vs zobrist", k_zobrist_kunci(&pos) == pos.kunci);

    k_eksekusi_unmake(&pos, K_LANGKAH_TAK_ADA, &undo);
    K_CEK("null: pulih kunci", pos.kunci == kunci_awal);
    K_CEK("null: pulih giliran", pos.giliran == K_HITAM);
    K_CEK("null: pulih ep", pos.ep == (k_i8)K_E3);
    K_CEK("null: pulih separuh", pos.separuh == 0);
}

/* deteksi serang: kotak biasa + slider dengan pemblok. */
static void
k_uji_disorang(void)
{
    k_posisi pos;

    /* kiwipete: e1 aman, f3 aman (kuda hitam f6 hanya memblok diagonal
     * gajah g7, bukan penyerang f3), d5 diserang (kuda b6 + pion e6). */
    k_fen_baca(&pos, "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1");
    K_CEK("kiwipete e1 aman", !k_eksekusi_disorang(&pos, K_E1));
    K_CEK("kiwipete f3 aman", !k_eksekusi_disorang(&pos, K_F3));
    K_CEK("kiwipete d5 diserang", k_eksekusi_disorang(&pos, K_D5));

    /* benteng hitam di e7 menyerang e1 melalui file kosong. */
    k_fen_baca(&pos, "4k3/4r3/8/8/8/8/8/4K3 w - - 0 1");
    K_CEK("e7-e1 serang raja", k_eksekusi_disorang(&pos, K_E1));
    K_CEK("d1 tak diserang", !k_eksekusi_disorang(&pos, K_D1));

    /* pemblok memutus serangan: pion putih e3 menghentikan benteng e7. */
    k_fen_baca(&pos, "4k3/4r3/8/8/8/4P3/8/4K3 w - - 0 1");
    K_CEK("pion e3 blok e-file", !k_eksekusi_disorang(&pos, K_E1));
}

int
k_test_eksekusi(void)
{
    for (k_u32 i = 0; i < K_ARRAY_LEN(k_daftar); i++)
    {
        k_uji_make(&k_daftar[i]);
        k_uji_bulang(&k_daftar[i]);
        k_uji_kunci_full(&k_daftar[i]);
    }

    k_uji_disorang();
    k_uji_null();

    return (int)k_gagal;
}