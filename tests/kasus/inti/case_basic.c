/* Kestrel — kasus uji primitif dasar (memori, bit, acak, format).
 *
 * Setiap helper memeriksa satu assertion dan menambah penghitung gagal;
 * nilai acuan splitmix64 dihitung di host agar non-regresi lintas geng.
 */
#include "core/inti/basic.h"           /* mem*, bit, teks */
#include "core/dukungan/format.h"  /* k_fmt_* */
#include "core/dukungan/random.h"  /* k_random_* */
#include "devices/channel.h"      /* k_write* kunci laporan kegagalan */

static k_u32 k_gagal = 0; /* penghitung assertion gagal (kasus ini) */

/* cetak satu assertion gagal, lalu naikkan penghitung. */
static void
k_lapor(const char *pesan)
{
    K_WRITE("  GAGAL: "); /* indentasi + label */
    k_write_str(pesan);   /* pesan kesalahan satu baris */
    K_WRITE("\n");        /* akhiri baris laporan */
    k_gagal++;            /* catat kegagalan */
}

/* periksa satu syarat; lapor bila tidak terpenuhi. */
static void
k_periksa(kbool syarat, const char *pesan)
{
    if (!syarat)          /* syarat tidak terpenuhi */
        k_lapor(pesan);   /* cetak dan hitung */
}

/* periksa perbandingan equality 64-bit; lapor label bila tak sama. */
static void
k_periksa_u64(k_u64 nilai, k_u64 harapan, const char *label)
{
    if (nilai != harapan) /* beda dari acuan */
    {
        K_WRITE("  GAGAL: ");        /* indentasi + label */
        k_write_str(label);          /* nama pemeriksaan */
        K_WRITE(" diperoleh ");      /* pemisah */
        k_write_hex64(nilai, K_TRUE); /* nilai aktual */
        k_gagal++;                   /* catat kegagalan */
    }
}

/* periksa perbandingan equality 32-bit; lapor label bila tak sama. */
static void
k_periksa_u32(k_u32 nilai, k_u32 harapan, const char *label)
{
    if (nilai != harapan) /* beda dari acuan */
    {
        K_WRITE("  GAGAL: ");        /* indentasi + label */
        k_write_str(label);          /* nama pemeriksaan */
        K_WRITE(" diperoleh ");      /* pemisah */
        k_write_u32(nilai, K_TRUE);  /* nilai aktual */
        k_gagal++;                   /* catat kegagalan */
    }
}

/* verifikasi bahwa hasil format sama persis dengan teks acuan. */
static void
k_periksa_teks(const char *dapat, k_usize n, const char *harapan, const char *label)
{
    if (k_strlen(harapan) != n || memcmp(dapat, harapan, n) != 0) /* panjang/isi beda */
    {
        K_WRITE("  GAGAL: ");        /* indentasi + label */
        k_write_str(label);          /* nama pemeriksaan */
        K_WRITE(" diperoleh '");     /* kutip hasil aktual */
        k_write(dapat, n);           /* tulis isi buffer mentah */
        K_WRITE_LINE("'");          /* tutup kutip */
        k_gagal++;                   /* catat kegagalan */
    }
}

/* uji salin/isi/banding byte, termasuk jalur word dan kasus tumpang-tindih. */
static void
k_uji_mem(void)
{
    static const char k_sumber[] = "abcdefg"; /* 7 byte: memicu sisa byte */

    k_u8 a[16]; /* buffer tujuan uji memcpy */
    k_u8 b[16]; /* buffer kedua untuk memcmp */

    memcpy(a, k_sumber, sizeof(k_sumber)); /* salin termasuk NUL */
    k_periksa(k_streq((const char *)a, k_sumber), "memcpy string pendek");

    memset(a, 0xAB, sizeof(a));       /* isi seluruh buffer dengan pola */
    for (k_u32 i = 0; i < sizeof(a); i++) /* periksa tiap byte */
        k_periksa(a[i] == 0xAB, "memset byte");
    memset(a, 0xAB, sizeof(a));       /* isi ulang agar laporan jelas */

    memcpy(b, k_sumber, sizeof(k_sumber)); /* salin sumber ke buffer kedua */
    k_periksa(memcmp(a, b, 7) > 0, "memcmp unsigned 0xAB > 'a'"); /* byte tanpa tanda: 0xAB > 0x61 */
    k_periksa(memcmp(a, b, 7) != 0, "memcmp tak sama saat beda");

    memcpy(a, "abc", 3); /* salin 3 byte persis */
    k_periksa(memcmp(a, "abc", 3) == 0, "memcmp sama");
}

