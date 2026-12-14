/* Kestrel MK1 — transposition table (TT) untuk pencarian.
 *
 * Tabel hash berbasis Zobrist key penuh: satu slot per indeks, penggantian
 * depth-preferred dengan always-replace sebagai jaring.
 *
 * Kenapa entry 16 byte: probe menyentuh satu cache line yang memuat empat
 * slot; tanpa heap — array statis di .bss (host no-libc).
 *
 * Skor mate disimpan relatif-ply (lihat k_tt_skor_simpan/k_tt_skor_baca)
 * agar jarak mate tidak bergantung pada ply saat entri ditulis. Field
 * `langkah` masuk ke move ordering sebagai hash move
 * (`k_pencarian_skor_langkah`).
 */
#include "core/pencarian/inti/inti.h"
#include "core/inti/types.h"

/* tabel global pencarian: satu pencarian berjalan pada satu waktu (CLI). */
static k_entri_tabel k_tt[K_TT_UKURAN];

k_i64
k_tt_skor_baca(k_i16 skor, k_u32 ply)
{
    k_i64 s = skor;
    if (s >= K_MATE_SKOR)
    {
        return s - (k_i64)ply;
    }
    if (s <= -K_MATE_SKOR)
    {
        return s + (k_i64)ply;
    }
    return s;
}

static k_i16
k_tt_skor_simpan(k_i64 skor, k_u32 ply)
{
    if (skor >= K_MATE_SKOR)
    {
        return (k_i16)(skor + (k_i64)ply);
    }
    if (skor <= -K_MATE_SKOR)
    {
        return (k_i16)(skor - (k_i64)ply);
    }
    return (k_i16)skor;
}

void
k_tt_bersihkan(void)
{
    for (k_u32 i = 0; i < K_TT_UKURAN; ++i)
    {
        k_tt[i].kunci = 0;
        k_tt[i].langkah = K_LANGKAH_TAK_ADA;
        k_tt[i].skor = 0;
        k_tt[i].kedalaman = 0;
        k_tt[i].flag = K_TT_KOSONG;
    }
}

kbool
k_tt_cari(k_u64 kunci, k_u32 ply, k_entri_tabel *keluaran)
{
    k_u32 idx = (k_u32)(kunci & K_TT_MASK);
    const k_entri_tabel *e = &k_tt[idx];

    if (e->flag == K_TT_KOSONG || e->kunci != kunci)
    {
        return K_FALSE; /* miss atau tabrakan indeks */
    }

    keluaran->kunci = e->kunci;
    keluaran->langkah = e->langkah;
    keluaran->skor = k_tt_skor_baca(e->skor, ply); /* pulihkan jarak mate */
    keluaran->kedalaman = e->kedalaman;
    keluaran->flag = e->flag;
    return K_TRUE;
}

void
k_tt_simpan(k_u64 kunci, k_u16 langkah, k_i64 skor, k_u32 kedalaman, k_u8 flag, k_u32 ply)
{
    k_u32 idx = (k_u32)(kunci & K_TT_MASK);
    k_entri_tabel *e = &k_tt[idx];

    if (kedalaman > K_TT_KEDALAMAN_MAKS)
    {
        kedalaman = K_TT_KEDALAMAN_MAKS; /* simpan sebagai k_u8 tanpa wrapping */
    }

    /* depth-preferred: entri lain yang lebih dalam tak ditimpa. */
    if (e->flag != K_TT_KOSONG && e->kunci != kunci && (k_u32)e->kedalaman > kedalaman)
    {
        return;
    }

    e->kunci = kunci;
    e->langkah = langkah;
    e->skor = k_tt_skor_simpan(skor, ply);
    e->kedalaman = (k_u8)kedalaman;
    e->flag = flag;
}