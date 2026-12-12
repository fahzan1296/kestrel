/* Kestrel MK1 — implementasi tabel kunci Zobrist.
 *
 * Pengindeksan: tabel[2][6][64] — warna (0 putih, 1 hitam), jenis-1
 * (P_PION..K_RAJA), kotak. Baris jenis kosong tak dipakai (bidak tak ada
 * tidak punya kontribusi).
 */
#include "core/posisi/eksekusi/zobrist.h" /* prototipe + benih tetap */
#include "core/dukungan/random.h"         /* k_random_* (splitmix64) */
#include "core/koordinat/kotak.h"         /* K_LAJUR_JUMLAH, k_kotak_lajur */

/* tabel kunci static: diisi sekali oleh k_zobrist_init, lalu hanya baca. */
static k_u64 k_kunci_bidak[2][6][K_KOTAK_JUMLAH];
static k_u64 k_kunci_giliran;
static k_u64 k_kunci_castling[K_HAK_SEMUA + 1]; /* indeks = mask hak 0..15 */
static k_u64 k_kunci_berkas[8];                 /* satu per berkas a..h */

static kbool k_tabel_siap = K_FALSE; /* true setelah init */

void
k_zobrist_init(void)
{
    if (k_tabel_siap) /* idempoten: jangan bangun ulang */
        return;

    k_random mesin;
    k_random_seed(&mesin, K_ZOBRIST_BENIH);

    /* urutan pengisian tetap; perubahan urutan = perubahan nilai kunci. */
    k_random_fill(&mesin, &k_kunci_bidak[0][0][0],
                  sizeof k_kunci_bidak / sizeof k_kunci_bidak[0][0][0]);
    k_kunci_giliran = k_random_next(&mesin);
    k_random_fill(&mesin, &k_kunci_castling[0], K_HAK_SEMUA + 1);
    k_random_fill(&mesin, &k_kunci_berkas[0], K_LAJUR_JUMLAH);

    k_kunci_castling[0] = 0; /* hak tak ada: kontribusi nol */

    k_tabel_siap = K_TRUE;
}

kbool
k_zobrist_siap(void)
{
    return k_tabel_siap;
}

k_u64
k_zobrist_bidak(k_u32 kotak, k_u8 bidak)
{
    if (bidak == K_BIDAK_TAK_ADA)
        return 0; /* bidak kosong tidak menambah entropi */

    return k_kunci_bidak[K_BIDAK_WARNA(bidak)][K_BIDAK_JENIS(bidak) - 1][kotak];
}

k_u64
k_zobrist_giliran(void)
{
    return k_kunci_giliran;
}

k_u64
k_zobrist_castling(k_u8 hak)
{
    return k_kunci_castling[hak & K_HAK_SEMUA]; /* mask kejituan */
}

k_u64
k_zobrist_ep(k_u32 berkas)
{
    if (berkas >= K_LAJUR_JUMLAH) /* di luar papan: tak ada kontribusi */
        return 0;

    return k_kunci_berkas[berkas];
}

void
k_zobrist_siapkan(void)
{
    if (!k_zobrist_siap()) /* pemuat posisi tak perlu ingat urutan init */
        k_zobrist_init();
}

k_u64
k_zobrist_kunci(k_posisi *pos)
{
    k_u64 kunci = 0;

    if (pos == K_NULL)
        return 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];
        kunci ^= k_zobrist_bidak(kotak, bidak);
    }

    if (pos->castling != K_HAK_TAK_ADA)
        kunci ^= k_zobrist_castling(pos->castling);

    if (pos->ep != K_EP_TAK_ADA)
        kunci ^= k_zobrist_ep(k_kotak_lajur((k_u32)pos->ep));

    if (pos->giliran == K_HITAM) /* putih = 0: kontribusi nol dihash */
        kunci ^= k_zobrist_giliran();

    pos->kunci = kunci;
    return kunci;
}