/* Kestrel — manajemen waktu pencarian.
 *
 * Strategi time management (sederhana, phase 1):
 * - Hard limit: `waktu_ms` (ms absolut). Pencarian HARUS berhenti sebelum ini.
 * - Soft limit: `waktu_soft_ms` (ms). Lewat di tengah iterasi (setelah
 *   iterasi pertama utuh), iterasi berjalan dibuang dan hasil iterasi
 *   paripurna sebelumnya dipakai; hard tetap batas keras absolut.
 * - Node limit: `nodes_maks` (hard cap simpul).
 * - Depth limit: `kedalaman_maks` (hard cap iterative deepening).
 *
 * Untuk fase NNUE nanti: akan ditambah "time allocation per move" berdasarkan
 * sisa waktu total, increment, move number, dll (Stockfish-style).
 *
 * Freestanding: pakai clock_gettime (host) / RTC (embedded) via abstraction.
 */
// #include "core/pencarian/waktu.h" (merged)
#include "core/pencarian/pencarian.h"
#include "core/inti/basic.h"
#include "core/inti/types.h"
#include "devices/host/system.h"

/* ============================================================
 * helper waktu (freestanding-compatible)
 * ============================================================ */

/* jam monotonic: `clock_gettime` via lapisan syscall host
 * (`devices/host/system.c` menangani perbedaan ABI aarch64/x86_64). */
#define K_CLOCK_MONOTONIC 1 /* CLOCK_MONOTONIC bernilai sama di kedua ABI */

k_u64
k_waktu_sekarang_ms(void)
{
    struct k_timespec ts;
    if (k_sys_clock_gettime(K_CLOCK_MONOTONIC, &ts) == 0)
    {
        return (k_u64)ts.tv_sec * 1000 + (k_u64)ts.tv_nsec / 1000000;
    }
    return 0;
}

/* ============================================================
 * alokasi waktu per langkah (placeholder untuk fase NNUE)
 * ============================================================ */

/* hitung budget waktu untuk langkah ini berdasarkan:
 * - sisa waktu total (ms)
 * - increment per langkah (ms)
 * - nomor langkah (1-based)
 * - sisa waktu lawan (ms) — opsional
 * return: budget ms untuk langkah ini (hard cap).
 *
 * SAAT INI: return `waktu_total / 30 + increment` (heuristik kasar).
 * AKAN DIGANTI: Stockfish-style time management di phase NNUE. */
k_u32
k_waktu_alokasi_per_langkah(k_u64 waktu_total_ms, k_u32 increment_ms, k_u32 nomor_langkah, k_u64 waktu_lawan_ms)
{
    K_IGNORE(nomor_langkah);
    K_IGNORE(waktu_lawan_ms);

    if (waktu_total_ms == 0)
    {
        return 0;
    }

    /* gunakan ~3% sisa waktu + increment */
    k_u64 budget = waktu_total_ms / 30 + increment_ms;

    /* cap: minimal 10ms, maksimal 50% sisa waktu */
    if (budget < 10)
        budget = 10;
    if (budget > waktu_total_ms / 2)
        budget = waktu_total_ms / 2;

    return (k_u32)budget;
}

/* ============================================================
 * cek apakah harus berhenti berdasarkan batas (dipakai di loop)
 * ============================================================ */

kbool
k_waktu_cek_batas(const k_batas_pencarian *batas, k_u64 elapsed_ms, k_u64 nodes)
{
    if (!batas)
    {
        return K_FALSE;
    }

    if (batas->waktu_ms && elapsed_ms >= batas->waktu_ms)
    {
        return K_TRUE;
    }
    if (batas->nodes_maks && nodes >= batas->nodes_maks)
    {
        return K_TRUE;
    }
    return K_FALSE;
}

/* ============================================================
 * cek soft limit (dipakai k_pencarian_cek_henti di tengah iterasi)
 * ============================================================ */

/* Helper murni: hanya membandingkan elapsed dengan soft. Kontrak
 * efektifnya — terhadap hard (soft < hard, atau hard tak dibatasi)
 * dan pengecualian iterasi pertama — ditegakkan pemanggilnya di
 * `k_pencarian_cek_henti`, bukan di sini. */

kbool
k_waktu_cek_soft(const k_batas_pencarian *batas, k_u64 elapsed_ms)
{
    if (!batas || !batas->waktu_soft_ms)
    {
        return K_FALSE;
    }
    return elapsed_ms >= batas->waktu_soft_ms;
}