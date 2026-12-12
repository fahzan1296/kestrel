/* Kestrel MK1 — pembacaan FEN (enam medan standar).
 *
 * Validasi sengaja ketat: FEN mustahil (tanpa raja, dua raja, pion di baris
 * tepi, panjang baris ≠ 8, aritmatika rusak) ditolak di sini sehingga
 * movegen hanya pernah menerima posisi yang sah secara struktural.
 */
#include "core/posisi/papan/papan.h" /* k_posisi, prototipe FEN */
#include "core/koordinat/kotak.h"    /* baris/lajur, k_kotak_* */
#include "core/posisi/eksekusi/zobrist.h" /* kunci FEN lengkap */

/* baca satu medan angka desimal sederhana (>0, tanpa tanda). */
static kbool
k_cek_angka(const char *s, k_u32 *keluaran)
{
    k_u32 nilai = 0;

    if (s == K_NULL || *s < '0' || *s > '9')
        return K_FALSE;

    while (*s >= '0' && *s <= '9') /* akumulasi digit */
    {
        nilai = nilai * 10 + (k_u32)(*s - '0');
        s++;
    }

    if (*s != '\0' && *s != ' ') /* medan berakhir tepat di NUL/spasi */
        return K_FALSE;

    *keluaran = nilai;
    return K_TRUE;
}

/* baca bagian papan: 8 baris dipisah '/', digit = kotak kosong berturut. */
static kbool
k_baca_papan(k_posisi *pos, const char *s, const char **sisa)
{
    k_u32 baris = 7; /* FEN dimulai dari baris 8 */

    if (s == K_NULL)
        return K_FALSE;

    while (K_TRUE)
    {
        k_u32 lajur = 0;

        while (*s != '/' && *s != ' ' && *s != '\0')
        {
            k_u8 bidak;

            if (*s >= '1' && *s <= '8') /* digit = kotak kosong */
            {
                lajur += (k_u32)(*s - '0');
                s++;
                continue;
            }

            bidak = k_bidak_dari_aksara((k_i32)*s);

            if (bidak == K_BIDAK_TAK_ADA || lajur >= K_LAJUR_JUMLAH)
                return K_FALSE; /* aksara asing atau baris meluap */

            pos->papan[k_kotak_buat(baris, lajur)] = bidak;
            lajur++; /* satu kotak terisi */
            s++;
        }

        if (lajur != K_LAJUR_JUMLAH) /* jumlah kotak per baris harus tepat 8 */
            return K_FALSE;

        if (*s == '/')
        {
            if (baris == 0) /* baris 1 sudah terakhir */
                return K_FALSE;

            baris--;
            s++;
            continue;
        }

        break; /* selesai: *s spasi atau NUL */
    }

    if (baris != 0) /* kurang dari 8 baris */
        return K_FALSE;

    *sisa = s;
    return K_TRUE;
}

/* verifikasi posisi mustahil: raja (tepat 1/sisi), pion tak di baris tepi. */
static kbool
k_cek_sah(const k_posisi *pos)
{
    k_u32 raja[2] = {0, 0};

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];
        k_u8 jenis = K_BIDAK_JENIS(bidak);

        if (bidak == K_BIDAK_TAK_ADA)
            continue;

        if (jenis == K_RAJA) /* raja per sisi */
            raja[K_BIDAK_WARNA(bidak)]++;

        if (jenis == K_PION) /* pion penghuni baris 1/8 = mustahil */
        {
            k_u32 baris = k_kotak_baris(kotak);
            if (baris == 0 || baris == K_BARIS_JUMLAH - 1)
                return K_FALSE;
        }
    }

    return raja[K_PUTIH] == 1 && raja[K_HITAM] == 1;
}

kbool
k_fen_baca(k_posisi *pos, const char *fen)
{
    const char *s = fen;
    const char *sisa;
    k_u32 angka;
    k_i8 ep = K_EP_TAK_ADA;
    k_u8 castling = K_HAK_TAK_ADA;

    if (pos == K_NULL || s == K_NULL)
        return K_FALSE;

    k_posisi_kosong(pos);

    if (!k_baca_papan(pos, s, &sisa)) /* bagian papan + verifikasi panjang */
        return K_FALSE;

    s = sisa;

    if (*s++ != ' ') /* papan wajib diikuti spasi giliran */
        return K_FALSE;

    if (*s == 'w')
        pos->giliran = K_PUTIH;
    else if (*s == 'b')
        pos->giliran = K_HITAM;
    else
        return K_FALSE;

    s++;

    if (*s++ != ' ') /* spasi castling */
        return K_FALSE;

    if (*s == '-')
    {
        castling = K_HAK_TAK_ADA;
        s++;
    }
    else
    {
        while (*s != ' ' && *s != '\0')
        {
            if (*s == 'K')
                castling |= K_HAK_PUTIH_K;
            else if (*s == 'Q')
                castling |= K_HAK_PUTIH_R;
            else if (*s == 'k')
                castling |= K_HAK_HITAM_K;
            else if (*s == 'q')
                castling |= K_HAK_HITAM_R;
            else
                return K_FALSE;

            s++;
        }
    }

    pos->castling = castling;

    if (*s++ != ' ') /* spasi en-passant */
        return K_FALSE;

    if (*s == '-')
    {
        ep = K_EP_TAK_ADA;
        s++;
    }
    else
    {
        char teks[3];

        teks[0] = *s++; /* aksara lajur */
        teks[1] = *s++; /* aksara baris */
        teks[2] = '\0';

        if (teks[0] < 'a' || teks[0] > 'h' || teks[1] < '1' || teks[1] > '8')
            return K_FALSE;

        ep = (k_i8)k_kotak_dari_teks(teks);
    }

    pos->ep = ep;

    if (*s++ != ' ') /* spasi hitungan separuh */
        return K_FALSE;

    if (!k_cek_angka(s, &angka)) /* hitungan 50 langkah */
        return K_FALSE;

    pos->separuh = (k_u16)angka;

    while (*s != ' ' && *s != '\0') /* geser ke medan terakhir */
        s++;

    if (*s == ' ')
        s++;

    if (!k_cek_angka(s, &angka)) /* nomor langkah penuh */
        return K_FALSE;

    if (angka == 0) /* nomor langkah dimulai dari 1 */
        return K_FALSE;

    pos->penuh = angka;

    k_posisi_segarkan(pos);

    if (!k_cek_sah(pos))
        return K_FALSE;

    k_zobrist_siapkan();
    pos->kunci = k_zobrist_kunci(pos);

    return K_TRUE;
}