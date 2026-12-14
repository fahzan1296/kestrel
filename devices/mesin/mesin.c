/* Kestrel MK1 — titik masuk mesin host (binari terpisah dari runner uji).
 *
 * Sub-perintah dipilih dari argv:
 *   kestrel versi                                      identifikasi build
 *   kestrel eval "<fen>"                               evaluasi statis (cp)
 *   kestrel selfplay <file> <n_permainan> <kedalaman> [benih] <ply_acak>  tulis dataset latih
 *   kestrel cari "<fen>" <kedalaman>                    skor + langkah terbaik
 *
 * Mesin dibangun tanpa libc: seluruh keluar lewat devices/channel.h dan
 * seluruh berkas lewat syscall (devices/host/system.h).
 */
#include "core/inti/basic.h"                /* k_streq, kbool, k_usize */
#include "core/inti/types.h"                /* k_u32, k_u64, K_ARRAY_LEN */
#include "core/dukungan/format.h"           /* k_fmt_hex64 */
#include "core/dukungan/random.h"           /* k_random_seed/next (pembukaan) */
#include "core/posisi/papan/papan.h"        /* k_posisi, k_fen_baca, k_posisi_awal */
#include "core/evaluasi/nilai.h"            /* k_evaluasi_putih */
#include "core/pencarian/pencarian.h"       /* k_pencarian, k_batas_pencarian */
#include "core/selfplay/selfplay.h"         /* k_selfplay_* */
#include "core/dataset/dataset.h"          /* k_dataset */
#include "devices/channel.h"               /* k_write*, K_WRITE* */

/* identitas build: satu tempat, dipakai sub-perintah "versi". */
#define KESTREL_NAMA "Kestrel MK1"

/* pembukaan bervariasi: dataset menerima posisi yang sudah bergerak agar
 * distribusi fitur latih tidak hanya satu baris awal. Daftar kecil & tetap. */
static const char *const k_pembukaan[] = {
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 4",
    "rnbqkb1r/pp1ppppp/5n2/2p5/4P3/2N5/PPPP1PPP/R1BQKBNR w KQkq - 2 4",
    "r3k2r/p1ppqpb1/bn2pnp1/2pPN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
};

/* angka desimal non-negatif 64 bit dari teks; 0 bila teks kosong atau bukan
 * angka murni (dipakai untuk benih: kelipatan rentang pembukaan). */
static k_u64
k_num_u64_dari_teks(const char *teks)
{
    if (teks == (const char *)0 || *teks == '\0')
        return 0;

    k_u64 nilai = 0;  /* akumulator */
    k_u64 digit = 0;  /* batas digit: cegah overflow sebelum terjadi */

    while (*teks >= '0' && *teks <= '9')
    {
        nilai = nilai * 10 + (k_u64)(*teks - '0');
        teks++;

        if (++digit > 19) /* > 19 digit sudah di luar kebutuhan mesin */
            return 0;
    }

    return *teks == '\0' ? nilai : 0; /* sisa karakter = bukan angka bersih */
}

/* angka desimal non-negatif dari teks; 0 bila bukan angka murni (gen-1:
 * cukup untuk berargumen, bukan untuk parsing teks sembarangan). */
static k_u32
k_num_dari_teks(const char *teks)
{
    k_u32 nilai = 0;  /* akumulator */
    k_u32 digit = 0;  /* batas digit: cegah overflow sebelum terjadi */

    while (*teks >= '0' && *teks <= '9')
    {
        nilai = nilai * 10 + (k_u32)(*teks - '0');
        teks++;

        if (++digit > 9) /* > 999999999 sudah di luar kebutuhan mesin */
            return 0;
    }

    return *teks == '\0' ? nilai : 0; /* sisa karakter = bukan angka bersih */
}

/* nyatakan status gagal dalam satu baris; kode keluar nanti 1. */
static void
lapor_gagal(const char *pesan)
{
    K_WRITE("GAGAL: ");
    K_WRITE_STR(pesan);
    k_write("\n", 1);
}

/* tampilkan identitas build beserta fase model saat ini. */
static int
perintah_versi(void)
{
    K_WRITE_LINE(KESTREL_NAMA " (host, freestanding, no_std)");
    K_WRITE_LINE("  pencarian: alpha-beta + quiescence + TT 16 MiB + null-move");
    K_WRITE_LINE("  evaluasi : PeSTO material+PSQT bertaper fase");
    K_WRITE_LINE("  model    : fase pipeline data (self-play), NNUE blueprint");
    return 0;
}

/* evaluasi statis satu posisi FEN (cp dari sudut pandang putih). */
static int
perintah_eval(int argc, char **argv)
{
    if (argc < 3) /* butuh FEN sebagai argumen */
    {
        lapor_gagal("eval butuh <fen>");
        return 1;
    }

    k_posisi pos; /* posisi hasil parse FEN */

    if (!k_fen_baca(&pos, argv[2]))
    {
        lapor_gagal("FEN tidak sah");
        return 1;
    }

    k_i32 skor = (k_i32)k_evaluasi_putih(&pos); /* cp, sudut pandang putih */

    K_WRITE("eval cp (putih): ");
    k_write_i64(skor, K_FALSE);
    k_write("\n", 1);
    return 0;
}

