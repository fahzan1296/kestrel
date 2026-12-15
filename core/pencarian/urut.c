/* Kestrel MK1 — pengurutan langkah (move ordering).
 *
 * Strategi urutan (prioritas tinggi → rendah):
 * 1. Hash move (TT move) — N/A di fase ini (TT nanti)
 * 2. Winning captures (MVV-LVA: Most Valuable Victim - Least Valuable Attacker)
 * 3. Equal captures (MVV-LVA)
 * 4. Losing captures (MVV-LVA) — tetap dicoba karena bisa force mate
 * 5. Killer moves (2 per ply: killer[0] = terbaru, killer[1] = lama)
 * 6. Promotions (Ratu > Benteng > Gajah > Kuda)
 * 7. Quiet moves dengan history heuristic (butterfly)
 *
 * MVV-LVA scoring:
 *   skor = 10 * nilai_korban - nilai_penyerang
 *   nilai: P=100, N=300, B=325, R=500, Q=900, K=20000 (untuk sorting saja)
 *
 * History heuristic: butterfly boards per warna [dari][ke].
 *   bonus += depth^2 untuk best move
 *   penalty -= depth^2 untuk moves yang dicoba tapi gagal (bounded)
 *
 * Referensi: Stockfish MovePicker, CPW "Move Ordering"
 */
// #include "core/pencarian/urut.h" (merged into pencarian.h)
#include "core/pencarian/pencarian.h"
#include "core/posisi/papan/papan.h"
#include "core/posisi/langkah/langkah.h"
#include "core/posisi/movegen/movegen.h"
#include "core/inti/basic.h"

/* ============================================================
 * nilai bidak untuk MVV-LVA (centipawn, relatif)
 * ============================================================ */

static const k_i32 K_NILAI_BIDAK_MVV[8] = {
    0,      /* K_BIDAK_TAK_ADA */
    100,    /* PION */
    300,    /* KUDA */
    325,    /* GAJAH */
    500,    /* BENTENG */
    900,    /* RATU */
    20000,  /* RAJA (hanya untuk sorting, tidak ditangkap) */
    0       /* padding */
};

/* ============================================================
 * scoring langkah tunggal
 * ============================================================ */

k_i32
k_pencarian_skor_langkah(k_pencarian *pc, k_u16 langkah, const k_posisi *pos, k_u16 hash_move, k_u32 ply)
{
    K_IGNORE(pc);  /* digunakan untuk killer/history access */

    /* 1. Hash move (TT) — highest priority jika cocok */
    if (hash_move != K_LANGKAH_TAK_ADA && langkah == hash_move)
    {
        return 1000000; /* di atas semua */
    }

    k_u32 jenis = k_langkah_jenis(langkah);
    k_u32 dari = k_langkah_dari(langkah);
    k_u32 ke = k_langkah_ke(langkah);
    k_u8 penyerang = k_posisi_bidak_di(pos, dari);
    k_u8 korban = k_posisi_bidak_di(pos, ke);

    /* 2. Captures (MVV-LVA) */
    if (korban != K_BIDAK_TAK_ADA || k_langkah_promo(langkah))
    {
        k_i32 nilai_korban = 0;
        if (korban != K_BIDAK_TAK_ADA)
        {
            k_u8 j_korban = K_BIDAK_JENIS(korban);
            if (j_korban < 8)
            {
                nilai_korban = K_NILAI_BIDAK_MVV[j_korban];
            }
        }
        else if (k_langkah_promo(langkah))
        {
            /* promotion capture (EP capture): korban = pion */
            nilai_korban = 100;
        }

        k_i32 nilai_penyerang = 0;
        k_u8 j_penyerang = K_BIDAK_JENIS(penyerang);
        if (j_penyerang < 8)
        {
            nilai_penyerang = K_NILAI_BIDAK_MVV[j_penyerang];
        }

        /* MVV-LVA: 10 * victim - attacker */
        return 10000 + 10 * nilai_korban - nilai_penyerang;
    }

    /* 3. Promotions (non-capture) */
    if (k_langkah_promo(langkah))
    {
        /* prioritas promo: ratu > benteng > gajah > kuda */
        static const k_i32 K_PROMO_BONUS[9] = {
            0,
            0, 0, 0, 0, /* biasa, dobel, ep, rok */
            9000, /* promo kuda */
            9100, /* promo gajah */
            9200, /* promo benteng */
            9300  /* promo ratu */
        };
        return 9000 + K_PROMO_BONUS[jenis];
    }

    /* 4. Killer moves */
    if (ply < K_KEDALAMAN_MAKS)
    {
        if (pc->killer[ply][0] == langkah)
        {
            return 8000;
        }
        if (pc->killer[ply][1] == langkah)
        {
            return 7900;
        }
    }

    /* 5. Quiet moves: history heuristic (butterfly) */
    k_u8 warna = pos->giliran;
    k_i32 h = 0;
    if (warna < 2 && dari < 64 && ke < 64)
    {
        h = pc->history[warna][dari][ke];
    }
    /* clamp history ke range reasonable untuk sorting */
    if (h > 5000)
        h = 5000;
    if (h < -5000)
        h = -5000;
    return 5000 + h; /* 5000 base, history menambah/kurang */
}

