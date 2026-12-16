/* Kestrel — pencarian alpha-beta + quiescence + iterative deepening.
 *
 * Arsitektur (lihat docs/decisions/pencarian/0005-pencarian-alpha-beta-tabel-transposisi.md):
 * - Negamax framework dengan alpha-beta pruning (standar Stockfish-style)
 * - Quiescence search: captures + promotions + checks (menghindari horizon effect)
 * - Move ordering: MVV-LVA (captures), killer moves, history heuristic
 * - Iterative deepening dengan time management (hard/soft limit)
 * - Transposition table: TIDAK di tahap ini (phase NNUE)
 * - Seluruh state pencarian di struct `k_pencarian`; tidak ada variabel global.
 *
 * API utama:
 *   k_pencarian_inisialisasi(&pencarian);     // sekali per program
 *   k_pencarian_mulai(&pencarian, &pos, &batas); // cari langkah terbaik
 *   k_pencarian_hentikan(&pencarian);         // opsional: sinyal stop eksternal
 *
 * Hasil:
 *   pencarian->hasil.langkah_terbaik  : langkah terpilih (0 = tidak ada)
 *   pencarian->hasil.skor             : skor dari sudut pandang pihak berjalan (cp)
 *   pencarian->hasil.kedalaman        : kedalaman pencarian tercapai (ply)
 *   pencarian->info.nodes             : total simpul dikunjungi
 *   pencarian->info.nps               : simpul per detik (akhir pencarian)
 *   pencarian->info.seldepth          : kedalaman maksimum tercapai
 *   pencarian->info.waktu_ms          : waktu yang digunakan (ms)
 */
#ifndef KESTREL_CORE_PENCARIAN_H /* penjaga anti include-ganda */
#define KESTREL_CORE_PENCARIAN_H /* didefinisikan sekali per unit */

#include "core/inti/basic.h"             /* tipe dasar, K_ALWAYS_INLINE */
#include "core/inti/types.h"             /* k_i64, k_u64, k_usize, k_u32 */
#include "core/posisi/papan/papan.h"     /* k_posisi */
#include "core/posisi/langkah/langkah.h" /* k_u16, K_LANGKAH_TAK_ADA */
#include "core/posisi/movegen/movegen.h" /* k_daftar_langkah */
#include "core/evaluasi/nilai.h"        /* k_evaluasi_giliran */
#include "core/model/model.h"           /* k_model, k_model_nilai */

/* ============================================================
 * konstanta evaluasi & batas pencarian
 * ============================================================ */

/* skor "infinity" (checkmate) dalam cp — cukup jauh dari evaluasi materi. */
#define K_MATE_SKOR ((k_i64)30000)

/* skor dekat mate: MATE_SKOR - ply (semakin cepat mate semakin baik). */
#define K_MATE_DALAM(ply) ((k_i64)(K_MATE_SKOR - (ply)))

/* kedalaman maksimum pencarian (hard cap untuk stack safety). */
#define K_KEDALAMAN_MAKS ((k_u32)128)

/* batas keras ply: quiescence evasi cek yang tak dibatasi kedalaman;
 * jaga agar indeks killer/history tetap in-bounds dan stack terbatas. */
#define K_PLY_MAKS ((k_u32)128)

/* nilai skor untuk posisi draw (stalemate, repetisi, 50-move, dll). */
#define K_DRAW_SKOR ((k_i64)0)

/* ============================================================
 * struktur hasil & info pencarian
 * ============================================================ */

typedef struct
{
    k_u16 langkah_terbaik; /* langkah terpilih; 0 = tidak ada (mate/stalemate) */
    k_i64 skor;            /* skor posisi dari sudut pandang pihak berjalan (cp) */
    k_u32 kedalaman;       /* kedalaman iteratif tercapai (ply) */
    kbool selesai;         /* true jika pencarian selesai normal (bukan dihentikan) */
} k_hasil_pencarian;

