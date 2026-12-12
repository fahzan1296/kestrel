# 0004 — Evaluasi statis awal: PeSTO material + PSQT bertaper fase

- Status: Diterima
- Tanggal: 2026-12-12
- Konteks: Kestrel MK1 butuh evaluasi statis pertama untuk self-play dan
  perbandingan berminat sebelum pencarian ada. Tuntutan: determinis,
  tanpa alokasi heap, C freestanding `no_std`, cepat dieksekusi (NPS tinggi),
  dan cukup terukur agar tidak jadi kabut kebetulan.

## Keputusan

Memakai tabel PeSTO (Ronald Friederichsen, lisensi bebas) dengan variabel
sudut-pandang putih persis sebagaimana definisinya, bukan versi "mirror
vertikal" yang biasa dipakai mesin lain. Interpolasi dua fase:

```
fasa   = min(24, sum(bobot_fase[jenis]))             /* 0..24, berat di atas */
skor   = (mg * fasa + eg * (24 - fasa)) / 24         /* C: pemotongan ke nol */
```

Bobot fase per bidak: $Q=4, R=2, B=1, N=1$; fase = jumlah berat jenis bidak non-paon (semua bidak di papan, bukan hanya yang hidup), dijepit ke 24; tidak ada offset jumlah pion.
PP (kedekatan pion-raja) dan ancangan-nyaman-rumah-raja tetap per fase
sesuai tabel aslinya.

Evaluator mengekspor dua putusan: `k_evaluasi_putih` (cp, sudut pandang putih)
dan `k_evaluasi_giliran` (relatif pihak berjalan). Tidak ada tempo giliran —
posisi identik selalu bernilai sama agar pencarian stabil dan harvest/selfplay
tak bising.

## Konsekuensi

- Evaluasi awal jauh di bawah Elo mesin modern; ini pondasi terukur, bukan
  produk akhir. Ekstensi (mobilitas, pasangan benteng, struktur pion,
  ancangan terhadap raja) masuk setelah data self-play tersedia.
- Simetri cermin TIDAK dipertahankan: tabel PeSTO asimetris vertikal (mis. ratu mg a1 = -20 vs h8 = -17), jadi skor posisi warna-tukar ≠ lawan skor asal. Yang dikunci tes: simetri ratu-raja-saja (0), nilai acuan literal per pengujian acuan, dan tempo tidak berpengaruh pada skor papan.
- Selisih tabel terhadap "mirror" asal tidak dapat divalidasi dari skor total
  (bit memori sama); pengujian memakai nilai acuan literal, bukan skor
  kumulatif yang bisa mengambang.
- NNUE/policy-head tetap di luar ruang lingkup hingga tahap latih data.

## Alternatif yang ditolak

- EVALUASI hanya material: cepat, tapi self-play melatih model deg-denganan
  cuma totalisasi materi; PSQT memberi sinyal posisional sejak awal.
- HCE kustom tangan sendiri: butuh eksperimen rubah banyak untuk setara
  PeSTO; tidak ada bukti empiris pra-print.
- Evaluasi linenagn "mirror vertikal" PeSTO: identik secara sel tetapi
  membingungkan jejak review (nah, saya sudah memutuskan memakai versi putih
  apa adanya untuk kesetaraan cermin).