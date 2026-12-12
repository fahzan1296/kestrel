/* Kestrel MK1 — channel keluaran host: syscall write/exit langsung ke kernel.
 *
 * Dipakai target host (aarch64/x86_64): stdout = fd 1, stderr = fd 2. Proses
 * uji juga memakai file ini untuk mengakhiri diri dengan kode keluar.
 */
#include "devices/channel.h"   /* API channel */
#include "devices/host/system.h" /* prototype syscall */

/* tulis tepat n byte ke fd, menangani tulis-sebagian (syscall write boleh
 * mengirim kurang dari n byte). Kembali ke pemanggil hanya setelah seluruh
 * buffer benar-benar terkirim atau terjadi kegagalan.
 */
void
k_write(const char *data, k_usize n)
{
    const char *p = data;        /* penunjuk progres */
    k_usize sisa = n;            /* sisa byte yang belum terkirim */

    while (sisa > 0) /* loop sampai tuntas atau gagal */
    {
        k_isize h = k_sys_write(1, p, sisa); /* fd 1 = stdout */

        if (h < 0) /* kernel menolak: hentikan tanpa menggantung */
            return;

        if (h == 0) /* fd menolak nol byte: hindari loop tak berujung */
            return;

        p += h;          /* majukan penunjuk tulis */
        sisa -= (k_usize)h; /* kurangi sisa */
    }
}

/* akhiri proses uji dengan kode keluar tertentu (0 = sukses). */
K_NORETURN void
k_exit(int kode)
{
    k_sys_exit(kode < 0 ? 1u : (k_usize)kode); /* negatif diperlakukan gagal */
}
