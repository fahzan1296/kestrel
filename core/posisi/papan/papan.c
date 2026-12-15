/* Kestrel MK1 — implementasi posisi catur dan I/O FEN.
 *
 * FEN dibatasi pada bagian enam medan standar; ketat pada separator spasi
 * dan penolakan awam (dua raja, pion di baris tepi, occupancy tak cocok)
 * supaya movegen tidak pernah menerima posisi mustahil.
 */
#include "core/posisi/papan/papan.h" /* prototipe + tipe posisi */
#include "core/koordinat/kotak.h"    /* k_kotak_* konversi/spelling */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, k_popcount */
#include "core/posisi/zobrist/zobrist.h" /* kunci dihitung saat posisi dimuat */
#include "core/evaluasi/nilai.h" /* akumulasi eval disegarkan bersama papan */

/* bidak awal standar per lajur: R N B Q K B N R (kode hitam = warna<<3). */
static const k_u8 k_baris_belakang[K_LAJUR_JUMLAH] = {
    K_BIDAK_KODE(K_PUTIH, K_BENTENG), K_BIDAK_KODE(K_PUTIH, K_KUDA),
    K_BIDAK_KODE(K_PUTIH, K_GAJAH),   K_BIDAK_KODE(K_PUTIH, K_RATU),
    K_BIDAK_KODE(K_PUTIH, K_RAJA),    K_BIDAK_KODE(K_PUTIH, K_GAJAH),
    K_BIDAK_KODE(K_PUTIH, K_KUDA),    K_BIDAK_KODE(K_PUTIH, K_BENTENG),
};

static const k_u8 k_baris_belakang_hitam[K_LAJUR_JUMLAH] = {
    K_BIDAK_KODE(K_HITAM, K_BENTENG), K_BIDAK_KODE(K_HITAM, K_KUDA),
    K_BIDAK_KODE(K_HITAM, K_GAJAH),   K_BIDAK_KODE(K_HITAM, K_RATU),
    K_BIDAK_KODE(K_HITAM, K_RAJA),    K_BIDAK_KODE(K_HITAM, K_GAJAH),
    K_BIDAK_KODE(K_HITAM, K_KUDA),    K_BIDAK_KODE(K_HITAM, K_BENTENG),
};

void
k_posisi_segarkan(k_posisi *pos)
{
    if (pos == K_NULL)
        return;

    pos->terisi[K_PUTIH] = 0;
    pos->terisi[K_HITAM] = 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak & (K_KOTAK_JUMLAH - 1)];

        if (bidak == K_BIDAK_TAK_ADA) /* kosong: tanpa occupancy */
            continue;

        pos->terisi[K_BIDAK_WARNA(bidak)] |= K_BIT(kotak);
    }
    k_evaluasi_hitung_akumulasi(pos); /* pencacah eval segar bersama occupancy */
}

void
k_posisi_kosong(k_posisi *pos)
{
    if (pos == K_NULL)
        return;

    for (k_u32 i = 0; i < K_KOTAK_JUMLAH; i++) /* seluruh kotak kosong */
        pos->papan[i] = K_BIDAK_TAK_ADA;

    pos->giliran = K_PUTIH;
    pos->castling = K_HAK_TAK_ADA;
    pos->ep = K_EP_TAK_ADA;
    pos->separuh = 0;
    pos->penuh = 1;
    k_posisi_segarkan(pos);
    k_zobrist_siapkan();
    k_zobrist_kunci(pos); /* kunci sah sejak posisi ada */
}

