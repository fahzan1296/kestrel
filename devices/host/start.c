/* Kestrel MK1 — titik masuk proses host (tanpa CRT/libc).
 *
 * Kernel Linux menaruk pointer stack di `sp`/`rsp` menunjuk ke argc, argv,
 * NULL, envp, lalu auxv. Kita cukup membaca argc/argv dan menyiapkan stack
 * yang selaras ABI sebelum memanggil C, lalu keluar lewat syscall `exit`.
 */
#include "core/inti/basic.h"          /* k_streq (dipakai runner) */
#include "devices/channel.h"     /* k_exit (kepemilikan keluar proses) */

int k_main(int argc, char **argv); /* runner uji, ada di tests/main.c */

/* diteruskan dari `_start` dengan pointer stack mentah dari kernel. */
K_NORETURN void k_start_host(long *sp);

/* baca argc/argv dari stack kernel, jalankan runner, keluar dengan status. */
K_NORETURN void
k_start_host(long *sp)
{
    int argc = (int)sp[0];        /* jumlah argumen (entry proses Linux) */
    char **argv = (char **)(sp + 1); /* vektor argumen langsung mengikuti argc */

    int hasil = k_main(argc, argv); /* jumlah kasus uji yang gagal */

    k_exit(hasil); /* 0 = semua lulus, selain itu gagal */
}

#if defined(__aarch64__) /* ---- jalur ARM64 ---- */
__asm__(".globl _start\n"
        ".type _start, %function\n"
        "_start:\n"
        "  mov x0, sp\n"        /* teruskan pointer stack kernel */
        "  bl k_start_host\n"   /* masuk ke C, tak pernah kembali */
        "  b .\n"               /* penjaga bila noreturn dilanggar */
        ".size _start, . - _start\n");

#elif defined(__x86_64__) /* ---- jalur x86_64 ---- */
__asm__(".globl _start\n"
        ".type _start, %function\n"
        "_start:\n"
        "  xorl %ebp, %ebp\n"     /* tandai batas frame terdalam */
        "  movq %rsp, %rdi\n"     /* arg1: pointer stack kernel */
        "  andq $-16, %rsp\n"     /* selaraskan 16 byte sesuai ABI */
        "  pushq %rax\n"          /* pastikan stack jelas terpakai */
        "  pushq %rsp\n"          /* arg kedua (tidak dipakai) */
        "  call k_start_host\n"   /* masuk ke C */
        "  hlt\n"                 /* jaring terakhir */
        ".size _start, . - _start\n");

#else
#error "start.c host: arsitektur host tidak dikenal (butuh aarch64 atau x86_64)"
#endif
