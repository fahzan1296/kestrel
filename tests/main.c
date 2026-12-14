/* Kestrel MK1 — runner uji host.
 *
 * Satu entri `k_main` dipanggil dari _start host. Kasus didaftarkan manual
 * memakai tabel statis; argumen pertama berfungsi sebagai penyaring nama.
 */
#include "core/inti/basic.h"      /* k_streq */
#include "devices/channel.h" /* k_write* k_exit, makro K_WRITE* */
#include "core/inti/types.h"      /* K_ARRAY_LEN */

/* setiap kasus mengembalikan jumlah assertion yang gagal (0 = lulus). */
typedef int (*k_test_fn)(void);

/* satu baris registry: nama kasus dan fungsi pelaksananya. */
typedef struct
{
    const char *nama;        /* nama pendek untuk penyaring argv[1] */
    k_test_fn jalankan;      /* pointer fungsi kasus */
} k_test_case;

int k_test_basic(void); /* kasus primitif dasar, ada di case_basic.c */
int k_test_bitboard(void); /* kasus serangan bitboard + koordinat kotak */
int k_test_papan(void); /* kasus papan + FEN round-trip, ada di case_papan.c */
int k_test_eksekusi(void); /* kasus eksekusi, ada di case_eksekusi.c */
int k_test_movegen(void); /* kasus movegen + perft, ada di case_movegen.c */
int k_test_evaluasi(void); /* kasus evaluasi, ada di case_evaluasi.c */
int k_test_pencarian(void); /* kasus pencarian, ada di case_search.c */
int k_test_pencarian_dasar(void); /* kasus pencarian dasar, ada di case_search_dasar.c */
int k_test_nnue(void); /* kasus jaringan nilai int8, ada di case_nnue.c */

/* daftar kasus aktif; tambah baris di sini saat ada kasus baru. */
static const k_test_case k_daftar[] = {
    {"basic", k_test_basic},
    {"bitboard", k_test_bitboard},
    {"papan", k_test_papan},
    {"eksekusi", k_test_eksekusi},
    {"movegen", k_test_movegen},
    {"evaluasi", k_test_evaluasi},
    {"pencarian-dasar", k_test_pencarian_dasar},
    {"nnue", k_test_nnue},
    {"pencarian", k_test_pencarian},
};

/* true bila kasus `nama` lolos penyaring (atau tak ada penyaring). */
static kbool
k_terpilih(const char *saring, const char *nama)
{
    if (saring == K_NULL) /* tanpa argumen: jalankan semua */
        return K_TRUE;

    return k_streq(saring, nama); /* bandingkan persis */
}

/* jalankan semua kasus yang terpilih, cetak ringkasan, kembalikan jumlah gagal. */
int
k_main(int argc, char **argv)
{
    const char *saring = (argc > 1) ? argv[1] : K_NULL; /* penyaring opsional */
    k_u32 lulus = 0;  /* hitung kasus lulus */
    k_u32 gagal = 0;  /* hitung kasus gagal */

    for (k_usize i = 0; i < K_ARRAY_LEN(k_daftar); i++) /* telusuri registry */
    {
        const k_test_case *k = &k_daftar[i]; /* satu kasus */

        if (!k_terpilih(saring, k->nama)) /* kasus tidak lolos penyaring */
            continue;                     /* lewati tanpa jeda */

        K_WRITE("uji: ");            /* awali baris dengan label */
        k_write_str(k->nama);        /* nama kasus */
        K_WRITE(" ... ");            /* pemisah sebelum status */

        int hasil = k->jalankan();   /* jumlah assertion gagal di kasus ini */

        if (hasil == 0)              /* semua assertion lulus */
        {
            K_WRITE_LINE("LULUS");   /* status baris */
            lulus++;                 /* hitung sukses */
        }
        else                         /* ada assertion gagal */
        {
            K_WRITE("GAGAL (");           /* status inline */
            k_write_u32((k_u32)hasil, K_FALSE); /* jumlah kegagalan */
            K_WRITE_LINE(" assertion)");   /* tutup baris */
            gagal++;                      /* hitung kegagalan */
        }
    }

    K_WRITE("ringkasan: ");              /* ringkasan akhir ... */
    k_write_u32(lulus, K_FALSE);         /* jumlah lulus */
    K_WRITE(" lulus, ");                 /* pemisah */
    k_write_u32(gagal, K_FALSE);         /* jumlah gagal */
    K_WRITE_LINE(" gagal");              /* tutup baris */

    return (int)gagal; /* kode keluar: 0 bila semua lulus */
}
