/* Kestrel MK1 — forward jaringan nilai int8 (freestanding, integer murni).
 *
 * Modul ini menguraikan berkas `.knn` (layout KNN1, core/model/model.h) dan
 * menjalankan forward 2 lapis: satu-panas → tersembunyi int8 → ReLU →
 * keluaran dua jalur (skor + perataan hasil). Seluruh skala adalah tetap
 * Q0.20 sehingga tidak ada float bahkan pada target soft-float; hanya
 * pembacaan byte LE yang dipakai agar tak bergantung pada endianness/alias.
 */
#include "core/model/model.h" /* kontrak KNN1 + API evaluasi */

/* --- pembaca little-endian (byte demi byte, aman untuk pointer tak sejajar) --- */

static k_u32 k_baca_u32(const k_u8 *p)
{
    return (k_u32)p[0] | ((k_u32)p[1] << 8) | ((k_u32)p[2] << 16) | ((k_u32)p[3] << 24);
}

static k_i32 k_baca_i32(const k_u8 *p)
{
    return (k_i32)k_baca_u32(p);
}

/* Indeks fitur satu-panas setelah normalisasi ke sudut pandang pihak
 * berjalan: kotak dibalik baris (a1<->h8) + warna ditukar bila hitam jalan
 * (jadi bidak putih di PGN tetap bersandar di warna putih). Lajur (file)
 * tidak dibalik — sama dengan src/fitur.py di repo data.
 * Indeks = (jenis_0_5 + 6*jika_hitam) * 64 + kotak_relatif. */
static k_u32 k_model_fitur(k_u8 bidak, k_u32 kotak, kbool hitam_jalan)
{
    k_u32 jenis = (k_u32)K_BIDAK_JENIS(bidak) - 1; /* enum 1..6 → indeks 0..5 */
    k_u32 warna = (k_u32)K_BIDAK_WARNA(bidak);     /* 0 putih, 1 hitam */
    k_u32 kotak_rel = kotak;

    if (hitam_jalan)
    {
        kotak_rel ^= (K_KOTAK_JUMLAH - 8); /* 56: balik baris saja */
        warna ^= 1u;                       /* tukar warna: sudut pandang aktif */
    }
    if (warna != 0u)
    {
        jenis += 6u; /* jenis 6..11 = hitam */
    }
    return jenis * K_KOTAK_JUMLAH + kotak_rel;
}

kbool k_model_isi(k_model *m, const k_u8 *mentah, k_usize ukuran)
{
    if (!m || !mentah || ukuran < K_MODEL_KEPALA_UKURAN)
    {
        return K_FALSE;
    }
    if (mentah[0] != K_MODEL_MAGIC0 || mentah[1] != K_MODEL_MAGIC1 ||
        mentah[2] != K_MODEL_MAGIC2 || mentah[3] != K_MODEL_MAGIC3)
    {
        return K_FALSE;
    }
    if (k_baca_u32(mentah + 4) != K_MODEL_VERSI)
    {
        return K_FALSE;
    }

    k_u32 h = k_baca_u32(mentah + 8);
    k_u32 fitur = k_baca_u32(mentah + 12);
    if (h < 2 || h > K_MODEL_H_MAKS || fitur != K_MODEL_FITUR)
    {
        return K_FALSE;
    }

    k_usize ofs_w1 = K_MODEL_KEPALA_UKURAN;
    k_usize ofs_b1 = ofs_w1 + (k_usize)h * fitur;
    k_usize ofs_w2 = ofs_b1 + (k_usize)h * 4u; /* i32 per hidden */
    k_usize ofs_b2 = ofs_w2 + (k_usize)2u * h;
    k_usize akhir = ofs_b2 + 2u * 4u;
    if (akhir > ukuran)
    {
        return K_FALSE; /* buffer terlalu pendek untuk layout yang dinyatakan */
    }

    m->mentah = mentah;
    m->ukuran = ukuran;
    m->sembunyi = h;
    m->w1 = (const k_i8 *)(mentah + ofs_w1); /* feature-major: [f][j], f 0..fitur-1 */
    m->b1 = (const k_u8 *)(mentah + ofs_b1);
    m->w2 = (const k_i8 *)(mentah + ofs_w2);
    m->b2 = (const k_u8 *)(mentah + ofs_b2);
    m->skala1 = k_baca_i32(mentah + 16);
    m->skala2 = k_baca_i32(mentah + 20);
    m->bobot_hasil = k_baca_i32(mentah + 24);
    m->cp_klip = k_baca_i32(mentah + 28);
    if (m->skala1 <= 0 || m->skala2 <= 0 || m->cp_klip < 0)
    {
        return K_FALSE;
    }
    return K_TRUE;
}

k_i64 k_model_nilai(const k_model *m, const k_posisi *pos)
{
    const k_u32 h = m->sembunyi;
    const k_i8 *w1 = (const k_i8 *)m->w1;
    const k_u8 *b1 = (const k_u8 *)m->b1;
    const k_u8 *b2 = (const k_u8 *)m->b2;

    /* accumulator hidden mentah (jumlah int8; bias masuk pada tahap aktivasi). */
    k_i64 acc[K_MODEL_H_MAKS];

    for (k_u32 j = 0; j < h; j++)
    {
        acc[j] = 0;
    }

    /* lapis 1: akumulasi satu-panas langsung pada kolom w1 (tak ada matmul). */
    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];
        if (bidak == K_BIDAK_TAK_ADA)
        {
            continue;
        }
        k_u32 f = k_model_fitur(bidak, kotak, pos->giliran == K_HITAM);
        const k_i8 *kolom = w1 + (k_usize)f * h; /* tata letak feature-major: [f][j] */
        for (k_u32 j = 0; j < h; j++)
        {
            acc[j] += kolom[j];
        }
    }
    /* fitur 768: giliran aktual; 769 (separuh) selalu 0 (riwayat, bukan posisi). */
    if (pos->giliran == K_HITAM)
    {
        for (k_u32 j = 0; j < h; j++)
        {
            acc[j] += w1[(k_usize)768 * h + (k_usize)j];
        }
    }

    /* aktivasi: h = relu(h_pre), seluruhnya tetap Q0.20 (b1 sudah Q0.20). */
    k_i64 h_q20[K_MODEL_H_MAKS];
    for (k_u32 j = 0; j < h; j++)
    {
        k_i64 v = acc[j] * m->skala1 + k_baca_i32(b1 + 4 * j); /* Q0.20 */
        h_q20[j] = (v > 0) ? v : 0; /* relu; unit tetap Q0.20 */
    }

    /* lapis 2 (Q0.20): Σ h_q20 * w2 * skala2 >> Q + b2_q20. */
    k_i64 v[2];
    for (k_u32 k = 0; k < 2; k++)
    {
        const k_i8 *baris = (const k_i8 *)m->w2 + (k_usize)k * h;
        k_i64 r2 = 0;
        for (k_u32 j = 0; j < h; j++)
        {
            r2 += h_q20[j] * baris[j];
        }
        v[k] = (r2 * m->skala2 >> K_MODEL_Q) + k_baca_i32(b2 + 4 * k);
    }

    /* cp = (nilai_Q20 * cp_klip) / 2^Q — nilai sudah Q0.20, clip integer cp. */
    k_i64 nilai = v[0] + ((k_i64)m->bobot_hasil * v[1] >> K_MODEL_Q);
    return (nilai * m->cp_klip) >> K_MODEL_Q;
}