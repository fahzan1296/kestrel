/* Kestrel MK1 — penyaringan legalitas: satu make/unmake per kandidat.
 *
 * Cara paling murah dan tak rawan: eksekusi langkah, periksa apakah raja
 * pihak yang baru jalan diserang (`k_eksekusi_disorang` resmi dari eksekusi.c),
 * lalu pulihkan. Ini otomatis menangani pin, e-pin, serta raja yang harus
 * keluar dari serangan. Castling sudah disaring hak/kosong/aman di pseudo.c.
 *
 * Jalur cepat (posisi tidak dalam cek, raja ada): legalitas langkah bidak
 * bukan-raja hanya dapat gagal lewat pin absolut terhadap raja sendiri.
 * Bidak ter-pin hanya boleh bergerak sepanjang garis raja-penyerang, jadi
 * predikatnya cukup mask garis itu; bidak selain itu selalu sah kecuali
 * en-passant (korban tidak di kotak tujuan sehingga dapat membuka garis).
 * Langkah raja, en-passant, dan castling tetap memakai make/unmake penuh.
 * Daftar hasil selalu sama persis dengan jalur penuh: urutan pseudo
 * dipertahankan, yang berubah hanya biaya memutuskan legalitasnya.
 */
#include "core/posisi/movegen/movegen.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/papan/papan.h"   /* K_BIDAK_KODE, K_RAJA */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT, k_bb_antara */
#include "core/koordinat/kotak.h"       /* K_KOTAK_TAK_SAH, K_KOTAK_JUMLAH */
#include "core/inti/basic.h"            /* K_TRUE/K_FALSE */