typedef struct
{
    k_u64 nodes;       /* total simpul dikunjungi (termasuk qsearch) */
    k_u64 qnodes;      /* simpul di quiescence saja */
    k_u32 seldepth;    /* kedalaman maksimum tercapai (ply) */
    k_u32 waktu_ms;    /* waktu terpakai (ms) */
    k_u64 nps;         /* nodes per second (0 jika waktu < 1 ms) */
    k_u32 tbhits;      /* transposition table hits (0 di fase ini) */
} k_info_pencarian;

/* ============================================================
 * batas waktu / node (diteruskan ke k_pencarian_mulai)
 * ============================================================ */

typedef struct
{
    k_u32 waktu_ms;     /* batas keras waktu (ms); 0 = tidak dibatasi waktu */
    k_u32 waktu_soft_ms; /* batas lunak (ms); lewat di tengah iterasi -> iterasi berjalan dibuang, iterasi paripurna sebelumnya dilaporkan */
    k_u64 nodes_maks;   /* batas keras simpul; 0 = tidak dibatasi node */
    k_u32 kedalaman_maks; /* batas kedalaman iteratif; 0 = tidak dibatasi */
} k_batas_pencarian;

/* ============================================================
 * state pencarian utuh (dialokasi pemakai, tidak ada global)
 * ============================================================ */

typedef struct
{
    /* input (di-set sebelum k_pencarian_mulai) */
    k_posisi *posisi;           /* posisi root (akan dimutasi, caller restore) */
    const k_batas_pencarian *batas; /* batas waktu/node/kedalaman */
    const k_model *model;      /* jaringan nilai int8; NULL = PSQT (nilai.h) */

    /* output (di-set oleh k_pencarian_mulai) */
    k_hasil_pencarian hasil;
    k_info_pencarian info;

    /* internal: killer moves [kedalaman][2] — dua killer per ply */
    k_u16 killer[K_KEDALAMAN_MAKS][2];

    /* internal: history heuristic [warna][64][64] — butterfly boards */
    k_i32 history[2][64][64];

    /* internal: flag penghentian (di-set k_pencarian_hentikan atau timeout) */
    kbool dihentikan;

    /* internal: kedalaman root saat ini (untuk killer/history indexing) */
    k_u32 kedalaman_root;

    /* internal: waktu mulai (ms epoch, di-set di mulai) */
    k_u64 waktu_mulai_ms;
} k_pencarian;

/* ============================================================
 * API publik
 * ============================================================ */

/* inisialisasi state pencarian (kosongkan killer/history, set default).
 * dipanggil sekali per program atau sebelum sesi pencarian baru. */
void k_pencarian_inisialisasi(k_pencarian *pc);

/* mulai pencarian iteratif deepening hingga batas tercapai.
 * - `posisi` akan DIMUTASI selama pencarian (make/unmake); caller wajib
 *   memulihkan sendiri jika perlu (mis. salin posisi sebelum panggil).
 * - `batas` boleh NULL (tanpa batas selain K_KEDALAMAN_MAKS).
 * - non-blocking terhadap sinyal eksternal; cek `k_pencarian_cek_henti`
 *   di titik-titik aman (tengah iterasi tiap 2048 node, awal qsearch).
 * - mengembalikan `langkah_terbaik` via `pc->hasil.langkah_terbaik`. */
void k_pencarian_mulai(k_pencarian *pc, k_posisi *posisi, const k_batas_pencarian *batas);

/* sinyal penghentian eksternal (mis. dari thread waktu / UI).
 * aman dipanggil kapan saja; pencarian berhenti di titik aman berikutnya. */
void k_pencarian_hentikan(k_pencarian *pc);

/* cek apakah pencarian seharusnya berhenti (waktu/node/hentikan).
 * dipanggil di loop iteratif deepening dan awal quiescence; batas yang
 * terlampaui dikunci ke flag `dihentikan` agar abort merambat antar frame.
 * Batas lunak ditegakkan di sini juga — sampel tiap 2048 node seperti
 * batas keras — sehingga iterasi yang sedang berjalan berhenti segera
 * setelah soft terlampaui, bukan menunggu iterasi itu selesai; langkah
 * terbaik iterasi paripurna sebelumnya yang dilaporkan. Iterasi pertama
 * selalu selesai utuh (cadangan langkah), dan soft hanya efektif bila
 * soft < hard atau hard tak dibatasi (0): bila soft >= hard yang tak
 * konsisten, hard tetap batas keras absolut. */
