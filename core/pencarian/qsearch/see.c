/* Kestrel MK1 — static exchange evaluation: hasil urutan tangkap pada
 * satu kotak tujuan bila kedua pihak selalu membalas dengan bidak
 * termurahnya. Dimainkan pada salinan bitboard lokal (array stack),
 * tanpa make/unmake dan tanpa alokasi; posisi asli tidak berubah.
 *
 * Nilai bidak diambil dari tabel PSQT gabungan (`k_kontribusi` pada
 * evaluasi/nilai.h): entri per kode bidak sudah memuat material + PSQT
 * per fase, dibaca mutlak lalu diinterpolasi fase posisi seperti
 * evaluasi penuh. Pengecualian raja: entri PSQT raja hanya bonus kotak
 * (material nol), padahal kehilangan raja dalam lipatan pertukaran
 * harus bernilai sangat negatif pembandingnya, jadi raja memakai
 * konstanta besar.
 *
 * Algoritma daftar tukar klasik: `gain[d]` adalah keuntungan bersih
 * pihak yang baru menangkap pada ply ke-d bila pertukaran berhenti di
 * situ; lipatan minimaks dari belakang memilih berhenti-terbaik bagi
 * tiap pihak. Penyerang dicari ulang tiap ply dari occupancy kini,
 * sehingga slider di belakang bidak yang baru bergerak (x-ray)
 * otomatis ikut terhitung.
 */
#include "core/pencarian/qsearch/see.h"
#include "core/evaluasi/nilai.h"               /* k_kontribusi, K_EVAL_FASE_MAKS */
#include "core/inti/basic.h"                   /* k_ctz */
#include "core/posisi/bitboard/bitboard.h"     /* k_bb_serang_*, K_BIT */
#include "core/posisi/langkah/langkah.h"       /* k_langkah_* */
#include "core/posisi/papan/papan.h"           /* k_posisi, K_BIDAK_* */

/* nilai tukar satu bidak pada satu kotak (cp, selalu positif). */
static k_i64
k_nilai_see(k_u8 kode, k_u32 kotak, k_i32 fase)
{
    if (K_BIDAK_JENIS(kode) == K_RAJA)
    {
        return (k_i64)20000; /* raja tak ternilai dalam pertukaran */
    }
    k_i64 mg;
    k_i64 eg;
    k_i32 fase_bidak;
    k_kontribusi(kotak, kode, &mg, &eg, &fase_bidak);
    if (mg < 0)
    {
        mg = -mg;
    }
    if (eg < 0)
    {
        eg = -eg;
    }
    return (mg * fase + eg * ((k_i32)K_EVAL_FASE_MAKS - fase)) /
           (k_i32)K_EVAL_FASE_MAKS;
}

/* penyerang termurah `warna` ke `kotak` pada occupancy `occ`:
 * jenis bidak diurut naik (pion..raja = hierarki materi K_PION..K_RAJA).
 * Penyerang pion dari kotak sasaran adalah kotak yang diserang pion
 * warna lawan dari kotak itu (`k_bb_serang_pion` dibalik). */
static kbool
k_penyerang_termurah(const k_u64 bb[2][7], k_u64 occ, k_u32 kotak, k_u8 warna,
                     k_u32 *jenis_keluar, k_u32 *kotak_keluar)
{
    for (k_u32 jenis = K_PION; jenis <= K_RAJA; ++jenis)
    {
        k_u64 serang = 0;
        if (jenis == K_PION)
        {
            serang = k_bb_serang_pion(kotak, warna == K_HITAM);
        }
        else if (jenis == K_KUDA)
        {
            serang = k_bb_serang_kuda(kotak);
        }
        else if (jenis == K_GAJAH)
        {
            serang = k_bb_serang_gajah(occ, kotak);
        }
        else if (jenis == K_BENTENG)
        {
            serang = k_bb_serang_benteng(occ, kotak);
        }
        else if (jenis == K_RATU)
        {
            serang = k_bb_serang_gajah(occ, kotak) | k_bb_serang_benteng(occ, kotak);
        }
        else /* K_RAJA */
        {
            serang = k_bb_serang_raja(kotak);
        }
        const k_u64 calon = serang & bb[warna][jenis];
        if (calon != 0)
        {
            *jenis_keluar = jenis;
            *kotak_keluar = k_ctz(calon);
            return K_TRUE;
        }
    }
    return K_FALSE;
}

