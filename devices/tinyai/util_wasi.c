/* Kestrel MK1 — utilitas adaptor tinyai.run (WASI preview1).
 *
 * Memuat pembaca baris stdin berbuffer (syscall WASI mahal per panggilan),
 * tokenizer perintah arena, pengurai angka kecil, penulis info/bestmove,
 * dan penerapan satu token langkah UCI ke posisi berjalan. Dipisah dari
 * uci_wasi.c agar tiap berkas tetap di bawah batas SLOC repo.
 */
#include "core/inti/basic.h"                 /* k_streq, k_strlen, K_TRUE/K_FALSE */
#include "core/posisi/papan/papan.h"         /* k_posisi (g_pos) */
#include "core/posisi/langkah/langkah.h"     /* k_langkah_*, K_LANGKAH_TAK_ADA */
#include "core/posisi/movegen/movegen.h"     /* k_moves_sah, k_daftar_langkah */
#include "core/posisi/eksekusi/eksekusi.h"   /* k_eksekusi_make, k_undo */
#include "core/pencarian/pencarian.h"        /* K_MATE_SKOR (konversi mate) */
#include "devices/channel.h"                 /* k_write, k_write_str, k_write_u32, k_write_i64 */
#include "devices/host/system.h"             /* k_sys_read */
#include "devices/tinyai/tinyai.h"           /* deklarasi utilitas adaptor; K_BARIS_MAKS */

/* --- pembaca baris stdin berbuffer (syscall WASI mahal per panggilan) --- */
#define K_BACA_AWAL ((k_usize)512) /* potongan baca mentah dari fd 0 */

static char g_mentah[K_BACA_AWAL]; /* buffer baca mentah antar panggilan */
static k_usize g_sisa_mentah;      /* byte mentah valid tersisa */
static k_usize g_idx_mentah;       /* indeks byte mentah berikutnya */

/* ambil satu byte dari stdin; -1 pada EOF/gagal baca (sama-sama akhir). */
static k_i32
baca_byte(void)
{
    if (g_idx_mentah >= g_sisa_mentah) /* buffer habis: isi ulang satu potongan */
    {
        k_isize n = k_sys_read(0, g_mentah, K_BACA_AWAL); /* fd 0 = stdin arena */

        if (n <= 0)
        {
            return -1; /* EOF atau error: pemanggil mengakhiri loop */
        }
        g_sisa_mentah = (k_usize)n;
        g_idx_mentah = 0;
    }
    return (k_i32)(k_u8)g_mentah[g_idx_mentah++]; /* byte berikut, diperlebar aman */
}

/* baca satu baris (tanpa '\n') ke luaran; false bila EOF sebelum byte apa pun.
 * baris berlebih dipotong tetapi sisanya tetap dikonsumsi sampai '\n'. */
kbool
baca_baris(char *luaran, k_usize maks)
{
    k_usize len = 0; /* panjang baris terisi sejauh ini */
    k_i32 c;         /* byte berjalan; -1 = EOF */

    for (;;)
    {
        c = baca_byte();
        if (c < 0)
        {
            if (len == 0)
            {
                return K_FALSE; /* EOF bersih di batas baris: akhir protokol */
            }
            break; /* EOF di tengah baris: baris terakhir tetap dipakai */
        }
        if (c == '\n')
        {
            break; /* akhir baris normal */
        }
        if (len + 1 < maks)
        {
            luaran[len++] = (char)c; /* simpan; '\r' ikut, tokenizer memperlakukannya spasi */
        }
    }
    luaran[len] = '\0'; /* akhiri sebagai teks C */
    return K_TRUE;
}

/* --- utilitas token & angka kecil (arena memakai spasi tunggal) --- */

/* true bila aksara adalah pemisah token (spasi, tab, CR sisa CRLF). */
static kbool
spasi_aksara(char c)
{
    return (c == ' ' || c == '\t' || c == '\r') ? K_TRUE : K_FALSE;
}

/* salin token berikut ke tok; penunjuk maju melewati token itu.
 * false bila sisa baris hanya pemisah. */
kbool
token_berikut(const char **p, char *tok, k_usize maks)
{
    k_usize len = 0; /* panjang token terisi */

    while (**p != '\0' && spasi_aksara(**p))
    {
        (*p)++; /* lewati pemisah awal */
    }
    if (**p == '\0')
    {
        return K_FALSE; /* baris habis */
    }
    while (**p != '\0' && !spasi_aksara(**p))
    {
        if (len + 1 < maks)
        {
            tok[len++] = **p; /* token arena pendek (fen utuh muat 128) */
        }
        (*p)++; /* aksara berlebih terpotong, token tetap dikonsumsi */
    }
    tok[len] = '\0';
    return K_TRUE;
}

/* true bila teks diawali awalan persis (perbandingan klausa perintah). */
kbool
awalan_sama(const char *teks, const char *awalan)
{
    k_usize i = 0; /* indeks pembanding berjalan */

    while (awalan[i] != '\0')
    {
        if (teks[i] != awalan[i])
        {
            return K_FALSE; /* beda aksara => bukan awalan ini */
        }
        i++;
    }
    return K_TRUE;
}

