/* Kestrel MK1 — bitboard: tabel serangan dibangun saat runtime.
 *
 * Pendekatan "ray + nearest blocker": tiap arah disimpan sebagai garis penuh
 * (`k_garis_benteng`/`k_garis_gajah`), lalu serangan slider = garis dipotong
 * pada bidak pemblok terdekat. Metode ini sederhana dan deterministik; bila
 * generator langkah terbukti menjadi jalur panas (perft/NPS), tabel ini bisa
 * ditukar dengan magic bitboard tanpa mengubah satu pun pemakainya.
 */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, prototipe publik */
#include "core/inti/basic.h" /* k_ctz, k_clz: cari bidak pemblok terdekat */

/* --- tabel internal (.bss, dibentuk sekali oleh k_bb_init) --- */

static k_u64 k_garis_benteng[K_KOTAK_JUMLAH][4]; /* N,S,E,W per kotak */
static k_u64 k_garis_gajah[K_KOTAK_JUMLAH][4];   /* NE,SE,NW,SW per kotak */
static k_u64 k_serang_kuda[K_KOTAK_JUMLAH];      /* bebas occupancy */
static k_u64 k_serang_raja[K_KOTAK_JUMLAH];
static k_u64 k_serang_pion[2][K_KOTAK_JUMLAH];   /* [0]=putih, [1]=hitam */
static k_u64 k_lajur_penuh[K_LAJUR_JUMLAH];
static k_u64 k_baris_penuh[K_BARIS_JUMLAH];
static k_u64 k_diagonal_penuh[K_KOTAK_JUMLAH];     /* diagonal NE/SW + kotak */
static k_u64 k_antidiagonal_penuh[K_KOTAK_JUMLAH]; /* anti-diagonal NW/SE + kotak */

/* kedua slider memakai pola indeks sama: 0 dan 2 adalah arah indeks-naik
 * (N,E / NE,NW), 1 dan 3 arah indeks-turun (S,W / SE,SW). Pemakai tabel
 * `k_garis_*` wajib menjaga urutan ini; lihat k_bb_init. */
static const kbool k_arah_naik[4] = {K_TRUE, K_FALSE, K_TRUE, K_FALSE};

static kbool k_tabel_siap = K_FALSE; /* true setelah k_bb_init selesai */

kbool
k_bb_siap(void)
{
    return k_tabel_siap; /* dibaca tanpa perlu bangun tabel */
}

/* bit tunggal `baris`/`lajur` dalam koordinat kotak, bila masih di papan. */
static k_u64
k_bit_koord(k_i32 baris, k_i32 lajur)
{
    if (baris < 0 || baris >= (k_i32)K_BARIS_JUMLAH || lajur < 0 ||
        lajur >= (k_i32)K_LAJUR_JUMLAH)
        return 0; /* keluar papan: tanpa bit */

    return K_BIT(k_kotak_buat((k_u32)baris, (k_u32)lajur));
}

/* bangun satu arah: semua kotak dari `kotak` sampai tepi, searah (dl, db). */
static k_u64
k_bangun_garis(k_u32 kotak, k_i32 dl, k_i32 db)
{
    k_i32 lajur = (k_i32)k_kotak_lajur(kotak) + dl; /* langkah pertama */
    k_i32 baris = (k_i32)k_kotak_baris(kotak) + db;
    k_u64 ray = 0;

    while (lajur >= 0 && lajur < (k_i32)K_LAJUR_JUMLAH && baris >= 0 &&
           baris < (k_i32)K_BARIS_JUMLAH)
    {
        ray |= k_bit_koord(baris, lajur); /* tambah kotak segaris */
        lajur += dl;                      /* lanjut ke kotak berikutnya */
        baris += db;
    }

    return ray;
}

/* tambahkan satu lompatan kuda (ukuran 1x2) bila masih di papan. */
static void
k_tambah_lompatan(k_u64 *keluaran, k_u32 kotak, k_i32 dl, k_i32 db)
{
    *keluaran |= k_bit_koord((k_i32)k_kotak_baris(kotak) + db,
                             (k_i32)k_kotak_lajur(kotak) + dl); /* 0 bila keluar */
}

/* satu blok 8 tetangga raja berukuran 3x3 di sekitar kotak. */
static k_u64
k_bangun_raja(k_u32 kotak)
{
    k_u64 raja = 0;

    for (k_i32 db = -1; db <= 1; db++)
    {
        for (k_i32 dl = -1; dl <= 1; dl++)
        {
            if (dl == 0 && db == 0)
                continue;
            raja |= k_bit_koord((k_i32)k_kotak_baris(kotak) + db,
                                (k_i32)k_kotak_lajur(kotak) + dl);
        }
    }

    return raja;
}

