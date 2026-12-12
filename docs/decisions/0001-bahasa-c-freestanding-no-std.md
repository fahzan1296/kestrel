# ADR 0001 — Bahasa implementasi: C11 freestanding (no_std)

- Status: diterima (2026-12-12)
- Konteks: repo awalnya scaffold Rust ( workspace krat `kestrel-core`, `kestrel-search`, dst).
  Target mesin harus jalan pada dua backend: host (pengujian, tanpa libc) dan
  mikrokontroler ESP32-S3 (tanpa operasi sistem).

## Keputusan

Pivot penuh ke **C11 freestanding `-nostdlib -nostartfiles`** untuk seluruh kode
inti, lapisan perangkat, dan runner uji. Tidak ada libc, runtime, atau pustaka
eksternal; semua primitif (`k_*`) ditulis sendiri.

## Alasan

1. Satu toolchain C melayani host dan target silang (xtensa-esp32s3-elf); tidak
   ada perbedaan runtime antara host dan firmware.
2. Startup dan tautan sepenuhnya di tangan kita: entri `_start` eksplisit,
   syscall langsung (host) dan linker script (firmware). Ini prasyarat mesin
   yang paling hemat memori/ukuran biner.
3. Bahasa Indonesia + istilah teknis Inggris dipakai konsisten; gate build
   (`make check`) menegakkan aturan tanpa bergantung pada tooling bahasa lain.

## Konsekuensi

- Tidak ada allocator: tak ada `malloc`/heap di jalur inti (lihat gate
  `tools/check-nostd.sh`).
- Uji host jalan sebagai ELF statis `-static -no-pie`; wajib memakai flag tautan
  `-Wl,-z,max-page-size=4096` (lihat ADR 0002).
- `make check` = tiga gate + uji: nostd, kemurnian (tanpa Python/Rust tooling di
  repo), struktur (maks 5 file/folder, maks 250 SLOC/file).