/* uji salin/isi word 8-byte: dua word diisi 0x5A harus identik pola. */
static void
k_uji_mem_kata(void)
{
    k_u64 dst[2]; /* dua word tujuan */
    k_u64 src[2]; /* dua word sumber */

    src[0] = K_U64(0x0123456789ABCDEF); /* pola pertama */
    src[1] = K_U64(0xFEDCBA9876543210); /* pola kedua */

    k_memcpy_words(dst, src, 2); /* salin dua word */
    k_periksa_u64(dst[0], src[0], "k_memcpy_words word0");
    k_periksa_u64(dst[1], src[1], "k_memcpy_words word1");

    k_memset_words(dst, 0, 2); /* nolkan dua word */
    k_periksa_u64(dst[0], 0, "k_memset_words word0");
    k_periksa_u64(dst[1], 0, "k_memset_words word1");
}

/* acuan popcount per-bit yang sengaja naif; hanya untuk keperluan uji. */
static k_u32
k_popcount_acuan(k_u64 x)
{
    k_u32 n = 0; /* penghitung bit 1 */

    while (x != 0)            /* selama masih ada bit tersisa */
    {
        n += (k_u32)(x & 1u); /* bit terendah bernilai 1 */
        x >>= 1;              /* geser ke bit berikutnya */
    }
    return n; /* total bit 1 */
}

/* bandingkan k_popcount(x) dengan acuan; catat pola pertama yang beda. */
static void
k_bandingkan_popcount(k_u64 x, k_u32 *beda, k_u64 *pola)
{
    if (k_popcount(x) != k_popcount_acuan(x)) /* beda dari acuan per-bit */
    {
        if (*beda == 0) /* pola pertama yang salah */
            *pola = x;  /* simpan untuk diagnosis */
        (*beda)++;      /* catat ketidakcocokan */
    }
}

/* uji operasi bit sesuai konvensi bitboard (LSB = a1). */
static void
k_uji_bit(void)
{
    k_periksa_u32(k_ctz(0x0001), 0, "ctz 0x01");          /* bit 0 */
    k_periksa_u32(k_ctz(K_U64(0x8000000000000000)), 63, "ctz bit63");
    k_periksa_u32(k_clz(0x0001), 63, "clz 0x01");         /* 63 nol di depan */
    k_periksa_u32(k_clz(K_U64(0x8000000000000000)), 0, "clz bit63");
    k_periksa_u32(k_popcount(0), 0, "popcount 0");
    k_periksa_u32(k_popcount(~K_U64(0)), 64, "popcount semua");
    /* exhaustive vs acuan per-bit: semua nilai byte pada tiap lajur byte,
     * tiap bit tunggal, pola selang-seling, dan 100 ribu pola acak
     * deterministik (benih tetap). Di x86_64 tanpa POPCNT yang diuji
     * adalah jalur SWAR; kegagalan taut `__popcountdi2` tertangkap link. */
    k_u32 beda = 0; /* jumlah pola yang hasilnya beda dari acuan */
    k_u64 pola = 0; /* pola pertama yang beda, untuk diagnosis */

    for (k_u32 lajur = 0; lajur < 8; lajur++) /* tiap lajur byte */
    {
        for (k_u32 nilai = 0; nilai < 256; nilai++) /* semua nilai byte */
        {
            k_u64 x = (k_u64)nilai << (lajur * 8u); /* pola hanya di lajur ini */

            k_bandingkan_popcount(x, &beda, &pola); /* bandingkan dengan acuan per-bit */
        }
    }

    for (k_u32 bit = 0; bit < 64; bit++) /* tiap bit tunggal */
        k_bandingkan_popcount(K_U64(1) << bit, &beda, &pola); /* satu bit menyala vs acuan */

    k_bandingkan_popcount(K_U64(0x5555555555555555), &beda, &pola); /* pola selang-seling rendah */
    k_bandingkan_popcount(K_U64(0xAAAAAAAAAAAAAAAA), &beda, &pola); /* pola selang-seling tinggi */

    k_random r_pop;                   /* generator pola acak */
    k_random_seed(&r_pop, 424242u);   /* benih tetap: kegagalan bisa direproduksi */

    for (k_u32 i = 0; i < 100000; i++) /* seratus ribu pola acak 64-bit */
        k_bandingkan_popcount(k_random_next(&r_pop), &beda, &pola); /* pola berikutnya vs acuan */

    k_periksa_u32(beda, 0, "popcount exhaustive vs acuan per-bit"); /* nol ketidakcocokan */

    if (beda != 0)                /* tampilkan pola pertama yang beda */
    {
        K_WRITE("  pola beda pertama: "); /* label diagnosis */
        k_write_hex64(pola, K_TRUE);      /* pola 64-bit yang salah */
        K_WRITE("\n");                    /* akhiri baris diagnosis */
    }
    k_periksa_u64(k_lsb(K_U64(0x8000000000000000)), K_U64(0x8000000000000000), "lsb bit63");
    k_periksa_u64(k_bswap32(0x01020304), 0x04030201, "bswap32");
    k_periksa_u64(k_bswap64(K_U64(0x0102030405060708)), K_U64(0x0807060504030201), "bswap64");
}

