/* Kestrel MK1 — pembangkitan langkah pseudo-legal (aturan lokal per bidak).
 *
 * Belum termasuk legalitas: pin, raja yang sedang diserang, dan castling
 * yang melewati serang disaring di legal.c. Semua target dihitung dari tabel
 * bitboard `k_bb_serang_*` (edge lajur sudah ditangani di dalam tabel) sehingga
 * tidak ada percabangan per arah pion; tanpa alokasi, tanpa heap.
 */
#include "core/posisi/movegen/movegen.h"
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, k_bb_serang_* */
#include "core/posisi/eksekusi/eksekusi.h" /* k_eksekusi_boleh_rok_k/r */
#include "core/koordinat/kotak.h"          /* k_kotak_baris, K_E1..K_H8 */
#include "core/inti/basic.h"               /* k_ctz */

/* baris pion (0 = rank 1): baris awal dan baris sebelum promosi. */
#define K_PION_AWAL_P ((k_u32)1)
#define K_PION_AWAL_H ((k_u32)6)
#define K_PION_PROMO_P ((k_u32)6)
#define K_PION_PROMO_H ((k_u32)1)

/* tambah langkah bila daftar masih punya ruang. */
static void
k_tambah(k_daftar_langkah *daftar, k_u32 dari, k_u32 ke, k_u32 jenis)
{
    if (daftar->jumlah < K_MOVE_MAKS)
        daftar->langkah[daftar->jumlah++] = k_langkah_buat(dari, ke, jenis);
}

/* promosi: empat kemunglan tujuan;urut dari nilai jenis terendah. */
static void
k_tambah_promo(k_daftar_langkah *daftar, k_u32 dari, k_u32 ke)
{
    k_tambah(daftar, dari, ke, K_LANGKAH_PROMO_KUDA);
    k_tambah(daftar, dari, ke, K_LANGKAH_PROMO_GAJAH);
    k_tambah(daftar, dari, ke, K_LANGKAH_PROMO_BENTENG);
    k_tambah(daftar, dari, ke, K_LANGKAH_PROMO_RATU);
}

/* langkah satu pion: maju satu/dua kotak, tangkap (termasuk en-passant),
 * promosi otomatis saat sumber berada di baris sebelum promosi. */
static void
k_pion_satu(const k_posisi *pos, k_u32 dari, k_daftar_langkah *daftar)
{
    k_u8 kita = pos->giliran;
    k_i32 naik = (kita == K_PUTIH) ? 8 : -8; /* satu baris ke arah musuh */
    k_u64 kosong = ~(pos->terisi[kita] | pos->terisi[K_WARNA_LAWAN(kita)]);
    k_u64 lawan = pos->terisi[K_WARNA_LAWAN(kita)];
    k_u32 promo = (kita == K_PUTIH) ? K_PION_PROMO_P : K_PION_PROMO_H;
    k_u32 dasar = (kita == K_PUTIH) ? K_PION_AWAL_P : K_PION_AWAL_H;
    k_u32 ke;

    /* maju satu kotak; baris promosi memakai arah sama, tak keluar papan. */
    ke = (k_u32)((k_i32)dari + naik);

    if ((K_BIT(ke) & kosong) != 0)
    {
        if (k_kotak_baris(dari) == promo)
        {
            k_tambah_promo(daftar, dari, ke);
        }
        else
        {
            k_tambah(daftar, dari, ke, K_LANGKAH_BIASA);

            /* maju dua kotak dari baris awal; kotak tengah wajib kosong. */
            if (k_kotak_baris(dari) == dasar
                && (K_BIT((k_u32)((k_i32)dari + 2 * naik)) & kosong) != 0)
                k_tambah(daftar, dari, (k_u32)((k_i32)dari + 2 * naik),
                         K_LANGKAH_DOBEL);
        }
    }

    /* tangkap diagonal (k_bb_serang_pion sudah benar di tepi lajur). */
    {
        k_u64 serang = k_bb_serang_pion(dari, kita == K_PUTIH) & lawan;

        while (serang != 0)
        {
            k_u32 sasaran = k_ctz(serang);

            serang &= serang - 1;

            if (k_kotak_baris(dari) == promo)
                k_tambah_promo(daftar, dari, sasaran);
            else
                k_tambah(daftar, dari, sasaran, K_LANGKAH_BIASA);
        }
    }

    /* tangkap en-passant: posisi hanya menyimpan target ep bila benar-benar
     * ada korban yang bisa ditangkap (lihat eksekusi.c). */
    if (pos->ep != K_EP_TAK_ADA
        && (K_BIT((k_u32)pos->ep)
            & k_bb_serang_pion(dari, kita == K_PUTIH)) != 0)
        k_tambah(daftar, dari, (k_u32)pos->ep, K_LANGKAH_EP);
}

/* langkah bidak non-pion: semua kotak serangan milik sendiri dikeluarkan. */
static void
k_bidak_satu(const k_posisi *pos, k_u32 dari, k_u8 jenis,
             k_daftar_langkah *daftar)
{
    k_u64 terisi = pos->terisi[K_PUTIH] | pos->terisi[K_HITAM];
    k_u64 tahan = ~pos->terisi[pos->giliran];
    k_u64 serang;

    switch (jenis)
    {
    case K_KUDA:
        serang = k_bb_serang_kuda(dari);
        break;
    case K_GAJAH:
        serang = k_bb_serang_gajah(terisi, dari);
        break;
    case K_BENTENG:
        serang = k_bb_serang_benteng(terisi, dari);
        break;
    case K_RATU:
        serang = k_bb_serang_benteng(terisi, dari) | k_bb_serang_gajah(terisi, dari);
        break;
    default: /* K_RAJA */
        serang = k_bb_serang_raja(dari);
        break;
    }

    serang &= tahan;

    while (serang != 0)
    {
        k_u32 ke = k_ctz(serang);

        serang &= serang - 1;
        k_tambah(daftar, dari, ke, K_LANGKAH_BIASA);
    }
}

/* castling: hak/kosongan/aman diperiksa modul eksekusi (k_eksekusi_boleh_*),
 * jadi di sini cukup encoded e1g1 / e1c1 bagi pihak yang berjalan. */
static void
k_rok_satu(const k_posisi *pos, k_daftar_langkah *daftar)
{
    k_u32 baris = 56 * pos->giliran; /* offbaris putih = 0, hitam = 56 */

    if (k_eksekusi_boleh_rok_k(pos))
        k_tambah(daftar, K_E1 + baris, K_G1 + baris, K_LANGKAH_ROK_K);

    if (k_eksekusi_boleh_rok_r(pos))
        k_tambah(daftar, K_E1 + baris, K_C1 + baris, K_LANGKAH_ROK_R);
}

void
k_moves_pseudo(const k_posisi *pos, k_daftar_langkah *daftar)
{
    k_u64 kita = pos->terisi[pos->giliran];

    daftar->jumlah = 0;

    while (kita != 0)
    {
        k_u32 dari = k_ctz(kita);
        k_u8 jenis = K_BIDAK_JENIS(pos->papan[dari]);

        kita &= kita - 1;

        if (jenis == K_PION)
            k_pion_satu(pos, dari, daftar);
        else
            k_bidak_satu(pos, dari, jenis, daftar);
    }

    k_rok_satu(pos, daftar);
}