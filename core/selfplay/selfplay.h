/* Kestrel MK1 — self-play determinis: memainkan satu permainan penuh dengan
 * mesin sendiri dan merekam posisi + skor pencarian sebagai data latih.
 *
 * Kenapa buffer per permainan dan bukan tulis-saat-jalan: label hasil
 * permainan baru diketahui setelah langkah terakhir, sementara satu rekam
 * posisi perlu label itu. Jadi posisi (dan skornya) ditahan sampai permainan
 * berakhir, lalu ditulis sekali jalan. Batas 400 ply cukup jauh di atas
 * permainan terpanjang yang sah (batas ply = 300) dan tetap ~45 KiB buffer.
 *
 * Supervisi dipilih sedemikian rupa (skor pencarian + hasil permainan), bukan
 * hanya hasil, karena keduanya tersedia dari mesin tanpa hentian data eksternal
 * dan sudah cukup untuk melatih jaringan nilai.
 */
#ifndef KESTREL_CORE_SELFPLAY_H /* penjaga anti include-ganda */
#define KESTREL_CORE_SELFPLAY_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h"             /* k_u32, k_u8, kbool, K_ARRAY_LEN */
#include "core/posisi/papan/papan.h"     /* k_posisi */
#include "core/pencarian/pencarian.h"    /* k_pencarian, k_batas_pencarian */
#include "core/dataset/dataset.h"        /* k_dataset, K_HASIL_* */

/* batas ply permainan (buffer + batas keras game di atas aturan 50 langkah). */
#define K_SELFPLAY_PLY_MAKS ((k_u32)400)

/* batas kedalaman pencarian default per langkah (dipakai bila konfig 0). */
#define K_SELFPLAY_KEDALAMAN_BAWAAN ((k_u32)2)

/* konfigurasi satu permainan. */
typedef struct
{
    k_u32 kedalaman;  /* kedalaman maksimum pencarian per langkah (ply) */
    k_u32 ply_maks;   /* batas panjang permainan; setelah itu berhenti */
    k_u64 benih;      /* benih RNG pembukaan acak; 0 = pembukaan normal */
    k_u8  ply_acak;   /* banyak ply awal dimainkan acak sebelum pencarian */
    const k_model *model_putih;  /* model evaluasi sisi putih (0 = PSQT) */
    const k_model *model_hitam;  /* model evaluasi sisi hitam (0 = PSQT) */
} k_selfplay_konfig;

/* Catatan: benih berbeda menghasilkan permainan berbeda (dipakai untuk
 * variasi dataset); benih 0 memakai pembukaan normal. */

/* satu catatan: posisi saat itu + skor pencarian dari sisi berjalan. */
typedef struct
{
    k_posisi posisi;  /* salinan posisi (copy blok, tanpa FEN) */
    k_i32 skor;       /* skor pencarian cp dari sudut pandang berjalan */
} k_catatan_langkah;

/* penyangga catatan satu permainan (dipakai ulang antar permainan). */
typedef struct
{
    k_catatan_langkah catatan[K_SELFPLAY_PLY_MAKS]; /* antrian posisi */
    k_u32 jumlah;                                   /* catatan terisi */
} k_selfplay_penyangga;

/* ringkasan hasil permainan (untuk laporan + statistik pemanggil). */
typedef struct
{
    k_u32 ply;    /* banyak langkah yang dimainkan */
    k_u8 hasil;   /* K_HASIL_*: menang/seri/tak selesai */
} k_selfplay_ringkasan;

/* mainkan satu permainan mulai dari `awal` (posisi pemanggil tidak dimutasi),
 * catat setiap posisi non-terminal beserta skornya, lalu tulis semuanya ke
 * `ds` dengan hasil akhir. `pc` milik pemanggil (diisi bersih setiap permainan)
 * karena ukurannya ~33 KiB. Mengembalikan ringkasan hasil permainan. */
void k_selfplay_permainan(k_posisi *awal, const k_selfplay_konfig *konfig,
                          k_selfplay_penyangga *penyangga,
                          k_selfplay_ringkasan *ringkas, k_pencarian *pc,
                          k_dataset *ds);

#endif /* KESTREL_CORE_SELFPLAY_H */