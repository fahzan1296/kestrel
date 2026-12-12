/* Kestrel MK1 — channel keluaran: penulis angka + teks di atas `k_write`. */
#include "devices/channel.h"   /* API channel */
#include "core/dukungan/format.h" /* k_fmt_u32/i64/hex64 */
#include "core/inti/basic.h"        /* k_strlen */

#define K_CAP_U32 11 /* "4294967295" + 1 ruang penampung aman */
#define K_CAP_I64 20 /* "-9223372036854775808" */
#define K_CAP_HEX64 18 /* "0x" + 16 digit */

/* tulis tepat n byte, memastikan seluruh buffer terkirim (host: EOF hanya
 * pada kegagalan nyata; perangkat: FIFO penuh menunggu, bukan menggugurkan).
 */
void k_write(const char *data, k_usize n);

/* tulis teks NUL-terminated; panjang dihitung byte-demi-byte. */
void
k_write_str(const char *teks)
{
    k_write(teks, k_strlen(teks)); /* panjang dulu, lalu tulis sekali */
}

/* tulis u32 desimal dan opsional satu byte-baru. */
void
k_write_u32(k_u32 nilai, kbool baris_baru)
{
    char b[K_CAP_U32];                    /* penampung digit */
    k_usize n = k_fmt_u32(b, nilai);     /* format desimal */

    k_write(b, n);                        /* tulis angkanya saja */
    if (baris_baru)                        /* hanya bila diminta */
        k_write("\n", 1);                  /* akhiri baris */
}

/* tulis i64 desimal dan opsional satu byte-baru. */
void
k_write_i64(k_i64 nilai, kbool baris_baru)
{
    char b[K_CAP_I64];                    /* penampung digit + tanda */
    k_usize n = k_fmt_i64(b, nilai);     /* format desimal bertanda */

    k_write(b, n);                        /* tulis angkanya saja */
    if (baris_baru)                        /* hanya bila diminta */
        k_write("\n", 1);                  /* akhiri baris */
}

/* tulis u64 hex ("0x...") dan opsional satu byte-baru. */
void
k_write_hex64(k_u64 nilai, kbool baris_baru)
{
    char b[K_CAP_HEX64];                 /* penampung "0x" + 16 digit */
    k_usize n = k_fmt_hex64(b, nilai);  /* format hex tetap */

    k_write(b, n);                       /* tulis angkanya saja */
    if (baris_baru)                       /* hanya bila diminta */
        k_write("\n", 1);                 /* akhiri baris */
}
