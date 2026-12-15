/* Kestrel MK1 — evaluasi PeSTO: material + PSQT per fase, tanpa alokasi.
 *
 * Akumulasi mg/eg/fase dirawat inkremental di `k_posisi` (dihitung ulang
 * penuh oleh `k_posisi_segarkan`, disesuaikan per perubahan kotak oleh
 * `k_set_kotak`) sehingga penilaian satu posisi adalah interpolasi O(1)
 * dari tiga pencacah; bidak hitam dibalik baris agar tabel putih bisa
 * dipakai langsung. Fasa permainan = jumlah kontribusi jenis bidak
 * non-pion, dijepit ke K_EVAL_FASE_MAKS; interpolasi
 * (mg*fasa + eg*(24-fasa)) / 24. Penjumlahan integer inkremental memberi
 * hasil yang sama persis dengan menjumlah ulang seluruh papan.
 */
#include "core/evaluasi/nilai.h"
#include "core/evaluasi/tabel.h"

/* kontribusi satu bidak pada kotak tertentu, sudut pandang putih:
 * bidak hitam bertanda negatif dan indeks PSQT-nya dibalik baris. */
static inline void
k_kontribusi(k_u32 kotak, k_u8 bidak, k_i64 *mg, k_i64 *eg, k_i32 *fase)
{
    const k_u8 warna = K_BIDAK_WARNA(bidak);
    const k_u8 jenis = K_BIDAK_JENIS(bidak);
    const k_u32 kotak_t = warna == K_PUTIH ? kotak : K_EVAL_BALIK(kotak);
    const k_i64 tanda = warna == K_PUTIH ? 1 : -1;

    *mg = tanda * (k_i64)(k_eval_mg_materi[jenis] + k_eval_psqt_mg[jenis][kotak_t]);
    *eg = tanda * (k_i64)(k_eval_eg_materi[jenis] + k_eval_psqt_eg[jenis][kotak_t]);
    *fase = (k_i32)k_eval_fase_naik[jenis];
}

/* hitung ulang akumulasi eval dari seluruh papan; dipanggil `k_posisi_segarkan`
 * setiap papan ditulis langsung di luar `k_set_kotak` (FEN, posisi awal). */
void
k_evaluasi_hitung_akumulasi(k_posisi *pos)
{
    if (pos == K_NULL)
        return;

    pos->eval_mg = 0;
    pos->eval_eg = 0;
    pos->eval_fase = 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];
        k_i64 mg;
        k_i64 eg;
        k_i32 fase;

        if (bidak == K_BIDAK_TAK_ADA)
            continue;

        k_kontribusi(kotak, bidak, &mg, &eg, &fase);
        pos->eval_mg += mg;
        pos->eval_eg += eg;
        pos->eval_fase += fase;
    }
}

/* sesuaikan akumulasi eval untuk satu perubahan kotak lama -> baru;
 * dipanggil `k_set_kotak` sehingga make/unmake menjaga pencacah tetap segar. */
void
k_evaluasi_sesuaikan(k_posisi *pos, k_u32 kotak, k_u8 lama, k_u8 baru)
{
    k_i64 mg;
    k_i64 eg;
    k_i32 fase;

    if (lama != K_BIDAK_TAK_ADA)
    {
        k_kontribusi(kotak, lama, &mg, &eg, &fase);
        pos->eval_mg -= mg;
        pos->eval_eg -= eg;
        pos->eval_fase -= fase;
    }

    if (baru != K_BIDAK_TAK_ADA)
    {
        k_kontribusi(kotak, baru, &mg, &eg, &fase);
        pos->eval_mg += mg;
        pos->eval_eg += eg;
        pos->eval_fase += fase;
    }
}

k_i64
k_evaluasi_putih(const k_posisi *pos)
{
    k_i32 fase = pos->eval_fase;

    if (fase < 0)
        fase = 0;
    if (fase > (k_i32)K_EVAL_FASE_MAKS)
        fase = (k_i32)K_EVAL_FASE_MAKS;

    return (pos->eval_mg * (k_i64)fase +
            pos->eval_eg * (k_i64)(K_EVAL_FASE_MAKS - (k_u32)fase)) /
           (k_i64)K_EVAL_FASE_MAKS;
}
