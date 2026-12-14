# Arsitektur Kestrel MK1

Kestrel MK1 ditulis dalam C11 freestanding tanpa libc atau allocator
(lihat [ADR 0001](decisions/0001-bahasa-c-freestanding-no-std.md)). Saat ini
proyek membangun fondasi deterministik yang dapat diuji di host dan menyediakan
evaluasi, pencarian, serta pembangkitan data self-play.

## Lapisan

```text
core/
  inti/       tipe dasar dan primitif memori, bit, serta teks
  dukungan/   pemformat angka dan random splitmix64
  koordinat/  pemetaan kotak dan konversi karakter FEN
  posisi/     bitboard, papan/FEN, langkah, eksekusi, movegen, dan Zobrist
  evaluasi/   evaluator material dan PSQT PeSTO
  pencarian/  driver, move ordering, waktu, terminal, negamax, dan TT
  dataset/    format rekam data biner
  selfplay/   permainan determinis untuk pembangkitan dataset
  model/      pemuatan model int8 dan antarmuka penilaian
devices/
  channel.h   API keluaran
  host/       startup, syscall host, kanal, dan pembaca model
  mesin/      subperintah versi, eval, cari, dan selfplay
tests/
  main.c      runner uji dan registry statis
  kasus/      suite uji per modul
  acuan/      implementasi acuan independen untuk bitboard
tools/
  gate no_std, kemurnian jalur build, dan batas struktur
```

Modul domain baru tumbuh sebagai subfolder baru di `core/`. Aturan ketergantungan
adalah: `core` tidak mengenal `devices`, `devices` memakai `core`, dan `tests`
memakai kedua lapisan tersebut.

## Startup host

1. `_start` pada `devices/host/start.c` atau `devices/mesin/mula.c` membaca
   pointer stack mentah dan meneruskan eksekusi ke fungsi `k_start_*`.
2. Fungsi start membaca `argc` dan `argv`, memanggil `k_main`, lalu keluar lewat
   syscall `exit`.
3. Runner uji menjalankan kasus melalui registry statis. Biner mesin memilih
   subperintah `versi`, `eval`, `cari`, atau `selfplay`.

Tanpa libc, CRT, atau TLS. Semua format keluaran melalui `devices/channel`
dan semua operasi sistem melalui wrapper syscall host.

## Batas struktur

Gate struktur membatasi:

- maksimum 5 berkas per folder;
- maksimum 250 SLOC per berkas;
- jalur inti tidak boleh memakai header atau fungsi pustaka standar.

Batas ini menjaga modul tetap kecil dan dapat direview. Pelanggaran ditangkap
oleh `make check-structure`, bukan oleh konvensi lisan.

## Graf kode

Trailmark dapat menghasilkan snapshot graf kode untuk membantu blast-radius
review dan analisis entry point:

```bash
trailmark analyze . -l c --json --output .trailmark/codegraph.json
```

## Status dan roadmap

1. ✅ Koordinat kotak, bitboard, dan tabel serangan.
2. ✅ Posisi/FEN, langkah, make/unmake, dan Zobrist.
3. ✅ Generator langkah legal serta uji `perft`.
4. ✅ Evaluator PSQT PeSTO, pencarian alpha-beta, quiescence, move ordering,
   dan transposition table.
5. ✅ Self-play determinis serta format dataset `KMRCDS01`.
6. Antarmuka model int8 tersedia untuk eksperimen. Pelatihan NNUE/policy-head
   dan validasi performa terukur belum menjadi bagian repo ini.
7. Peningkatan pencarian berikutnya: check evasion pada quiescence, futility
   dan pruning lanjutan, serta validasi Elo/SPRT.