/* kotak raja milik `warna`; K_KOTAK_TAK_SAH bila posisinya tanpa raja. */
static k_u32
k_raja_kotak(const k_posisi *pos, k_u8 warna)
{
    k_u8 kode = K_BIDAK_KODE(warna, K_RAJA);
    k_u32 kotak;

    for (kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
        if (pos->papan[kotak] == kode)
            return kotak;

    return K_KOTAK_TAK_SAH;
}

/* true bila raja pihak yang baru jalan aman setelah langkah dijalankan;
 * `raja` adalah kotak raja pihak itu sesudah make (atau posisi awal bila
 * langkah tidak bergerak raja tersebut). */
static kbool
k_raja_aman(k_posisi *pos, k_u16 langkah, k_u32 raja)
{
    k_undo undo;
    k_u8 pemain;
    kbool aman;

    k_eksekusi_make(pos, langkah, &undo);
    /* Pemain yang baru jalan adalah yang di atas kertas; giliran pasca-make
     * berlawanan. Karena disorang memerlukan sudut pandang pemain yang
     * menyerang raja, giliran diganti dulu supaya raja sendiri yang dicek
     * (bukan lawan) dan bidak miliknya tak dianggap menyerang raja. */
    pemain = K_WARNA_LAWAN(pos->giliran);
    pos->giliran = pemain;
    aman = (raja != K_KOTAK_TAK_SAH && !k_eksekusi_disorang(pos, raja))
               ? K_TRUE
               : K_FALSE;
    pos->giliran = K_WARNA_LAWAN(pemain);
    k_eksekusi_unmake(pos, langkah, &undo);

    return aman;
}

/* pin absolut dari kotak `raja`: untuk tiap bidak sendiri yang menjadi
 * pemblok pertama pada satu garis dan diikuti slider lawan yang cocok
 * sebagai pemblok kedua, catat kotak bidak itu dan mask garisnya (dari
 * raja sampai slider penyerang, kedua ujung penanganan mask standar).
 * Bidak demikian hanya legal bila tujuannya tetap di dalam mask.
 * Prasyarat pemanggil: raja sah dan posisi tidak sedang dalam cek. */
static k_u32
k_pin_hitung(const k_posisi *pos, k_u32 raja, k_u32 *pin_kotak, k_u64 *pin_mask)
{
    static const k_i32 k_arah_baris[8] = {1, 1, 0, -1, -1, -1, 0, 1};
    static const k_i32 k_arah_lajur[8] = {0, 1, 1, 1, 0, -1, -1, -1};
    const k_i32 baris0 = (k_i32)k_kotak_baris(raja);
    const k_i32 lajur0 = (k_i32)k_kotak_lajur(raja);
    const k_u8 kita = pos->giliran;
    k_u32 jumlah = 0;
    k_u32 arah;

    for (arah = 0; arah < 8; arah++)
    {
        const kbool tegak = (k_arah_baris[arah] == 0 || k_arah_lajur[arah] == 0)
                                ? K_TRUE
                                : K_FALSE;
        k_u32 kandidat = K_KOTAK_TAK_SAH;
        k_i32 langkah;

        for (langkah = 1; langkah <= 7; langkah++)
        {
            const k_i32 baris = baris0 + k_arah_baris[arah] * langkah;
            const k_i32 lajur = lajur0 + k_arah_lajur[arah] * langkah;
            k_u32 kotak;
            k_u8 bidak;
            k_u8 jenis;

            if (baris < 0 || baris > 7 || lajur < 0 || lajur > 7)
                break;

            kotak = (k_u32)(baris * 8 + lajur);
            bidak = pos->papan[kotak];

            if (bidak == K_BIDAK_TAK_ADA)
                continue;

            if (kandidat == K_KOTAK_TAK_SAH)
            {
                /* pemblok pertama lawan: bukan pin (bukan cek per prasyarat). */
                if (K_BIDAK_WARNA(bidak) != kita)
                    break;
                kandidat = kotak;
                continue;
            }

            /* pemblok kedua: pin hanya bila slider lawan searah garis. */
            if (K_BIDAK_WARNA(bidak) != kita)
            {
                jenis = K_BIDAK_JENIS(bidak);
                if ((tegak && (jenis == K_BENTENG || jenis == K_RATU)) ||
                    (!tegak && (jenis == K_GAJAH || jenis == K_RATU)))
                {
                    pin_kotak[jumlah] = kandidat;
                    pin_mask[jumlah] = k_bb_antara(raja, kotak) | K_BIT(kotak);
                    jumlah++;
                }
            }
            break;
        }
    }

    return jumlah;
}

k_u16
k_moves_sah(k_posisi *pos, k_daftar_langkah *daftar)
{
    k_daftar_langkah pseudo; /* ~518 byte stack: dapat ditampung gerak panggil */
    k_u16 jumlah = 0;
    k_u16 i;

    k_moves_pseudo(pos, &pseudo);

    k_u8 kode_raja = K_BIDAK_KODE(pos->giliran, K_RAJA);
    k_u32 raja_awal = k_raja_kotak(pos, pos->giliran);

    /* jalur penuh: tanpa raja (fixture rusak) atau sedang dicek (evasi cek
     * wajib make/unmake per kandidat, persis perilaku semula). */
    if (raja_awal == K_KOTAK_TAK_SAH || k_eksekusi_disorang(pos, raja_awal))
    {
        for (i = 0; i < pseudo.jumlah; i++)
        {
            k_u32 raja_pasca = (pos->papan[k_langkah_dari(pseudo.langkah[i])] == kode_raja)
                                   ? k_langkah_ke(pseudo.langkah[i])
                                   : raja_awal;
            if (k_raja_aman(pos, pseudo.langkah[i], raja_pasca))
                daftar->langkah[jumlah++] = pseudo.langkah[i];
        }
    }
    else
    {
        /* jalur cepat: pin dihitung sekali; hanya langkah raja, en-passant,
         * dan castling yang masih diuji dengan make/unmake penuh. */
        k_u32 pin_kotak[8];
        k_u64 pin_mask[8];
        k_u32 n_pin = k_pin_hitung(pos, raja_awal, pin_kotak, pin_mask);

        for (i = 0; i < pseudo.jumlah; i++)
        {
            k_u16 mv = pseudo.langkah[i];
            k_u32 dari = k_langkah_dari(mv);
            k_u32 ke = k_langkah_ke(mv);
            k_u32 jenis = k_langkah_jenis(mv);
            kbool legal;

            if (pos->papan[dari] == kode_raja || jenis == K_LANGKAH_EP ||
                k_langkah_rok(mv))
            {
                k_u32 raja_pasca = (pos->papan[dari] == kode_raja) ? ke : raja_awal;

                legal = k_raja_aman(pos, mv, raja_pasca);
            }
            else
            {
                k_u32 p;

                legal = K_TRUE;
                for (p = 0; p < n_pin; p++)
                {
                    if (pin_kotak[p] == dari)
                    {
                        legal = (pin_mask[p] & K_BIT(ke)) != 0 ? K_TRUE : K_FALSE;
                        break;
                    }
                }
            }

            if (legal)
                daftar->langkah[jumlah++] = mv;
        }
    }

    daftar->jumlah = jumlah;

    return jumlah;
}

/* true bila raja pihak berjalan diserang: qsearch memakai ini untuk
 * memaksai evasi penuh (stand-pat ilegal saat dalam cek). */
kbool
k_posisi_dicek(const k_posisi *pos)
{
    k_u32 raja = k_raja_kotak(pos, pos->giliran);

    /* tanpa raja (fixture rusak) posisi tak mungkin dicek. */
    return (raja != K_KOTAK_TAK_SAH && k_eksekusi_disorang(pos, raja))
               ? K_TRUE
               : K_FALSE;
}
