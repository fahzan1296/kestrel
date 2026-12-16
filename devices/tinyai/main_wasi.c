/* Kestrel MK1 — titik masuk proses WASI tinyai.run.
 *
 * Modul command wasi-libc memanggil fungsi ini sebagai main; _start
 * disediakan CRT pustaka (bukan asm Linux seperti devices/host/start.c).
 * Loop protokol mengakhiri proses sendiri pada quit/EOF, jadi main hanya
 * meneruskannya lalu menutup dengan kode sukses sebagai jaring pengaman.
 */
#include "devices/host/system.h"   /* k_sys_exit (tak pernah kembali) */
#include "devices/tinyai/tinyai.h" /* k_tinyai_loop */

/* entri proses: jalankan loop UCI sampai arena menutup/mengakhiri. */
int
main(void)
{
    k_tinyai_loop(); /* baca perintah, jawab, sampai stdin habis */
    k_sys_exit(0);   /* EOF bersih: keluar sukses tanpa pesan tambahan */
    return 0;        /* tak tercapai karena k_sys_exit noreturn */
}
