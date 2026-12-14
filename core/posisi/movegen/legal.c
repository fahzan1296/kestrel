/* Kestrel MK1 — penyaringan legalitas: satu make/unmake per kandidat.
 *
 * Cara paling murah dan tak rawan: eksekusi langkah, periksa apakah raja
 * pihak yang baru jalan diserang (`k_eksekusi_disorang` resmi dari eksekusi.c),
 * lalu pulihkan. Ini otomatis menangani pin, e-pin, serta raja yang harus
 * keluar dari serangan. Castling sudah disaring hak/kosong/aman di pseudo.c.
 */
#include "core/posisi/movegen/movegen.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/papan/papan.h"   /* K_BIDAK_KODE, K_RAJA */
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

/* true bila raja pihak yang baru jalan aman setelah langkah dijalankan. */
static kbool
k_raja_aman(k_posisi *pos, k_u16 langkah)
{
    k_undo undo;
    k_u8 pemain;
    k_u32 raja;
    kbool aman;

    k_eksekusi_make(pos, langkah, &undo);
    /* Pemain yang baru jalan adalah yang di atas kertas; giliran pasca-make
     * berlawanan. Karena disorang memerlukan sudut pandang pemain yang
     * menyerang raja, giliran diganti dulu supaya raja sendiri yang dicek
     * (bukan lawan) dan bidak miliknya tak dianggap menyerang raja. */
    pemain = K_WARNA_LAWAN(pos->giliran);
    raja = k_raja_kotak(pos, pemain);
    pos->giliran = pemain;
    aman = (raja != K_KOTAK_TAK_SAH && !k_eksekusi_disorang(pos, raja))
               ? K_TRUE
               : K_FALSE;
    pos->giliran = K_WARNA_LAWAN(pemain);
    k_eksekusi_unmake(pos, langkah, &undo);

    return aman;
}

k_u16
k_moves_sah(k_posisi *pos, k_daftar_langkah *daftar)
{
    k_daftar_langkah pseudo; /* ~518 byte stack: dapat ditampung gerak panggil */
    k_u16 jumlah = 0;
    k_u16 i;

    k_moves_pseudo(pos, &pseudo);

    for (i = 0; i < pseudo.jumlah; i++)
    {
        if (k_raja_aman(pos, pseudo.langkah[i]))
            daftar->langkah[jumlah++] = pseudo.langkah[i];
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