kbool k_pencarian_cek_henti(k_pencarian *pc);

/* waktu monoton kini dalam milidetik (dipakai driver + batas waktu). */
k_u64 k_waktu_sekarang_ms(void);

/* cek batas lunak murni: true bila `waktu_soft_ms` diatur dan
 * `elapsed_ms` mencapai soft itu; false bila batas NULL / soft 0.
 * Apakah soft efektif (terhadap hard dan iterasi pertama) diputuskan
 * `k_pencarian_cek_henti`, bukan helper ini. */
kbool k_waktu_cek_soft(const k_batas_pencarian *batas, k_u64 elapsed_ms);

/* ============================================================
 * API internal (untuk test & modul terkait)
 * ============================================================ */

/* negamax alpha-beta pada kedalaman `kedalaman` (ply tersisa).
 * `alpha`/`beta` adalah batas jendela (alpha < beta).
 * `ply` adalah kedalaman dari root (0 = root) untuk scoring mate.
 * mengembalikan skor dari sudut pandang pihak berjalan. */
k_i64 k_pencarian_negamax(k_pencarian *pc, k_i64 alpha, k_i64 beta, k_u32 kedalaman, k_u32 ply);

/* quiescence search: captures + promotions + checks saja.
 * `alpha`/`beta` window; `ply` untuk mate scoring.
 * mengembalikan skor stabil (tanpa horizon effect). */
k_i64 k_pencarian_quiescence(k_pencarian *pc, k_i64 alpha, k_i64 beta, k_u32 ply);

/* evaluasi statis dari sudut pandang pihak berjalan (cp).
 * dua backend: bila pc->model != NULL pakai jaringan nilai int8
 * (k_model_nilai); jika NULL, pakai PSQT via k_evaluasi_giliran. */
static inline k_i64
k_pencarian_evaluasi_giliran(const k_pencarian *pc, const k_posisi *pos)
{
    if (pc->model != 0)
        return k_model_nilai(pc->model, pos);
    return k_evaluasi_giliran(pos);
}

/* generate & urutkan langkah untuk node non-root (quiescence pakai subset).
 * `hanya_tangkap_promo` = true untuk qsearch (hanya capture + promo).
 * `hash_move` = move dari transposition table (K_LANGKAH_TAK_ADA bila tak ada),
 * dipakai sebagai langkah paling diutamakan (TT move). */
k_u16 k_pencarian_gen_urut(k_pencarian *pc, k_posisi *pos, k_daftar_langkah *daftar, kbool hanya_tangkap_promo, k_u32 ply, k_u16 hash_move);

/* urutkan in-place daftar langkah yang sudah tergenerate (MVV-LVA + killer
 * + history; TT move didahulukan lewat `hash_move`).
 * `daftar` tidak digenerate ulang di sini — dipakai negamax agar daftar
 * legal hasil pengecekan terminal (materi/mate) dipakai ulang tanpa
 * movegen kedua, sehingga panas (hot) tanpa duplikasi simpul. */
void k_pencarian_urutkan(k_pencarian *pc, const k_posisi *pos, k_daftar_langkah *daftar, k_u32 ply, k_u16 hash_move);

/* skor langkah untuk pengurutan (MVV-LVA + killer + history).
 * return: skor urutan (lebih besar = lebih baik dicoba dulu). */
k_i32 k_pencarian_skor_langkah(k_pencarian *pc, k_u16 langkah, const k_posisi *pos, k_u16 hash_move, k_u32 ply);

/* update killer moves setelah cutoff. */
void k_pencarian_killer_update(k_pencarian *pc, k_u16 langkah, k_u32 ply);

/* update history heuristic setelah cutoff (butterfly: +depth^2 untuk pemenang,
 * -depth^2 untuk yang dicoba tapi gagal). */
void k_pencarian_history_update(k_pencarian *pc, const k_posisi *pos, k_u16 langkah, k_i32 bonus, k_u32 ply);

#endif /* KESTREL_CORE_PENCARIAN_H */