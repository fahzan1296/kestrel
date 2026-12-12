/* Kestrel MK1 — channel UART0 untuk ESP32-S3 (tanpa driver/UART ringan).
 *
 * Register diakses langsung sesuai TRM: basis UART0 = 0x6000_0000, register
 * FIFO_OR_RW di +0x00, dan UART_STATUS di +0x1C (bit 16..23 = isi FIFO TX).
 */
#include "devices/channel.h" /* API channel */

#define K_UART0 0x60000000UL          /* basis register UART0 (TRM ESP32-S3) */
#define K_UART0_FIFO (K_UART0 + 0x00UL) /* tulis byte di sini untuk kirim */
#define K_UART0_STATUS (K_UART0 + 0x1CUL) /* bit 16..23: ruang terisi FIFO TX */
#define K_UART_KAPASITAS_MAKS 126u      /* ambang aman di bawah FIFO 128 byte */

static volatile k_u32 *k_uart_fifo = (volatile k_u32 *)(k_usize)K_UART0_FIFO;
static volatile k_u32 *k_uart_status = (volatile k_u32 *)(k_usize)K_UART0_STATUS;

/* tulis tepat n byte ke UART0; menunggu bila FIFO TX penuh. */
void
k_write(const char *data, k_usize n)
{
    for (k_usize i = 0; i < n; i++) /* per byte ... */
    {
        /* tunggu sampai FIFO TX punya ruang (ambang aman). */
        while (((*k_uart_status >> 16) & 0xFFu) >= K_UART_KAPASITAS_MAKS)
        {
            /* tunggu aktif: register status di-poll terus */
        }
        *k_uart_fifo = (k_u32)(k_u8)data[i]; /* kirim satu byte ke FIFO */
    }
}
