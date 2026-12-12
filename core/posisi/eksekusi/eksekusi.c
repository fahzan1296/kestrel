/* Kestrel MK1 — eksekusi langkah: make/unmake inkremental.
 *
 * Mutasi posisi hanya lewat dua jalur di berkas ini (plus pembacaan FEN).
 * Setiap perubahan kotak memakai k_set_kotak() sehingga `papan`, `terisi[]`
 * dan `kunci` Zobrist tak mungkin saling berselisih.
 */
#include "core/posisi/eksekusi/eksekusi.h" /* prototipe + tipe undo */
#include "core/koordinat/kotak.h"         /* K_A1..., k_kotak_lajur */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, k_bb_serang_* */

/* tambah/hapus bidak di satu kotak, memutakhirkan turunan sekaligus. */
static void
k_set_kotak(k_posisi *pos, k_u32 kotak, k_u8 bidak)
{
    k_u8 lama = pos->papan[kotak];

    if (lama == bidak) /* tanpa perubahan: tak ada efek samping */
        return;

    if (lama != K_BIDAK_TAK_ADA) /* cabut kunci + occupancy lama */
    {
        pos->terisi[K_BIDAK_WARNA(lama)] &= ~K_BIT(kotak);
        pos->kunci ^= k_zobrist_bidak(kotak, lama);
    }

    if (bidak != K_BIDAK_TAK_ADA) /* pasang kunci + occupancy baru */
    {
        pos->terisi[K_BIDAK_WARNA(bidak)] |= K_BIT(kotak);
        pos->kunci ^= k_zobrist_bidak(kotak, bidak);
    }

    pos->papan[kotak] = bidak;
}

/* hak castling yang hilang karena bidak bergerak/tertangkap pada sudut. */
static k_u8
k_hak_hilang(k_u8 bidak, k_u32 dari, k_u32 ke)
{
    k_u8 hilang = 0;

    if (K_BIDAK_JENIS(bidak) == K_RAJA)
    {
        if (K_BIDAK_WARNA(bidak) == K_PUTIH)
            hilang |= K_HAK_PUTIH_K | K_HAK_PUTIH_R;
        else
            hilang |= K_HAK_HITAM_K | K_HAK_HITAM_R;
    }

    switch (dari) /* sudut asal: benteng yang berpihak sendiri */
    {
    case K_A1:
        hilang |= K_HAK_PUTIH_R;
        break;
    case K_H1:
        hilang |= K_HAK_PUTIH_K;
        break;
    case K_A8:
        hilang |= K_HAK_HITAM_R;
        break;
    case K_H8:
        hilang |= K_HAK_HITAM_K;
        break;
    default:
        break;
    }

    switch (ke) /* sudut tujuan: benteng lawan yang tertangkap */
    {
    case K_A1:
        hilang |= K_HAK_PUTIH_R;
        break;
    case K_H1:
        hilang |= K_HAK_PUTIH_K;
        break;
    case K_A8:
        hilang |= K_HAK_HITAM_R;
        break;
    case K_H8:
        hilang |= K_HAK_HITAM_K;
        break;
    default:
        break;
    }

    return hilang;
}

/* geser benteng saat castling: properti castling bagian tersendiri.
 * `balik` = pemulihan (unmake): asal/tujuan dipertukarkan, sehingga satu
 * pasangan pemanggilan k_set_kotak sekaligus memindahkan dan mengosongkan. */
static void
k_geser_benteng_rok(k_posisi *pos, k_u32 warna, k_u32 ke, kbool balik)
{
    k_u32 asal, tujuan;

    if (warna == K_PUTIH)
    {
        asal = (ke == K_G1) ? K_H1 : K_A1; /* O-O putih: h1 -> f1 */
        tujuan = (ke == K_G1) ? K_F1 : K_D1; /* O-O-O putih: a1 -> d1 */
    }
    else
    {
        asal = (ke == K_G8) ? K_H8 : K_A8; /* O-O hitam: h8 -> f8 */
        tujuan = (ke == K_G8) ? K_F8 : K_D8; /* O-O-O hitam: a8 -> d8 */
    }

    if (balik)
    {
        k_u32 tmp = asal;
        asal = tujuan;
        tujuan = tmp;
    }

    k_set_kotak(pos, tujuan, K_BIDAK_KODE((k_u8)warna, K_BENTENG));
    k_set_kotak(pos, asal, K_BIDAK_TAK_ADA);
}

