/* Kestrel MK1 — kasus uji serangan bitboard dan koordinat kotak.
 *
 * Nilai acuan berasal dari tests/acuan/bitboard.h (implementasi terpisah yang
 * berjalan per kotak, bukan memakai tabel garis). Kombinasi acuan tangan +
 * acuan komparatif membuat tabel `k_garis_*` diuji untuk 64 kotak x beberapa
 * pola occupancy, termasuk tepi papan dan occupancy penuh.
 */
#include "tests/acuan/bitboard.h" /* k_ref_* (k_jalan_arah, k_ref_kuda, ...) */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, k_bb_* */
#include "core/dukungan/random.h" /* pola occupancy determinis */
#include "devices/channel.h"      /* k_write* untuk laporan kegagalan */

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
    if (!syarat)        /* syarat tidak terpenuhi */
        k_lapor(pesan); /* cetak dan hitung */
}

/* periksa perbandingan equality 64-bit; lapor label bila tak sama. */
static void
k_periksa_u64(k_u64 nilai, k_u64 harapan, const char *label)
{
    if (nilai != harapan)             /* beda dari acuan */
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
        K_WRITE("  GAGAL: ");   /* indentasi + label */
        k_write_str(label);     /* nama pemeriksaan */
        K_WRITE(" diperoleh "); /* pemisah */
        k_write_u32(nilai, K_TRUE);
        k_gagal++;
    }
}

/* --- kelompok uji --- */

/* konvensi indeks, konversi karakter FEN, dan mask garis penuh. */
static void
k_uji_kotak(void)
{
    char teks[3];
    k_u64 tengah;

    k_periksa_u32(k_kotak_buat(0, 0), K_A1, "kotak a1 = 0");
    k_periksa_u32(k_kotak_buat(7, 7), K_H8, "kotak h8 = 63");
    k_periksa_u32(k_kotak_buat(3, 4), K_E4, "kotak e4 = 28");
    k_periksa_u32(k_kotak_baris(K_A1), 0, "baris a1 = 0");
    k_periksa_u32(k_kotak_baris(K_A8), 7, "baris a8 = 7");
    k_periksa_u32(k_kotak_lajur(K_A1), 0, "lajur a1 = 0");
    k_periksa_u32(k_kotak_lajur(K_H1), 7, "lajur h1 = 7");
    k_periksa(k_kotak_sah(K_H8) && !k_kotak_sah(64), "k_kotak_sah batas");

    k_periksa_u32(k_kotak_dari_teks("e4"), K_E4, "dari_teks e4");
    k_periksa_u32(k_kotak_dari_teks("a1"), K_A1, "dari_teks a1");
    k_periksa_u32(k_kotak_dari_teks("h8"), K_H8, "dari_teks h8");
    k_periksa_u32(k_kotak_dari_teks("i9"), K_KOTAK_TAK_SAH, "dari_teks i9");
    k_periksa_u32(k_kotak_dari_teks("a0"), K_KOTAK_TAK_SAH, "dari_teks a0");
    k_periksa_u32(k_kotak_dari_teks("e"), K_KOTAK_TAK_SAH, "dari_teks pendek");
    k_periksa_u32(k_kotak_dari_karakter('e', '4'), K_E4, "dari_karakter e4");
    k_periksa_u32(k_kotak_dari_karakter('z', '9'), K_KOTAK_TAK_SAH, "dari_karakter z9");

    k_kotak_ke_teks(K_E4, teks); /* teks 3 byte: 2 karakter + NUL */
    k_periksa(k_streq(teks, "e4"), "ke_teks e4");

    k_periksa_u64(K_BIT(K_A1), K_U64(1), "bit a1 = 1");
    k_periksa_u64(K_BIT(K_H8), K_U64(0x8000000000000000), "bit h8");

    k_periksa_u32(k_popcount(k_bb_lajur(0)), 8, "lajur a penuh 8 kotak");
    k_periksa_u32(k_popcount(k_bb_baris(0)), 8, "baris 1 penuh 8 kotak");
    k_periksa_u32(k_popcount(k_bb_diagonal(K_A1)), 8, "diagonal a1 8 kotak");
    k_periksa_u32(k_popcount(k_bb_antidiagonal(K_A1)), 1, "antidiagonal a1 1");
    k_periksa_u32(k_popcount(k_bb_diagonal(K_E4)), 7, "diagonal e4 7 kotak");
    k_periksa((k_bb_diagonal(K_D4) & (K_BIT(K_A1) | K_BIT(K_H8))) ==
                  (K_BIT(K_A1) | K_BIT(K_H8)),
              "diagonal d4 memuat a1 dan h8");

    tengah = k_bb_antara(K_A1, K_H8);
    k_periksa_u32(k_popcount(tengah), 6, "antara a1,h8 = 6 kotak");
    k_periksa((tengah & (K_BIT(K_A1) | K_BIT(K_H8))) == 0, "antara tanpa ujung");
    k_periksa_u64(k_bb_antara(K_A1, K_A2), 0, "antara a1,a2 kosong");
    k_periksa_u64(k_bb_antara(K_A1, K_B3), 0, "antara a1,b3 tak segaris");
}