/* uji splitmix64 terhadap nilai acuan tetap (benih 0 dan 12345). */
static void
k_uji_acak(void)
{
    static const k_u64 acuan0[3] = { /* benih 0, tiga langkah pertama */
        K_U64(0xe220a8397b1dcdaf),
        K_U64(0x6e789e6aa1b965f4),
        K_U64(0x6c45d188009454f),
    };
    static const k_u64 acuan1[3] = { /* benih 12345, tiga langkah pertama */
        K_U64(0x22118258a9d111a0),
        K_U64(0x346edce5f713f8ed),
        K_U64(0x1e9a57bc80e6721d),
    };

    for (k_u32 kasus = 0; kasus < 2; kasus++) /* dua benih berbeda */
    {
        k_u64 benih = (kasus == 0) ? 0u : 12345u; /* pilih benih kasus */
        const k_u64 *acuan = (kasus == 0) ? acuan0 : acuan1; /* acuan yang cocok */

        k_random r;                       /* keadaan generator */
        k_random_seed(&r, benih);         /* tetapkan benih */

        for (k_u32 i = 0; i < 3; i++)     /* tiga langkah pertama */
            k_periksa_u64(k_random_next(&r), acuan[i], "acak sesui benih");
    }

    k_random r1;                           /* generator pertama */
    k_random r2;                           /* generator kedua */
    k_random_seed(&r1, 7u);                /* benih sama di keduanya */
    k_random_seed(&r2, 7u);                /* harus menghasilkan deret identik */

    for (k_u32 i = 0; i < 4; i++)          /* empat langkah */
        k_periksa(k_random_next(&r1) == k_random_next(&r2), "acak deterministik");

    k_u64 kunci[5];                        /* tabel kunci untuk diisi */
    k_random r3;                           /* generator isian */
    k_random_seed(&r3, 99u);               /* benih khusus */

    k_random_fill(&r3, kunci, K_ARRAY_LEN(kunci)); /* isi lima slot */
    k_random_seed(&r3, 99u);               /* reset agar bisa diulang */

    for (k_u32 i = 0; i < K_ARRAY_LEN(kunci); i++) /* bandingkan tiap slot */
        k_periksa_u64(kunci[i], k_random_next(&r3), "acak isian tabel");
}

/* uji pemformat angka: desimal, bertanda, hex. */
static void
k_uji_format(void)
{
    char b[32];    /* buffer sementara hasil format */
    k_usize n;     /* panjang hasil aktual */

    n = k_fmt_u32(b, 0u);                  /* kasus tepi bawah */
    k_periksa_teks(b, n, "0", "fmt u32 0");

    n = k_fmt_u32(b, 42u);                 /* nilai kecil */
    k_periksa_teks(b, n, "42", "fmt u32 42");

    n = k_fmt_u32(b, 4294967295u);         /* tepi atas unsigned 32-bit */
    k_periksa_teks(b, n, "4294967295", "fmt u32 max");

    n = k_fmt_i64(b, 0);                   /* nol bertanda */
    k_periksa_teks(b, n, "0", "fmt i64 0");

    n = k_fmt_i64(b, -1);                  /* negatif satu digit */
    k_periksa_teks(b, n, "-1", "fmt i64 -1");

    n = k_fmt_i64(b, 9223372036854775807LL); /* tepi atas signed 64-bit */
    k_periksa_teks(b, n, "9223372036854775807", "fmt i64 max");

    n = k_fmt_i64(b, (-9223372036854775807LL - 1)); /* INT64_MIN */
    k_periksa_teks(b, n, "-9223372036854775808", "fmt i64 min");

    n = k_fmt_hex64(b, 0u);                /* nol hex */
    k_periksa_teks(b, n, "0x0000000000000000", "fmt hex 0");

    n = k_fmt_hex64(b, 1u);                /* satu bit terendah */
    k_periksa_teks(b, n, "0x0000000000000001", "fmt hex 1");
}

/* entri kasus: jalankan tiap kelompok uji, kembalikan jumlah assertion gagal. */
int
k_test_basic(void)
{
    k_gagal = 0; /* reset penghitung saat uji diulang */

    k_uji_mem();       /* memcpy/memset/memcmp */
    k_uji_mem_kata();  /* salin/isi word */
    k_uji_bit();       /* ctz/clz/popcount/lsb/bswap */
    k_uji_acak();      /* splitmix64 deterministik */
    k_uji_format();    /* desimal/hex */

    return (int)k_gagal; /* 0 = kasus lulus */
}
