/* Kestrel MK1 — loop protokol UCI untuk arena tinyai.run (WASI preview1).
 *
 * Arena hanya mengirim empat perintah: uci, isready, position
 * (startpos/fen + moves), go movetime 100; tanpa setoption/ucinewgame/
 * stop. Proses segar per game, jadi tak ada state yang perlu bertahan
 * antar game; TT dibersihkan tiap pencarian oleh k_pencarian_mulai.
 *
 * Waktu: movetime arena diukur dalam instruksi yang tervirtualkan;
 * jam monoton WASI mengikuti metrik yang sama, jadi pencarian membatasi
 * diri pada 80% movetime (keras) dan ~60% (lunak) dengan jitter ±10%
 * dari benih entropi arena agar permainan antar game tidak identik.
 * Ilegal/tanpa langkah = bestmove (none); anotasi arena membaca info
 * terakhir sebelum bestmove.
 */
#include "core/inti/basic.h"                 /* k_streq, k_strlen, K_TRUE/K_FALSE */
#include "core/dukungan/random.h"            /* k_random_seed, k_random_next */
#include "core/posisi/papan/papan.h"         /* k_posisi, k_posisi_awal, k_fen_baca */
#include "core/posisi/langkah/langkah.h"     /* k_langkah_*, K_LANGKAH_TAK_ADA */
#include "core/posisi/movegen/movegen.h"     /* k_moves_sah, k_daftar_langkah */
#include "core/posisi/eksekusi/eksekusi.h"   /* k_eksekusi_make, k_undo */
#include "core/pencarian/pencarian.h"        /* k_pencarian_*, k_batas_pencarian */
#include "core/model/model.h"                /* k_model (NULL = PSQT warisan) */
#include "devices/channel.h"                 /* k_write_str, k_write_u32, k_write_i64 */
#include "devices/host/system.h"             /* k_sys_read, k_sys_exit */
#include "devices/tinyai/tinyai.h"           /* k_wasi_benih, kontrak loop */

/* posisi berjalan + state pencarian: statis (satu proses = satu game),
 * history 32 KiB di dalam k_pencarian tinggal di .bss, bukan tumpukan. */
k_posisi g_pos; /* definisi tunggal; deklarasi extern di tinyai.h dipinjam util_wasi.c */
static k_pencarian g_pc;
static k_random g_acak; /* jitter anggaran waktu antar langkah */


/* tangani perintah position: atur ulang dari startpos/fen lalu moves. */
static void
tangani_position(const char *baris)
{
    const char *p = baris;       /* penunjuk pemindai token */
    char tok[160];               /* token berjalan; fen terpanjang muat */
    kbool mode_moves = K_FALSE;  /* true setelah kata kunci moves */
    k_u32 medan_fen = 0;         /* hitungan token fen + medan (target 7) */
    char fen[K_FEN_UKURAN + 32]; /* rakitan fen 6 medan + spasi */

    fen[0] = '\0'; /* mulai rakitan kosong */
    if (!token_berikut(&p, tok, sizeof(tok)))
    {
        return; /* baris kosong tak punya perintah */
    }
    while (token_berikut(&p, tok, sizeof(tok)))
    {
        if (mode_moves)
        {
            terap_token(tok); /* langkah riwayat diterapkan berurutan */
        }
        else if (k_streq(tok, "startpos"))
        {
            k_posisi_awal(&g_pos); /* reset penuh ke babakan standar */
            medan_fen = 0;         /* medan fen tak relevan lagi */
        }
        else if (k_streq(tok, "fen"))
        {
            medan_fen = 1;    /* medan pertama fen menyusul berikutnya */
            fen[0] = '\0';    /* buang rakitan lama bila ada */
        }
        else if (k_streq(tok, "moves"))
        {
            if (medan_fen > 0) /* fen mode: pasang hasil rakitan dulu */
            {
                if (!k_fen_baca(&g_pos, fen))
                {
                    k_posisi_awal(&g_pos); /* fen rusak: jatuh aman ke awal */
                }
                medan_fen = 0;
            }
            mode_moves = K_TRUE; /* token berikut adalah langkah */
        }
        else if (medan_fen > 0 && medan_fen < 7) /* medan fen lanjutan */
        {
            k_usize len = k_strlen(fen); /* panjang rakitan sejauh ini */
            k_usize i = 0;               /* indeks salin medan baru */
            k_usize maks = sizeof(fen) - 1; /* jaga selalu ada ruang NUL */

            if (len > 0 && len < maks)
            {
                fen[len++] = ' '; /* pemisah antar medan fen */
            }
            while (tok[i] != '\0' && len < maks)
            {
                fen[len++] = tok[i++]; /* salin medan apa adanya */
            }
            fen[len] = '\0';
            medan_fen++; /* hitung medan terkumpul */
            if (medan_fen == 7) /* token fen + 6 medan: fen lengkap tanpa moves */
            {
                if (!k_fen_baca(&g_pos, fen))
                {
                    k_posisi_awal(&g_pos); /* fen rusak: jatuh aman ke awal */
                }
                medan_fen = 0;
            }
        }
        /* token tak dikenal di luar mode: diabaikan */
    }
    if (medan_fen > 0 && medan_fen != 1) /* baris berakhir tepat setelah fen penuh/parsial */
    {
        if (!k_fen_baca(&g_pos, fen))
        {
            k_posisi_awal(&g_pos); /* fen parsial/rusak: babakan standar */
        }
    }
}