static inline void k_urut_insertion(k_daftar_langkah *daftar, k_i32 *skor, k_u16 n)
{
    for (k_u16 i = 1; i < n; ++i)
    {
        k_u16 mv = daftar->langkah[i];
        k_i32 s = skor[i];
        k_u16 j = i;
        while (j > 0 && skor[j - 1] < s)
        {
            daftar->langkah[j] = daftar->langkah[j - 1];
            skor[j] = skor[j - 1];
            --j;
        }
        daftar->langkah[j] = mv;
        skor[j] = s;
    }
}

/* ============================================================
 * urutkan langkah yang sudah dihasilkan (insertion sort kecil)
 * ============================================================ */

/*
 * k_pencarian_urutkan — mengurutkan daftar langkah yang sudah ter-generate
 * secara in-place, dari skor tertinggi ke terendah (descending).
 *
 * Gunakan k_pencarian_skor_langkah() untuk setiap langkah, lalu urutkan
 * dengan insertion sort (efektif dan cepat untuk n <= 256).
 *
 * Proses pemisahan pembuatan (generate) dan pengurutan (urut):
 *   gen_urut()  : generate pseudo-legal/legal + filter (qsearch) + k_pencarian_urutkan()
 *   urutkan()   : hanya skor + sort, dipanggil langsung kalau daftar sudah siap
 */
void
k_pencarian_urutkan(k_pencarian *pc, const k_posisi *pos, k_daftar_langkah *daftar, k_u32 ply, k_u16 hash_move)
{
    /* skor setiap langkah */
    static k_i32 skor[K_MOVE_MAKS];
    for (k_u16 i = 0; i < daftar->jumlah; ++i)
    {
        skor[i] = k_pencarian_skor_langkah(pc, daftar->langkah[i], pos, hash_move, ply);
    }

    /* sort descending by score (insertion sort OK untuk n <= 256) */
    k_urut_insertion(daftar, skor, daftar->jumlah);
}

k_u16
k_pencarian_gen_urut(k_pencarian *pc, k_posisi *pos, k_daftar_langkah *daftar, kbool hanya_tangkap_promo, k_u32 ply, k_u16 hash_move)
{
    /* generate pseudo-legal dulu */
    if (hanya_tangkap_promo)
    {
        /* qsearch: generate all, filter nanti */
        k_moves_pseudo(pos, daftar);
        /* filter: hanya capture + promo */
        k_u16 j = 0;
        for (k_u16 i = 0; i < daftar->jumlah; ++i)
        {
            k_u16 mv = daftar->langkah[i];
            (void)k_langkah_jenis(mv); /* reservasi untuk future move filtering */
            k_u32 ke = k_langkah_ke(mv);
            k_u8 korban = k_posisi_bidak_di(pos, ke);
            if (korban != K_BIDAK_TAK_ADA || k_langkah_promo(mv))
            {
                daftar->langkah[j++] = mv;
            }
        }
        daftar->jumlah = j;
    }
    else
    {
        /* full width: legal moves only */
        daftar->jumlah = k_moves_sah(pos, daftar);
    }

    /* skor & urutkan daftar yang sudah ter-generate */
    k_pencarian_urutkan(pc, pos, daftar, ply, hash_move);

    return daftar->jumlah;
}

/* ============================================================
 * killer moves update
 * ============================================================ */

void
k_pencarian_killer_update(k_pencarian *pc, k_u16 langkah, k_u32 ply)
{
    if (ply >= K_KEDALAMAN_MAKS)
    {
        return;
    }
    /* jangan simpan capture/promo sebagai killer */
    if (k_langkah_promo(langkah))
    {
        return;
    }
    k_u32 ke = k_langkah_ke(langkah);
    /* cek apakah capture (butuh akses posisi — caller punya pos di pc->posisi) */
    k_u8 korban = k_posisi_bidak_di(pc->posisi, ke);
    if (korban != K_BIDAK_TAK_ADA)
    {
        return;
    }

    /* shift: killer[1] = killer[0], killer[0] = baru */
    if (pc->killer[ply][0] != langkah)
    {
        pc->killer[ply][1] = pc->killer[ply][0];
        pc->killer[ply][0] = langkah;
    }
}

/* ============================================================
 * history heuristic update (butterfly)
 * ============================================================ */

void
k_pencarian_history_update(k_pencarian *pc, const k_posisi *pos, k_u16 langkah, k_i32 bonus, k_u32 ply)
{
    K_IGNORE(ply); /* ply tidak dipakai langsung, bonus sudah depth-scaled */

    k_u32 dari = k_langkah_dari(langkah);
    k_u32 ke = k_langkah_ke(langkah);
    k_u8 warna = pos->giliran;

    if (warna >= 2 || dari >= 64 || ke >= 64)
    {
        return;
    }

    k_i32 *h = &pc->history[warna][dari][ke];
    *h += bonus;

    /* clamp agar tidak overflow & tetap berguna untuk sorting */
    if (*h > 30000)
        *h = 30000;
    if (*h < -30000)
        *h = -30000;
}