/* Kestrel MK1 — koordinat kotak papan dan konversi karakter FEN.
 *
 * Konvensi indeks: a1 = 0 (bit terendah bitboard), h1 = 7, a8 = 56, h8 = 63.
 * FEN memakai huruf lajur ('a'..'h') lalu angka baris ('1'..'8'); konversi
 * huruf itu terisolasi di modul ini, modul lain hanya memakai angka.
 * File ini hidup di `core/koordinat/`: koordinat kotak dipisahkan dari tabel
 * serangan yang ada di `core/posisi/`.
 */
#ifndef KESTREL_CORE_KOORDINAT_KOTAK_H /* penjaga anti include-ganda */
#define KESTREL_CORE_KOORDINAT_KOTAK_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u32, kbool */

#define K_KOTAK_TAK_SAH ((k_u32)64) /* hasil bila masukan di luar papan */
#define K_KOTAK_JUMLAH ((k_u32)64)  /* banyaknya kotak papan */
#define K_LAJUR_JUMLAH ((k_u32)8)   /* a..h */
#define K_BARIS_JUMLAH ((k_u32)8)   /* 1..8 */

/* nama kotak = nilai indeks bit, ditulis eksplisit agar kode gerak terbaca. */
typedef enum
{
    K_A1, K_B1, K_C1, K_D1, K_E1, K_F1, K_G1, K_H1,
    K_A2, K_B2, K_C2, K_D2, K_E2, K_F2, K_G2, K_H2,
    K_A3, K_B3, K_C3, K_D3, K_E3, K_F3, K_G3, K_H3,
    K_A4, K_B4, K_C4, K_D4, K_E4, K_F4, K_G4, K_H4,
    K_A5, K_B5, K_C5, K_D5, K_E5, K_F5, K_G5, K_H5,
    K_A6, K_B6, K_C6, K_D6, K_E6, K_F6, K_G6, K_H6,
    K_A7, K_B7, K_C7, K_D7, K_E7, K_F7, K_G7, K_H7,
    K_A8, K_B8, K_C8, K_D8, K_E8, K_F8, K_G8, K_H8
} k_kotak;

k_u32 k_kotak_buat(k_u32 baris, k_u32 lajur);        /* baris 0 = baris rank 1 */
k_u32 k_kotak_baris(k_u32 kotak);                    /* 0..7, 0 = rank 1 */
k_u32 k_kotak_lajur(k_u32 kotak);                    /* 0..7, 0 = lajur a */
kbool k_kotak_sah(k_u32 kotak);                      /* true bila 0..63 */
k_u32 k_kotak_dari_karakter(char lajur, char baris); /* huruf lajur + angka baris */
k_u32 k_kotak_dari_teks(const char *teks);           /* "e4" → indeks 28 */
void k_kotak_ke_teks(k_u32 kotak, char *keluaran);   /* tulis "e4" + NUL */

#endif /* KESTREL_CORE_KOORDINAT_KOTAK_H */