/* cari langkah terbaik satu posisi dengan batas kedalaman (tanpa waktu). */
static int
perintah_cari(int argc, char **argv)
{
    if (argc < 4) /* butuh FEN + kedalaman */
    {
        lapor_gagal("cari butuh <fen> <kedalaman>");
        return 1;
    }

    k_posisi pos;

    if (!k_fen_baca(&pos, argv[2]))
    {
        lapor_gagal("FEN tidak sah");
        return 1;
    }

    k_u32 kedalaman = k_num_dari_teks(argv[3]); /* angka sederhana */

    if (kedalaman == 0 || kedalaman > K_KEDALAMAN_MAKS)
    {
        lapor_gagal("kedalaman di luar 1..K_KEDALAMAN_MAKS");
        return 1;
    }

    k_pencarian pc;                     /* state pencarian (milik caller) */
    k_batas_pencarian batas;

    batas.waktu_ms = 0;
    batas.waktu_soft_ms = 0;
    batas.nodes_maks = 0;
    batas.kedalaman_maks = kedalaman;

    k_pencarian_inisialisasi(&pc);
    k_pencarian_mulai(&pc, &pos, &batas);

    char buf[24]; /* buffer hex (prefiks + 16 digit) */

    K_WRITE("langkah: ");
    k_usize n = k_fmt_hex64(buf, pc.hasil.langkah_terbaik);
    k_write(buf, n);                    /* kode mentah (belum ada coords) */
    k_write("\n", 1);

    K_WRITE("skor cp (berjalan): ");
    k_write_i64(pc.hasil.skor, K_FALSE);
    k_write("\n", 1);

    K_WRITE("kedalaman: ");
    k_write_u32(pc.hasil.kedalaman, K_TRUE);

    K_WRITE("node: ");
    k_write_u32((k_u32)pc.info.nodes, K_TRUE);
    return 0;
}

/* pembukaan determinis per indeks permainan (benih = indeks). */
static void
posisi_awal_perm(k_u32 indeks, k_posisi *pos)
{
    k_random acak; /* pembangkit determinis splitmix64 */

    k_random_seed(&acak, 0x9e3779b97f4a7c15ULL ^ (k_u64)indeks);
    k_u64 pilih = k_random_next(&acak);

    kbool ok = k_fen_baca(pos, k_pembukaan[pilih % K_ARRAY_LEN(k_pembukaan)]);

    if (!ok) /* pembukaan statik selalu sah; jaga bila ada revisi daftar */
        k_posisi_awal(pos);
}

/* mainkan n permainan; tulis semua rekam ke satu berkas dataset. */
static int
perintah_selfplay(int argc, char **argv)
{
    if (argc < 5) /* butuh jalur berkas + jumlah + kedalaman */
    {
        lapor_gagal("selfplay butuh <berkas> <n> <kedalaman>");
        return 1;
    }

    k_u32 jumlah = k_num_dari_teks(argv[3]);
    k_u32 kedalaman = k_num_dari_teks(argv[4]);
    k_u64 benih = k_num_u64_dari_teks(argc > 5 ? argv[5] : (const char *)0);
    k_u8 ply_acak = 0;
    if (argc > 6)
    {
        ply_acak = (k_u8)k_num_dari_teks(argv[6]);
        if (ply_acak > 60) { lapor_gagal("ply_acak di luar rentang sah"); return 1; }
    }

    if (jumlah == 0 || kedalaman == 0 || kedalaman > K_KEDALAMAN_MAKS)
    {
        lapor_gagal("argumen di luar rentang sah");
        return 1;
    }

    k_dataset ds;               /* penulis rekam */
    k_pencarian pc;             /* state pencarian (33 KiB, milik fungsi ini) */
    k_selfplay_penyangga penyangga; /* antrian catatan per permainan */
    k_selfplay_konfig konfig;

    konfig.kedalaman = kedalaman;
    konfig.ply_maks = 120; /* panjang masuk akal untuk latih gen-1 */
    konfig.ply_acak = ply_acak;

    if (!k_dataset_mulai(&ds, argv[2]))
    {
        lapor_gagal("tak bisa menulis berkas dataset");
        return 1;
    }

    k_u64 total = 0; /* rekam akumulasi seluruh permainan */

    for (k_u32 i = 0; i < jumlah; i++)
    {
        k_posisi awal;
        k_selfplay_ringkasan ringkas;

        posisi_awal_perm(i, &awal); /* pembukaan bervariasi determinis */
        konfig.benih = benih + i; /* benih per permainan berbeda: tiap kunci unik */
        k_selfplay_permainan(&awal, &konfig, &penyangga, &ringkas, &pc, &ds);

        total = ds.jumlah;     /* ds.jumlah akumulatif (berkas ditulis terus) */

        K_WRITE("  permainan ");
        k_write_u32(i, K_FALSE);
        K_WRITE(": ply ");
        k_write_u32(ringkas.ply, K_FALSE);
        K_WRITE(", hasil ");
        k_write_u32(ringkas.hasil, K_TRUE);
    }

    k_dataset_selesai(&ds);

    char num[11]; /* buffer desimal u32 */
    k_usize n = k_fmt_u32(num, (k_u32)total);

    K_WRITE("dataset: ");
    K_WRITE_STR(argv[2]);
    K_WRITE(" : ");
    k_write(num, n);
    K_WRITE(" rekam (112 byte masing-masing, header 32 byte).\n");
    return 0;
}

/* titik masuk host; dipanggil oleh _start (devices/mesin/mula.c). */
int
k_main(int argc, char **argv)
{
    if (argc < 2) /* tanpa sub-perintah: tampilkan panduan singkat */
    {
        K_WRITE_LINE("pakai: kestrel versi | eval <fen> | selfplay <berkas> <n> <kedalaman> | cari <fen> <kedalaman>");
        return 1;
    }

    const char *perintah = argv[1]; /* nama sub-perintah */

    if (k_streq(perintah, "versi"))
        return perintah_versi();

    if (k_streq(perintah, "eval"))
        return perintah_eval(argc, argv);

    if (k_streq(perintah, "selfplay"))
        return perintah_selfplay(argc, argv);

    if (k_streq(perintah, "cari"))
        return perintah_cari(argc, argv);

    lapor_gagal("perintah tidak dikenal");
    return 1;
}