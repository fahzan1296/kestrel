/* Kestrel MK1 — channel keluaran rendah: stdout di host.
 *
 * Dipakai mesin uji dan runner supaya bisa memanggil perintah keluaran yang
 * sama di kedua platform tanpa tahu di mana "layar" berada. Pihak yang
 * membenamkan (runner host) harus menyediakan `k_write` dan `k_exit`.
 */
#ifndef KESTREL_DEVICES_CHANNEL_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_CHANNEL_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_u32, k_usize, kbool */

/* tulis tepat n byte ke saluran keluaran; tidak menambah apa pun. */
void k_write(const char *data, k_usize n);

/* tulis teks NUL-terminated (memakai panjang yang dihitung sendiri). */
void k_write_str(const char *teks);

/* tulis angka desimal diikuti byte-baru bila diminta. */
void k_write_u32(k_u32 nilai, kbool baris_baru);
void k_write_i64(k_i64 nilai, kbool baris_baru);
void k_write_hex64(k_u64 nilai, kbool baris_baru);

/* hentikan proses/kontrol: `byebye` di host, hentian tanpa akhir di MCU. */
K_NORETURN void k_exit(int kode);

/* tulis literal string tanpa menghitung panjang saat run-time. */
#define K_WRITE(literal) k_write((literal), sizeof(literal) - 1)

/* Tulis string non-literal (buffer/pointer): panjang dihitung runtime oleh
 * k_write_str, karena sizeof(pointer) bukan panjang teks. Memakai K_WRITE
 * pada variabel akan menulis byte sampah + NUL dari stack. */
#define K_WRITE_STR(teks) k_write_str((teks))

/* tulis literal string lalu akhiri dengan satu byte baru. */
#define K_WRITE_LINE(literal)               \
    do {                                    \
        k_write((literal), sizeof(literal) - 1); \
        k_write("\n", 1);                   \
    } while (0)

#endif /* KESTREL_DEVICES_CHANNEL_H */
