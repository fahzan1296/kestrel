/* Kestrel MK1 — jaringan nilai int8 (NNUE sederhana) untuk evaluasi mesin.
 *
 * Kontrak biner berkas `.knn` (layout "KNN1") ditulis oleh repo data
 * (src/ekspor_biner.py) dan diuraikan modul ini:
 *
 *     0  : 4 byte  magic "KNN1"
 *     4  : u32     versi (k_MODEL_VERSI)
 *     8  : u32     H (unit tersembunyi, <= K_MODEL_H_MAKS)
 *     12 : u32     fitur (k_MODEL_FITUR = 770)
 *     16 : i32     skala1, skala2, bobot_hasil, cp_klip (Q0.20; cp_klip persis)
 *     32 : int8    w1[H * fitur]  (baris hidden, kolom fitur)
 *     .. : i32     b1[H]  (Q0.20)
 *     .. : int8    w2[2 * H]       (baris keluaran 0/1)
 *     .. : i32     b2[2]  (Q0.20)
 *
 * Fitur (sama persis dengan repo data src/fitur.py): 768 one-hot
 * (jenis*64 + kotak_relatif), jenis 0..5 = P N B R Q K putih, 6..11 hitam;
 * 768 giliran (1 hitam); 769 separuh (riwayat → selalu 0, determinisme).
 * Posisi selalu dinormalisasi ke sudut pandang pihak berjalan (mirror baris
 * + tukar warna bila hitam jalan), sehingga keluaran sudah relatif mover.
 * Semua aritmetika integer freestanding; tidak ada float/libc di jalur panas.
 */
#ifndef KESTREL_CORE_MODEL_MODEL_H /* penjaga anti include-ganda */
#define KESTREL_CORE_MODEL_MODEL_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h"     /* k_u8/k_i8/k_i32/k_i64/k_usize/kbool */
#include "core/posisi/papan/papan.h" /* k_posisi, K_BIDAK_*, K_KOTAK_JUMLAH */

/* magic biner "KNN1" (4 byte, lihat dokumen atas). */
#define K_MODEL_MAGIC0 ((k_u8)'K')
#define K_MODEL_MAGIC1 ((k_u8)'N')
#define K_MODEL_MAGIC2 ((k_u8)'N')
#define K_MODEL_MAGIC3 ((k_u8)'1')

#define K_MODEL_VERSI ((k_u32)1)       /* versi layout yang didukung mesin. */
#define K_MODEL_FITUR ((k_u32)770)     /* 768 fisik + giliran + separuh. */
#define K_MODEL_H_MAKS ((k_u32)256)    /* batas H agar stack accumulator tetap. */
#define K_MODEL_Q ((k_u8)20)           /* bit pecahan skala tetap Q0.20. */
#define K_MODEL_KEPALA_UKURAN ((k_usize)32) /* ukuran header .knn. */

/* model yang sudah diurai: hanya pointer + skala; tanpa alokasi. */
typedef struct
{
    const k_u8 *mentah;   /* berkas .knn mentah (dipinjam pemanggil). */
    k_usize ukuran;       /* ukuran buffer mentah. */
    k_u32 sembunyi;       /* H. */
    const k_i8 *w1;       /* [H][fitur] int8, baris = hidden. */
    const k_u8 *b1;       /* i32 Q0.20 per hidden (dibaca byte LE) */
    const k_i8 *w2;       /* [2][H] int8, baris = keluaran. */
    const k_u8 *b2;       /* i32 Q0.20 untuk 2 keluaran */
    k_i32 skala1;         /* Q0.20 dekuantisasi w1. */
    k_i32 skala2;         /* Q0.20 dekuantisasi w2. */
    k_i32 bobot_hasil;    /* Q0.20 bobot jalur keluaran 1. */
    k_i32 cp_klip;        /* pengali akhir -> cp (integer). */
} k_model;

/* Isi `m` dari buffer KNN1; false bila magic/versi/ukuran/H tak sah.
 * Tidak menyalin data: `m->mentah` menunjuk ke `mentah` (bertahan statis). */
kbool k_model_isi(k_model *m, const k_u8 *mentah, k_usize ukuran);

/* Evaluasi satu posisi (cp, sudut pandang pihak berjalan). `m` tak boleh NULL. */
k_i64 k_model_nilai(const k_model *m, const k_posisi *pos);

#endif /* KESTREL_CORE_MODEL_MODEL_H */