void
k_posisi_awal(k_posisi *pos)
{
    if (pos == K_NULL)
        return;

    k_posisi_kosong(pos);

    for (k_u32 lajur = 0; lajur < K_LAJUR_JUMLAH; lajur++)
    {
        k_u32 kotak;
        kotak = k_kotak_buat(1, lajur); /* baris 2 = pion putih */
        pos->papan[kotak] = K_BIDAK_KODE(K_PUTIH, K_PION);
        kotak = k_kotak_buat(0, lajur); /* baris 1 = baris belakang putih */
        pos->papan[kotak] = k_baris_belakang[lajur];
        kotak = k_kotak_buat(6, lajur); /* baris 7 = pion hitam */
        pos->papan[kotak] = K_BIDAK_KODE(K_HITAM, K_PION);
        kotak = k_kotak_buat(7, lajur); /* baris 8 = baris belakang hitam */
        pos->papan[kotak] = k_baris_belakang_hitam[lajur];
    }

    pos->giliran = K_PUTIH;
    pos->castling = K_HAK_SEMUA;
    pos->ep = K_EP_TAK_ADA;
    pos->separuh = 0;
    pos->penuh = 1;

    k_posisi_segarkan(pos);
    k_zobrist_siapkan();
    k_zobrist_kunci(pos); /* kunci awal standar */
}

k_u8
k_posisi_bidak_di(const k_posisi *pos, k_u32 kotak)
{
    if (pos == K_NULL || !k_kotak_sah(kotak))
        return K_BIDAK_TAK_ADA;

    return pos->papan[kotak & (K_KOTAK_JUMLAH - 1)];
}

/* peta aksara FEN → kode bidak; '.'/spasi berarti kosong. */
k_u8
k_bidak_dari_aksara(k_i32 aksara)
{
    switch (aksara)
    {
    case 'P':
        return K_BIDAK_KODE(K_PUTIH, K_PION);
    case 'N':
        return K_BIDAK_KODE(K_PUTIH, K_KUDA);
    case 'B':
        return K_BIDAK_KODE(K_PUTIH, K_GAJAH);
    case 'R':
        return K_BIDAK_KODE(K_PUTIH, K_BENTENG);
    case 'Q':
        return K_BIDAK_KODE(K_PUTIH, K_RATU);
    case 'K':
        return K_BIDAK_KODE(K_PUTIH, K_RAJA);
    case 'p':
        return K_BIDAK_KODE(K_HITAM, K_PION);
    case 'n':
        return K_BIDAK_KODE(K_HITAM, K_KUDA);
    case 'b':
        return K_BIDAK_KODE(K_HITAM, K_GAJAH);
    case 'r':
        return K_BIDAK_KODE(K_HITAM, K_BENTENG);
    case 'q':
        return K_BIDAK_KODE(K_HITAM, K_RATU);
    case 'k':
        return K_BIDAK_KODE(K_HITAM, K_RAJA);
    default:
        return K_BIDAK_TAK_ADA; /* bukan aksara bidak */
    }
}

k_i32
k_bidak_ke_aksara(k_u8 bidak)
{
    switch (bidak)
    {
    case K_BIDAK_KODE(K_PUTIH, K_PION):
        return 'P';
    case K_BIDAK_KODE(K_PUTIH, K_KUDA):
        return 'N';
    case K_BIDAK_KODE(K_PUTIH, K_GAJAH):
        return 'B';
    case K_BIDAK_KODE(K_PUTIH, K_BENTENG):
        return 'R';
    case K_BIDAK_KODE(K_PUTIH, K_RATU):
        return 'Q';
    case K_BIDAK_KODE(K_PUTIH, K_RAJA):
        return 'K';
    case K_BIDAK_KODE(K_HITAM, K_PION):
        return 'p';
    case K_BIDAK_KODE(K_HITAM, K_KUDA):
        return 'n';
    case K_BIDAK_KODE(K_HITAM, K_GAJAH):
        return 'b';
    case K_BIDAK_KODE(K_HITAM, K_BENTENG):
        return 'r';
    case K_BIDAK_KODE(K_HITAM, K_RATU):
        return 'q';
    case K_BIDAK_KODE(K_HITAM, K_RAJA):
        return 'k';
    default:
        return (bidak == K_BIDAK_TAK_ADA) ? '.' : '?';
    }
}