void
k_bb_init(void)
{
    if (k_tabel_siap) /* sudah dibentuk: tidak ada kerjaan */
        return;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        /* garis slider; urutan indeks = pola k_arah_naik (naik,turun,naik,turun). */
        k_garis_benteng[kotak][0] = k_bangun_garis(kotak, 0, 1);   /* N: +8 */
        k_garis_benteng[kotak][1] = k_bangun_garis(kotak, 0, -1);  /* S: -8 */
        k_garis_benteng[kotak][2] = k_bangun_garis(kotak, 1, 0);   /* E: +1 */
        k_garis_benteng[kotak][3] = k_bangun_garis(kotak, -1, 0);  /* W: -1 */
        k_garis_gajah[kotak][0] = k_bangun_garis(kotak, 1, 1);    /* NE: +9 */
        k_garis_gajah[kotak][1] = k_bangun_garis(kotak, 1, -1);    /* SE: -7 */
        k_garis_gajah[kotak][2] = k_bangun_garis(kotak, -1, 1);   /* NW: +7 */
        k_garis_gajah[kotak][3] = k_bangun_garis(kotak, -1, -1);   /* SW: -9 */

        /* mask garis penuh: berguna untuk pin, X-ray, dan deteksi segaris. */
        k_diagonal_penuh[kotak] = k_garis_gajah[kotak][0] |
                                  k_garis_gajah[kotak][3] | K_BIT(kotak);
        k_antidiagonal_penuh[kotak] = k_garis_gajah[kotak][2] |
                                      k_garis_gajah[kotak][1] | K_BIT(kotak);

        k_serang_kuda[kotak] = 0; /* delapan lompatan kuda */
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, 1, 2);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, 2, 1);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, 2, -1);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, 1, -2);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, -1, -2);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, -2, -1);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, -2, 1);
        k_tambah_lompatan(&k_serang_kuda[kotak], kotak, -1, 2);

        k_serang_raja[kotak] = k_bangun_raja(kotak);

        /* serangan pion: dua diagonal, naik untuk putih, turun untuk hitam. */
        k_serang_pion[0][kotak] = k_bit_koord((k_i32)k_kotak_baris(kotak) + 1,
                                              (k_i32)k_kotak_lajur(kotak) - 1) |
                                  k_bit_koord((k_i32)k_kotak_baris(kotak) + 1,
                                              (k_i32)k_kotak_lajur(kotak) + 1);
        k_serang_pion[1][kotak] = k_bit_koord((k_i32)k_kotak_baris(kotak) - 1,
                                              (k_i32)k_kotak_lajur(kotak) - 1) |
                                  k_bit_koord((k_i32)k_kotak_baris(kotak) - 1,
                                              (k_i32)k_kotak_lajur(kotak) + 1);
    }

    for (k_u32 i = 0; i < K_LAJUR_JUMLAH; i++) /* mask lajur/baris penuh */
    {
        k_lajur_penuh[i] = 0;
        k_baris_penuh[i] = 0;
        for (k_u32 j = 0; j < K_BARIS_JUMLAH; j++)
        {
            k_lajur_penuh[i] |= K_BIT(k_kotak_buat(j, i)); /* seluruh baris */
            k_baris_penuh[i] |= K_BIT(k_kotak_buat(i, j)); /* seluruh lajur */
        }
    }

    k_tabel_siap = K_TRUE; /* tabel siap dipakai query */
}

/* kotak terdekat di sepanjang satu arah: dari bit terendah/tertinggi pemblok. */
static k_u32
k_terdekat(k_u64 pemblok, kbool indeks_naik)
{
    if (indeks_naik)
        return k_ctz(pemblok); /* arah indeks-naik: ambil bit terendah */

    return (k_u32)(63 - k_clz(pemblok)); /* arah indeks-turun: bit tertinggi */
}

/* serangan satu arah slider: garis dipotong pada bidak pemblok terdekat.
 * Arah indeks-naik/turun dipilih per arah oleh tabel k_arah_naik (sama dengan
 * pola indeks k_garis_benteng/k_garis_gajah). */
static k_u64
k_serang_arah(const k_u64 garis[][4], k_u32 arah, k_u64 terisi,
              k_u32 kotak)
{
    k_u64 ray = garis[kotak][arah]; /* garis penuh menuju tepi */
    k_u64 pemblok = ray & terisi;   /* bidak pemblok yang menghalangi */
    k_u64 hasil = ray;

    if (pemblok != 0) /* ada penghalang: ekor di belakangnya dibuang */
    {
        k_u32 dekat = k_terdekat(pemblok, k_arah_naik[arah]);

        hasil ^= garis[dekat][arah]; /* buang sisa garis di balik pemblok */
        hasil |= K_BIT(dekat);        /* kotak pemblok tetap bisa diserang */
    }

    return hasil & ~K_BIT(kotak); /* kotak asal tidak ikut serangan */
}

