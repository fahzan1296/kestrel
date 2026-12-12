/* Kestrel MK1 — titik masuk firmware ESP32-S3 (tanpa newlib/ESP-IDF).
 *
 * Boot ROM Espressif sudah menyiapkan stack sebelum melompat ke entri ELF,
 * jadi fase ini tidak memasang SP sendiri: cukup menyalin `.data` dari flash
 * ke DRAM, mengosongkan `.bss`, lalu memanggil runner yang sama dengan host.
 */
#include "core/inti/basic.h"      /* memcpy/memset ABI C dari kita */

int k_main(int argc, char **argv); /* runner uji, ada di tests/main.c */

extern k_u8 __data_mulai[];   /* awal rentang .data di DRAM */
extern k_u8 __data_akhir[];   /* akhir rentang .data */
extern k_u8 __data_sumber[];  /* bayangan .data di flash (LOADADDR) */
extern k_u8 __bss_mulai[];    /* awal rentang .bss */
extern k_u8 __bss_akhir[];    /* akhir rentang .bss */

/* dipakai sebagai entri ELF (lihat linker.ld). */
K_NORETURN void k_start_esp32s3(void);

/* hentikan firmware: tak ada proses untuk dikembalikan, jadi hentian abadi. */
K_NORETURN void
k_exit(int kode)
{
    K_IGNORE(kode); /* firmware tidak punya kode keluar; status diabaikan */
    for (;;)
    {
        /* henti: loop sengaja kosong supaya tak ever fall-through */
    }
}

/* siapkan .data/.bss lalu jalankan runner; tak pernah kembali. */
K_NORETURN void
k_start_esp32s3(void)
{
    k_usize n = (k_usize)(__data_akhir - __data_mulai); /* panjang data yang perlu disalin */

    if (n != 0u)                             /* hanya bila ada isi .data */
        memcpy(__data_mulai, __data_sumber, n); /* salin bayangan flash → DRAM */

    n = (k_usize)(__bss_akhir - __bss_mulai); /* panjang .bss yang perlu dinolkan */

    if (n != 0u)                       /* hanya bila ada ruang .bss */
        memset(__bss_mulai, 0, n);     /* nolkan agar variabel global mulai bersih */

    (void)k_main(0, K_NULL);            /* firmware selalu argumen kosong */

    k_exit(0);                          /* runner tak pernah kembali ke sini */
}