k_i64
k_qsearch_lihat_pertukaran(const k_posisi *pos, k_u16 mv)
{
    const k_u32 dari = k_langkah_dari(mv);
    const k_u32 ke = k_langkah_ke(mv);
    const k_u8 penyerang = pos->papan[dari];
    if (penyerang == K_BIDAK_TAK_ADA)
    {
        return 0; /* langkah dari kotak kosong: bukan pertukaran */
    }
    const k_u8 warna = K_BIDAK_WARNA(penyerang);
    const k_u8 lawan = K_BIDAK_LAWAN(warna);
    const kbool ep = k_langkah_jenis(mv) == K_LANGKAH_EP;
    /* korban en-passant berdiri di lajur asal penyerang, seberang ke */
    const k_u32 kotak_korban = ep ? (warna == K_PUTIH ? ke - 8 : ke + 8) : ke;
    const k_u8 korban = pos->papan[kotak_korban];
    if (korban == K_BIDAK_TAK_ADA)
    {
        return 0; /* bukan tangkapan: tidak ada yang dipertukarkan */
    }

    /* bidak yang menempati kotak tujuan setelah langkah awal */
    k_u32 jenis_di_ke = K_BIDAK_JENIS(penyerang);
    if (k_langkah_promo(mv))
    {
        jenis_di_ke = k_langkah_jenis(mv) - K_LANGKAH_PROMO_KUDA + (k_u32)K_KUDA;
    }

    /* salinan bitboard per (warna, jenis) + occupancy gabungan */
    k_u64 bb[2][7];
    k_u64 occ = 0;
    for (k_u32 w = 0; w < 2; ++w)
    {
        for (k_u32 j = 0; j < 7; ++j)
        {
            bb[w][j] = 0;
        }
    }
    for (k_u32 sq = 0; sq < K_KOTAK_JUMLAH; ++sq)
    {
        const k_u8 bidak = pos->papan[sq];
        if (bidak != K_BIDAK_TAK_ADA)
        {
            bb[K_BIDAK_WARNA(bidak)][K_BIDAK_JENIS(bidak)] |= K_BIT(sq);
            occ |= K_BIT(sq);
        }
    }

    k_i32 fase = pos->eval_fase;
    if (fase < 0)
    {
        fase = 0;
    }
    if (fase > (k_i32)K_EVAL_FASE_MAKS)
    {
        fase = (k_i32)K_EVAL_FASE_MAKS;
    }

    /* terapkan langkah awal pada salinan */
    bb[warna][K_BIDAK_JENIS(penyerang)] &= ~K_BIT(dari);
    occ &= ~K_BIT(dari);
    bb[lawan][K_BIDAK_JENIS(korban)] &= ~K_BIT(kotak_korban);
    if (ep)
    {
        occ &= ~K_BIT(kotak_korban);
    }
    bb[warna][jenis_di_ke] |= K_BIT(ke);
    occ |= K_BIT(ke);

    k_i64 gain[64];
    gain[0] = k_nilai_see(korban, kotak_korban, fase);
    k_u32 d = 0;
    k_u8 sisi = lawan;
    k_u32 jenis_terkorban = jenis_di_ke;
    while (d < 63)
    {
        k_u32 jenis_penyerang;
        k_u32 kotak_penyerang;
        if (!k_penyerang_termurah(bb, occ, ke, sisi, &jenis_penyerang, &kotak_penyerang))
        {
            break;
        }
        ++d;
        gain[d] = k_nilai_see(K_BIDAK_KODE(K_BIDAK_LAWAN(sisi), (k_u8)jenis_terkorban),
                              ke, fase) -
                  gain[d - 1];
        /* balas-tangkap: penyerang pindah ke kotak tujuan */
        bb[sisi][jenis_penyerang] &= ~K_BIT(kotak_penyerang);
        occ &= ~K_BIT(kotak_penyerang);
        bb[K_BIDAK_LAWAN(sisi)][jenis_terkorban] &= ~K_BIT(ke);
        bb[sisi][jenis_penyerang] |= K_BIT(ke);
        jenis_terkorban = jenis_penyerang;
        sisi = K_BIDAK_LAWAN(sisi);
    }

    /* lipatan minimaks: tiap pihak memilih berhenti bila lebih baik */
    while (d > 0)
    {
        const k_i64 berhenti = -gain[d - 1] > gain[d] ? -gain[d - 1] : gain[d];
        gain[d - 1] = -berhenti;
        --d;
    }
    return gain[0];
}
