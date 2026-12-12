# Catatan perubahan

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/), dan
proyek ini memakai [Semantic Versioning](https://semver.org/lang/id/) — selama
fase fondasi (belum ada rilis) entri masuk ke bagian **Belum Dirilis**.

## [Belum Dirilis]

### Ditambah

- Fondasi inti C freestanding `no_std` untuk host dan ESP32-S3: `core/inti/`
  (tipe dasar + primitif memori/bit/teks, termasuk `memcpy`/`memset`/`memcmp`
  ABI C karena GCC memanggilnya saat kompilasi freestanding) dan
  `core/dukungan/` (pemformat angka `k_fmt_*`, pembangkit acak determinis
  splitmix64).
- Abstraksi keluaran `devices/channel` dengan implementasi host (syscall
  `write`/`exit` langsung) dan ESP32-S3 (UART0), plus startup `_start` custom
  untuk kedua platform.
- Runner uji `tests/` dengan registry kasus statis: `./build/test-host
  [penyaring]`.
- Gate arsitektur: `make check` menjalankan `tools/check-nostd.sh`,
  `tools/check-pure.sh` (tanpa Python di jalur build), dan
  `tools/check-structure.sh` (maks 5 file/folder, maks 250 SLOC/file).
- Fondasi bitboard + koordinat kotak: `core/koordinat/kotak.{h,c}` (a1=0 .. h8=63; baris 0 = rank 1, lajur 0 = 'a') dan `core/posisi/bitboard.{h,c}` (tabel serangan dibangun runtime oleh `k_bb_init()`; metode 'ray + nearest blocker' agar bisa ditukar ke magic bitboard tanpa mengubah pemakainya).
- Dokumentasi: `docs/architecture.md`, ADR 0001 (bahasa C freestanding
  `no_std`), ADR 0002 (flag tautan host), dan CHANGELOG ini.

### Diubah

- `core/` dipecah menjadi subfolder `inti/` dan `dukungan/` agar akar `core/`
  tidak memenuhi batas 5 file/folder; Makefile kini mengumpulkan sumber core
  secara rekursif (`find`), sehingga modul domain baru tidak perlu diubah lagi.
- `tests/` mendapat subfolder `tests/acuan/bitboard.h`: implementasi acuan independen (jalan per kotak, bukan tabel garis) untuk memvalidasi modul secara eksponensial (64 kotak × 8 pola occupancy).

### Diperbaiki

- SIGBUS saat menjalankan binari host `-O2`: halaman tautan ELF bawaan `ld`
  (64 KiB) membuat segmen LOAD RW tak sejajar mod halaman sehingga `.bss`
  dipetakan keliru. Tautan host sekarang memakai
  `-Wl,-z,max-page-size=4096` (diagnosis lengkap di ADR 0002).
- `tools/check-pure.sh` kini membangun daftar berkas dari `find` plus
  `grep -vxF`; versi glob sebelumnya bisa melewatkan berkas secara senyap.
- `tools/check-nostd.sh` memakai daftar dari `find` untuk alasan yang sama.

### Status

Bitboard, generator langkah, Zobrist, FEN, dan perft belum ada — lihat
[Roadmap](README.md#roadmap). NNUE/policy-head masih blueprint, tidak boleh
diklaim selesai sebelum implementasi terukur.