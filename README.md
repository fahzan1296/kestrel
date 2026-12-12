# Kestrel MK1

Mesin catur tulis sendiri: **paling kuat dan paling efisien**. Rust → C freestanding
`no_std` (lihat [ADR 0001](docs/decisions/0001-bahasa-c-freestanding-no-std.md)):
diretahami penuh, satu toolchain untuk host dan ESP32-S3, tanpa libc/allocator.

> **Status: fondasi.** Runner uji + primitif inti sudah jalan (`make check` hijau).
> Bitboard, generator langkah, Zobrist, FEN, perft, pencarian, dan evaluator masih
> tahap berikutnya. NNUE/policy-head masih blueprint — belum ada.

## Cepat

```sh
make test     # susun + jalankan uji host (freestanding, tanpa libc)
make check    # gate: no_std, kemurnian, struktur, lalu uji
make cross    # susun firmware ESP32-S3 (butuh tools/setup-toolchain.sh)
make clean
make help
```

Butuh `gcc` (host) dan opsional toolchain `xtensa-esp32s3-elf` untuk `make cross`.

## Struktur

```
core/            inti murni (tanpa I/O): inti/{types,basic}, dukungan/{format,random} (dan modul domain: posisi, langkah, hash)
devices/         channel (abstraksi) + host/ dan esp32s3/ (implementasi)
tests/           k_main runner (tests/main.c) + kasus uji (tests/case_basic.c)
tools/           gate pematuhan aturan + setup toolchain silang
docs/            architecture.md + decisions/ (ADR 0001, 0002)
build/           artefak (tidak di-commit)
```

Aturan ditegakkan gate, bukan manusia:

- maks **5 file per folder**, maks **250 SLOC per file** — `make check-structure`
- maks **~30% baris komentar/dokumentasi** oleh file (dicatat di review, tidak otomatis)
- **tidak ada header pustaka standar** (`<>`) dan fungsi libc di jalur inti/firmware — `make check-nostd`
- **tidak ada Python/tool lain** sebagai jalur build — `make check-pure`
- komentar/dok/identifikasi memakai **Bahasa Indonesia** + istilah teknis Inggris yang lazim
- commit Conventional Commits dalam Bahasa Indonesia; sasaran: `main` selalu stabil

## Catatan teknis penting

Tautan host **wajib** `-Wl,-z,max-page-size=4096`. Tanpa itu, `ld` membuat LOAD RW
64K-sejajar yang salah posisi mod halaman → kernel memetakan `.bss` keliru →
**SIGBUS saat exec sebelum kode pertama jalan** (diagnosis di
[ADR 0002](docs/decisions/0002-flag-tautan-host-max-page-size.md)).

## Roadmap

1. `core/board.h` bitboard + tipe dasar papan.
2. Generator langkah legal (inkl. castling, en-passant, check evasion).
3. Zobrist + baca/tulis FEN.
4. `perft` sebagai pembuktian kebenaran generator.
5. Pencarian + evaluator PSQT, lalu pipeline NNUE (lihat docs/arsitektur).

## Token Lichess (aturan keamanan operasional)

Token dibaca dari `LICHESS_TOKEN`, `./.env`, lalu `$HOME/secrets/.env`. Token tidak
pernah dicetak, masuk kode, log, commit, atau jawaban.

## Lisensi

Belum ditetapkan (akan ditambahkan sebelum rilis publik pertama).
