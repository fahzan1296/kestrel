/* Kestrel MK1 — pembacaan berkas `.knn` lewat syscall host (tanpa libc). */
#include "devices/host/model/berkas.h" /* kontrak pemuat */
#include "devices/host/system.h"        /* k_sys_open/read/close */
#include "core/inti/basic.h"            /* k_streq, kbool */

#define K_O_RDONLY ((k_i32)0) /* flag Linux: baca saja. */
#define K_MODEL_BACA_BLOK ((k_usize)65536)

#define K_MODEL_SLOT_JUMLAH ((k_usize)2) /* dua model hidup sekaligus (duel) */

static k_u8 g_buf[K_MODEL_SLOT_JUMLAH][K_MODEL_SLOT_MAKS]; /* satu slot per pemain duel. */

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
        if (total >= K_MODEL_SLOT_MAKS)
        {
            k_sys_close(fd);
            return K_FALSE; /* terlalu besar */
        }
        k_isize n = k_sys_read((int)fd, g_buf[0] + total, K_MODEL_BACA_BLOK);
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

    /* pointer `m->mentah` diisi k_model_isi menunjuk ke slot pertama g_buf[0]. */
    return k_model_isi(m, g_buf[0], total);
}

kbool k_model_muat_slot(int slot, const char *path, k_model *m)
{
    if (!path || !m || slot < 0 || (k_usize)slot >= K_MODEL_SLOT_JUMLAH)
    {
        return K_FALSE;
    }
    k_isize fd = k_sys_open(path, K_O_RDONLY, 0);
    if (fd < 0)
    {
        return K_FALSE;
    }

    k_u8 *buf = g_buf[slot]; /* slot pemain (putih = 0) */
    k_usize total = 0;
    for (;;)
    {
        if (total >= K_MODEL_SLOT_MAKS)
        {
            k_sys_close(fd);
            return K_FALSE; /* terlalu besar */
        }
        k_isize n = k_sys_read((int)fd, buf + total, K_MODEL_BACA_BLOK);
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

    return k_model_isi(m, buf, total);
}

static const char *cari_nilai_opsi(int argc, char **argv, const char *nama, int batas_awal)
{
    for (int i = batas_awal; i < argc - 1; ++i)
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

    const char *path = cari_nilai_opsi(argc, argv, "--model", 2);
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

const k_model *k_model_opsi(int argc, char **argv, const char *nama, int slot,
                            kbool *gagal)
{
    *gagal = K_FALSE;

    const char *path = cari_nilai_opsi(argc, argv, nama, 2);
    if (!path)
    {
        return (const k_model *)0; /* opsi tak dipakai: pemain pakai PSQT */
    }

    static k_model m[K_MODEL_SLOT_JUMLAH]; /* satu model statis per slot */
    if (!k_model_muat_slot(slot, path, &m[slot]))
    {
        *gagal = K_TRUE;
        return (const k_model *)0;
    }
    return &m[slot];
}

int k_arg_posisional(int argc, char **argv, const char **out, int maks)
{
    static const char *opsi_nilai[] = {"--model", "--model-putih", "--model-hitam"};
    k_usize jml_opsi = sizeof(opsi_nilai) / sizeof(opsi_nilai[0]);

    int n = 0;
    for (int i = 2; i < argc && n < maks; ++i)
    {
        int lewati = 0; /* jumlah token yang dilewati untuk opsi bernilai */
        for (k_usize j = 0; j < jml_opsi; ++j)
        {
            if (k_streq(argv[i], opsi_nilai[j]))
            {
                lewati = 2; /* nama opsi + nilainya */
                break;
            }
        }
        if (lewati)
        {
            i += lewati - 1; /* -1 karena ++i milik for */
            continue;
        }
        out[n++] = argv[i];
    }
    return n;
}