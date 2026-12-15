/* Kestrel — hasil perintah `cari` untuk konsumen eksternal (duel A/B).
 *
 * Baris lama `langkah:` (hex mentah) dipertahankan apa adanya demi
 * kompatibilitas; di sini ditambah dua baris yang bisa dibaca mesin lain:
 * `langkah-terbaik:` dalam teks UCI dan `fen-hasil:` — FEN posisi setelah
 * langkah terbaik dimainkan. Dengan begitu pengemudi eksternal dapat
 * menyusun permainan penuh dari proses ke proses tanpa menyentuh
 * pencarian itu sendiri, dan skor pencarian tidak berubah sejengkal pun.
 *
 * Bila tak ada langkah (mate/stalemate), langkah ditulis `(tak-ada)` dan
 * fen-hasil sama dengan fen masukan — penanda terminal yang eksplisit,
 * bukan fen kosong yang ambigu.
 */
#include "core/inti/basic.h"              /* k_strlen */
#include "core/posisi/eksekusi/eksekusi.h" /* k_eksekusi_make, k_undo */
#include "core/pencarian/pencarian.h"       /* k_pencarian (hasil + info) */
#include "devices/channel.h"               /* k_write, K_WRITE */
#include "core/dukungan/format.h"          /* k_fmt_hex64, angka desimal */
#include "devices/mesin/mesin.h"           /* k_cetak_hasil_cari, k_cetak_blok_cari */

/* cetak `langkah-terbaik:` (UCI) dan `fen-hasil:` untuk satu pencarian. */
void
k_cetak_hasil_cari(k_posisi *pos, k_u16 langkah_terbaik)
{
    char teks[6];      /* UCI 4..5 aksara + NUL */
    char fen[128];     /* teks FEN posisi hasil */
    k_undo undo;       /* jejak eksekusi (tak dipakai untuk unmake di sini) */

    K_WRITE("langkah-terbaik: ");
    k_langkah_teks(langkah_terbaik, teks);
    if (teks[0] != '\0')
    {
        k_write(teks, k_strlen(teks));
    }
    else
    {
        K_WRITE("(tak-ada)");
    }
    k_write("\n", 1);

    if (langkah_terbaik != K_LANGKAH_TAK_ADA)
    {
        k_eksekusi_make(pos, langkah_terbaik, &undo);
    }

    k_fen_tulis(pos, fen, sizeof fen);
    K_WRITE("fen-hasil: ");
    k_write(fen, k_strlen(fen));
    k_write("\n", 1);
}

/* cetak blok keluaran penuh satu pencarian: langkah hex mentah, skor cp,
 * kedalaman tercapai, node, lalu langkah-terbaik + fen-hasil (baris yang
 * dibaca pengemudi). Dipakai perintah `cari` (satu tembakan) dan `sesi`
 * (persisten) supaya format keluaran tidak pernah bercabang dua. */
void
k_cetak_blok_cari(k_pencarian *pc, k_posisi *pos)
{
    char buf[24]; /* buffer hex (prefiks + 16 digit) */

    K_WRITE("langkah: ");
    k_usize n = k_fmt_hex64(buf, pc->hasil.langkah_terbaik);
    k_write(buf, n);                    /* kode mentah (belum ada coords) */
    k_write("\n", 1);

    K_WRITE("skor cp (berjalan): ");
    k_write_i64(pc->hasil.skor, K_FALSE);
    k_write("\n", 1);

    K_WRITE("kedalaman: ");
    k_write_u32(pc->hasil.kedalaman, K_TRUE);

    K_WRITE("node: ");
    k_write_u32((k_u32)pc->info.nodes, K_TRUE);
    k_cetak_hasil_cari(pos, pc->hasil.langkah_terbaik);
}
