/* Kestrel MK1 — kasus uji jaringan nilai int8 (layout KNN1 sintetis).
 *
 * Model tiruan H=2/fitur=770 dibangun di memori statis dengan bobot yang
 * dipilih agar hasil akhir bisa dihitung tangan: fitur hanya diisi pada
 * empat indeks (raja putih e4/h1 + pasangan cermin) sehingga langkah
 * normalisasi sudut pandang aktif ikut terukur. Nilai acuan dihitung dari
 * hitungan Q0.20 eksplisit, bukan dari keluaran mesin.
 *
 * Kontrak yang diuji: uraian header (magic/versi/ukuran/H), pemetaan fitur
 * bidak-per-kotak beserta normalisasi giliran, determinisme, dan penolakan
 * buffer rusak.
 */
#include "core/inti/basic.h"          /* kbool, K_TRUE/K_FALSE, K_ARRAY_LEN */
#include "core/inti/types.h"          /* k_u8/k_i8/k_i32/k_i64/k_usize */
#include "core/koordinat/kotak.h"     /* K_KOTAK_JUMLAH */
#include "core/posisi/papan/papan.h"  /* k_posisi, K_BIDAK_*, k_fen_baca */
#include "core/model/model.h"         /* k_model, k_model_isi, k_model_nilai */
#include "devices/channel.h"          /* K_WRITE, K_WRITE_LINE */

#define K_CEK(ket, eks)                                                  \
    do                                                                   \
    {                                                                    \
        if (!(eks))                                                      \
        {                                                                \
            K_WRITE("  GAGAL: ");                                        \
            K_WRITE_LINE(ket);                                           \
            gagal_total++;                                               \
        }                                                                \
    } while (0)

#define K_H_TIRUAN ((k_u32)2)     /* unit tersembunyi model tiruan */
#define K_Q20 ((k_i64)1 << 20)    /* 1.0 dalam skala tetap Q0.20 */
#define K_SKALA_TIRUAN ((k_i32)2) /* skala2 tiruan: bobot kelipatan dua */

/* indeks fitur tiruan: raja putih e5 = (5*64+36); raja hitam h1 = (11*64+7);
 * cermin giliran: putih e5→hitam e4 (732), hitam h1→putih h6 (383). */
#define K_F_RAJA_E5 ((k_u32)356)
#define K_F_RAJA_H1 ((k_u32)711)
#define K_F_CERMIN_E4 ((k_u32)732)
#define K_F_CERMIN_H1 ((k_u32)383)
#define K_F_GILIRAN ((k_u32)768)

/* bobot tiruan diemas agar keluaran eksak: acc0 = 8 → relu(8.5) → 34 & 68. */
#define K_W_E4 ((k_i8)3)
#define K_W_H1 ((k_i8)5)
#define K_B1_EVEN ((k_i32)524288) /* +0.5 Q0.20 */
#define K_B1_ODD ((k_i32)(-262144)) /* -0.25 Q0.20 -> relu mati di unit 1 */
#define K_B2_A ((k_i32)0)
#define K_B2_B ((k_i32)0)
#define K_CP_KLIP ((k_i32)8000)          /* sama dengan artefak pelatihan */
#define K_NILAI_ACUAN ((k_i64)544000)    /* (34 + 0.5*68) * 8000 */

/* model tiruan terpasang: ukuran buffer = header + w1 + b1 + w2 + b2. */
#define K_TIRUAN_UKURAN ((k_usize)32 + (k_usize)K_H_TIRUAN *770 + (k_usize)K_H_TIRUAN *4 + (k_usize)2 *K_H_TIRUAN + 8)

static k_u8 k_tiruan[K_TIRUAN_UKURAN]; /* buffer KNN1 tiruan (statis) */

/* tulis satu u32 little-endian ke offset tertentu (tanpa libc). */
static void
k_tulis_u32(k_u8 *p, k_usize ofs, k_u32 v)
{
    p[ofs + 0] = (k_u8)(v & 0xffu);
    p[ofs + 1] = (k_u8)((v >> 8) & 0xffu);
    p[ofs + 2] = (k_u8)((v >> 16) & 0xffu);
    p[ofs + 3] = (k_u8)((v >> 24) & 0xffu);
}

