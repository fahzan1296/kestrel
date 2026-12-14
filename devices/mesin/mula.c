/* Kestrel MK1 — titik masuk proses mesin host (binari `mesin`).
 *
 * Bentuk identik dengan devices/host/start.c: baca argc/argv dari stack
 * kernel, selaraskan stack, lalu panggil `k_main` di devices/mesin/mesin.c.
 * Dipisah agar binari mesin (self-play/eval/cari) tak menarik runner uji
 * beserta seluruh tests/ ke berkas eksekusi produksi.
 */
#include "core/inti/basic.h"                /* k_streq (tidak dimodifikasi) */
#include "devices/channel.h"               /* k_exit: keluar lewat syscall */

int k_main(int argc, char **argv); /* mesin, ada di devices/mesin/mesin.c */

/* diteruskan dari `_start` dengan pointer stack mentah dari kernel. */
K_NORETURN void k_start_mesin(long *sp);

/* baca argc/argv, jalankan mesin, keluar dengan status keluaran k_main. */
K_NORETURN void
k_start_mesin(long *sp)
{
    int argc = (int)sp[0];            /* jumlah argumen (entry proses Linux) */
    char **argv = (char **)(sp + 1);  /* vektor argumen mengikuti argc */

    int hasil = k_main(argc, argv);   /* kode keluar sub-perintah */

    k_exit(hasil);                    /* 0 = sukses, selain itu gagal */
}

#if defined(__aarch64__) /* ---- jalur ARM64 ---- */
__asm__(".globl _start\n"
        ".type _start, %function\n"
        "_start:\n"
        "  mov x0, sp\n"        /* teruskan pointer stack kernel */
        "  bl k_start_mesin\n"  /* masuk ke C, tak pernah kembali */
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
        "  call k_start_mesin\n"  /* masuk ke C */
        "  hlt\n"                 /* jaring terakhir */
        ".size _start, . - _start\n");

#else
#error "mula.c mesin: arsitektur host tidak dikenal (butuh aarch64 atau x86_64)"
#endif