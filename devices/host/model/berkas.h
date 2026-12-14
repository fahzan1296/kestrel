/* Kestrel MK1 — pemuat berkas `.knn` untuk CLI mesin (host Linux).
 *
 * Berkas dibaca ke buffer statis satu kali (tanpa alokasi) lalu divalidasi
 * melalui `k_model_isi`. Jalur ini khusus perangkat host; target
 * embedded memakai loader sendiri. */
#ifndef KESTREL_DEVICES_MESIN_MODEL_BERKAS_H
#define KESTREL_DEVICES_MESIN_MODEL_BERKAS_H

#include "core/model/model.h" /* k_model, k_model_isi */

/* batas ukuran berkas .knn (H maks efektif ~660 dengan fitur 770). */
#define K_MODEL_BERKAS_MAKS ((k_usize)524288)

/* Muat berkas `path` (KNN1) ke buffer statis dan isi `m` dari sana.
 * Kembalikan true bila berkas sah dan layout tervalidasi; `m` menunjuk ke
 * buffer statis internal sehingga hanya satu model aktif per proses. */
kbool k_model_muat(const char *path, k_model *m);

/* Cari pasangan `--model <path>` di argv[2..]; muat berkas bila ada.
 * Kembalikan pointer model statis, atau 0 bila tak ada opsi.
 * Bila opsi ada tetapi gagal dimuat, set `*gagal` = K_TRUE. */
const k_model *k_model_dari_arg(int argc, char **argv, kbool *gagal);

/* Pindai argv[2..] dan kembalikan argumen posisional (non-opsi) ke `out`.
 * Opsi `--model <nilai>` di-skip bersama nilainya; return = jumlah ditemukan
 * (0..maks). Ordering bebas: opsi boleh sebelum/sesudah argumen. */
int k_arg_posisional(int argc, char **argv, const char **out, int maks);

#endif /* KESTREL_DEVICES_MESIN_MODEL_BERKAS_H */