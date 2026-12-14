/* Kestrel MK1 — kunci Zobrist: hash inkremental posisi.
 *
 * Tabel diturunkan dari PRNG determinis (benih tetap) sehingga nilai kunci
 * identik lintas host — prasyarat replay self-play & uji.
 * Dirawat statis di .bss (≈7.7 KB) untuk menghindari alokasi dinamis.
 */
#ifndef KESTREL_CORE_POSISI_EKSEKUSI_ZOBRIST_H /* penjaga include-ganda */
#define KESTREL_CORE_POSISI_EKSEKUSI_ZOBRIST_H /* sekali per unit terjemahan */

#include "core/inti/basic.h"        /* kbool, K_TRUE/K_FALSE */
#include "core/posisi/papan/papan.h" /* k_posisi, K_BIDAK_KODE, enum warna */

/* benih tetap turunan kunci; jangan diubah tanpa migrasi data self-play. */
#define K_ZOBRIST_BENIH ((k_u64)0x9E3779B97F4A7C15ULL)

/* bangun tabel; idempoten dan wajib dipanggil sebelum kunci dipakai. */
void k_zobrist_init(void);

/* true setelah k_zobrist_init berjalan. */
kbool k_zobrist_siap(void);

/* pastikan tabel terisi; idempoten dan murah dipanggil berulang. */
void k_zobrist_siapkan(void);

/* hitung kunci penuh dari `papan`/giliran/castling/ep dan simpan ke pos. */
k_u64 k_zobrist_kunci(k_posisi *pos);

/* kontribusi satu bidak di satu kotak (untuk update inkremental). */
k_u64 k_zobrist_bidak(k_u32 kotak, k_u8 bidak);

/* kontribusi giliran (hitam berjalan memodifikasi kunci). */
k_u64 k_zobrist_giliran(void);

/* kontribusi mask hak castling (0..15) pada tabel. */
k_u64 k_zobrist_castling(k_u8 hak);

/* kontribusi berkas en-passant (berkas 0..7; bukan kotak, agar stabil). */
k_u64 k_zobrist_ep(k_u32 berkas);

#endif /* KESTREL_CORE_POSISI_EKSEKUSI_ZOBRIST_H */