/* tangani perintah go: cari lalu jawab info + bestmove. */
static void
tangani_go(const char *baris)
{
    const char *p = baris;                 /* penunjuk pemindai token */
    char tok[32];                          /* token opsi berjalan */
    k_u32 movetime = 100;                  /* bawaan arena: 100 ms per langkah */
    k_u32 kedalaman_tok = 0;               /* batas depth eksplisit; 0 = tak ada */
    k_u64 nodes_tok = 0;                   /* batas nodes eksplisit; 0 = tak ada */
    kbool ada_movetime = K_FALSE;          /* true bila token movetime hadir */
    k_batas_pencarian batas;               /* batas diteruskan ke pencarian */
    k_daftar_langkah daftar;               /* daftar legal root (cek terminal) */
    k_u16 n_root;                          /* banyak langkah legal root */
    k_u32 keras;                           /* batas keras ms untuk pencarian */
    k_u32 lunak;                           /* batas lunak ms sebelum iterasi akhir */
    k_u64 acak;                            /* undian jitter lunak */

    if (!token_berikut(&p, tok, sizeof(tok)))
    {
        return; /* baris "go" kosong: tak ada yang perlu dijawab */
    }
    while (token_berikut(&p, tok, sizeof(tok)))
    {
        if (k_streq(tok, "movetime"))
        {
            if (token_berikut(&p, tok, sizeof(tok)))
            {
                movetime = baca_u32(tok); /* anggaran per langkah arena */
                ada_movetime = K_TRUE;
            }
        }
        else if (k_streq(tok, "depth"))
        {
            if (token_berikut(&p, tok, sizeof(tok)))
            {
                kedalaman_tok = baca_u32(tok); /* mode uji lokal terbatas kedalaman */
            }
        }
        else if (k_streq(tok, "nodes"))
        {
            if (token_berikut(&p, tok, sizeof(tok)))
            {
                nodes_tok = (k_u64)baca_u32(tok); /* mode uji; cap bawah di bawah */
            }
        }
        else if (k_streq(tok, "infinite"))
        {
            movetime = 1000; /* uji lokal: beri ruang bernapas satu detik */
            ada_movetime = K_TRUE;
        }
        /* opsi lain (wtime/btime/movestogo): arena tak mengirim; abaikan */
    }
    if (movetime == 0)
    {
        movetime = 1; /* jaga batas keras tidak nol tak terbatas tak sengaja */
    }

    n_root = k_moves_sah(&g_pos, &daftar); /* hitung legal + siapkan cadangan */
    if (n_root == 0)
    {
        /* mate/stalemate: anotasi mate 0 lalu resign sesuai kontrak arena. */
        k_write_str("info depth 0 score mate 0 nodes 0\n");
        kirim_bestmove(K_LANGKAH_TAK_ADA); /* (none): satu-satunya jawaban sah */
        return;
    }

    /* anggaran: keras 80% movetime, lunak ~60% dengan jitter ±10%. Di mode
     * depth/nodes murni (tanpa movetime) waktu dimatikan agar uji lokal
     * deterministik terhadap iterasi saja. */
    acak = k_random_next(&g_acak); /* undian per langkah untuk jitter lunak */
    keras = ada_movetime ? (movetime * 80u) / 100u : 0;
    lunak = ada_movetime ? ((movetime * 60u) / 100u) * (90u + (k_u32)(acak % 21u)) / 100u : 0;
    if (ada_movetime && keras == 0)
    {
        keras = 1; /* movetime kecil sekali pun harus tetap berbatas */
    }
    batas.waktu_ms = keras;            /* berhenti keras di tengah iterasi */
    batas.waktu_soft_ms = lunak;       /* berhenti lunak di akhir iterasi */
    batas.nodes_maks = nodes_tok;      /* 0 = tak berbatas node */
    batas.kedalaman_maks = kedalaman_tok; /* 0 = tak berbatas (cap internal 128) */

    g_pc.model = (const k_model *)0; /* v1: PSQT PeSTO warisan, tanpa berkas .knn */
    k_pencarian_mulai(&g_pc, &g_pos, &batas); /* iteratif deepening sampai batas */

    if (g_pc.hasil.langkah_terbaik == K_LANGKAH_TAK_ADA)
    {
        /* pencarian terhenti sebelum langkah pertama selesai: pakai legal
         * pertama yang sudah tergenerate (posisi root pulih setelah cari). */
        g_pc.hasil.langkah_terbaik = daftar.langkah[0];
        g_pc.hasil.kedalaman = 1; /* minimal satu ply pernah tersentuh */
    }

    /* anotasi arena: info terakhir sebelum bestmove dibaca sebagai evaluasi. */
    k_write_str("info depth ");
    k_write_u32(g_pc.hasil.kedalaman, K_FALSE);
    k_write_str(" score ");
    tulis_skor(g_pc.hasil.skor);
    k_write_str(" nodes ");
    tulis_u64(g_pc.info.nodes);
    k_write_str(" nps ");
    tulis_u64(g_pc.info.nps);
    k_write_str(" time ");
    k_write_u32(g_pc.info.waktu_ms, K_FALSE);
    k_write("\n", 1); /* baris info ditutup newline */

    kirim_bestmove(g_pc.hasil.langkah_terbaik); /* klausa penutup giliran */
}