k_u64
k_bb_serang_benteng(k_u64 terisi, k_u32 kotak)
{
    k_bb_init(); /* pastikan tabel terbentuk */

    return k_serang_arah(k_garis_benteng, 0, terisi, kotak) |
           k_serang_arah(k_garis_benteng, 1, terisi, kotak) |
           k_serang_arah(k_garis_benteng, 2, terisi, kotak) |
           k_serang_arah(k_garis_benteng, 3, terisi, kotak);
}

k_u64
k_bb_serang_gajah(k_u64 terisi, k_u32 kotak)
{
    k_bb_init();

    return k_serang_arah(k_garis_gajah, 0, terisi, kotak) |
           k_serang_arah(k_garis_gajah, 1, terisi, kotak) |
           k_serang_arah(k_garis_gajah, 2, terisi, kotak) |
           k_serang_arah(k_garis_gajah, 3, terisi, kotak);
}

k_u64
k_bb_serang_kuda(k_u32 kotak)
{
    k_bb_init();

    return k_serang_kuda[kotak & (K_KOTAK_JUMLAH - 1)];
}

k_u64
k_bb_serang_raja(k_u32 kotak)
{
    k_bb_init();

    return k_serang_raja[kotak & (K_KOTAK_JUMLAH - 1)];
}

k_u64
k_bb_serang_pion(k_u32 kotak, kbool putih)
{
    k_bb_init();

    return k_serang_pion[putih ? 0 : 1][kotak & (K_KOTAK_JUMLAH - 1)];
}

k_u64
k_bb_lajur(k_u32 lajur)
{
    k_bb_init();

    return lajur < K_LAJUR_JUMLAH ? k_lajur_penuh[lajur] : 0;
}

k_u64
k_bb_baris(k_u32 baris)
{
    k_bb_init();

    return baris < K_BARIS_JUMLAH ? k_baris_penuh[baris] : 0;
}

k_u64
k_bb_diagonal(k_u32 kotak)
{
    k_bb_init();

    return k_diagonal_penuh[kotak & (K_KOTAK_JUMLAH - 1)];
}

k_u64
k_bb_antidiagonal(k_u32 kotak)
{
    k_bb_init();

    return k_antidiagonal_penuh[kotak & (K_KOTAK_JUMLAH - 1)];
}

/* kotak di antara `dari` dan `ke`: potongan garis yang sama-sama
 * diperpanjang dari kedua ujung — `garis[dari][arah]` (arah menuju `ke`)
 * dibatasi oleh garis yang menuju lawan dari `ke`, dan sebaliknya. Kedua
 * ujung dibuang karena garis tidak memuat kotak asalnya, jadi `dari` dan
 * `ke` tak pernah muncul: yang terpilih hanyalah kotak di antara keduanya. */
k_u64
k_bb_antara(k_u32 dari, k_u32 ke)
{
    k_i32 dl, db; /* selisih kolom/baris antara kedua kotak */
    k_u32 arah;   /* indeks arah menuju `ke` dari `dari` */
    k_u8 geser;     /* indeks arah lawan: ^1 untuk benteng, ^3 untuk gajah */
    k_u64 (*garis)[4]; /* tabel garis arah: benteng atau gajah */

    k_bb_init();

    dl = (k_i32)k_kotak_lajur(ke) - (k_i32)k_kotak_lajur(dari);
    db = (k_i32)k_kotak_baris(ke) - (k_i32)k_kotak_baris(dari);

    if (dl == 0 && db == 0)
        return 0; /* kotak sama */

    if (dl == 0 || db == 0)
    {
        /* kartesian: baris atau lajur sama; pasangan berlawanan N<->S, E<->W */
        arah = dl != 0 ? (dl > 0 ? 2 : 3) : (db > 0 ? 0 : 1);
        geser = (k_u8)(arah ^ 1);
        garis = k_garis_benteng;
    }
    else if (dl == db || dl == -db)
    {
        /* diagonal; pasangan berlawanan NE<->SW, SE<->NW (selisih 3) */
        arah = (db > 0) ? (dl > 0 ? 0 : 2) : (dl > 0 ? 1 : 3);
        geser = (k_u8)(arah ^ 3);
        garis = k_garis_gajah;
    }
    else
    {
        return 0; /* tidak segaris */
    }

    return garis[dari & 63][arah] & garis[ke & 63][geser]; /* geser = arah lawan */
}