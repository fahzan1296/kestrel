/* Kestrel — deklarasi internal bagi inti pencarian (quiescence, negamax,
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

/* ============================================================
 * transposition table (TT) — lihat inti/tabel.c
 * ============================================================ */

/* flag jenis entri (batas nilai, dari sudut node). */
#define K_TT_KOSONG ((k_u8)0) /* slot belum terisi */
#define K_TT_EXAK ((k_u8)1)   /* skor tepat */
#define K_TT_LOWER ((k_u8)2)  /* skor = batas bawah (beta cutoff) */
#define K_TT_ATAS ((k_u8)3)   /* skor = batas atas (fail low) */

/* ukuran tabel default: 2^20 slot x 16 byte = 16 MiB .bss. Build khusus
 * (arena tinyai.run/WASI) mengecilkan lewat -DK_TT_LOG2 karena anggaran
 * memori arena dihitung dari total linear+data+code modul. */
#ifndef K_TT_LOG2
#define K_TT_LOG2 ((k_u32)20)
#endif
#define K_TT_UKURAN ((k_u32)(1u << K_TT_LOG2))
#define K_TT_MASK (K_TT_UKURAN - 1u)
#define K_TT_KEDALAMAN_MAKS ((k_u32)200)

/* baris tabel: 14 byte isi -> 16 byte dengan padding alignment. */
typedef struct
{
    k_u64 kunci;    /* Zobrist key penuh: verifikasi + indeks */
    k_u16 langkah;  /* langkah terbaik untuk ordering; 0 = tak ada */
    k_i16 skor;     /* cp; ±30000 cp muat i16 dengan ruang jarak mate */
    k_u8 kedalaman; /* kedalaman tersisa saat entri ditulis */
    k_u8 flag;      /* K_TT_* */
} k_entri_tabel;

void k_tt_bersihkan(void);
kbool k_tt_cari(k_u64 kunci, k_u32 ply, k_entri_tabel *keluaran);
void k_tt_simpan(k_u64 kunci, k_u16 langkah, k_i64 skor, k_u32 kedalaman,
                 k_u8 flag, k_u32 ply);
k_i64 k_tt_skor_baca(k_i16 skor, k_u32 ply);

#endif