/* tulis satu i32 little-endian (bit pattern sama dengan u32). */
static void
k_tulis_i32(k_u8 *p, k_usize ofs, k_i32 v)
{
    k_tulis_u32(p, ofs, (k_u32)v);
}

/* tulis satu int8 ke offset berbasis byte (w1/w2 dipadatkan tanpa padding). */
static void
k_tulis_i8(k_u8 *p, k_usize ofs, k_i8 v)
{
    p[ofs] = (k_u8)(k_i32)v; /* dua komplement: cast ulang ke byte */
}

/* tulis satu bobot lapis 1 pada posisi (fitur f, hidden j) tata letak
 * feature-major yang dibaca mesin: offset = ofs_w1 + f*h + j. */
static void
k_tulis_w1(k_u8 *p, k_usize ofs, k_u32 f, k_u32 j, k_i8 v)
{
    p[ofs + (k_usize)f * K_H_TIRUAN + j] = (k_u8)(k_i32)v; /* tata letak w1[f][j] */
}

/* susun ulang buffer tiruan dari nol (bobet deterministik, tanpa libc). */
static void
k_tiruan_bangun(k_usize rusak_ofs)
{
    k_usize ofs = 32; /* header sudah 32 byte; w1 menyusul */
    for (k_usize i = 0; i < K_TIRUAN_UKURAN; i++)
    {
        k_tiruan[i] = 0; /* nol penuh: semua fitur tak terpakai = 0 */
    }

    /* header: magic, versi, H, fitur, skala1, skala2, bobot, cp_klip. */
    k_tiruan[0] = (k_u8)'K';
    k_tiruan[1] = (k_u8)'N';
    k_tiruan[2] = (k_u8)'N';
    k_tiruan[3] = (k_u8)'1';
    k_tulis_u32(k_tiruan, 4, 1);
    k_tulis_u32(k_tiruan, 8, K_H_TIRUAN);
    k_tulis_u32(k_tiruan, 12, 770);
    k_tulis_i32(k_tiruan, 16, (k_i32)K_Q20);     /* skala1 = 1.0 */
    k_tulis_i32(k_tiruan, 20, K_SKALA_TIRUAN * (k_i32)K_Q20); /* skala2 = 2 */
    k_tulis_i32(k_tiruan, 24, (k_i32)(K_Q20 / 2)); /* bobot hasil = 0.5 */
    k_tulis_i32(k_tiruan, 28, K_CP_KLIP);

    /* w1 tata letak feature-major: kolom hidden di dalam tiap fitur. */
    k_tulis_w1(k_tiruan, ofs, K_F_RAJA_E5, 0, K_W_E4);
    k_tulis_w1(k_tiruan, ofs, K_F_RAJA_E5, 1, (k_i8)(-K_W_E4));
    k_tulis_w1(k_tiruan, ofs, K_F_RAJA_H1, 0, K_W_H1);
    k_tulis_w1(k_tiruan, ofs, K_F_RAJA_H1, 1, (k_i8)1);
    /* cermin giliran: bobot sama agar kedua sisi jalan bernilai identik. */
    k_tulis_w1(k_tiruan, ofs, K_F_CERMIN_E4, 0, K_W_E4);
    k_tulis_w1(k_tiruan, ofs, K_F_CERMIN_E4, 1, (k_i8)(-K_W_E4));
    k_tulis_w1(k_tiruan, ofs, K_F_CERMIN_H1, 0, K_W_H1);
    k_tulis_w1(k_tiruan, ofs, K_F_CERMIN_H1, 1, (k_i8)1);
    k_tulis_w1(k_tiruan, ofs, K_F_GILIRAN, 0, (k_i8)0); /* fitur giliran netral */
    k_tulis_w1(k_tiruan, ofs, K_F_GILIRAN, 1, (k_i8)0);

    ofs += (k_usize)K_H_TIRUAN * 770;
    k_tulis_i32(k_tiruan, ofs, K_B1_EVEN); /* b1[0] = +0.5 */
    k_tulis_i32(k_tiruan, ofs + 4, K_B1_ODD); /* b1[1] = -0.25 */

    ofs += (k_usize)K_H_TIRUAN * 4;
    /* w2[2][H]: baris keluaran 0/1; bobot 2 dan 4 agar kelipatan 17/34 Q20. */
    k_tulis_i8(k_tiruan, ofs, (k_i8)2);
    k_tulis_i8(k_tiruan, ofs + 1, (k_i8)(-3));
    k_tulis_i8(k_tiruan, ofs + 2, (k_i8)4);
    k_tulis_i8(k_tiruan, ofs + 3, (k_i8)6);

    ofs += (k_usize)2 * K_H_TIRUAN;
    k_tulis_i32(k_tiruan, ofs, K_B2_A); /* b2[0] = 0 */
    k_tulis_i32(k_tiruan, ofs + 4, K_B2_B); /* b2[1] = 0 */

    if (rusak_ofs) /* salah satu byte header diacak untuk uji penolakan */
    {
        k_tiruan[rusak_ofs]++;
    }
}