/* nilai acuan tetap yang dihitung tangan (kotak spesifik, occupancy spesifik). */
static void
k_uji_tetap(void)
{
    k_periksa_u32(k_popcount(k_bb_serang_kuda(K_D4)), 8, "kuda d4 = 8");
    k_periksa_u32(k_popcount(k_bb_serang_kuda(K_A1)), 2, "kuda a1 = 2");
    k_periksa_u32(k_popcount(k_bb_serang_kuda(K_H8)), 2, "kuda h8 = 2");
    k_periksa_u32(k_popcount(k_bb_serang_raja(K_E4)), 8, "raja e4 = 8");
    k_periksa_u32(k_popcount(k_bb_serang_raja(K_A1)), 3, "raja a1 = 3");

    k_periksa_u32(k_popcount(k_bb_serang_benteng(0, K_D4)), 14, "benteng d4 kosong");
    k_periksa_u32(k_popcount(k_bb_serang_benteng(0, K_A1)), 14, "benteng a1 kosong");
    k_periksa_u32(k_popcount(k_bb_serang_benteng(K_BIT(K_D8), K_D1)), 14,
                  "benteng d1 blokir d8: 7 file + 7 baris");
    k_periksa_u32(k_popcount(k_bb_serang_benteng(K_BIT(K_E1) | K_BIT(K_E8), K_E4)), 14,
                  "benteng e4 blokir dua ujung");

    k_periksa_u32(k_popcount(k_bb_serang_gajah(0, K_C1)), 7, "gajah c1 kosong");
    k_periksa_u32(k_popcount(k_bb_serang_gajah(K_BIT(K_F4), K_C1)), 5,
                  "gajah c1 blokir f4");
    k_periksa_u32(k_popcount(k_bb_serang_gajah(0, K_H8)), 7, "gajah h8 kosong");

    k_periksa_u64(k_bb_serang_pion(K_E4, K_TRUE), K_BIT(K_D5) | K_BIT(K_F5),
                  "pion putih e4");
    k_periksa_u64(k_bb_serang_pion(K_E4, K_FALSE), K_BIT(K_D3) | K_BIT(K_F3),
                  "pion hitam e4");
    k_periksa_u64(k_bb_serang_pion(K_A1, K_TRUE), K_BIT(K_B2), "pion putih a1");
    k_periksa_u64(k_bb_serang_pion(K_H7, K_TRUE), K_BIT(K_G8), "pion putih h7");
    k_periksa_u64(k_bb_serang_pion(K_H8, K_TRUE), 0, "pion putih h8 tepi kosong");
}

/* pemeriksaan komparatif: modul vs acuan untuk seluruh 64 kotak. */
static void
k_uji_komparatif(void)
{
    k_random acak; /* pola occupancy determinis, benih tetap */
    static const k_u64 pola[4] = {
        0,                               /* papan kosong */
        ~K_U64(0),                       /* papan penuh */
        K_U64(0x0F0F0F0F0F0F0F0F),        /* baris bergantian */
        K_U64(0x0000FFFFFFFFFFFF) | K_BIT(K_A1), /* separuh + sudut */
    };

    k_random_seed(&acak, K_U64(20261212)); /* benih tetap: uji bisa diulang */

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_periksa_u64(k_bb_serang_kuda(kotak), k_ref_kuda(kotak), "kuda referensi");
        k_periksa_u64(k_bb_serang_raja(kotak), k_ref_raja(kotak), "raja referensi");
        k_periksa_u64(k_bb_serang_pion(kotak, K_TRUE), k_ref_pion(kotak, K_TRUE),
                      "pion putih referensi");
        k_periksa_u64(k_bb_serang_pion(kotak, K_FALSE), k_ref_pion(kotak, K_FALSE),
                      "pion hitam referensi");

        for (k_u32 p = 0; p < 8; p++) /* empat pola tetap + empat pola acak */
        {
            k_u64 terisi = (p < 4) ? pola[p] : k_random_next(&acak);

            k_periksa_u64(k_bb_serang_benteng(terisi, kotak),
                          k_ref_benteng(kotak, terisi), "benteng referensi");
            k_periksa_u64(k_bb_serang_gajah(terisi, kotak), k_ref_gajah(kotak, terisi),
                          "gajah referensi");
        }
    }

    /* kotak antara: seluruh pasangan, dua kali lipat (lurus + tak segaris). */
    for (k_u32 a = 0; a < K_KOTAK_JUMLAH; a += 7)
        for (k_u32 b = 0; b < K_KOTAK_JUMLAH; b++)
            k_periksa_u64(k_bb_antara(a, b), k_ref_antara(a, b), "antara referensi");
}

/* entri kasus: jalankan tiap kelompok uji, kembalikan jumlah assertion gagal. */
int
k_test_bitboard(void)
{
    k_periksa(!k_bb_siap(), "tabel belum terbentuk saat kasus dimulai");

    k_gagal = 0; /* reset penghitung saat uji diulang */

    k_uji_kotak();      /* konvensi indeks + FEN + mask garis */
    k_uji_tetap();      /* nilai acuan tangan */
    k_uji_komparatif(); /* modul vs acuan, 64 kotak x beberapa occupancy */

    k_periksa(k_bb_siap(), "tabel terbentuk setelah query");

    return (int)k_gagal; /* 0 = kasus lulus */
}