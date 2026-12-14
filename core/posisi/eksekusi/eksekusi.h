/* Kestrel MK1 — eksekusi langkah: make/unmake inkremental.
 *
 * Satu-satunya penulis `k_posisi` di luar pembacaan FEN. Setiap mutasi
 * memperbarui `papan`, `terisi[]`, `kunci` (Zobrist), hak castling, target
 * en-passant, hitungan separuh/penuh, dan giliran — tanpa alokasi.
 *
 * CATATAN: make/unmake TIDAK memeriksa legalitas. Pemeriksaan ada di modul
 * movegen (pin/check) serta k_eksekusi_boleh_* di bawah untuk castling.
 */
#ifndef KESTREL_CORE_POSISI_EKSEKUSI_H /* penjaga anti include-ganda */
#define KESTREL_CORE_POSISI_EKSEKUSI_H /* didefinisikan sekali per unit */

#include "core/inti/basic.h"                /* k_u16/k_u8/k_u64, kbool */
#include "core/posisi/papan/papan.h"        /* k_posisi */
#include "core/posisi/zobrist/zobrist.h"   /* k_zobrist_* */
#include "core/posisi/langkah/langkah.h"    /* encoding k_langkah_* */

/* informasi pemulihan untuk unmake (16 byte). */
typedef struct
{
    k_u16 langkah; /* langkah yang dieksekusi */
    k_u8 castling; /* hak castling sebelum */
    k_i8 ep;       /* target en-passant sebelum */
    k_u16 separuh; /* hitungan separuh sebelum */
    k_u8 sita;     /* kode bidak yang ditangkap di kotak tujuan (0 = tak ada) */
    k_u32 penuh;   /* nomor langkah penuh sebelum */
    k_u64 kunci;   /* kunci Zobrist sebelum */
} k_undo;

/* true bila raja sejajar boleh castling ke sisi raja (kosong + hak aman). */
kbool k_eksekusi_boleh_rok_k(const k_posisi *pos);

/* true bila raja sejajar boleh castling ke sisi ratu (kosong + hak aman). */
kbool k_eksekusi_boleh_rok_r(const k_posisi *pos);

/* true bila kotak `kotak` diserang pihak yang sedang menunggu giliran lawan. */
kbool k_eksekusi_disorang(const k_posisi *pos, k_u32 kotak);

/* eksekusi langkah; isi `undo` untuk pemulihan. Posisi harus legal. */
void k_eksekusi_make(k_posisi *pos, k_u16 langkah, k_undo *undo);

/* pulihkan posisi sebelum langkah memakai `undo`. */
void k_eksekusi_unmake(k_posisi *pos, k_u16 langkah, const k_undo *undo);

/* --- internal: dipakai bersama eksekusi.c dan pemulih.c --- */
/* tambah/hapus bidak di satu kotak, memutakhirkan turunan sekaligus. */
void k_set_kotak(k_posisi *pos, k_u32 kotak, k_u8 bidak);

/* geser benteng saat castling (balik = pemulihan alur berlawanan). */
void k_geser_benteng_rok(k_posisi *pos, k_u32 warna, k_u32 ke, kbool balik);

/* langkah kosong (null move) untuk null-move pruning: hanya berganti
 * giliran + menghapus target en-passant; hanya dipakai pencarian.
 * Batalkan dengan k_eksekusi_unmake(pos, K_LANGKAH_TAK_ADA, undo). */
void k_eksekusi_null(k_posisi *pos, k_undo *undo);

/* hash posisi saat ini (k_zobrist_kunci tanpa menulis ulang kunci). */
k_u64 k_eksekusi_kunci(const k_posisi *pos);

#endif /* KESTREL_CORE_POSISI_EKSEKUSI_H */