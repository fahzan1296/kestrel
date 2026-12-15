/* Kestrel MK1 — evaluasi PeSTO: material + PSQT per fase, tanpa alokasi.
 *
 * Akumulasi mg/eg/fase dirawat inkremental di `k_posisi` (dihitung ulang
 * penuh oleh `k_posisi_segarkan`, disesuaikan per perubahan kotak oleh
 * `k_set_kotak`) sehingga penilaian satu posisi adalah interpolasi O(1)
 * dari tiga pencacah; bidak hitam dibalik baris agar tabel putih bisa
 * dipakai langsung. Fasa permainan = jumlah kontribusi jenis bidak
 * non-pion, dijepit ke K_EVAL_FASE_MAKS; interpolasi
 * (mg*fasa + eg*(24-fasa)) / 24. Penjumlahan integer inkremental memberi
 * hasil yang sama persis dengan menjumlah ulang seluruh papan.
 * Kontribusi per bidak, penyesuaian inkremental, dan interpolasi skor
 * tinggal di `nilai.h` sebagai inline wajib agar pemanggil terpanas
 * (`k_set_kotak` pada make/unmake, daun pencarian) menanggung lookup
 * tabel tanpa panggilan eksternal; file ini hanya memegang hitung ulang
 * seluruh papan yang jalur dinginnya sekali per muat posisi.
 */
#include "core/evaluasi/nilai.h"
#include "core/evaluasi/tabel.h"


/* hitung ulang akumulasi eval dari seluruh papan; dipanggil `k_posisi_segarkan`
 * setiap papan ditulis langsung di luar `k_set_kotak` (FEN, posisi awal). */
void
k_evaluasi_hitung_akumulasi(k_posisi *pos)
{
    if (pos == K_NULL)
        return;

    pos->eval_mg = 0;
    pos->eval_eg = 0;
    pos->eval_fase = 0;

    for (k_u32 kotak = 0; kotak < K_KOTAK_JUMLAH; kotak++)
    {
        k_u8 bidak = pos->papan[kotak];
        k_i64 mg;
        k_i64 eg;
        k_i32 fase;

        if (bidak == K_BIDAK_TAK_ADA)
            continue;

        k_kontribusi(kotak, bidak, &mg, &eg, &fase);
        pos->eval_mg += mg;
        pos->eval_eg += eg;
        pos->eval_fase += fase;
    }
}

