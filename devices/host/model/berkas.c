/* Kestrel MK1 — pembacaan berkas `.knn` lewat syscall host (tanpa libc). */
#include "devices/host/model/berkas.h" /* kontrak pemuat */
#include "devices/host/system.h"        /* k_sys_open/read/close */
#include "core/inti/basic.h"            /* k_streq, kbool */

#define K_O_RDONLY ((k_i32)0) /* flag Linux: baca saja. */
#define K_MODEL_BACA_BLOK ((k_usize)65536)

static k_u8 g_buf[K_MODEL_BERKAS_MAKS]; /* satu model aktif per proses; buffer statis bebas dari beban stack. */

kbool k_model_muat(const char *path, k_model *m)
{
    if (!path || !m)
    {
        return K_FALSE;
    }
    k_isize fd = k_sys_open(path, K_O_RDONLY, 0);
    if (fd < 0)
    {
        return K_FALSE;
    }

    k_usize total = 0;
    for (;;)
    {
        if (total >= K_MODEL_BERKAS_MAKS)
        {
            k_sys_close(fd);
            return K_FALSE; /* terlalu besar */
        }
        k_isize n = k_sys_read((int)fd, g_buf + total, K_MODEL_BACA_BLOK);
        if (n < 0)
        {
            k_sys_close(fd);
            return K_FALSE;
        }
        if (n == 0)
        {
            break; /* EOF */
        }
        total += (k_usize)n;
    }
    k_sys_close(fd);

    /* pointer `m->mentah` diisi k_model_isi menunjuk ke buffer statis ini. */
    return k_model_isi(m, g_buf, total);
}

static const char *cari_nilai_opsi(int argc, char **argv, const char *nama)
{
    for (int i = 2; i < argc - 1; ++i)
    {
        if (k_streq(argv[i], nama))
        {
            return argv[i + 1]; /* pakai opsi pertama yang ditemukan */
        }
    }
    return (const char *)0;
}

const k_model *k_model_dari_arg(int argc, char **argv, kbool *gagal)
{
    *gagal = K_FALSE;

    const char *path = cari_nilai_opsi(argc, argv, "--model");
    if (!path)
    {
        return (const k_model *)0; /* tak ada opsi model: PSQT */
    }

    static k_model m; /* statis: hidup sampai proses selesai */
    if (!k_model_muat(path, &m))
    {
        *gagal = K_TRUE;
        return (const k_model *)0;
    }
    return &m;
}

int k_arg_posisional(int argc, char **argv, const char **out, int maks)
{
    int n = 0;
    for (int i = 2; i < argc && n < maks; ++i)
    {
        if (k_streq(argv[i], "--model"))
        {
            ++i; /* lewati nilai opsi */
            continue;
        }
        out[n++] = argv[i];
    }
    return n;
}