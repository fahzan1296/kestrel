/* Kestrel MK1 — syscall Linux tanpa libc (aarch64/x86_64). */
#ifndef KESTREL_DEVICES_HOST_SYSTEM_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_HOST_SYSTEM_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_isize, k_usize */

/* Tulis `n` byte ke file descriptor `fd`; negatif bila gagal. Host saja —
 * di ESP32-S3 channel memakai UART langsung, bukan syscall.
 */
k_isize k_sys_write(int fd, const void *buf, k_usize n);

/* Hentikan proses dengan kode `kode`; tak pernah kembali. */
K_NORETURN void k_sys_exit(k_usize kode);

#endif /* KESTREL_DEVICES_HOST_SYSTEM_H */
