/* Kestrel MK1 — pemulihan langkah: unmake make/unmake null move.
 * Dipisah dari eksekusi.c agar tiap unit tetap kecil; null move hanya
 * dipakai null-move pruning di pencarian.
 */
#include "core/posisi/eksekusi/eksekusi.h" /* prototipe + tipe undo */

/* langkah kosong (null move): berganti giliran, hapus ep, hitungan
 * separuh dan penuh dibiarkan maju; kunci Zobrist mencerminkan itu. */
void
k_eksekusi_null(k_posisi *pos, k_undo *undo)
{
    undo->langkah = K_LANGKAH_TAK_ADA;
    undo->castling = pos->castling;
    undo->ep = pos->ep;
    undo->separuh = pos->separuh;
    undo->penuh = pos->penuh;
    undo->kunci = pos->kunci;
    undo->sita = K_BIDAK_TAK_ADA;

    if (pos->ep != K_EP_TAK_ADA)
    {
        pos->kunci ^= k_zobrist_ep(k_kotak_lajur((k_u32)pos->ep));
        pos->ep = K_EP_TAK_ADA;
    }

    pos->separuh++;
    if (pos->giliran == K_HITAM) /* hitam selesai jalan: langkah penuh berikutnya */
        pos->penuh++;

    pos->giliran = K_WARNA_LAWAN(pos->giliran);
    pos->kunci ^= k_zobrist_giliran();
}

void
k_eksekusi_unmake(k_posisi *pos, k_u16 langkah, const k_undo *undo)
{
    k_u32 dari = k_langkah_dari(langkah);
    k_u32 ke = k_langkah_ke(langkah);
    k_u32 jenis = k_langkah_jenis(langkah);
    k_u8 kita = K_WARNA_LAWAN(pos->giliran);
    k_u8 lawan = pos->giliran;

    /* null move: tak ada bidak yang bergerak; hanya state dikembalikan. */
    if (langkah == K_LANGKAH_TAK_ADA)
    {
        pos->castling = undo->castling;
        pos->ep = undo->ep;
        pos->separuh = undo->separuh;
        pos->penuh = undo->penuh;
        pos->giliran = kita;
        pos->kunci = undo->kunci;
        return;
    }

    /* castling: kembalikan benteng lebih dulu sebelum raja dipulihkan. */
    if (k_langkah_rok(langkah))
        k_geser_benteng_rok(pos, kita, ke, K_TRUE);

    /* promosi: bidak asal selalu pion. */
    if (k_langkah_promo(langkah))
        k_set_kotak(pos, dari, K_BIDAK_KODE(kita, K_PION));
    else
        k_set_kotak(pos, dari, pos->papan[ke]);

    k_set_kotak(pos, ke, K_BIDAK_TAK_ADA);

    /* pulihkan korban tangkap: biasa di kotak tujuan, ep di belakangnya. */
    if (jenis == K_LANGKAH_EP)
    {
        k_u32 korban = ke + (kita == K_PUTIH ? -8 : 8);
        k_set_kotak(pos, korban, K_BIDAK_KODE(lawan, K_PION));
    }
    else if (undo->sita != K_BIDAK_TAK_ADA)
    {
        k_set_kotak(pos, ke, undo->sita);
    }

    /* pulihkan seluruh state tambahan beserta kunci. */
    pos->castling = undo->castling;
    pos->ep = undo->ep;
    pos->separuh = undo->separuh;
    pos->penuh = undo->penuh;
    pos->giliran = kita;
    pos->kunci = undo->kunci;
}

