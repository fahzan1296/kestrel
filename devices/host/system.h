/* Kestrel MK1 — syscall Linux tanpa libc (aarch64/x86_64). */
#ifndef KESTREL_DEVICES_HOST_SYSTEM_H /* penjaga anti include-ganda */
#define KESTREL_DEVICES_HOST_SYSTEM_H /* didefinisikan sekali per unit terjemahan */

#include "core/inti/types.h" /* tipe dasar: k_isize, k_usize */

/* `timespec` gaya-kernel: detik + nanodetik (CLOCK_MONOTONIC). */
struct k_timespec
{
    k_i64 tv_sec;
    k_i64 tv_nsec;
};

/* Tulis `n` byte ke file descriptor `fd`; negatif bila gagal. Host —
 * jalur sistem kolektif, dibedakan dari driver perangkat di bawah.
 */
k_isize k_sys_write(int fd, const void *buf, k_usize n);

/* Hentikan proses dengan kode `kode`; tak pernah kembali. */
K_NORETURN void k_sys_exit(k_usize kode);

/* Baca jam monotonic ke `ts` (CLOCK_MONOTONIC = 1); 0 bila sukses. Menggantikan
 * duplikasi inline-asm yang sebelumnya tercecer di modul pencarian. */
k_i32 k_sys_clock_gettime(k_i32 clk_id, struct k_timespec *ts);

/* Buka berkas jalur relatif dengan flag gaya Linux; mode 0644, fd positif bila berhasil, negatif bila gagal. */
k_isize k_sys_open(const char *path, k_i32 flags, k_usize mode);

/* Tutup descriptor `fd`; 0 bila sukses, negatif bila gagal. */
k_isize k_sys_close(k_i32 fd);

/* Baca `n` byte dari descriptor `fd` ke `buf`; jumlah baca bila sukses, negatif bila gagal. */
k_isize k_sys_read(k_i32 fd, void *buf, k_usize n);

#endif /* KESTREL_DEVICES_HOST_SYSTEM_H */
