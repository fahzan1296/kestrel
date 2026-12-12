/* Kestrel MK1 — bitboard: mask utilitas dan tabel serangan klasik.
 *
 * Satu kotak = satu bit; a1 = bit 0 (lihat core/posisi/kotak.h). Tabel
 * serangan dibangun sekali saat runtime oleh `k_bb_init` (dipanggil otomatis
 * oleh setiap query) agar berkas ini tetap kecil dan deterministik; nanti
 * bisa ditukar dengan tabel `const` hasil generator tanpa mengubah pemakai.
 *
 * Catatan kinerja: `k_bb_serang_*` adalah jalur panas generator langkah;
 * bentuknya sengaja inline-able dan bebas alokasi (tanpa heap, tanpa libc).
 */
#ifndef KESTREL_CORE_POSISI_BITBOARD_H /* penjaga anti include-ganda */
#define KESTREL_CORE_POSISI_BITBOARD_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u64, k_u32, kbool */
#include "core/koordinat/kotak.h" /* K_KOTAK_JUMLAH, indeks kotak */

/* bit tunggal untuk kotak `kotak` (0..63); kotak > 63 dibungkus mod 64. */
#define K_BIT(kotak) (K_U64(1) << ((kotak) & (K_KOTAK_JUMLAH - 1)))

/* serangan pion: `putih` = true untuk pion putih (bergerak ke baris naik). */
k_u64 k_bb_serang_pion(k_u32 kotak, kbool putih);

/* serangan bidak non-slider (kuda, raja): tak tergantung occupancy. */
k_u64 k_bb_serang_kuda(k_u32 kotak);
k_u64 k_bb_serang_raja(k_u32 kotak);

/* serangan slider pada kotak `kotak` dengan occupancy `terisi`; kotak asal
 * tidak ikut dalam hasil, kotak bidak pemblok ikut (bisa diambil). */
k_u64 k_bb_serang_benteng(k_u64 terisi, k_u32 kotak);
k_u64 k_bb_serang_gajah(k_u64 terisi, k_u32 kotak);

/* mask garis penuh: berguna untuk pin, X-ray, dan deteksi segaris. */
k_u64 k_bb_lajur(k_u32 lajur);        /* seluruh kotak satu lajur */
k_u64 k_bb_baris(k_u32 baris);        /* seluruh kotak satu baris (rank) */
k_u64 k_bb_diagonal(k_u32 kotak);     /* diagonal utama yang memuat kotak */
k_u64 k_bb_antidiagonal(k_u32 kotak); /* anti-diagonal yang memuat kotak */

/* kotak di antara dua kotak pada garis lurus (kedua ujung tidak ikut);
 * 0 bila kedua kotak tidak segaris lurus/vertikal/diagonal. */
k_u64 k_bb_antara(k_u32 dari, k_u32 ke);

/* bangun tabel internal; idempoten, aman dipanggil berulang. */
void k_bb_init(void);
kbool k_bb_siap(void); /* true setelah tabel terbentuk */

#endif /* KESTREL_CORE_POSISI_BITBOARD_H */