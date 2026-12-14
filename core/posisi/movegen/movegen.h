/* Kestrel MK1 — generator langkah: daftar pseudo-legal, filter legalitas, perft.
 *
 * Alur data:
 * - `k_moves_pseudo` mengisi daftar langkah yang benar secara aturan lokal
 *   (setiap bidak bergerak sesuai jenisnya) tetapi belum tentu legal — boleh
 *   saja raja sendiri menjadi diserang (pin) atau bidak itu ilegal.
 * - `k_moves_sah` menyaring lewat make/unmake + deteksi serang pada raja
 *   sendiri; pemenangnya aman dipakai pencarian.
 * - `k_moves_perft` adalah pembuktian kebenaran eksperimental: jumlah simpul
 *   pohon langkah sampai kedalaman tertentu harus sama dengan angka acuan
 *   independen (lihat tests/kasus/case_movegen.c).
 */
#ifndef KESTREL_CORE_POSISI_MOVEGEN_H /* penjaga anti include-ganda */
#define KESTREL_CORE_POSISI_MOVEGEN_H /* didefinisikan sekali per unit */

#include "core/inti/basic.h"             /* k_u16/k_u64/k_u32, kbool */
#include "core/posisi/papan/papan.h"     /* k_posisi */
#include "core/posisi/langkah/langkah.h" /* encoding k_langkah_* */

/* batas aman langkah pseudo-legal satu posisi; posisi catur terdaftar
 * maksimum 218 langkah, 256 memberi margin tanpa biaya praktis. */
#define K_MOVE_MAKS ((k_u16)256)

/* daftar langkah tetap: tanpa alokasi dinamis (panjang = K_MOVE_MAKS). */
typedef struct
{
    k_u16 langkah[K_MOVE_MAKS]; /* isi langkah terkompresi 16-bit */
    k_u16 jumlah;               /* banyak langkah terisi */
} k_daftar_langkah;

/* isi `daftar` dengan semua langkah pseudo-legal pihak `pos->giliran`. */
void k_moves_pseudo(const k_posisi *pos, k_daftar_langkah *daftar);

/* salin hanya langkah legal ke `daftar`; kembalikan jumlahnya. Posisi
 * kembali ke keadaan semula (make/unmake selalu berpasangan) walau argumen
 * tidak const — legalitas hanya dapat diuji dengan mengeksekusi. */
k_u16 k_moves_sah(k_posisi *pos, k_daftar_langkah *daftar);

/* true bila raja pihak yang sedang berjalan diserang (posisi dalam cek). */
kbool k_posisi_dicek(const k_posisi *pos);

/* perft: jumlah simpul pohon langkah legal sampai `kedalaman` (0 = 1). */
k_u64 k_moves_perft(k_posisi *pos, k_u32 kedalaman);

#endif /* KESTREL_CORE_POSISI_MOVEGEN_H */