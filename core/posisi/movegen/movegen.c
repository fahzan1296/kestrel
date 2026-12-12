/* Kestrel MK1 — gerbang publik generator langkah + perft.
 *
 * perft rekursif: tiap simpul internal menjalankan make/unmake berpasangan,
 * setiap daun adalah satu langkah legal. Kedalaman 1 langsung memakai jumlah
 * langkah legal (setara perft daun) tanpa make/unmake tambahan.
 */
#include "core/posisi/movegen/movegen.h"
#include "core/posisi/eksekusi/eksekusi.h" /* make/unmake */

k_u64
k_moves_perft(k_posisi *pos, k_u32 kedalaman)
{
    k_daftar_langkah daftar;
    k_u64 total;

    if (kedalaman == 0)
        return K_U64(1);

    if (kedalaman == 1)
        return (k_u64)k_moves_sah(pos, &daftar);

    total = 0;

    {
        k_u16 jumlah = k_moves_sah(pos, &daftar);
        k_u16 i;

        for (i = 0; i < jumlah; i++)
        {
            k_undo undo;

            k_eksekusi_make(pos, daftar.langkah[i], &undo);
            total += k_moves_perft(pos, kedalaman - 1);
            k_eksekusi_unmake(pos, daftar.langkah[i], &undo);
        }
    }

    return total;
}