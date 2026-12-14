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

/* baca jam monotonic: syscall `clock_gettime` (nomor 113) via `svc #0`. */
k_i32
k_sys_clock_gettime(k_i32 clk_id, struct k_timespec *ts)
{
    register long x0 __asm__("x0") = (long)clk_id;  /* arg1: id clock */
    register long x1 __asm__("x1") = (long)ts;      /* arg2: tujuan */
    register long x8 __asm__("x8") = 113;           /* nomor __NR_clock_gettime */

    __asm__ __volatile__("svc #0"
                         : "+r"(x0)                  /* x0 menampung hasil */
                         : "r"(x1), "r"(x8)          /* masukan lain */
                         : "memory");

    return (k_i32)x0; /* 0 bila sukses, negatif bila gagal */
}

/* buka jalur: syscall `openat` (nomor 56) via `svc #0`.
 * AT_FDCWD (-100) di x0 artinya path relatif ke direktori kerja.
 */
k_isize
k_sys_open(const char *path, k_i32 flags, k_usize mode)
{
    register long x0 __asm__("x0") = -100L; /* arg1: AT_FDCWD */
    register long x1 __asm__("x1") = (long)path; /* arg2: path */
    register long x2 __asm__("x2") = (long)flags; /* arg3: flags */
    register long x3 __asm__("x3") = (long)mode; /* arg4: mode */
    register long x8 __asm__("x8") = 56;         /* nomor __NR_openat */

    __asm__ __volatile__("svc #0"
                         : "+r"(x0)                  /* x0 menampung hasil */
                         : "r"(x1), "r"(x2), "r"(x3), "r"(x8) /* masukan lain */
                         : "memory");               /* batalkan reorder memori */

    return (k_isize)x0; /* fd hasil, atau negatif bila gagal */
}

/* tutup jalur: syscall `close` (nomor 57) via `svc #0`. */
k_isize
k_sys_close(int fd)
{
    register long x0 __asm__("x0") = (long)fd; /* arg1: file descriptor */
    register long x8 __asm__("x8") = 57;         /* nomor __NR_close */

    __asm__ __volatile__("svc #0"
                         : "+r"(x0)                  /* x0 menampung hasil */
                         : "r"(x8)                    /* masukan lain */
                         : "memory");               /* batalkan reorder memori */

    return (k_isize)x0; /* 0 bila sukses, negatif bila gagal */
}

/* baca data: syscall `read` (nomor 63) via `svc #0`. */
k_isize
k_sys_read(int fd, void *buf, k_usize n)
{
    register long x0 __asm__("x0") = (long)fd; /* arg1: file descriptor */
    register long x1 __asm__("x1") = (long)buf; /* arg2: penunjuk buffer */
    register long x2 __asm__("x2") = (long)n;   /* arg3: panjang */
    register long x8 __asm__("x8") = 63;         /* nomor __NR_read */

    __asm__ __volatile__("svc #0"
                         : "+r"(x0)                  /* x0 menampung hasil */
                         : "r"(x1), "r"(x2), "r"(x8) /* masukan lain */
                         : "memory");               /* batalkan reorder memori */

    return (k_isize)x0; /* jumlah byte dibaca, atau negatif bila gagal */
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

/* baca jam monotonic: syscall `clock_gettime` (nomor 228) via `syscall`. */
k_i32
k_sys_clock_gettime(k_i32 clk_id, struct k_timespec *ts)
{
    long hasil; /* tempat hasil */

    __asm__ __volatile__("syscall"
                         : "=a"(hasil)                /* rax = hasil */
                         : "a"(228L),                 /* nomor __NR_clock_gettime */
                           "D"((long)clk_id),         /* rdi: id clock */
                           "S"(ts)                    /* rsi: tujuan */
                         : "rcx", "r11", "memory");   /* rcx/r11 tercemar syscall */

    return (k_i32)hasil; /* 0 bila sukses, negatif bila gagal */
}

/* buka jalur: syscall `open` (nomor 2) via `syscall`.
 * path di rdi, flags di rsi, mode di rdx; AT_FDCWD (-100) di rdi artinya path
 * relatif ke direktori kerja, sebagaimana di blok aarch64.
 */
k_isize
k_sys_open(const char *path, k_i32 flags, k_usize mode)
{
    long hasil; /* tempat hasil */

    __asm__ __volatile__("syscall"
                         : "=a"(hasil)                /* rax = hasil */
                         : "a"(2L),                    /* nomor __NR_open */
                           "D"(path),                  /* rdi: path */
                           "S"((long)flags),           /* rsi: flags */
                           "d"((long)mode)             /* rdx: mode */
                         : "rcx", "r11", "memory");   /* rcx/r11 tercemar syscall */

    return (k_isize)hasil; /* fd hasil, atau negatif bila gagal */
}

/* tutup jalur: syscall `close` (nomor 3) via `syscall`. */
k_isize
k_sys_close(k_i32 fd)
{
    long hasil; /* tempat hasil */

    __asm__ __volatile__("syscall"
                         : "=a"(hasil)                /* rax = hasil */
                         : "a"(3L),                    /* nomor __NR_close */
                           "D"((long)fd)               /* rdi: file descriptor */
                         : "rcx", "r11", "memory");   /* rcx/r11 tercemar syscall */

    return (k_isize)hasil; /* 0 bila sukses, negatif bila gagal */
}

/* baca data: syscall `read` (nomor 0) via `syscall`. */
k_isize
k_sys_read(int fd, void *buf, k_usize n)
{
    long hasil; /* tempat hasil */

    __asm__ __volatile__("syscall"
                         : "=a"(hasil)                /* rax = hasil */
                         : "a"(0L),                    /* nomor __NR_read */
                           "D"((long)fd),              /* rdi: file descriptor */
                           "S"(buf),                   /* rsi: penunjuk buffer */
                           "d"((long)n)                /* rdx: panjang */
                         : "rcx", "r11", "memory");   /* rcx/r11 tercemar syscall */

    return (k_isize)hasil; /* jumlah byte dibaca, atau negatif bila gagal */
}

#else /* ---- tidak ada ABI host yang dikenal ---- */
#error "syscall host: arsitektur tidak dikenal (butuh aarch64 atau x86_64)"
#endif