/* promosi: jenis bidak hasil dari kode langkah (K_KUDA..K_RATU). */
static k_u8
k_jenis_promo(k_u32 jenis)
{
    return (k_u8)(jenis - K_LANGKAH_PROMO_KUDA + K_KUDA);
}
/* cari bidak pihak `warna` bertipe `jenis_a`/`jenis_b` di antara kotak
 * kandidat; dipakai slider supaya pemblok jalur tak dihitung penyerang. */
static kbool
k_ada_penyerang(const k_posisi *pos, k_u64 kalon, k_u8 warna, k_u8 jenis_a,
                k_u8 jenis_b)
{
    while (kalon != 0)
    {
        k_u32 kotak = k_ctz(kalon);
        k_u8 bidak = pos->papan[kotak];
        k_u8 jenis = K_BIDAK_JENIS(bidak);

        if (K_BIDAK_WARNA(bidak) == warna &&
            (jenis == jenis_a || jenis == jenis_b))
            return K_TRUE;

        kalon &= kalon - 1;
    }

    return K_FALSE;
}

/* apakah kotak diserang lawan: pion, kuda, raja, lalu slider. */
kbool
k_eksekusi_disorang(const k_posisi *pos, k_u32 kotak)
{
    k_u8 kita = pos->giliran;              /* pihak yang diserang */
    k_u8 lawan = K_WARNA_LAWAN(kita);
    k_u64 semua = pos->terisi[K_PUTIH] | pos->terisi[K_HITAM];

    /* serangan langsung: pion, kuda, raja.
     * Bitboard serangan hanya himpunan kotak, bukan jenis penyerang; jangan
     * memakainya dengan & musuh karena pion c7 di ray kuda a6 atau ratu f3
     * di ray kuda g1 tak pernah benar-benar menyerang. */
    if (k_ada_penyerang(pos, k_bb_serang_pion(kotak, kita == K_PUTIH), lawan,
                        K_PION, K_PION))
        return K_TRUE;

    if (k_ada_penyerang(pos, k_bb_serang_kuda(kotak), lawan, K_KUDA, K_KUDA))
        return K_TRUE;

    if (k_ada_penyerang(pos, k_bb_serang_raja(kotak), lawan, K_RAJA, K_RAJA))
        return K_TRUE;

    /* serangan garis: hanya jenis penyerang yang dihitung; pemblok di
     * ujung jalur bukan penyerang (kiwipete: kuda hitam f6 "menyerang" f3
     * padahal cuma memblok jalan benteng). */
    if (k_ada_penyerang(pos, k_bb_serang_benteng(semua, kotak), lawan,
                        K_BENTENG, K_RATU))
        return K_TRUE;

    if (k_ada_penyerang(pos, k_bb_serang_gajah(semua, kotak), lawan,
                        K_GAJAH, K_RATU))
        return K_TRUE;

    return K_FALSE;
}

/* pion lawan bisa menangkap en-passant? hanya pion berdiri di lajur
 * tetangga pada baris tiba; bidak lain di sana bukan korban ep. */
static kbool
k_ep_bisa_ditangkap(const k_posisi *pos, k_u32 kotak_ke, k_u8 kita)
{
    k_u32 lajur = k_kotak_lajur(kotak_ke);
    k_u64 kalon = 0;

    if (lajur > 0)
        kalon |= K_BIT(kotak_ke - 1);

    if (lajur + 1 < K_LAJUR_JUMLAH)
        kalon |= K_BIT(kotak_ke + 1);

    while (kalon != 0)
    {
        k_u8 bidak = pos->papan[k_ctz(kalon)];

        kalon &= kalon - 1;

        if (K_BIDAK_WARNA(bidak) == K_WARNA_LAWAN(kita) &&
            K_BIDAK_JENIS(bidak) == K_PION)
            return K_TRUE;
    }

    return K_FALSE;
}

