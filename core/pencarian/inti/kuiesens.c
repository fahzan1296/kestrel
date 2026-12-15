/* Kestrel MK1 — quiescence search: hanya capture, promo, dan jalan dari cek.
 *
 * Dipisahkan dari driver iterative deepening supaya aturan horizon (delta
 * pruning, stand pat) dapat dikembangkan tanpa membengkakkan pencarian.c.
 * Bila posisi dalam cek (dicek), semua langkah legal diperiksa (evasi) dan
 * stand-pat/delta pruning TIDAK diterapkan.
 */
#include "core/pencarian/inti/inti.h"
#include "core/evaluasi/nilai.h"
#include "core/posisi/eksekusi/eksekusi.h"
#include "core/posisi/movegen/movegen.h"
#include "core/pencarian/qsearch/see.h" /* k_qsearch_lihat_pertukaran (SEE) */

/* delta pruning margin di quiescence (cp) — skip capture jika gain material
 * (statik + delta) masih di bawah alpha. */
#define K_QS_DELTA ((k_i64)200)

/* margin SEE di quiescence (cp) — skip capture non-promosi bila hasil
 * pertukaran statisnya lebih buruk dari nol sebesar margin ini. Margin
 * kecil terbukti tidak aman pada posisi padat tangkapan (membalik
 * pilihan akar dan menggelembungkan node); margin ini hanya memangkas
 * bencana material setara ratu bertukar pion terbela. Langkah promosi,
 * simpul dalam cek (evasi), tangkapan yang memberi cek, dan tangkapan
 * oleh raja tidak pernah dipangkas SEE. */
#define K_QS_SEE_MIN ((k_i64)900)

/* nilai material kasar per jenis (indeks K_PION..K_RAJA) untuk pra-saring
 * SEE: hasil pertukaran tidak pernah lebih buruk daripada nilai korban
 * dikurangi penyerang, jadi hanya tangkapan yang penyerangnya jauh lebih
 * berharga daripada korban yang bisa melewati margin. Kelonggaran 200 cp
 * menutup varians PSQT per kotak. Pra-saring hanya melewati perhitungan
 * SEE — pemangkasan tetap diputuskan SEE sendiri. Tangkapan oleh raja
 * dikecualikan: SEE tidak menilai keamanan kotak raja maupun pin,
 * jadi SEE tidak boleh memveto langkah raja. */
static const k_i64 k_qs_nilai_kasar[7] = {0, 100, 300, 320, 500, 950, 20000};

static kbool
k_qs_perlu_see(const k_posisi *pos, k_u16 mv)
{
    const k_u8 penyerang = pos->papan[k_langkah_dari(mv)];
    if (penyerang == K_BIDAK_TAK_ADA || K_BIDAK_JENIS(penyerang) == K_RAJA)
    {
        return K_FALSE;
    }
    k_u32 jenis_korban;
    if (k_langkah_jenis(mv) == K_LANGKAH_EP)
    {
        jenis_korban = (k_u32)K_PION;
    }
    else
    {
        const k_u8 korban = pos->papan[k_langkah_ke(mv)];
        if (korban == K_BIDAK_TAK_ADA)
        {
            return K_FALSE; /* bukan tangkapan: tak ada yang dipertukarkan */
        }
        jenis_korban = K_BIDAK_JENIS(korban);
    }
    return k_qs_nilai_kasar[K_BIDAK_JENIS(penyerang)] -
               k_qs_nilai_kasar[jenis_korban] >
           K_QS_SEE_MIN - 200;
}

