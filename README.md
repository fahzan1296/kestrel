# Kestrel MK1

Kestrel MK1 adalah mesin catur yang ditulis dari awal dalam C11 freestanding.
Implementasinya tidak bergantung pada libc atau allocator dan saat ini berjalan
sebagai biner host untuk pengujian, pencarian, evaluasi, dan pembangkitan data
self-play.

## Status

Komponen yang sudah tersedia:

- posisi catur lengkap dan pembacaan/penulisan FEN;
- bitboard, generator langkah legal, castling, en-passant, dan `perft`;
- make/unmake, kunci Zobrist inkremental, dan deteksi posisi terminal;
- evaluator PeSTO material + PSQT bertaper fase;
- pencarian alpha-beta dengan iterative deepening, quiescence, move ordering,
  aspiration window, null-move pruning, dan transposition table;
- self-play determinis dan format dataset biner `KMRCDS01`;
- runner uji serta gate arsitektur host no_std.

NNUE/policy-head masih berupa kerangka model dan belum menjadi komponen
terukur untuk performa mesin. Lihat [status dan roadmap](docs/architecture.md).

## Persyaratan

- GCC host;
- GNU Make;
- arsitektur host `x86_64` atau `aarch64`.

## Mulai cepat

```sh
# Susun dan jalankan seluruh uji host.
make test

# Jalankan semua gate dan uji.
make check

# Susun mesin host.
make mesin

./build/mesin-host versi
./build/mesin-host eval "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
./build/mesin-host cari "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1" 8
```

Argumentasi FEN perlu dikutip agar diperlakukan sebagai satu argumen. Subperintah
self-play dapat menghasilkan dataset:

```sh
./build/mesin-host selfplay build/data.kmrcds 10 4
./build/mesin-host selfplay build/data.kmrcds 10 4 12345 8
```

Parameter pilihan terakhir masing-masing adalah benih RNG dan jumlah ply acak
awal (maksimum 60).

## Dokumen

- [Arsitektur](docs/architecture.md) — lapisan kode, alur startup, dan roadmap.
- [ADR 0001](docs/decisions/0001-bahasa-c-freestanding-no-std.md) — C11 freestanding.
- [ADR 0002](docs/decisions/0002-flag-tautan-host-max-page-size.md) — flag tautan host.
- [ADR 0003](docs/decisions/0003-skema-indeks-arah-garis.md) — indeks arah bitboard.
- [ADR 0004](docs/decisions/0004-eval-psqt-pesto.md) — evaluasi PeSTO.
- [ADR 0005](docs/decisions/0005-pencarian-alpha-beta-tabel-transposisi.md) — pencarian.

## Struktur kode

```text
core/        implementasi inti mesin
devices/     abstraksi keluaran, syscall host, dan biner mesin
tests/       runner uji dan suite per modul
tools/       gate no_std, kemurnian, dan struktur
docs/        arsitektur serta keputusan arsitektur
build/       artefak build lokal; tidak di-commit
```

Aturan struktur ditegakkan oleh `make check`:

- maksimum 5 berkas per folder;
- maksimum 250 SLOC per berkas;
- tanpa header atau fungsi pustaka standar di jalur inti;
- tidak ada Python atau tool lain sebagai jalur build;
- kode, komentar, dan dokumen memakai Bahasa Indonesia dengan istilah teknis
  Inggris yang lazim.

Tautan host wajib memakai `-Wl,-z,max-page-size=4096`. Tanpa flag itu, ELF
default dapat memetakan segmen `.bss` secara salah dan menyebabkan `SIGBUS`
sebelum instruksi pengguna dijalankan. Detailnya ada di
[ADR 0002](docs/decisions/0002-flag-tautan-host-max-page-size.md).

## Lisensi

Apache License 2.0. Lihat `legal/LICENSE` dan `legal/NOTICE`.