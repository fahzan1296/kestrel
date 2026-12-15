/* Kestrel MK1 — posisi catur: representasi satu posisi lengkap.
 *
 * Posisi disimpan sebagai mailbox 64 kotak (`papan`) plus occupancy bitboard
 * per warna (`terisi`) sebagai turunan yang disegarkan setiap mutasi.
 * Mailbox dipilih (bukan hanya bitboard per jenis) karena movegen legal
 * membutuhkan "bidak apa di kotak ini" — pertanyaan termurah di mailbox —
 * sementara evaluasi/search yang butuh kecepatan memakai bitboard serangan
 * dari `core/posisi/bitboard`.
 *
 * Semua bidang integer tetap (tipe dasar dari core/inti); posisi tinggal di
 * .bss/.data, tanpa heap, dan bisa di-`sizeof` untuk disalin blok.
 */
#ifndef KESTREL_CORE_POSISI_PAPAN_PAPAN_H /* penjaga include-ganda */
#define KESTREL_CORE_POSISI_PAPAN_PAPAN_H /* didefinisikan sekali per unit */

#include "core/inti/basic.h"      /* k_u8/k_u64/k_i32, kbool, K_SWAP */
#include "core/inti/types.h"      /* K_ARRAY_LEN */
#include "core/koordinat/kotak.h" /* K_KOTAK_JUMLAH, indeks kotak */
#include "core/posisi/bitboard/bitboard.h" /* K_BIT untuk mask castling */

/* --- identitas bidak --- */

#define K_BIDAK_TAK_ADA ((k_u8)0) /* kotak kosong */

/* jenis bidak; dipetakan urut agar perbandingan nilai = hierarki materi. */
typedef enum
{
    K_PION = 1,    /* pion */
    K_KUDA = 2,    /* kuda */
    K_GAJAH = 3,   /* gajah */
    K_BENTENG = 4, /* benteng */
    K_RATU = 5,    /* ratu */
    K_RAJA = 6     /* raja */
} k_jenis_bidak;

/* warna pemain; putih = 0 supaya indeks array langsung dipakai. */
typedef enum
{
    K_PUTIH = 0, /* pihak putih (jalan naik baris) */
    K_HITAM = 1  /* pihak hitam (jalan turun baris) */
} k_warna_bidak;

/* kode bidak = (warna << 3) | jenis; kompatibel aksara FEN PCN 'PNBRQK'. */
#define K_BIDAK_KODE(warna, jenis) ((k_u8)(((warna) << 3) | (jenis)))
#define K_BIDAK_WARNA(bidak) ((k_u8)((bidak) >> 3))     /* 0 putih, 1 hitam */
#define K_BIDAK_JENIS(bidak) ((k_u8)((bidak) & 7))      /* 0 = kosong */
#define K_BIDAK_LAWAN(warna) ((k_u8)((warna) ^ 1))      /* pihak berlawanan */
#define K_WARNA_LAWAN(warna) ((k_u8)((warna) ^ 1))      /* alias keterbacaan */

/* --- hak castling: satu bit per sudut (K = sisi raja, R = sisi ratu) --- */

#define K_HAK_PUTIH_K ((k_u8)1)   /* putih O-O */
#define K_HAK_PUTIH_R ((k_u8)2)   /* putih O-O-O */
#define K_HAK_HITAM_K ((k_u8)4)   /* hitam O-O */
#define K_HAK_HITAM_R ((k_u8)8)   /* hitam O-O-O */
#define K_HAK_SEMUA ((k_u8)15)    /* mask semua hak */
#define K_HAK_TAK_ADA ((k_u8)0)   /* castling tutup kedua sisi */

/* nilai en-passant "tidak ada": memakai k_i8 agar cocok -1..63 tanpa dibahas. */
#define K_EP_TAK_ADA ((k_i8)-1)

/* ukuran buffer FEN yang aman: posisi penuh ~90 aksara + pelengkap. */
#define K_FEN_UKURAN ((k_usize)128)

/* --- struktur posisi --- */

typedef struct
{
    k_u8 papan[K_KOTAK_JUMLAH]; /* kode bidak per kotak, K_BIDAK_TAK_ADA = kosong */
    k_u8 giliran;               /* warna yang berjalan: K_PUTIH/K_HITAM */
    k_u8 castling;              /* mask K_HAK_* */
    k_i8 ep;                    /* kotak target en-passant atau K_EP_TAK_ADA */
    k_u16 separuh;              /* hitungan aturan 50 langkah */
    k_u32 penuh;                /* nomor langkah penuh, mulai 1 */
    k_u64 terisi[2];            /* occupancy per warna (turunan, segar tiap ubah) */
    k_u64 kunci; /* hash Zobrist posisi, dirawat inkremental oleh eksekusi */
    k_i64 eval_mg;              /* akumulasi PSQT mg sudut pandang putih (inkremental) */
    k_i64 eval_eg;              /* akumulasi PSQT eg sudut pandang putih (inkremental) */
    k_i32 eval_fase;            /* jumlah fase permainan dari pencacah inkremental */
} k_posisi;

/* --- API --- */

/* segarkan occupancy `terisi[]` dari `papan` (dipanggil setiap mutasi). */
void k_posisi_segarkan(k_posisi *pos);

/* true bila buffer berisi FEN sah; posisi terisi penuh saat sukses. */
kbool k_fen_baca(k_posisi *pos, const char *fen);

/* tulis FEN posisi ke `keluaran` (pastilah K_FEN_UKURAN); NUL-terminated. */
void k_fen_tulis(const k_posisi *pos, char *keluaran, k_usize ukuran);

/* muat posisi awal standar; selalu sukses. */
void k_posisi_awal(k_posisi *pos);

/* kosongkan papan + matikan semua state tambahan (occupancy ikut kosong). */
void k_posisi_kosong(k_posisi *pos);

/* utilitas pemeriksaan: warna bidak di kotak, 0 = kosong. */
k_u8 k_posisi_bidak_di(const k_posisi *pos, k_u32 kotak);

/* kode bidak dari aksara FEN ('P','n','.', ...); K_BIDAK_TAK_ADA bila tak sah. */
k_u8 k_bidak_dari_aksara(k_i32 aksara);

/* aksara FEN dari kode bidak ('P'..'K', '.' = kosong, '?' = kode tak sah). */
k_i32 k_bidak_ke_aksara(k_u8 bidak);

#endif /* KESTREL_CORE_POSISI_PAPAN_PAPAN_H */