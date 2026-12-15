/* Kestrel MK1 — static exchange evaluation (SEE) untuk quiescence.
 *
 * SEE menghitung hasil material bersih dari urutan tangkap-tertangkap
 * pada satu kotak tujuan dengan kedua pihak selalu menangkap memakai
 * bidak termurah yang tersedia, tanpa membuat langkah apa pun pada
 * posisi asli: seluruh pertukaran dimainkan di atas salinan bitboard
 * lokal (stack), sehingga bebas alokasi dan bebas efek samping.
 */
#ifndef KESTREL_CORE_PENCARIAN_QSEARCH_SEE_H /* penjaga anti include-ganda */
#define KESTREL_CORE_PENCARIAN_QSEARCH_SEE_H /* didefinisikan sekali per unit */

#include "core/inti/basic.h"        /* k_u16, k_i64 */
#include "core/posisi/papan/papan.h" /* k_posisi */

/* hasil pertukaran statis dari langkah `mv` pada `pos`, sudut pandang
 * pihak yang menjalankan langkah, dalam centipawn: positif berarti
 * pertukaran menguntungkan pihak itu (menang material bersih), negatif
 * berarti merugikan. Langkah bukan tangkapan (kotak tujuan kosong dan
 * bukan en-passant) bernilai 0. Promosi dihitung dengan bidak hasil
 * promosi sebagai bidak yang menempati kotak tujuan setelahnya;
 * bonus material promosi sendiri tidak ditambahkan pada keuntungan
 * awal, jadi nilai promosi-tangkap diremehkan secara konservatif —
 * pemakai tidak boleh memangkas langkah promosi berdasarkan SEE. */
k_i64 k_qsearch_lihat_pertukaran(const k_posisi *pos, k_u16 mv);

#endif /* KESTREL_CORE_PENCARIAN_QSEARCH_SEE_H */