int
k_test_nnue(void)
{
    int gagal_total = 0;
    k_model m;
    k_posisi pos;
    kbool ok;

    k_tiruan_bangun(0);
    ok = k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN);
    K_CEK("model tiruan sah harus terurai", ok);
    if (!ok)
    {
        return gagal_total + 1; /* lanjut tak bermakna bila uraian gagal */
    }

    /* nilai acuan: relu(8*1.0 + 0.5) = 8.5 Q0.20; v0 = 34, v1 = 68 (skala2 = 2);
     * cp = ((34 + 0.5*68) * 8000) = 544000. */
    ok = k_fen_baca(&pos, "8/8/8/4K3/8/8/8/7k w - - 0 1");
    K_CEK("FEN raja terurai", ok);
    K_CEK("nilai model = 544000 cp pada posisi acuan",
          k_model_nilai(&m, &pos) == K_NILAI_ACUAN);

    /* determinisme: posisi identik dua kali harus sama. */
    K_CEK("nilai deterministik antar pemanggilan",
          k_model_nilai(&m, &pos) == k_model_nilai(&m, &pos));

    /* normalisasi giliran: hitam jalan pada papan sama -> bobot cermin. */
    ok = k_fen_baca(&pos, "8/8/8/4K3/8/8/8/7k b - - 0 1");
    K_CEK("nilai sama saat hitam jalan (sudut pandang aktif)",
          k_model_nilai(&m, &pos) == K_NILAI_ACUAN);

    /* posisi lain: hanya raja putih (e5), tak ada bidak lain -> acc0 = 0; cp = 32000. */
    ok = k_fen_baca(&pos, "8/8/8/5K2/8/8/8/8 w - - 0 1");
    K_CEK("nilai berubah pada posisi lain (32000 cp)",
          k_model_nilai(&m, &pos) == (k_i64)32000);

    /* penolakan buffer rusak: setiap cacat harus gagal uraian. */
    k_tiruan_bangun(1); /* byte 1 magic ('N' -> 'O') */
    K_CEK("magic rusak ditolak", !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN));
    k_tiruan_bangun(4);
    K_CEK("versi rusak ditolak", !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN));
    k_tiruan_bangun(0);
    K_CEK("buffer terlalu pendek ditolak",
          !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN - 1));
    k_tulis_u32(k_tiruan, 8, 1); /* H = 1 di bawah batas */
    K_CEK("H terlalu kecil ditolak", !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN));
    k_tulis_u32(k_tiruan, 8, 257); /* H di atas K_MODEL_H_MAKS */
    K_CEK("H terlalu besar ditolak", !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN));

    k_tiruan_bangun(0);
    k_tulis_u32(k_tiruan, 12, 769); /* fitur bukan 770 */
    K_CEK("jumlah fitur salah ditolak", !k_model_isi(&m, k_tiruan, K_TIRUAN_UKURAN));

    return gagal_total;
}