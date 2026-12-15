/* Kestrel MK1 — tabel gabungan evaluasi PSQT PeSTO per kode bidak.
 *
 * Nilai diturunkan dari tabel literal PeSTO (Ronald Friederih) lewat
 * publikasi chessprogramming.org, orientasi rank-1-first yang sama dengan
 * `pesto.go` pada Rodent-V: kotak a1 = 0 untuk putih. Satu entri per
 * (kode bidak, kotak) menyimpan material + PSQT per fase yang sudah
 * digabung, sudah bertanda sudut pandang putih (hitam dibalik baris
 * `kotak ^ 56` lalu dinegasi), ditambah sumbangan fase jenisnya —
 * persis hasil lookup lama, hanya diprahitung agar jalur make/unmake
 * cukup membaca satu entri per perubahan kotak.
 */
#ifndef KESTREL_CORE_EVALUASI_TABEL_H /* penjaga anti include-ganda */
#define KESTREL_CORE_EVALUASI_TABEL_H /* didefinisikan sekali per unit */

#include "core/inti/types.h"     /* k_i16/k_u8/k_usize */
#include "core/koordinat/kotak.h" /* K_KOTAK_JUMLAH */

/* banyak slot indeks kode bidak: kode = (warna << 3) | jenis berkisar
 * 0..15 (putih 1..6, hitam 9..14); slot 0/7/8/15 tak dipakai, nol. */
#define K_EVAL_KODE_SLOT ((k_usize)16)

/* total fase pembuka maksimum (semua bidak non-paon hadir, kedua sisi). */
#define K_EVAL_FASE_MAKS ((k_u32)24)

/* satu entri gabungan per kode bidak pada satu kotak, sudut pandang putih:
 * mg/eg = material + PSQT fase yang bersangkutan, sudah bertanda;
 * fase = sumbangan fase jenis (kuda/gajah 1, benteng 2, ratu 4, else 0);
 * sisip/cadangan = pengisi nol agar entri tepat 8 byte sehingga satu
 * muatan 64-bit membaca ketiga medan sekaligus dari cache line sama. */
typedef struct
{
    k_i16 mg;
    k_i16 eg;
    k_u8 fase;
    k_u8 sisip;
    k_u8 cadangan1; /* pengisi nol: genap 8 byte per entri */
    k_u8 cadangan2; /* pengisi nol: genap 8 byte per entri */
} k_eval_entri;

/* Atribut tautan tabel evaluasi: mesin ditautkan statis satu binari, jadi
 * tabel tak pernah diekspor dinamis — visibilitas tersembunyi membuat
 * kompilator menautkannya langsung (PC-relative) tanpa muat alamat lewat
 * GOT pada setiap lookup jalur panas make/unmake. Nilai tabel tak berubah;
 * ini murni cara penautan, bukan perubahan isi. */
#define K_EVAL_TERSENBUNYI __attribute__((visibility("hidden")))


/* tabel gabungan per kode bidak per kotak; CA: +bagus putih. */
extern const k_eval_entri k_eval_gabung[K_EVAL_KODE_SLOT][K_KOTAK_JUMLAH] K_EVAL_TERSENBUNYI;

#endif /* KESTREL_CORE_EVALUASI_TABEL_H */