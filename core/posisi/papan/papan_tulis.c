/* Kestrel MK1 — penulisan FEN (enam medan standar).
 *
 * Semua keluaran lewat buffer pemanggil, tanpa alokasi dinamis: sesuai
 * batasan no_std/freestanding. Ukuran buffer aman minimal 88 byte.
 */
#include "core/posisi/papan/papan.h" /* k_posisi, prototipe FEN */
#include "core/koordinat/kotak.h"    /* k_kotak_teks, k_kotak_buat */
#include "core/dukungan/format.h"    /* k_fmt_u32 */

/* tambah satu aksara; gagal bila buffer tersisa hanya untuk NUL. */
static kbool
k_ak_satu(char *keluaran, k_usize ukuran, k_usize *tulis, char aksara)
{
    if (*tulis + 2 >= ukuran)
        return K_FALSE;

    keluaran[(*tulis)++] = aksara;
    return K_TRUE;
}

/* tambahkan string numerik/inisial tanpa NUL. */
static kbool
k_ak_teks(char *keluaran, k_usize ukuran, k_usize *tulis, const char *teks)
{
    while (*teks != '\0')
    {
        if (!k_ak_satu(keluaran, ukuran, tulis, *teks))
            return K_FALSE;

        teks++;
    }

    return K_TRUE;
}

/* tambahkan nilai desimal sebagai aksara. */
static kbool
k_ak_u32(char *keluaran, k_usize ukuran, k_usize *tulis, k_u32 nilai)
{
    char angkas[11]; /* 4294967295 + NUL */
    k_usize n = k_fmt_u32(angkas, nilai);
    angkas[n] = '\0';

    return k_ak_teks(keluaran, ukuran, tulis, angkas);
}

void
k_fen_tulis(const k_posisi *pos, char *keluaran, k_usize ukuran)
{
    k_usize tulis = 0;
    k_u32 kosong = 0; /* hitungan kotak kosong berturut */
    kbool penuh = K_TRUE;

    if (keluaran == K_NULL || pos == K_NULL || ukuran == 0)
        return;

    for (k_i32 baris = 7; baris >= 0; baris--)
    {
        for (k_u32 lajur = 0; lajur < K_LAJUR_JUMLAH; lajur++)
        {
            k_u8 bidak = pos->papan[k_kotak_buat((k_u32)baris, lajur)];

            if (bidak == K_BIDAK_TAK_ADA)
            {
                kosong++; /* tunda tulis hitungan kosong */
                continue;
            }

            if (kosong > 0) /* flush hitungan kosong pendek */
            {
                penuh = k_ak_satu(keluaran, ukuran, &tulis,
                                  (char)('0' + (k_i32)kosong));
                kosong = 0;

                if (!penuh)
                    goto selesai;
            }

            penuh = k_ak_satu(keluaran, ukuran, &tulis,
                              (char)k_bidak_ke_aksara(bidak));

            if (!penuh)
                goto selesai;
        }

        if (kosong > 0) /* flush sisa kosong di baris */
        {
            penuh = k_ak_satu(keluaran, ukuran, &tulis,
                              (char)('0' + (k_i32)kosong));
            kosong = 0;

            if (!penuh)
                goto selesai;
        }

        if (baris > 0) /* pemisah baris */
        {
            penuh = k_ak_satu(keluaran, ukuran, &tulis, '/');

            if (!penuh)
                goto selesai;
        }
    }

    /* medan 2: giliran. */
    penuh = k_ak_satu(keluaran, ukuran, &tulis, ' ')
            && k_ak_satu(keluaran, ukuran, &tulis,
                         (pos->giliran == K_PUTIH) ? 'w' : 'b');

    if (!penuh)
        goto selesai;

    /* medan 3: hak castling, urutan KQkq. */
    penuh = k_ak_satu(keluaran, ukuran, &tulis, ' ');

    if (!penuh)
        goto selesai;

    if (pos->castling == K_HAK_TAK_ADA)
    {
        penuh = k_ak_satu(keluaran, ukuran, &tulis, '-');
    }
    else
    {
        static const struct
        {
            k_u8 hak;
            char aksara;
        } peta[] = {
            {K_HAK_PUTIH_K, 'K'}, {K_HAK_PUTIH_R, 'Q'},
            {K_HAK_HITAM_K, 'k'}, {K_HAK_HITAM_R, 'q'},
        };

        for (k_u32 i = 0; i < K_ARRAY_LEN(peta); i++)
        {
            if ((pos->castling & peta[i].hak) == 0)
                continue;

            penuh = k_ak_satu(keluaran, ukuran, &tulis, peta[i].aksara);

            if (!penuh)
                goto selesai;
        }
    }

    /* medan 4: target en-passant. */
    penuh = k_ak_satu(keluaran, ukuran, &tulis, ' ');

    if (!penuh)
        goto selesai;

    if (pos->ep == K_EP_TAK_ADA)
    {
        penuh = k_ak_satu(keluaran, ukuran, &tulis, '-');
    }
    else
    {
        char teks[3];

        k_kotak_ke_teks((k_u32)pos->ep, teks);
        penuh = k_ak_satu(keluaran, ukuran, &tulis, teks[0])
                && k_ak_satu(keluaran, ukuran, &tulis, teks[1]);
    }

    if (!penuh)
        goto selesai;

    /* medan 5 & 6: separuh langkah, nomor langkah penuh. */
    penuh = k_ak_satu(keluaran, ukuran, &tulis, ' ')
            && k_ak_u32(keluaran, ukuran, &tulis, pos->separuh)
            && k_ak_satu(keluaran, ukuran, &tulis, ' ')
            && k_ak_u32(keluaran, ukuran, &tulis, pos->penuh);

selesai:
    if (tulis >= ukuran)
        tulis = ukuran - 1; /* jamin NUL terakhir */

    keluaran[tulis] = '\0';
}