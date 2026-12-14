/* Kestrel MK1 — evaluasi statis: material + PSQT ditaper per fase.
 *
 * Konvensi nilai (lihat docs/decisions/evaluasi/0004-eval-psqt-pesto.md):
 * - skor dalam centipawn (cp), sudut pandang PUTIH: positif = putih unggul;
 * - pencarian memakai `k_evaluasi_giliran` (relatif pihak berjalan);
 * - tidak ada tempo giliran — papan identik selalu bernilai sama.
 */
#ifndef KESTREL_CORE_EVALUASI_NILAI_H /* penjaga anti include-ganda */
#define KESTREL_CORE_EVALUASI_NILAI_H /* didefinisikan sekali per unit */

#include "core/inti/types.h"          /* k_i64, K_ALWAYS_INLINE */
#include "core/posisi/papan/papan.h"  /* k_posisi, K_PUTIH */
#include "core/evaluasi/tabel.h"      /* tabel gabungan per kode bidak untuk inline */

/* kontribusi satu bidak pada kotak tertentu, sudut pandang putih:
 * bidak hitam bertanda negatif dan indeks PSQT-nya dibalik baris.
 * Keduanya sudah tertanam di `k_eval_gabung` per kode bidak, jadi lookup
 * lama (empat tabel + tanda + balik baris) menyusut jadi satu entri.
 * Inline wajib: jalur make/unmake memanggilnya per perubahan kotak lewat
 * `k_set_kotak`, jadi panggilan eksternal per kotak tak boleh mendominasi
 * biaya pemeliharaan pencacah inkremental. Entri tepat 8 byte dibaca
 * sekali sebagai satu kata 64-bit (little-endian) lalu medan mg/eg/fase
 * diekstrak dari kata itu, mengganti tiga muatan medan terpisah. */
typedef k_u64 k_u64_alias __attribute__((may_alias)); /* baca entri sbg kata */
K_ALWAYS_INLINE void
k_kontribusi(k_u32 kotak, k_u8 bidak, k_i64 *mg, k_i64 *eg, k_i32 *fase)
{
    const k_u64 paket =
        *(const k_u64_alias *)&k_eval_gabung[(k_usize)bidak][(k_usize)kotak];

    *mg = (k_i64)(k_i16)paket;
    *eg = (k_i64)(k_i16)(paket >> 16);
    *fase = (k_i32)((paket >> 32) & 0xFFu);
}

/* skor penuh posisi dalam cp, sudut pandang putih (positif = putih unggul).
 * Inline wajib: pencarian membacanya di daun/qsearch lewat
 * `k_evaluasi_giliran`; interpolasi ini hanya aritmetika pencacah yang
 * sudah segar, jadi panggilan eksternal murni overhead. */
K_ALWAYS_INLINE k_i64
k_evaluasi_putih(const k_posisi *pos)
{
    k_i32 fase = pos->eval_fase;

    if (fase < 0)
        fase = 0;
    if (fase > (k_i32)K_EVAL_FASE_MAKS)
        fase = (k_i32)K_EVAL_FASE_MAKS;

    /* Aritmetika 32-bit cukup dan bit-identik: fase terpenjepit 0..24 dan
     * tiap kontribusi |mg| <= 1084, |eg| <= 994 dari 64 kotak, sehingga
     * tiap hasil kali jauh di bawah batas i32 (maks total sekitar 3,2 jt). */
    return ((k_i32)pos->eval_mg * fase +
            (k_i32)pos->eval_eg * (k_i32)(K_EVAL_FASE_MAKS - (k_u32)fase)) /
           (k_i32)K_EVAL_FASE_MAKS;
}

/* hitung ulang akumulasi eval dari seluruh papan; dipanggil setiap papan
 * ditulis langsung di luar `k_set_kotak` (FEN, posisi awal) oleh segarkan. */
void k_evaluasi_hitung_akumulasi(k_posisi *pos);

/* sesuaikan akumulasi eval untuk satu perubahan kotak lama -> baru;
 * dipanggil `k_set_kotak` sehingga make/unmake menjaga pencacah tetap segar.
 * Inline wajib: `k_set_kotak` mengubah 2-4 kotak per langkah pada jalur
 * make/unmake pencarian, sehingga lookup tabel harus menempel di pemanggil
 * agar alamat tabel bisa dipakai ulang antar perubahan kotak se-langkah. */
K_ALWAYS_INLINE void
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

/* skor relatif pihak yang berjalan; bentuk inilah yang dibaca search. */
K_ALWAYS_INLINE k_i64 k_evaluasi_giliran(const k_posisi *pos)
{
    k_i64 skor = k_evaluasi_putih(pos);

    return pos->giliran == K_PUTIH ? skor : -skor;
}

#endif /* KESTREL_CORE_EVALUASI_NILAI_H */