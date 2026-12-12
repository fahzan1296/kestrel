/* Kestrel MK1 — pemformat angka ke teks (pengganti snprintf/printf libc). */
#ifndef KESTREL_CORE_DUKUNGAN_FORMAT_H /* penjaga anti include-ganda */
#define KESTREL_CORE_DUKUNGAN_FORMAT_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u32, k_i64, k_u64, k_usize */

/* Tulis desimal `nilai` ke `buf`, kembalikan panjang hasil (tanpa NUL).
 * Ukuran minimum perangkat pemakai: k_fmt_u32 11 byte, k_fmt_i64 20 byte.
 */
k_usize k_fmt_u32(char *buf, k_u32 nilai); /* unsigned desimal, 0..4294967295 */
k_usize k_fmt_i64(char *buf, k_i64 nilai); /* signed desimal, termasuk INT64_MIN */
k_usize k_fmt_hex64(char *buf, k_u64 nilai); /* prefiks "0x" + 16 digit hex */

#endif /* KESTREL_CORE_DUKUNGAN_FORMAT_H */
