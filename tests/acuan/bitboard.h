/* Kestrel MK1 — acuan uji bitboard: implementasi TIDAK bergantung tabel garis.
 *
 * Dipakai tests/case_bitboard.c untuk memastikan modul `core/posisi/bitboard/bitboard.c`
 * benar secara eksponensial: acuan di sini berjalan per kotak dan memeriksa
 * occupancy di setiap langkah, bukan memakai tabel arah yang diuji. Karena
 * bentuknya beda dari modul, kesalahan tabel (arah, indeks, potongan) pasti
 * memunculkan perbedaan.
 */
#ifndef KESTREL_TESTS_ACUAN_BITBOARD_H /* penjaga anti include-ganda */
#define KESTREL_TESTS_ACUAN_BITBOARD_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/basic.h" /* K_BIT */
#include "core/koordinat/kotak.h" /* k_kotak_* */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT: hanya makro mask, tidak tabel */

typedef struct
{
    k_i32 lajur; /* geser lajur per langkah (-1, 0, +1) */
    k_i32 baris; /* geser baris per langkah (-1, 0, +1) */
} k_langkah;

/* delapan arah kompas: N, S, E, W, NE, SE, NW, SW (indeks 0..3 kartesian). */
static const k_langkah k_arah_kompas[8] = {
    {0, 1}, {0, -1}, {1, 0}, {-1, 0}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1},
};

/* true bila koordinat masih di dalam papan 8x8. */
static kbool
k_dalam_papan(k_i32 baris, k_i32 lajur)
{
    return baris >= 0 && baris < 8 && lajur >= 0 && lajur < 8;
}

/* satu arah slider: tambah kotak sampai tepi atau sampai bidak pemblok. */
static k_u64
k_jalan_arah(k_u32 kotak, k_u64 terisi, k_i32 dl, k_i32 db)
{
    k_i32 lajur = (k_i32)k_kotak_lajur(kotak) + dl; /* langkah pertama */
    k_i32 baris = (k_i32)k_kotak_baris(kotak) + db;
    k_u64 hasil = 0;

    while (k_dalam_papan(baris, lajur)) /* selama masih di papan */
    {
        k_u64 bit = K_BIT(k_kotak_buat((k_u32)baris, (k_u32)lajur));

        hasil |= bit; /* kotak segaris selalu diserang */

        if ((bit & terisi) != 0) /* bidak pemblok: ekor diabaikan */
            break;

        lajur += dl; /* lanjut ke kotak berikutnya */
        baris += db;
    }

    return hasil;
}

/* acuan serangan benteng: empat arah kartesian. */
static k_u64
k_ref_benteng(k_u32 kotak, k_u64 terisi)
{
    k_u64 hasil = 0;

    for (k_u32 i = 0; i < 4; i++)
        hasil |= k_jalan_arah(kotak, terisi, k_arah_kompas[i].lajur,
                              k_arah_kompas[i].baris);

    return hasil;
}

/* acuan serangan gajah: empat arah diagonal. */
static k_u64
k_ref_gajah(k_u32 kotak, k_u64 terisi)
{
    k_u64 hasil = 0;

    for (k_u32 i = 4; i < 8; i++)
        hasil |= k_jalan_arah(kotak, terisi, k_arah_kompas[i].lajur,
                              k_arah_kompas[i].baris);

    return hasil;
}

/* acuan serangan kuda: delapan lompatan ukuran 1x2. */
static k_u64
k_ref_kuda(k_u32 kotak)
{
    static const k_langkah lompat[8] = {
        {1, 2}, {2, 1}, {2, -1}, {1, -2}, {-1, -2}, {-2, -1}, {-2, 1}, {-1, 2},
    };
    k_u64 hasil = 0;

    for (k_u32 i = 0; i < 8; i++)
    {
        k_i32 lajur = (k_i32)k_kotak_lajur(kotak) + lompat[i].lajur;
        k_i32 baris = (k_i32)k_kotak_baris(kotak) + lompat[i].baris;

        if (k_dalam_papan(baris, lajur)) /* keluar papan tidak dihitung */
            hasil |= K_BIT(k_kotak_buat((k_u32)baris, (k_u32)lajur));
    }

    return hasil;
}

/* acuan serangan raja: blok 3x3 tanpa kotak sendiri. */
static k_u64
k_ref_raja(k_u32 kotak)
{
    k_u64 hasil = 0;

    for (k_i32 db = -1; db <= 1; db++)
    {
        for (k_i32 dl = -1; dl <= 1; dl++)
        {
            k_i32 lajur = (k_i32)k_kotak_lajur(kotak) + dl;
            k_i32 baris = (k_i32)k_kotak_baris(kotak) + db;

            if ((dl == 0 && db == 0) || !k_dalam_papan(baris, lajur))
                continue; /* kotak sendiri dan keluar papan */

            hasil |= K_BIT(k_kotak_buat((k_u32)baris, (k_u32)lajur));
        }
    }

    return hasil;
}

/* acuan serangan pion: dua diagonal, naik bila putih. */
static k_u64
k_ref_pion(k_u32 kotak, kbool putih)
{
    k_i32 db = putih ? 1 : -1; /* putih naik baris, hitam turun */
    k_u64 hasil = 0;

    for (k_i32 dl = -1; dl <= 1; dl += 2) /* dua diagonal */
    {
        k_i32 lajur = (k_i32)k_kotak_lajur(kotak) + dl;
        k_i32 baris = (k_i32)k_kotak_baris(kotak) + db;

        if (k_dalam_papan(baris, lajur))
            hasil |= K_BIT(k_kotak_buat((k_u32)baris, (k_u32)lajur));
    }

    return hasil;
}

/* acuan kotak antara: tanpa kedua ujung, 0 bila tidak segaris lurus. */
static k_u64
k_ref_antara(k_u32 dari, k_u32 ke)
{
    k_i32 dl = (k_i32)k_kotak_lajur(ke) - (k_i32)k_kotak_lajur(dari);
    k_i32 db = (k_i32)k_kotak_baris(ke) - (k_i32)k_kotak_baris(dari);
    k_i32 sl, sb, jarak;
    k_u64 hasil = 0;

    if (dl != 0 && db != 0 && (dl != db && dl != -db))
        return 0; /* diagonal miring tak segaris */

    if (dl == 0 && db == 0)
        return 0; /* kotak sama */

    sl = (dl > 0) - (dl < 0); /* tanda arah lajur */
    sb = (db > 0) - (db < 0); /* tanda arah baris */
    jarak = (dl != 0) ? ((dl > 0) ? dl : -dl) : ((db > 0) ? db : -db);

    for (k_i32 i = 1; i < jarak; i++) /* kotak murni di tengah */
        hasil |= K_BIT(k_kotak_buat((k_u32)((k_i32)k_kotak_baris(dari) + sb * i),
                                    (k_u32)((k_i32)k_kotak_lajur(dari) + sl * i)));

    return hasil;
}

#endif /* KESTREL_TESTS_ACUAN_BITBOARD_H */