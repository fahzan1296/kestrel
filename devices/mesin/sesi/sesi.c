/* Kestrel — sub-perintah `sesi`: mesin persisten baris-per-baris.
 *
 * Protokol stdin/stdout (satu baris masuk, satu blok keluar):
 *   masuk : "<kedalaman> <waktu_soft_ms> <waktu_ms> <fen>"
 *   keluar: blok keluaran pencarian (sama seperti `cari`) + terminator
 *           "sesi-selesai" — pengemudi berhenti membaca di baris itu.
 * Model dimuat sekali dari --model di awal sesi; proses hidup dipakai
 * ulang antar langkah oleh pengemudi (bot Lichess), jadi tak ada biaya
 * restart proses per langkah. EOF pada stdin mengakhiri sesi (kode 0).
 * Baris tak sah dijawab "sesi-gagal: <alasan>" + tetap "sesi-selesai"
 * supaya pengemudi tak pernah menunggu terminator yang tak datang.
 *
 * Idih: waktu_soft_ms adalah batas lunak iterative deepening (hasil
 * paripurna terakhir yang dipakai bila terlampaui); waktu_ms batas keras
 * yang memotong pencarian di tengah iterasi. Keduanya 0 = tanpa batas.
 */
#include "core/inti/basic.h"                /* kbool, k_usize, K_TRUE/K_FALSE */
#include "core/pencarian/pencarian.h"       /* k_pencarian, k_batas_pencarian */
#include "core/posisi/papan/papan.h"        /* k_posisi, k_fen_baca */
#include "devices/channel.h"                /* K_WRITE */
#include "devices/host/model/berkas.h"      /* k_model, k_model_dari_arg */
#include "devices/host/system.h"            /* k_sys_read */
#include "devices/mesin/mesin.h"            /* k_num_dari_teks, k_cetak_blok_cari */

#define K_SESI_BARIS_MAKS 256 /* FEN terpanjang jauh di bawah batas ini */

/* baca satu baris dari stdin byte-per-byte (syscall langsung, tanpa
 * libc); FALSE hanya bila EOF sebelum byte pertama (akhir sesi). Baris
 * parsial menyusul EOF tetap dikembalikan untuk diproses sekali. */
static kbool
baca_baris(char *buf, k_usize cap, k_usize *panjang)
{
    k_usize n = 0;

    for (;;)
    {
        char c;
        k_isize r = k_sys_read(0, &c, 1);

        if (r <= 0) /* EOF / galat baca: selesai, kecuali sisa parsial */
        {
            if (n == 0)
            {
                return K_FALSE;
            }
            break;
        }
        if (c == '\n')
        {
            break;
        }
        if (n + 1 < cap) /* akomodi: kelebihan dibuang, baris tetap sah */
        {
            buf[n++] = c;
        }
    }
    buf[n] = '\0';
    *panjang = n;
    return K_TRUE;
}

/* ambil satu token angka desimal dari depan *p (lewat spasi), majukan
 * *p melewati token; 0 bila tak ada token tersisa. */
static k_u32
ambil_angka(const char **p)
{
    char token[16]; /* token angka + NUL */
    k_usize n = 0;

    while (**p == ' ')
    {
        (*p)++;
    }
    while (**p != '\0' && **p != ' ')
    {
        if (n + 1 < sizeof token)
        {
            token[n++] = **p;
        }
        (*p)++;
    }
    token[n] = '\0';
    return k_num_dari_teks(token);
}

/* jawab satu baris tak sah lalu terminator (pengemudi tak menggantung). */
static void
jawab_gagal(const char *pesan)
{
    K_WRITE("sesi-gagal: ");
    K_WRITE_STR(pesan);
    K_WRITE("\nsesi-selesai\n");
}

/* titik masuk `sesi`: muat model sekali, lalu jawab baris sampai EOF. */
int
k_perintah_sesi(int argc, char **argv)
{
    kbool gagal = K_FALSE;
    const k_model *model = k_model_dari_arg(argc, argv, &gagal);

    if (gagal)
    {
        lapor_gagal("model tidak bisa dimuat");
        return 1;
    }

    char baris[K_SESI_BARIS_MAKS];

    for (;;)
    {
        k_usize panjang = 0;

        if (!baca_baris(baris, sizeof baris, &panjang))
        {
            break; /* EOF: sesi berakhir bersih */
        }
        if (panjang == 0)
        {
            continue; /* baris kosong: abaikan diam-diam */
        }

        const char *p = baris; /* kursor uraian: 3 angka lalu sisa FEN */
        k_u32 kedalaman = ambil_angka(&p);
        k_u32 waktu_soft = ambil_angka(&p);
        k_u32 waktu_ms = ambil_angka(&p);

        while (*p == ' ')
        {
            p++; /* FEN dimulai setelah spasi pemisah terakhir */
        }

        if (kedalaman == 0 || kedalaman > K_KEDALAMAN_MAKS)
        {
            jawab_gagal("kedalaman di luar 1..K_KEDALAMAN_MAKS");
            continue;
        }

        k_posisi pos;

        if (!k_fen_baca(&pos, p))
        {
            jawab_gagal("FEN tidak sah");
            continue;
        }

        k_pencarian pc; /* state pencarian (milik sesi ini, dipakai ulang) */
        k_batas_pencarian batas;

        batas.waktu_ms = waktu_ms;             /* 0 = tanpa batas keras */
        batas.waktu_soft_ms = waktu_soft;      /* 0 = tanpa batas lunak */
        batas.nodes_maks = 0;
        batas.kedalaman_maks = kedalaman;

        k_pencarian_inisialisasi(&pc);
        pc.model = model; /* NULL = tetap PSQT */
        k_pencarian_mulai(&pc, &pos, &batas);
        k_cetak_blok_cari(&pc, &pos);
        K_WRITE("sesi-selesai\n");
    }
    return 0;
}