void
k_tinyai_loop(void)
{
    char baris[K_BARIS_MAKS]; /* satu perintah arena per iterasi */
    k_u64 benih;              /* benih jitter dari entropi arena */

    k_posisi_awal(&g_pos);            /* babakan standar sebelum perintah pertama */
    k_pencarian_inisialisasi(&g_pc);  /* killer/history/TT awal bersih */
    g_pc.model = (const k_model *)0;  /* PSQT sampai build memuat .knn (v2) */
    benih = k_wasi_benih();           /* entropi proses dari random_get */
    if (benih == 0)
    {
        /* cadangan: jam monoton dicampur konstanta golden-ratio splitmix. */
        benih = (k_waktu_sekarang_ms() * (k_u64)0x9E3779B97F4A7C15ULL) ^ (k_u64)0x2545F4914F6CDD1DULL;
    }
    k_random_seed(&g_acak, benih); /* jitter tak berulang antar proses */

    while (baca_baris(baris, sizeof(baris)))
    {
        if (awalan_sama(baris, "uci"))
        {
            /* urutan contoh spec: nama mesin lalu uciok, tanpa opsi. */
            k_write_str("id name Kestrel Mk1\n"); /* identitas arena (opsional UCI) */
            k_write_str("uciok\n");               /* tanda kesiapan protokol */
        }
        else if (awalan_sama(baris, "isready"))
        {
            k_write_str("readyok\n"); /* arena mengasumsikan selalu siap */
        }
        else if (awalan_sama(baris, "position"))
        {
            tangani_position(baris); /* atur ulang posisi + riwayat langkah */
        }
        else if (awalan_sama(baris, "go"))
        {
            tangani_go(baris); /* cari dan jawab bestmove */
        }
        else if (awalan_sama(baris, "quit"))
        {
            k_sys_exit(0); /* berakhir bersih atas permintaan GUI lokal */
        }
        /* ucinewgame/setoption/stop: tak dikirim arena; diabaikan aman */
    }
    /* stdin EOF: kembali ke main yang mengakhiri proses tanpa pesan. */
}