/* uraikan awalan digit desimal tak-bertanda; berhenti di aksara non-digit. */
k_u32
baca_u32(const char *teks)
{
    k_u32 nilai = 0; /* akumulator digit */

    while (*teks >= '0' && *teks <= '9')
    {
        nilai = nilai * 10u + (k_u32)(*teks - '0'); /* geser desimal per digit */
        teks++;
    }
    return nilai; /* 0 bila tak ada digit sama sekali */
}

/* tulis bilangan 64-bit desimal (channel hanya punya varian u32/i64). */
void
tulis_u64(k_u64 nilai)
{
    char buf[24];        /* digit terbalik sementara; u64 maks 20 digit */
    k_usize len = 0;     /* banyak digit di buf */
    k_usize i;           /* indeks kirim ulang maju */

    if (nilai == 0)
    {
        k_write_str("0"); /* nol ditulis satu digit saja */
        return;
    }
    while (nilai > 0)
    {
        buf[len++] = (char)('0' + (k_i32)(nilai % 10u)); /* digit terakhir dulu */
        nilai /= 10u;
    }
    for (i = len; i > 0; i--)
    {
        k_write(&buf[i - 1], 1); /* kirim dari digit paling berarti */
    }
}

/* tulis skor pencarian sebagai "cp N" atau "mate ±N" gaya UCI. */
void
tulis_skor(k_i64 skor)
{
    if (skor > K_MATE_SKOR - 1000) /* mate sudah dekat: ubah ply ke langkah */
    {
        k_u32 ply = (k_u32)(K_MATE_SKOR - skor); /* sisa ply menuju mate */

        k_write_str("mate "); /* pihak berjalan mematekan */
        k_write_u32((ply + 1u) / 2u, K_FALSE); /* ply -> jumlah langkah genap */
    }
    else if (skor < -(K_MATE_SKOR - 1000)) /* mate melawan kita */
    {
        k_u32 ply = (k_u32)(skor + K_MATE_SKOR); /* sisa ply menuju kita dimatekan */

        k_write_str("mate -"); /* tanda minus wajib pada mate negatif */
        k_write_u32((ply + 1u) / 2u, K_FALSE);
    }
    else
    {
        k_i64 cp = skor; /* cp mentah dari sudut pandang pihak berjalan */

        if (cp > 29000)
        {
            cp = 29000; /* jaga anotasi tetap dalam rentang wajar GUI */
        }
        if (cp < -29000)
        {
            cp = -29000;
        }
        k_write_str("cp "); /* satuan centipawn standar UCI */
        k_write_i64(cp, K_FALSE);
    }
}

/* jawab bestmove: teks UCI 4-5 aksara, atau (none) sebagai resign. */
void
kirim_bestmove(k_u16 langkah)
{
    char teks[6]; /* "e2e4\0" atau "e7e8q\0" */

    k_write_str("bestmove "); /* klausa wajib arena di akhir giliran */
    if (langkah == K_LANGKAH_TAK_ADA)
    {
        k_write_str("(none)"); /* arena menafsirkan ini sebagai resign */
    }
    else
    {
        k_langkah_teks(langkah, teks); /* encoding inti: e2e4/e7e8q/e1g1 */
        k_write_str(teks);
    }
    k_write("\n", 1); /* flush implisit: k_write adalah syscall langsung */
}

/* terapkan satu token langkah UCI ke g_pos; token tak dikenal diabaikan
 * (arena hanya mengirim langkah legal, ini hanya jaring pengaman). */
void
terap_token(char *tok)
{
    k_u16 ingin = k_langkah_baca(tok); /* encoding kasar dari teks arena */
    k_daftar_langkah daftar;           /* langkah legal posisi berjalan */
    k_u16 n;                           /* banyak langkah legal */
    k_u16 i;                           /* indeks pemindaian daftar */

    if (ingin == K_LANGKAH_TAK_ADA)
    {
        return; /* teks rusak: jangan ubah posisi */
    }
    n = k_moves_sah(&g_pos, &daftar); /* legal penuh; posisi pulih setelahnya */
    for (i = 0; i < n; i++)
    {
        k_u16 leg = daftar.langkah[i]; /* kandidat legal sekarang */

        /* cocok dari+kota tujuan; promosi wajib jenis sama persis, sedangkan
         * langkah biasa (dobel/ep/rok) tak terbedakan dari teks UCI. */
        if (k_langkah_dari(leg) == k_langkah_dari(ingin) && k_langkah_ke(leg) == k_langkah_ke(ingin) &&
            k_langkah_promo(leg) == k_langkah_promo(ingin) &&
            (!k_langkah_promo(leg) || k_langkah_jenis(leg) == k_langkah_jenis(ingin)))
        {
            k_undo undo; /* catatan pemulihan make (tak terpakai di sini) */

            k_eksekusi_make(&g_pos, leg, &undo); /* majukan posisi satu ply */
            return;
        }
    }
    /* tak ditemukan: abaikan diam-diam demi ketahanan protokol */
}
