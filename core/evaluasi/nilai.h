/* Kestrel MK1 — evaluasi statis: material + PSQT ditaper per fase.
 *
 * Konvensi nilai (lihat docs/decisions/0004-eval-psqt-pesto.md):
 * - skor dalam centipawn (cp), sudut pandang PUTIH: positif = putih unggul;
 * - pencarian memakai `k_evaluasi_giliran` (relatif pihak berjalan);
 * - tidak ada tempo giliran — papan identik selalu bernilai sama.
 */
#ifndef KESTREL_CORE_EVALUASI_NILAI_H /* penjaga anti include-ganda */
#define KESTREL_CORE_EVALUASI_NILAI_H /* didefinisikan sekali per unit */

#include "core/inti/types.h"         /* k_i64, K_ALWAYS_INLINE */
#include "core/posisi/papan/papan.h" /* k_posisi, K_PUTIH */

/* skor penuh posisi dalam cp, sudut pandang putih (positif = putih unggul). */
k_i64 k_evaluasi_putih(const k_posisi *pos);

/* hitung ulang akumulasi eval dari seluruh papan; dipanggil setiap papan
 * ditulis langsung di luar `k_set_kotak` (FEN, posisi awal) oleh segarkan. */
void k_evaluasi_hitung_akumulasi(k_posisi *pos);

/* sesuaikan akumulasi eval untuk satu perubahan kotak lama -> baru;
 * dipanggil `k_set_kotak` sehingga make/unmake menjaga pencacah tetap segar. */
void k_evaluasi_sesuaikan(k_posisi *pos, k_u32 kotak, k_u8 lama, k_u8 baru);

/* skor relatif pihak yang berjalan; bentuk inilah yang dibaca search. */
K_ALWAYS_INLINE k_i64 k_evaluasi_giliran(const k_posisi *pos)
{
    k_i64 skor = k_evaluasi_putih(pos);

    return pos->giliran == K_PUTIH ? skor : -skor;
}

#endif /* KESTREL_CORE_EVALUASI_NILAI_H */