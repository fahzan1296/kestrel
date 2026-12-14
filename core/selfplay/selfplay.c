/* Kestrel MK1 — self-play determinis (implementasi).
 *
 * Tiap langkah: bangkitkan langkah legal; bila tak ada → mate/stalemate
 * (selesai); bila hitungan separuh mencapai 100 → seri (aturan 50 langkah);
 * bila ply mencapai batas → permainan dinyatakan tak selesai. Selain itu
 * jalankan pencarian berbatas kedalaman (tanpa batas waktu supaya determinis),
 * catat posisi + skor, lalu eksekusi langkah terbaik.
 *
 * Repetisi tiga-kali TIDAK dideteksi (belum ada riwayat kunci): permainan
 * self-play panjang tetap diberhenti batas ply, jadi dampaknya hanya berkas
 * latih memuat posisi berulang — bukan kesalahan hasil permainan.
 *
 * Pembukaan acak: ply pertama tempat config ply_acak dimainkan dengan langkah
 * acak dari RNG bercasek, sehingga dataset bervariasi antar benih sementara
 * tetap determinis per benih.
 */
#include "core/selfplay/selfplay.h"        /* k_selfplay_*, K_HASIL_* */
#include "core/posisi/movegen/movegen.h"   /* k_moves_sah, k_daftar_langkah */
#include "core/posisi/eksekusi/eksekusi.h" /* k_eksekusi_make/unmake */
#include "core/pencarian/inti/inti.h"      /* k_pencarian_adalah_mate */
#include "core/pencarian/pencarian.h"      /* k_pencarian_mulai, hasil */
#include "core/dukungan/random.h"       /* k_random_* (pembukaan acak) */

/* batas aturan lima puluh langkah: hitungan separuh >= 100 berarti remis. */
#define K_SEPARUH_REMIS ((k_u32)100)

/* mainkan satu langkah mensimulasikan giliran, kembalikan true bila permainan
 * masih berjalan (langkah dieksekusi) atau false bila sudah berakhir. */
static kbool
k_selfplay_satu_permain(k_posisi *kerja, const k_selfplay_konfig *konfig,
                    k_selfplay_penyangga *penyangga, k_pencarian *pc, k_undo *undo,
                    k_random *acak, k_u8 *hasil_akhir, k_u32 *ply_lihat)
{
    k_daftar_langkah daftar;        /* penampung langkah candidate */
    k_u16 jumlah = k_moves_sah(kerja, &daftar); /* langkah legal */

    if (jumlah == 0) /* tanpa langkah legal: cek mate vs stalemate */
    {
        if (k_pencarian_adalah_mate(kerja, &daftar))
        {
            /* pihak berjalan dimati: lawannya yang menang. */
            *hasil_akhir = (kerja->giliran == K_PUTIH) ? K_HASIL_HITAM
                                                       : K_HASIL_PUTIH;
            return K_FALSE; /* permainan berakhir: mati */
        }
        else
        {
            *hasil_akhir = K_HASIL_SERI; /* stalemate = remis */
        }

        return K_FALSE; /* permainan berakhir */
    }

    if (kerja->separuh >= K_SEPARUH_REMIS) /* aturan 50 langkah */
    {
        *hasil_akhir = K_HASIL_SERI;
        return K_FALSE;
    }

    if (*ply_lihat >= konfig->ply_maks) /* batas panjang permainan */
    {
        *hasil_akhir = K_HASIL_TAK_SELESAI;
        return K_FALSE; /* batas panjang tercapai: selesai */
    }

    /* fase pembukaan acak: pilih langkah legal tanpa pencarian, agar tiap
     * permainan berbeda antar benih (random pembukaan) tanpa biaya pencarian
     * dan tetap determinis per benih. */
    if (*ply_lihat < konfig->ply_acak)
    {
        k_u16 indeks = (k_u16)(k_random_next(acak) % jumlah);
        k_eksekusi_make(kerja, daftar.langkah[indeks], undo);
        (*ply_lihat)++;
        return K_TRUE;
    }

    k_batas_pencarian batas; /* batas: hanya kedalaman, tanpa waktu (determinis) */

    batas.waktu_ms = 0;
    batas.waktu_soft_ms = 0;
    batas.nodes_maks = 0;
    batas.kedalaman_maks = konfig->kedalaman;

    /* model dipilih per giliran supaya duel dua model (bukan hanya PSQT)
     * tetap berjalan lewat jalur selfplay yang sama. */
    pc->model = (kerja->giliran == K_PUTIH) ? konfig->model_putih
                                            : konfig->model_hitam;

    k_pencarian_mulai(pc, kerja, &batas); /* cari langkah terbaik */

    /* catat posisi (sebelum eksekusi) + skor dari sisi berjalan; posisi
     * terminal tak dicatat karena skor pencarian di sana bersifat termal. */
    if (penyangga->jumlah < K_SELFPLAY_PLY_MAKS)
    {
        k_catatan_langkah *c = &penyangga->catatan[penyangga->jumlah];
        c->posisi = *kerja;            /* salin blok struct (104 byte) */
        c->skor = (k_i32)pc->hasil.skor; /* cp, batasi ke i32 aman untuk NNUE */
        penyangga->jumlah++;           /* catatan terisi bertambah */
    }

    k_eksekusi_make(kerja, pc->hasil.langkah_terbaik, undo); /* jalan */
    (*ply_lihat)++; /* langkah ke-... */
    return K_TRUE; /* permainan lanjut */
}

