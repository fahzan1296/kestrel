# Kestrel MK1

Mesin catur tulis sendiri: **paling kuat dan paling efisien**. Rust → C freestanding
`no_std` (lihat [ADR 0001](docs/decisions/0001-bahasa-c-freestanding-no-std.md)):
diretahami penuh, satu toolchain host, tanpa libc/allocator.

> **Status: fondasi + eksekusi.** Runner uji + primitif inti sudah jalan
> (`make check` hijau). Sudah ada: bitboard + tabel serang, posisi + FEN
> baca/tulis, langkah encoding, make/unmake + Zobrist inkremental. Belum ada:
> generator langkah legal, `perft`, pencarian, evaluator PSQT, pipeline NNUE.
> NNUE/policy-head masih blueprint — belum ada.

## Cepat

```sh
make test     # susun + jalankan uji host (freestanding, tanpa libc)
make check    # gate: no_std, kemurnian, struktur, lalu uji
make clean
make help
```

Butuh `gcc` (host).

## Struktur

```
core/            inti murni (tanpa I/O): inti/{types,basic}, dukungan/{format,random},
                 koordinat/kotak, posisi/{bitboard,papan,langkah,eksekusi}
devices/         channel (abstraksi) + host/ (implementasi)
tests/           k_main runner (tests/main.c) + kasus uji (tests/kasus/*.c)
tools/           gate pematuhan aturan
docs/            architecture.md + decisions/ (ADR 0001, 0002, ...)
build/           artefak (tidak di-commit)
```

Aturan ditegakkan gate, bukan manusia:

- maks **5 file per folder**, maks **250 SLOC per file** — `make check-structure`
- maks **~30% baris komentar/dokumentasi** oleh file (dicatat di review, tidak otomatis)
- **tidak ada header pustaka standar** (`<>`) dan fungsi libc di jalur inti — `make check-nostd`
- **tidak ada Python/tool lain** sebagai jalur build — `make check-pure`
- komentar/dok/identifikasi memakai **Bahasa Indonesia** + istilah teknis Inggris yang lazim
- commit Conventional Commits dalam Bahasa Indonesia; sasaran: `main` selalu stabil

## Catatan teknis penting

Tautan host **wajib** `-Wl,-z,max-page-size=4096`. Tanpa itu, `ld` membuat LOAD RW
64K-sejajar yang salah posisi mod halaman → kernel memetakan `.bss` keliru →
**SIGBUS saat exec sebelum kode pertama jalan** (diagnosis di
[ADR 0002](docs/decisions/0002-flag-tautan-host-max-page-size.md)).

## Roadmap

1. `core/posisi/papan.{h,c}`: posisi penuh + FEN baca/tulis. ✔
2. `core/posisi/eksekusi/` (make/unmake) + Zobrist + langkah. ✔
3. Generator langkah legal (inkl. castling, en-passant, check evasion) + `perft` sebagai pembuktian kebenaran. ✔
4. Evaluator PSQT `Penilai` (PeSTO) → pencarian alpha-beta + quiescence (capture/promo, delta pruning). ✔ — berikutnya: transposition table, check-evasion di quiescence, harness self-play determinis.
5. Pipeline data NNUE (hasil + FEN dari self-play) → training; NNUE masuk engine hanya setelah PSQT lulus Elo/SPRT.

## Token Lichess (aturan keamanan operasional)

Token dibaca dari `LICHESS_TOKEN`, `./.env`, lalu `$HOME/secrets/.env`. Token tidak
pernah dicetak, masuk kode, log, commit, atau jawaban.

## Lisensi

Belum ditetapkan (akan ditambahkan sebelum rilis publik pertama).