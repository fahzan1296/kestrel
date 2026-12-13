/* Kestrel MK1 — statistik & info pencarian (NPS, nodes, depth, dll).
 *
 * Modul ini menyediakan helper untuk memformat & menampilkan info pencarian
 * ke output device (UART, stdout, log). Dipakai untuk debugging & UCI nanti.
 */
#include "core/pencarian/pencarian.h"
#include "core/dukungan/format.h"
#include "devices/channel.h"
#include "core/inti/basic.h"
#include "core/inti/types.h"

/* ============================================================
 * helper lokal: tulis string ke buffer
 * ============================================================ */

static inline void
k_info_append_str(const char *s, char *buf, k_usize *pos, k_usize ukuran)
{
    while (*s && *pos + 1 < ukuran)
    {
        buf[(*pos)++] = *s++;
    }
}

static inline void
k_info_append_u64(k_u64 v, char *buf, k_usize *pos, k_usize ukuran)
{
    char tmp[24];
    k_usize len = 0;
    if (v == 0)
    {
        tmp[len++] = '0';
    }
    else
    {
        char rev[24];
        k_usize r = 0;
        while (v > 0)
        {
            rev[r++] = '0' + (v % 10);
            v /= 10;
        }
        while (r-- > 0 && *pos + 1 < ukuran)
        {
            buf[(*pos)++] = rev[r];
        }
        return;
    }
    while (len-- > 0 && *pos + 1 < ukuran)
    {
        buf[(*pos)++] = tmp[len];
    }
}

static inline void
k_info_append_i64(k_i64 v, char *buf, k_usize *pos, k_usize ukuran)
{
    if (v < 0)
    {
        if (*pos + 1 < ukuran)
            buf[(*pos)++] = '-';
        v = -v;
    }
    k_info_append_u64((k_u64)v, buf, pos, ukuran);
}

/* ============================================================
 * format info pencarian ke buffer teks
 * ============================================================ */

/* tulis ringkasan pencarian ke buffer (NUL-terminated).
 * format: "depth N score cp X nodes Y nps Z time ms W seldepth D"
 * `buf` minimal 128 byte. */
void
k_info_tulis_ringkas(const k_info_pencarian *info, char *buf, k_usize ukuran)
{
    k_usize pos = 0;

    k_info_append_str("depth ", buf, &pos, ukuran);
    k_info_append_u64(info->seldepth, buf, &pos, ukuran);

    k_info_append_str(" score cp ", buf, &pos, ukuran);
    k_info_append_i64(0, buf, &pos, ukuran); /* skor tidak di sini, ada di hasil */

    k_info_append_str(" nodes ", buf, &pos, ukuran);
    k_info_append_u64(info->nodes, buf, &pos, ukuran);

    k_info_append_str(" nps ", buf, &pos, ukuran);
    k_info_append_u64(info->nps, buf, &pos, ukuran);

    k_info_append_str(" time ", buf, &pos, ukuran);
    k_info_append_u64(info->waktu_ms, buf, &pos, ukuran);

    k_info_append_str(" seldepth ", buf, &pos, ukuran);
    k_info_append_u64(info->seldepth, buf, &pos, ukuran);

    buf[pos] = '\0';
}

/* tulis info lengkap termasuk hash (nanti) ke device output.
 * gunakan K_WRITE / K_WRITE_LINE dari devices/channel.h. */
void
k_info_cetak_lengkap(const k_info_pencarian *info, const k_hasil_pencarian *hasil)
{
    char buf[256];
    k_info_tulis_ringkas(info, buf, sizeof(buf));
    K_WRITE("info ");
    K_WRITE_STR(buf);

    if (hasil->langkah_terbaik != K_LANGKAH_TAK_ADA)
    {
        char mv_txt[6];
        k_langkah_teks(hasil->langkah_terbaik, mv_txt);
        K_WRITE(" bestmove ");
        K_WRITE_STR(mv_txt);
    }
    K_WRITE(" score cp ");
    {
        char tmp[24];
        k_usize len = 0;
        k_i64 v = hasil->skor;
        if (v < 0)
        {
            tmp[len++] = '-';
            v = -v;
        }
        if (v == 0)
        {
            tmp[len++] = '0';
        }
        else
        {
            char rev[24];
            k_usize r = 0;
            while (v > 0)
            {
                rev[r++] = '0' + (v % 10);
                v /= 10;
            }
            while (r-- > 0)
            {
                tmp[len++] = rev[r];
            }
        }
        tmp[len] = '\0';
        K_WRITE_STR(tmp);
    }
    K_WRITE_LINE("");
}

/* reset info ke nol. */
void
k_info_reset(k_info_pencarian *info)
{
    info->nodes = 0;
    info->qnodes = 0;
    info->seldepth = 0;
    info->waktu_ms = 0;
    info->nps = 0;
    info->tbhits = 0;
}