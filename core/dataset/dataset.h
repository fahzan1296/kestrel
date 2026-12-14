/* Kestrel MK1 — penulis rekam data latih (pipa model, lihat
 * docs/architecture.md bagian "pipa data").
 *
 * Format biner berukuran tetap supaya bisa dibaca ulang oleh pelatih tanpa
 * pustaka: satu header, lalu N rekam identik, ditutup tanpa trailer (jumlah
 * rekam diturunkan dari panjang berkas). Header memuat nomor versi supaya
 * perubahan layout bisa ditolak pelatih, bukan salah dibaca.
 *
 * Semua rekam memuat FEN (bukan hanya Zobrist key) karena pelatih perlu
 * membangun fitur jaringan — key tunggal tidak bisa dibalik menjadi posisi.
 */
#ifndef KESTREL_CORE_DATASET_H /* penjaga anti include-ganda */
#define KESTREL_CORE_DATASET_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h"             /* tipe dasar: k_u64, k_i32, k_u32, kbool */
#include "core/posisi/papan/papan.h"     /* k_posisi, K_FEN_UKURAN */

/* penanda + versi format: 8 byte, dipakai sebagai pemeriksaan pertama. */
#define K_DATASET_PENANDA "KMRCDS01"     /* Kestrel MK1 rekam data, versi 01 */
/* nomor versi layout rekam; pelatih menolak berkas dengan versi lain. */
#define K_DATASET_VERSI ((k_u32)1)

/* ukuran header biner (byte): penanda + dua u32 + padding. */
#define K_DATASET_HEADER_UKURAN ((k_usize)32)

/* ukuran satu rekam (byte): tetap, dikunci _Static_assert di dataset.c. */
#define K_DATASET_REKAM_UKURAN ((k_usize)112)

/* hasil permainan dari sudut pandang absolut (bukan relatif side-to-move). */
#define K_HASIL_TAK_SELESAI ((k_u8)0) /* permainan berhenti karena batas ply (baseline harness) nilai benar */
#define K_HASIL_PUTIH ((k_u8)1)       /* putih menang */
#define K_HASIL_HITAM ((k_u8)2)       /* hitam menang */
#define K_HASIL_SERI ((k_u8)3)        /* seri: stalemate / 50 langkah */

/* satu rekam latih: posisi penuh (FEN) + label pencarian + hasil permainan.
 * Bidak kodeposisi disimpan sebagai teks agar pelatih bebas bahasanya. */
typedef struct
{
    k_u64 kunci;                  /* kunci Zobrist posisi (dedup/prefetch) */
    char fen[96];                 /* FEN, NUL-terminated; sisa dipadatkan 0 */
    k_i32 skor;                   /* skor pencarian cp, sudut pandang berjalan */
    k_u8 giliran;                 /* K_PUTIH/K_HITAM (duplikasi tak mengapa) */
    k_u8 hasil;                   /* K_HASIL_* permainan tempat rekam lahir */
    k_u8 ply;                     /* urutan langkah dalam permainan (0-based) */
    k_u8 cadangan;                /* perataan + ruang tumbuh format */
} k_rekam_posisi;

/* keadaan penulis: descriptor + penghitung rekam. Tanpa variabel global. */
typedef struct
{
    k_i32 fd;       /* descriptor berkas keluaran; <0 berarti belum dibuka */
    kbool terbuka; /* true bila k_dataset_mulai sukses */
    k_u64 jumlah;   /* banyak rekam yang sudah ditulis */
} k_dataset;

/* buka `path` untuk ditulis (truncate), tulis header, kembalikan true bila
 * berhasil. Gagal (path tak bisa dibuat) mengembalikan false. */
kbool k_dataset_mulai(k_dataset *ds, const char *path);

/* tambahkan satu rekam; abaikan bila ds belum terbuka (menjaga gen-1 sederhana
 * dan tak memecahkan alur self-play karena I/O). */
void k_dataset_rekam(k_dataset *ds, const k_posisi *pos, k_i32 skor, k_u8 hasil,
                     k_u32 ply);

/* tutup berkas; aman dipanggil ulang atau pada ds yang gagal dibuka. */
void k_dataset_selesai(k_dataset *ds);

#endif /* KESTREL_CORE_DATASET_H */