k_i64
k_pencarian_quiescence(k_pencarian *pc, k_i64 alpha, k_i64 beta, k_u32 ply)
{
    pc->info.qnodes++;
    pc->info.nodes++;

    /* batas kedalaman: evasi cek (semi-cek) tidak dibatasi kedalaman, jadi
     * wajib di-cap di sini agar rekursi tidak tak hingga. */
    if (ply >= K_PLY_MAKS)
    {
        return k_pencarian_evaluasi_giliran(pc, pc->posisi);
    }

    /* cek penghentian di awal qsearch */
    if (k_pencarian_cek_henti(pc))
    {
        return alpha; /* return best-so-far (conservative) */
    }

    /* update seldepth */
    if (ply > pc->info.seldepth)
    {
        pc->info.seldepth = ply;
    }
    /* probe TT di awal simpul qsearch, mengikuti pola negamax. Skor
     * EXAK dan batas ATAS hanya dipakai dari entri yang lebih dalam
     * dari qsearch (kedalaman > 0, hasil negamax). Batas LOWER
     * kedalaman 0 hanya dipakai pada ply >= 6: pada lapisan awal
     * qsearch nilai daun langsung memberi makan negamax sehingga
     * batas lama yang bergantung jendela (delta pruning di
     * keturunan) terlalu mudah membalikkan pilihan langkah; pada
     * lapisan capture lebih dalam batas itu tetap memangkas
     * transposisi. LOWER kedalaman 0 dikembalikan fail-hard ke beta
     * kini karena skor tersimpan adalah batas jendela lama. Entri
     * kedalaman 0 tetap berguna sebagai hash move. Store entri
     * kedalaman 0 dijaga dua hal: entri lama yang lebih dalam
     * (hasil negamax) tidak pernah ditimpa, dan simpul yang
     * capture-nya dipangkas delta pruning tidak menyimpan skor
     * akhir. Skor entri dipulihkan ke jarak mate pada `ply` kini
     * oleh k_tt_cari. */
    const k_i64 alpha_asli = alpha;
    k_u16 hash_move = K_LANGKAH_TAK_ADA;
    kbool boleh_simpan = K_TRUE;
    k_entri_tabel tt;
    if (k_tt_cari(pc->posisi->kunci, ply, &tt))
    {
        ++pc->info.tbhits;
        if (tt.kedalaman != 0 && tt.flag == K_TT_EXAK)
        {
            return tt.skor;
        }
        if (tt.flag == K_TT_LOWER && tt.skor >= beta &&
            (tt.kedalaman != 0 || ply >= 6))
        {
            return tt.kedalaman != 0 ? tt.skor : beta;
        }
        if (tt.kedalaman != 0 && tt.flag == K_TT_ATAS && tt.skor <= alpha)
        {
            return tt.skor;
        }
        if (tt.kedalaman != 0)
        {
            /* entri lama lebih dalam dari qsearch (0): jangan ditimpa */
            boleh_simpan = K_FALSE;
        }
        if (tt.langkah != K_LANGKAH_TAK_ADA)
        {
            hash_move = tt.langkah;
        }
    }

    /* posisi dalam cek: stand-pat ilegal -> evasi penuh (semua langkah
     * legal), tanpa delta pruning. Qsearch deeper cuma untuk cek ekstensi. */
    kbool dicek = k_posisi_dicek(pc->posisi);

    k_i64 skor_statis = 0; /* hanya dipakai bila tidak dalam cek */

    if (!dicek)
    {
        /* evaluasi statis (stand pat) */
        skor_statis = k_pencarian_evaluasi_giliran(pc, pc->posisi);

        /* beta cutoff dari stand-pat */
        if (skor_statis >= beta)
        {
            /* stand-pat saja sudah membuktikan batas bawah beta */
            if (boleh_simpan)
            {
                k_tt_simpan(pc->posisi->kunci, K_LANGKAH_TAK_ADA, beta, 0, K_TT_LOWER, ply);
            }
            return beta;
        }
        if (skor_statis > alpha)
        {
            alpha = skor_statis;
        }
    }

    /* generate: capture+promo, atau semua langkah legal saat dalam cek (evasi) */
    k_daftar_langkah daftar;
    /* hash move dari probe TT (bila ada) didahulukan saat pengurutan */
    k_u16 jumlah = k_pencarian_gen_urut(pc, pc->posisi, &daftar, dicek ? K_FALSE : K_TRUE, ply, hash_move);

    /* delta pruning: jika static score + delta < alpha, hanya promo lanjut.
     * Bila ada capture yang benar-benar terbuang, skor akhir simpul ini
     * bergantung pada jendela kini dan tidak disimpan sebagai entri TT. */
    kbool delta_terpicu = K_FALSE;
    if (!dicek && skor_statis + K_QS_DELTA < alpha)
    {
        k_u16 promo_idx = 0;
        for (k_u16 i = 0; i < jumlah; ++i)
        {
            k_u16 mv = daftar.langkah[i];
            if (k_langkah_promo(mv))
            {
                daftar.langkah[promo_idx++] = mv;
            }
        }
        if (promo_idx == 0)
        {
            return alpha;
        }
        delta_terpicu = promo_idx < jumlah;
        jumlah = promo_idx;
    }

    /* iterasi langkah; capture non-promosi yang SEE buktikan rugi
     * material dilewati tanpa rekursi, kecuali tangkapan yang memberi
     * cek (nilai taktisnya di luar pertukaran statis). Evasi cek dan
     * promosi selalu utuh. SEE hanya dihitung untuk kandidat dari
     * pra-saring material kasar. Bila SEE memangkas sesuatu, skor akhir
     * simpul bergantung pada jendela kini dan tidak disimpan ke TT —
     * pola yang sama dengan delta pruning di atas. */
    kbool see_terpicu = K_FALSE;
    k_u16 langkah_terbaik = K_LANGKAH_TAK_ADA;
    for (k_u16 i = 0; i < jumlah; ++i)
    {
        k_u16 mv = daftar.langkah[i];
        if (!dicek && !k_langkah_promo(mv) && k_qs_perlu_see(pc->posisi, mv) &&
            k_qsearch_lihat_pertukaran(pc->posisi, mv) < -K_QS_SEE_MIN)
        {
            k_undo undo_cek;
            k_eksekusi_make(pc->posisi, mv, &undo_cek);
            const kbool memberi_cek = k_posisi_dicek(pc->posisi);
            k_eksekusi_unmake(pc->posisi, mv, &undo_cek);
            if (!memberi_cek)
            {
                see_terpicu = K_TRUE;
                continue;
            }
        }
        k_undo undo;
        k_eksekusi_make(pc->posisi, mv, &undo);

        k_i64 skor = -k_pencarian_quiescence(pc, -beta, -alpha, ply + 1);

        k_eksekusi_unmake(pc->posisi, mv, &undo);

        if (skor >= beta)
        {
            if (boleh_simpan)
            {
                k_tt_simpan(pc->posisi->kunci, mv, beta, 0, K_TT_LOWER, ply);
            }
            return beta; /* beta cutoff */
        }
        if (skor > alpha)
        {
            alpha = skor;
            langkah_terbaik = mv;
        }
    }

    /* simpan hasil: langkah/stand-pat yang melewati alpha_asli adalah
     * skor eksak dalam jendela kini; selebihnya batas atas alpha_asli.
     * Terminal cek tanpa langkah legal (mate) tidak disimpan: nilai
     * mate tidak boleh berubah menjadi batas biasa di sini. Simpul
     * dengan delta pruning aktif juga tidak disimpan (lihat atas),
     * begitu pula simpul yang capture-nya dipangkas SEE. */
    if (boleh_simpan && !delta_terpicu && !see_terpicu && !(dicek && jumlah == 0))
    {
        if (alpha > alpha_asli)
        {
            k_tt_simpan(pc->posisi->kunci, langkah_terbaik, alpha, 0, K_TT_EXAK, ply);
        }
        else
        {
            k_tt_simpan(pc->posisi->kunci, hash_move, alpha_asli, 0, K_TT_ATAS, ply);
        }
    }

    return alpha;
}