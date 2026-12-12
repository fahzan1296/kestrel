/* Kestrel MK1 — syscall Linux tanpa libc (aarch64/x86_64).
 *
 * Implementasi memakai kata kunci register-variabel + `asm` inline GCC, jadi
 * tidak butuh CRT, libc, maupun header kernel. Nomor syscall dipilih menurut
 * ABI arsitektur (Linux: aarch64 memakai register x8, x86_64 memakai rax).
 */
#include "devices/host/system.h" /* prototype syscall */

#if defined(__aarch64__) /* ---- jalur ARM64 (mesin pengembangan harusnya ini) ---- */

/* tulis ke fd: syscall `write` (nomor 64) via instruksi `svc #0`. */
k_isize
k_sys_write(int fd, const void *buf, k_usize n)
{
    register long x0 __asm__("x0") = (long)fd;     /* arg1: file descriptor */
    register long x1 __asm__("x1") = (long)buf;    /* arg2: penunjuk buffer */
    register long x2 __asm__("x2") = (long)n;      /* arg3: panjang */
    register long x8 __asm__("x8") = 64;           /* nomor syscall: __NR_write */

    __asm__ __volatile__("svc #0"                    /* panggil kernel ... */
                         : "+r"(x0)                  /* x0 menampung hasil */
                         : "r"(x1), "r"(x2), "r"(x8) /* masukan lain */
                         : "memory");               /* batalkan reorder memori */

    return (k_isize)x0; /* hasil write, atau negatif bila gagal */
}

/* akhiri proses: syscall `exit` (nomor 93) via `svc #0`. */
K_NORETURN void
k_sys_exit(k_usize kode)
{
    register long x0 __asm__("x0") = (long)kode; /* arg1: kode keluar */
    register long x8 __asm__("x8") = 93;         /* nomor syscall: __NR_exit */

    __asm__ __volatile__("svc #0"
                         : /* tanpa keluaran: kernel tidak kembali */
                         : "r"(x0), "r"(x8) /* argumen */
                         : "memory");

    __builtin_unreachable(); /* penjaga: instruksi di atas tak pernah jalan lagi */
}

#elif defined(__x86_64__) /* ---- jalur x86_64 ---- */

/* tulis ke fd: syscall `write` (nomor 1) via instruksi `syscall`. */
k_isize
k_sys_write(int fd, const void *buf, k_usize n)
{
    long hasil;                                                     /* tempat hasil */

    __asm__ __volatile__("syscall"                                    /* panggil kernel ... */
                         : "=a"(hasil)                                /* rax = hasil */
                         : "a"(1L),                                   /* nomor __NR_write */
                           "D"((long)fd),                             /* rdi: fd */
                           "S"(buf),                                  /* rsi: buffer */
                           "d"((long)n)                               /* rdx: panjang */
                         : "rcx", "r11", "memory");                   /* rcx/r11 tercemar syscall */

    return (k_isize)hasil; /* hasil write, atau negatif bila gagal */
}

/* akhiri proses: syscall `exit` (nomor 60) via `syscall`. */
K_NORETURN void
k_sys_exit(k_usize kode)
{
    __asm__ __volatile__("syscall"
                         : /* tanpa keluaran */
                         : "a"(60L),           /* nomor __NR_exit */
                           "D"((long)kode)     /* rdi: kode keluar */
                         : "rcx", "r11", "memory");

    __builtin_unreachable(); /* penjaga: tak pernah kembali */
}

#else /* ---- tidak ada ABI host yang dikenal ---- */
#error "k_sys_write/k_sys_exit: arsitektur host tidak dikenal (butuh aarch64 atau x86_64)"
#endif
