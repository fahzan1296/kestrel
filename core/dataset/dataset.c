/* Kestrel MK1 — penulis rekam data latih (implementasi).
 *
 * Semua tulis langsung lewat syscall berkas (devices/host/system.h) supaya
 * mesin bisa menghasilkan dataset dari self-play tanpa pustaka. Ukuran blok
 * dikunci _Static_assert: pelatih di repo lain akan membaca berkas ini dengan
 * asumsi layout persis ini, jadi perubahan layout harus menaikkan versi.
 */
#include "core/dataset/dataset.h"            /* k_dataset, k_rekam_posisi, K_* */
#include "core/posisi/papan/papan.h"         /* k_fen_tulis, k_eksekusi_kunci */
#include "core/posisi/eksekusi/eksekusi.h" /* k_eksekusi_kunci */
#include "devices/host/system.h"             /* k_sys_open/close/write */

/* kunci ukuran rekam: FEN 96 + 16 byte bidang lain = 112 (tanpa padding). */
_Static_assert(sizeof(k_rekam_posisi) == 112, "k_rekam_posisi harus 112 byte");

/* flag open biner dari sistem (posix, bukan AKU/konstanta bahasa). */
#define K_BUKA_TULIS_O_WRONLY ((k_i32)1) /* 0x1: tulis saja */
#define K_BUKA_TULIS_O_CREAT  ((k_i32)64)  /* 0x40: buat bila belum ada */
#define K_BUKA_TULIS_O_TRUNC   ((k_i32)512) /* 0x200: kosongkan berkas */
#define K_BUKA_MODE ((k_i32)420)           /* 0644 rw-r--r-- */

/* tulis satu blok; kembalikan true hanya bila seluruh n byte terkirim. */
static kbool
tulis_blok(k_i32 fd, const void *data, k_usize n)
{
    const char *p = (const char *)data; /* kursor tulis */
    k_usize sisa = n;                  /* sisa byte yang belum terkirim */

    while (sisa > 0)
    {
        k_isize tulis = k_sys_write(fd, p, sisa);

        if (tulis <= 0) /* 0 atau negatif: pipa penuh/putus */
            return K_FALSE;

        p += tulis;      /* maju sejauh bytes yang benar-benar ditulis */
        sisa -= (k_usize)tulis;
    }

    return K_TRUE;
}

kbool
k_dataset_mulai(k_dataset *ds, const char *path)
{
    ds->fd = k_sys_open(path, K_BUKA_TULIS_O_WRONLY | K_BUKA_TULIS_O_CREAT |
                              K_BUKA_TULIS_O_TRUNC, K_BUKA_MODE);

    if (ds->fd < 0) /* path tidak bisa dibuat/ditulis */
    {
        ds->terbuka = K_FALSE;
        ds->jumlah = 0;
        return K_FALSE;
    }

    ds->terbuka = K_TRUE;
    ds->jumlah = 0;

    /* header 32 byte: penanda 8 + versi u32 + ukuran rekam u32 + padding. */
    k_u8 header[K_DATASET_HEADER_UKURAN];

    for (k_usize i = 0; i < K_DATASET_HEADER_UKURAN; i++)
        header[i] = 0; /* nolkan agar padding pasti deterministik */

    k_usize panjang = 0; /* kursor isi header */

    for (k_usize i = 0; i < 8; i++) /* salin penanda 8 byte "KMRCDS01" */
        header[panjang++] = (k_u8)K_DATASET_PENANDA[i];

    k_u32 versi = K_DATASET_VERSI; /* nomor versi layout rekam */

    for (k_usize i = 0; i < 4; i++) /* u32 little-endian (host + MCU sama) */
        header[panjang++] = (k_u8)(versi >> (8 * i));

    k_u32 ukuran = (k_u32)K_DATASET_REKAM_UKURAN;

    for (k_usize i = 0; i < 4; i++) /* u32 little-endian */
        header[panjang++] = (k_u8)(ukuran >> (8 * i));

    if (!tulis_blok(ds->fd, header, K_DATASET_HEADER_UKURAN)) /* gagal I/O */
    {
        k_sys_close(ds->fd);
        ds->terbuka = K_FALSE;
        ds->fd = -1;
        return K_FALSE;
    }

    return K_TRUE;
}

void
k_dataset_rekam(k_dataset *ds, const k_posisi *pos, k_i32 skor, k_u8 hasil,
                k_u32 ply)
{
    if (!ds || !ds->terbuka) /* baik gagal dibuka maupun belum mulai */
        return;

    k_rekam_posisi rekam; /* satu blok biner yang akan ditulis */

    rekam.kunci = k_eksekusi_kunci(pos); /* kunci Zobrist posisi */
    rekam.skor = skor;
    rekam.giliran = (k_u8)pos->giliran;
    rekam.hasil = hasil;
    rekam.ply = (k_u8)(ply > 255 ? 255 : ply); /* gen-1: pakai saja u8 */

    for (k_usize i = 0; i < sizeof(rekam.fen); i++)
        rekam.fen[i] = 0; /* nolkan agar padding tak menyampur FEN parsial */

    k_fen_tulis(pos, rekam.fen, sizeof(rekam.fen)); /* teks FEN + NUL */

    if (!tulis_blok(ds->fd, &rekam, K_DATASET_REKAM_UKURAN)) /* gagal I/O */
        return;

    ds->jumlah++; /* hanya hitung rekam yang benar-benar terkirim */
}

void
k_dataset_selesai(k_dataset *ds)
{
    if (!ds || !ds->terbuka) /* sudah ditutup / gagal dibuka */
        return;

    k_sys_close(ds->fd); /* tutup descriptor berkas */

    ds->terbuka = K_FALSE;
    ds->fd = -1;
}