void
k_selfplay_permainan(k_posisi *awal, const k_selfplay_konfig *konfig,
                    k_selfplay_penyangga *penyangga,
                    k_selfplay_ringkasan *ringkas, k_pencarian *pc,
                    k_dataset *ds)
{
    k_u32 kedalaman = konfig->kedalaman ? konfig->kedalaman
                                        : K_SELFPLAY_KEDALAMAN_BAWAAN;
    k_u32 ply_maks = konfig->ply_maks ? konfig->ply_maks
                                      : K_SELFPLAY_PLY_MAKS;
    k_selfplay_konfig pakai; /* konfig final (default terisi) */

    pakai.kedalaman = kedalaman;
    pakai.ply_maks = ply_maks;
    pakai.benih = konfig->benih;   /* benih pembukaan acak */
    pakai.ply_acak = konfig->ply_acak; /* banyak ply acak di awal */
    pakai.model_putih = konfig->model_putih;
    pakai.model_hitam = konfig->model_hitam;

    k_random acak; /* RNG pembukaan (benih 0 tetap sah, dipetakan ke 1) */
    k_random_seed(&acak, pakai.benih ? pakai.benih : (k_u64)1);

    k_posisi kerja;          /* posisi berjalan (awal disalin) */
    k_undo undo; /* undo eksekusi langkah (buffer lokasi) */
    k_pencarian_inisialisasi(pc); /* bersihkan killer/history/TT state */

    kerja = *awal;             /* pemanggil tidak dimutasi */
    penyangga->jumlah = 0;     /* buffer dipakai ulang */
    k_u8 hasil = K_HASIL_TAK_SELESAI; /* belum ada keputusan akhir */
    k_u32 ply = 0;             /* penghitung langkah */

    while (K_TRUE)
    {
        if (!k_selfplay_satu_permain(&kerja, &pakai, penyangga, pc, &undo, &acak, &hasil, &ply))
            break; /* permainan selesai (mate/remis/batas ply) */
    }

    for (k_u32 i = 0; i < penyangga->jumlah; i++)
    {
        const k_catatan_langkah *c = &penyangga->catatan[i];

        k_dataset_rekam(ds, &c->posisi, c->skor, hasil, i);
    }

    ringkas->ply = ply;         /* jumlah langkah dimainkan */
    ringkas->hasil = hasil;     /* K_HASIL_* */
}