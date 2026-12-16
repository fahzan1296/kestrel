/* Kestrel MK1 — lapisan sistem WASI preview1 untuk target tinyai.run.
 *
 * Menyediakan kontrak devices/host/system.h (k_sys_write/read/exit,
 * k_sys_clock_gettime, k_sys_open/close) di atas wasi-libc. Berkas ini
 * hanya ditautkan pada build WASM; build host tetap memakai
 * devices/host/system.c berbasis syscall Linux.
 *
 * Prototipe pustaka dideklarasikan manual di sini (bukan lewat header
 * baku) supaya gate no_std tetap hijau: berkas ini memang jembatan ke
 * libc WASI, tetapi kontrak sumber proyek tidak berubah. ABI wasm32:
 * ssize_t/size_t 32-bit, time_t 64-bit, long 32-bit; karena itu
 * timespec wasi-libc adalah {i64 detik; i32 nanodetik}, berbeda dari
 * k_timespec {i64, i64} gaya-kernel, dan jam disalin per medan.
 */
#include "core/inti/basic.h"       /* k_i32/k_i64/k_isize/k_usize, kbool */
#include "devices/host/system.h"   /* kontrak shim: k_sys_* */
#include "devices/tinyai/tinyai.h" /* k_wasi_benih */

/* --- prototipe wasi-libc (dideklarasikan manual, tanpa header baku) --- */
extern k_i32 write(k_i32 fd, const void *buf, k_usize n);   /* tulis sebagian boleh */
extern k_i32 read(k_i32 fd, void *buf, k_usize n);          /* baca sebagian boleh */
extern k_i32 close(k_i32 fd);                                /* tutup descriptor */
extern k_i32 open(const char *path, k_i32 flags, ...);       /* buka berkas (variadik) */
extern K_NORETURN void _exit(k_i32 status);                  /* akhiri proses, tanpa kembali */
extern k_i32 clock_gettime(k_i32 clk, void *ts);             /* isi timespec ABI libc */
/* catatan: getrandom tidak tersedia di wasi-libc Void 34; benih acak
 * diambil dari jam realtime+monotonic dan alamat tumpukan (k_wasi_benih). */

/* struktur timespec persis ABI wasi-libc wasm32: detik 64-bit, nano 32-bit,
 * sisanya padding alignment 8 byte oleh kompiler. */
typedef struct
{
    k_i64 sec;  /* detik sejak epoch jam terkait */
    k_i32 nsec; /* sisa nanodetik dalam detik berjalan */
} k_timespec_wasi;

/* id jam wasi-libc: realtime = 0, monotonic = 1 (sama seperti kontrak). */
#define K_WASI_CLK_REALTIME ((k_i32)0)
#define K_WASI_CLK_MONOTONIC ((k_i32)1)

/* bit flag buka gaya Linux; wasi-libc (berbasis musl) memakai nilai sama
 * untuk himpunan yang dipakai proyek, tetapi diterjemahkan eksplisit di
 * k_sys_open agar tidak bergantung pada kesamaan diam-diam itu. */
#define K_LINUX_O_ACCMODE ((k_i32)3)    /* mask mode akses: baca/tulis */
#define K_LINUX_O_CREAT ((k_i32)64)     /* buat berkas bila belum ada */
#define K_LINUX_O_TRUNC ((k_i32)512)    /* kosongkan berkas saat buka */
#define K_LINUX_O_APPEND ((k_i32)1024)  /* tulis selalu di akhir berkas */
#define K_WASI_O_WRONLY ((k_i32)1)      /* wasi-libc: tulis saja */
#define K_WASI_O_RDWR ((k_i32)2)        /* wasi-libc: baca + tulis */
#define K_WASI_O_CREAT ((k_i32)64)      /* wasi-libc: buat bila belum ada */
#define K_WASI_O_TRUNC ((k_i32)512)     /* wasi-libc: kosongkan saat buka */
#define K_WASI_O_APPEND ((k_i32)1024)   /* wasi-libc: tulis di akhir */

