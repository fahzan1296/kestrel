/* Kestrel MK1 — perintah `duel`: dua evaluator (model atau PSQT) bermain
 * satu melawan satu untuk mengukur kekuatan relatif.
 *
 * Kenapa lewat selfplay: satu panggil `k_selfplay_permainan` sudah menangani
 * aturan permainan (mate, remis 50 langkah, batas ply), sehingga duel hanya
 * memasang model berbeda per sisi lewat `k_selfplay_konfig`. Karena tanpa
 * buffer rekam (ds = 0), duel tidak menyentuh dataset sama sekali.
 *
 * Posisi awal memakai startpos + ply acak dengan benih per permainan, jadi
 * variasi pembukaan tetap terukur dan bisa direproduksi (argumen benih).
 * Model warna ditukar tiap permainan (genap: --model-putih putih; ganjil:
 * --model-putih hitam) supaya sisi mana pun tak punya keuntungan sistematis,
 * jadi skor putih tetap tak-bias walau jumlah permainan ganjil.
 * Skor akhir dilaporkan sebagai persentase (permil) dari sudut pandang putih.
 */
#include "devices/mesin/mesin.h"          /* k_perintah_duel + helper CLI */
#include "devices/channel.h"               /* k_write*, K_WRITE* */
#include "devices/host/model/berkas.h"     /* k_model_opsi, k_arg_posisional */
#include "core/inti/basic.h"               /* k_streq, kbool */
#include "core/posisi/papan/papan.h"       /* k_posisi, k_posisi_awal */
#include "core/pencarian/pencarian.h"      /* k_pencarian, k_batas_pencarian */
#include "core/selfplay/selfplay.h"        /* k_selfplay_* */

/* ply awal dimainkan acak sebagai "pembukaan" bervariasi tiap permainan. */
#define K_DUEL_PLY_ACAK ((k_u8)8)

/* panjang permainan duel: cukup panjang supaya sisi lebih kuat unggul. */
#define K_DUEL_PLY_MAKS ((k_u32)120)

/* nama opsi model per pemain. */
#define K_DUEL_OPSI_PUTIH "--model-putih"
#define K_DUEL_OPSI_HITAM "--model-hitam"

/* tulis persentase permil dari `bagian/keseluruhan` (tanpa pembagian float). */
static void
tulis_permil(k_u32 bagian, k_u32 keseluruhan)
{
    if (keseluruhan == 0)
    {
        K_WRITE("  -");
        return;
    }
    k_u32 p = (k_u32)(((k_u64)bagian * 1000u) / keseluruhan);

    K_WRITE("  ");
    k_write_u32(p / 10u, K_FALSE);            /* persen */
    K_WRITE(".");
    k_write_u32(p % 10u, K_FALSE);            /* sepersepuluh persen */
    K_WRITE("%");
}

/* muat model pemain dari opsi; kembalikan false bila opsi ada tapi gagal. */
static kbool
muat_pemain(int argc, char **argv, const char *nama, int slot,
            const k_model **keluar)
{
    kbool gagal = K_FALSE;
    *keluar = k_model_opsi(argc, argv, nama, slot, &gagal);
    return !gagal;
}

int
k_perintah_duel(int argc, char **argv)
{
    const char *pos[2]; /* n, kedalaman */
    int npos = k_arg_posisional(argc, argv, pos, 2);
    if (npos < 2)
    {
        lapor_gagal("duel butuh <n> <kedalaman> "
                    "[--model-putih p] [--model-hitam p]");
        return 1;
    }

    k_u32 jumlah = k_num_dari_teks(pos[0]);
    k_u32 kedalaman = k_num_dari_teks(pos[1]);

    if (jumlah == 0 || jumlah > 100000 || kedalaman == 0 ||
        kedalaman > K_KEDALAMAN_MAKS)
    {
        lapor_gagal("argumen di luar rentang sah");
        return 1;
    }

    const k_model *model_putih = 0;
    const k_model *model_hitam = 0;

    if (!muat_pemain(argc, argv, K_DUEL_OPSI_PUTIH, 0, &model_putih) ||
        !muat_pemain(argc, argv, K_DUEL_OPSI_HITAM, 1, &model_hitam))
    {
        lapor_gagal("model tidak bisa dimuat");
        return 1;
    }

    if (model_putih == 0 && model_hitam == 0)
    {
        lapor_gagal("duel butuh minimal satu --model-putih/--model-hitam");
        return 1; /* PSQT vs PSQT tak memberi informasi kekuatan */
    }

    k_selfplay_konfig konfig; /* konfig tetap, hanya benih berubah per game */
    konfig.kedalaman = kedalaman;
    konfig.ply_maks = K_DUEL_PLY_MAKS;
    konfig.ply_acak = K_DUEL_PLY_ACAK;
    konfig.model_putih = model_putih;
    konfig.model_hitam = model_hitam;

    k_pencarian pc;             /* state pencarian (33 KiB, milik fungsi ini) */
    k_selfplay_penyangga penyangga; /* dipakai selfplay walau tak direkam */

    k_u32 putih = 0, seri = 0, hitam = 0, tak_selesai = 0; /* hitung hasil */

    k_pencarian_inisialisasi(&pc);

    for (k_u32 i = 0; i < jumlah; i++)
    {
        k_posisi awal;
        k_selfplay_ringkasan ringkas;

        k_posisi_awal(&awal);
        konfig.benih = (k_u64)i + 1; /* pembukaan bervariasi determinis */
        /* konfig adalah satu struct yang dipakai ulang lintas permainan —
           hanya dua pointer model yang bergeser per game (genap: putih vs
           --model-putih, ganjil: putih vs --model-hitam). */
        konfig.model_putih = ((i % 2u) == 0u) ? model_putih : model_hitam;
        konfig.model_hitam = ((i % 2u) == 0u) ? model_hitam : model_putih;
        k_selfplay_permainan(&awal, &konfig, &penyangga, &ringkas, &pc, 0);

        if (ringkas.hasil == K_HASIL_PUTIH)
            putih++;
        else if (ringkas.hasil == K_HASIL_HITAM)
            hitam++;
        else if (ringkas.hasil == K_HASIL_SERI)
            seri++;
        else
            tak_selesai++;

        K_WRITE("  duel ");
        k_write_u32(i, K_FALSE);
        K_WRITE(": ply ");
        k_write_u32(ringkas.ply, K_FALSE);
        K_WRITE(", hasil ");
        k_write_u32(ringkas.hasil, K_TRUE);
    }

    K_WRITE("skor (putih): menang");
    tulis_permil(putih, jumlah);
    K_WRITE(", seri");
    tulis_permil(seri, jumlah);
    K_WRITE(", kalah");
    tulis_permil(hitam, jumlah);
    K_WRITE(", tak selesai");
    tulis_permil(tak_selesai, jumlah);
    K_WRITE("\n");
    return 0;
}