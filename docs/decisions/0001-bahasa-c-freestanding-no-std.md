# ADR 0001 — Bahasa implementasi: C11 freestanding (no_std)

- Status: diterima (2026-12-12)
- Konteks: repo awalnya scaffold Rust ( workspace krat `kestrel-core`, `kestrel-search`, dst).
  Target mesin satu backend saja: host (pengujian, tanpa libc). Proyek tinggi
  (mikrokontroler ESP32-S3) dibatalkan pada 2026-12-12 — modal dan risikonya
  besar sementara marginnya tak sebesar perkiraan; fokus pindah ke model
  (PSQT/NNUE) dan self-play.

## Keputusan

Pivot penuh ke **C11 freestanding `-nostdlib -nostartfiles`** untuk seluruh kode
inti, lapisan perangkat, dan runner uji. Tidak ada libc, runtime, atau pustaka
eksternal; semua primitif (`k_*`) ditulis sendiri.

## Alasan

1. Satu toolchain C hanya untuk host: tanpa perbedaan runtime, tanpa tautan
   silang yang harus dikelola dan diuji.
2. Startup dan tautan sepenuhnya di tangan kita: entri `_start` eksplisit dan
   syscall langsung (host). Ini prasyarat mesin yang paling hemat ukuran biner.
3. Bahasa Indonesia + istilah teknis Inggris dipakai konsisten; gate build
   (`make check`) menegakkan aturan tanpa bergantung pada tooling bahasa lain.

## Konsekuensi

- Tidak ada allocator: tak ada `malloc`/heap di jalur inti (lihat gate
  `tools/check-nostd.sh`).
- Uji host jalan sebagai ELF statis `-static -no-pie`; wajib memakai flag tautan
  `-Wl,-z,max-page-size=4096` (lihat ADR 0002).
- `make check` = tiga gate + uji: nostd, kemurnian (tanpa Python/Rust tooling di
  repo), struktur (maks 5 file/folder, maks 250 SLOC/file).
