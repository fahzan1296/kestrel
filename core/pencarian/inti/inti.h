/* Kestrel MK1 — deklarasi internal bagi inti pencarian (quiescence, negamax,
 * penilaian terminal).
 *
 * Header ini hanya dipakai di dalam folder core/pencarian: simbol yang sudah
 * publik ada di core/pencarian/pencarian.h dan tidak perlu diduplikasi.
 */
#ifndef K_PENCARIAN_INTI_H
#define K_PENCARIAN_INTI_H

#include "core/inti/basic.h"
#include "core/pencarian/pencarian.h"
#include "core/posisi/langkah/langkah.h"
#include "core/posisi/papan/papan.h"

/* kbool: posisi tanpa langkah legal adalah mate (dalam cek) atau bukan
 * (stalemate / variant lain). */
kbool k_pencarian_adalah_mate(const k_posisi *pos, const k_daftar_langkah *moves);

/* k_i64: skor posisi terminal; nilai <= K_MATE_SKOR berarti terminal,
 * nilai K_MATE_SKOR+1 adalah sentinel "bukan terminal". */
k_i64 k_pencarian_skor_terminal(const k_posisi *pos, const k_daftar_langkah *moves,
                                k_u32 ply);

#endif