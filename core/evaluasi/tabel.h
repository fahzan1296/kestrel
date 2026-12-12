/* Kestrel MK1 — tabel PSQT PeSTO + konstanta fase permainan.
 *
 * Isi tabel disalin verbatim dari sumber acuan PeSTO (Ronald Friederih) lewat
 * publikasi chessprogramming.org, orientasi rank-1-first yang sama dengan
 * `pesto.go` pada Rodent-V: kotak a1 = 0 untuk putih; bidak hitam dibalik
 * baris (`kotak ^ 56`). Nilai PSQT dan material disimpan terpisah agar
 * tabelnya tetap literal apa adanya (tanpa aritmetika tangan saat transkripsi)
 * dan digabung saat lookup — lihat core/evaluasi/nilai.c.
 */
#ifndef KESTREL_CORE_EVALUASI_TABEL_H /* penjaga anti include-ganda */
#define KESTREL_CORE_EVALUASI_TABEL_H /* didefinisikan sekali per unit */

#include "core/inti/types.h"     /* k_i16/k_u8/k_usize */
#include "core/koordinat/kotak.h" /* K_KOTAK_JUMLAH */

/* banyak slot indeks jenis: enum K_PION..K_RAJA = 1..6, slot 0 tak dipakai. */
#define K_EVAL_JENIS_SLOT ((k_usize)7)

/* total fase pembuka maksimum (semua bidak non-paon hadir, kedua sisi). */
#define K_EVAL_FASE_MAKS ((k_u32)24)

/* pembalikan baris: kotak putih a1(0)..h8(63) <-> tampilan hitam. */
#define K_EVAL_BALIK(kotak) ((k_u32)(kotak) ^ (K_KOTAK_JUMLAH - 8))

/* PSQT per jenis bidak, sudut pandang putih, a1 = 0; CA: +bagus putih. */
extern const k_i16 k_eval_psqt_mg[K_EVAL_JENIS_SLOT][K_KOTAK_JUMLAH];
extern const k_i16 k_eval_psqt_eg[K_EVAL_JENIS_SLOT][K_KOTAK_JUMLAH];

/* nilai material per jenis, centipawn, tengah/akhir permainan. */
extern const k_i16 k_eval_mg_materi[K_EVAL_JENIS_SLOT];
extern const k_i16 k_eval_eg_materi[K_EVAL_JENIS_SLOT];

/* sumbangan fase per jenis: kuda/gajah 1, benteng 2, ratu 4, pion/raja 0. */
extern const k_u8 k_eval_fase_naik[K_EVAL_JENIS_SLOT];

#endif /* KESTREL_CORE_EVALUASI_TABEL_H */