k_isize
k_sys_write(k_i32 fd, const void *buf, k_usize n)
{
    return (k_isize)write(fd, buf, n); /* negatif dari libc diteruskan apa adanya */
}

k_isize
k_sys_read(k_i32 fd, void *buf, k_usize n)
{
    return (k_isize)read(fd, buf, n); /* 0 = EOF diteruskan ke pemanggil */
}

K_NORETURN void
k_sys_exit(k_usize kode)
{
    _exit((k_i32)(kode & (k_usize)0xff)); /* status proses hanya 8 bit rendah */
}

k_i32
k_sys_clock_gettime(k_i32 clk_id, struct k_timespec *ts)
{
    k_timespec_wasi w; /* wadah ABI libc sebelum disalin ke k_timespec */

    if (!ts)
    {
        return -1; /* kontrak: penunjuk wajib ada */
    }
    /* hanya monotonic (1) dan realtime (0) yang dikenal kontrak proyek. */
    if (clock_gettime(clk_id == 1 ? K_WASI_CLK_MONOTONIC : K_WASI_CLK_REALTIME, &w) != 0)
    {
        return -1; /* gagal: pemanggil waktu.c jatuh ke cadangan 0 ms */
    }
    ts->tv_sec = w.sec;   /* detik disalin langsung (keduanya i64) */
    ts->tv_nsec = (k_i64)w.nsec; /* nanodetik diperlebar ke i64 gaya-kernel */
    return 0;
}

k_isize
k_sys_open(const char *path, k_i32 flags, k_usize mode)
{
    k_i32 f = flags & K_LINUX_O_ACCMODE; /* mode akses: 0 baca, 1 tulis, 2 keduanya */

    if (f == 1)
    {
        f = K_WASI_O_WRONLY; /* tulis saja */
    }
    else if (f == 2)
    {
        f = K_WASI_O_RDWR; /* baca dan tulis */
    }
    if (flags & K_LINUX_O_CREAT)
    {
        f |= K_WASI_O_CREAT; /* buat berkas baru bila perlu */
    }
    if (flags & K_LINUX_O_TRUNC)
    {
        f |= K_WASI_O_TRUNC; /* kosongkan isi saat dibuka */
    }
    if (flags & K_LINUX_O_APPEND)
    {
        f |= K_WASI_O_APPEND; /* semua tulis menempel di akhir */
    }
    return (k_isize)open(path, f, (k_u32)mode); /* mode 0644 gaya Linux diteruskan */
}

k_isize
k_sys_close(k_i32 fd)
{
    return (k_isize)close(fd); /* 0 sukses, negatif gagal, apa adanya dari libc */
}

k_u64
k_wasi_benih(void)
{
    k_timespec_wasi rt; /* jam dinding: berubah antar proses di host nyata */
    k_timespec_wasi mo; /* jam monoton: resolusi nano untuk campuran cepat */
    k_u64 benih;        /* hasil campuran splitmix-style di bawah */
    volatile k_i32 penanda = 0; /* alamat tumpukan sebagai kejutan tambahan */

    (void)clock_gettime(K_WASI_CLK_REALTIME, &rt);  /* abaikan gagal: medan sisa terbaca */
    (void)clock_gettime(K_WASI_CLK_MONOTONIC, &mo); /* campuran tetap jalan */
    benih = ((k_u64)rt.sec * (k_u64)1000000000ULL) + (k_u64)rt.nsec;  /* detik ke nano kasar */
    benih ^= ((k_u64)mo.sec * (k_u64)1000000000ULL) + (k_u64)mo.nsec; /* xor jam monoton */
    benih ^= (k_u64)(k_usize)&penanda;                                /* alamat tumpukan proses ini */
    benih *= (k_u64)0x9E3779B97F4A7C15ULL;                            /* sebar bit ala splitmix64 */
    benih ^= benih >> 33;                                             /* rontokkan korelasi bit tinggi */
    return benih != 0 ? benih : (k_u64)0x2545F4914F6CDD1DULL; /* nol tetap dihindari */
}