void
k_eksekusi_make(k_posisi *pos, k_u16 langkah, k_undo *undo)
{
    k_u32 dari = k_langkah_dari(langkah);
    k_u32 ke = k_langkah_ke(langkah);
    k_u32 jenis = k_langkah_jenis(langkah);
    k_u8 kita = pos->giliran;
    k_u8 lawan = K_WARNA_LAWAN(kita);
    k_u8 bidak = pos->papan[dari];
    kbool tangkap = pos->papan[ke] != K_BIDAK_TAK_ADA;

    undo->langkah = langkah;
    undo->castling = pos->castling;
    undo->ep = pos->ep;
    undo->separuh = pos->separuh;
    undo->penuh = pos->penuh;
    undo->kunci = pos->kunci;
    undo->sita = pos->papan[ke];

    /* tiru state lama keluar dari kunci. */
    if (pos->castling != K_HAK_TAK_ADA)
        pos->kunci ^= k_zobrist_castling(pos->castling);

    if (pos->ep != K_EP_TAK_ADA)
        pos->kunci ^= k_zobrist_ep(k_kotak_lajur((k_u32)pos->ep));

    /* korban en-passant: pion lawan di belakang kotak tujuan. */
    if (jenis == K_LANGKAH_EP)
    {
        k_u32 korban = ke + (kita == K_PUTIH ? -8 : 8);
        k_set_kotak(pos, korban, K_BIDAK_TAK_ADA);
    }

    /* pasang bidak di tujuan (promosi langsung jadi jenis baru). */
    if (k_langkah_promo(langkah))
        k_set_kotak(pos, ke, K_BIDAK_KODE(kita, k_jenis_promo(jenis)));
    else
        k_set_kotak(pos, ke, bidak);

    k_set_kotak(pos, dari, K_BIDAK_TAK_ADA);

    /* efek castling: geser benteng sisi yang bersangkutan. */
    if (k_langkah_rok(langkah))
        k_geser_benteng_rok(pos, kita, ke, K_FALSE);

    pos->castling &= (k_u8)~k_hak_hilang(bidak, dari, ke);

    /* hitungan aturan 50 langkah + giliran. */
    if (K_BIDAK_JENIS(bidak) == K_PION || tangkap)
        pos->separuh = 0;
    else
        pos->separuh++;

    if (kita == K_HITAM) /* hitam selesai jalan: langkah penuh berikutnya */
        pos->penuh++;

    pos->giliran = lawan;

    /* target en-passant hanya pada dorongan dua kotak yang benar-benar
     * bisa ditangkap; dorongan tanpa korban tak membuka berkas ep supaya
     * kunci Zobrist tak bercabang (repitisi & TT tetap akurat). */
    pos->ep = K_EP_TAK_ADA;

    if (jenis == K_LANGKAH_DOBEL && k_ep_bisa_ditangkap(pos, ke, kita))
        pos->ep = (k_i8)(dari + (kita == K_PUTIH ? 8 : -8));

    /* tiru state baru masuk ke kunci. */
    if (pos->castling != K_HAK_TAK_ADA)
        pos->kunci ^= k_zobrist_castling(pos->castling);

    if (pos->ep != K_EP_TAK_ADA)
        pos->kunci ^= k_zobrist_ep(k_kotak_lajur((k_u32)pos->ep));

    /* giliran selalui berganti: XOR tepat sekali, arah tak penting. */
    pos->kunci ^= k_zobrist_giliran();
}

void
k_eksekusi_unmake(k_posisi *pos, k_u16 langkah, const k_undo *undo)
{
    k_u32 dari = k_langkah_dari(langkah);
    k_u32 ke = k_langkah_ke(langkah);
    k_u32 jenis = k_langkah_jenis(langkah);
    k_u8 kita = K_WARNA_LAWAN(pos->giliran);
    k_u8 lawan = pos->giliran;

    /* castling: kembalikan benteng lebih dulu sebelum raja dipulihkan. */
    if (k_langkah_rok(langkah))
        k_geser_benteng_rok(pos, kita, ke, K_TRUE);

    /* promosi: bidak asal selalu pion. */
    if (k_langkah_promo(langkah))
        k_set_kotak(pos, dari, K_BIDAK_KODE(kita, K_PION));
    else
        k_set_kotak(pos, dari, pos->papan[ke]);

    k_set_kotak(pos, ke, K_BIDAK_TAK_ADA);

    /* pulihkan korban tangkap: biasa di kotak tujuan, ep di belakangnya. */
    if (jenis == K_LANGKAH_EP)
    {
        k_u32 korban = ke + (kita == K_PUTIH ? -8 : 8);
        k_set_kotak(pos, korban, K_BIDAK_KODE(lawan, K_PION));
    }
    else if (undo->sita != K_BIDAK_TAK_ADA)
    {
        k_set_kotak(pos, ke, undo->sita);
    }

    /* pulihkan seluruh state tambahan beserta kunci. */
    pos->castling = undo->castling;
    pos->ep = undo->ep;
    pos->separuh = undo->separuh;
    pos->penuh = undo->penuh;
    pos->giliran = kita;
    pos->kunci = undo->kunci;
}

k_u64
k_eksekusi_kunci(const k_posisi *pos)
{
    return (pos == K_NULL) ? 0 : pos->kunci;
}
