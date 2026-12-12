# Arsitektur Kestrel MK1

Mesin catur target: **paling kuat dan paling efisien**. Rust → C freestanding
(ADR 0001). Tujuan fase ini: fondasi deterministik tanpa libc yang bisa diuji di
host dan berjalan di ESP32-S3, lalu tumbuh ke mesin penuh.

## Lapisan

```
core/    inti/      types.h (tipe dasar: k_u8..k_u64, kbool, K_SWAP, K_ARRAY_LEN),
               basic.h/.c (mem*/k_mem*_words, k_ctz/k_clz/k_popcount/k_lsb,
               k_bswap32/64, k_strlen/k_streq)
    dukungan/  format.{h,c} (k_fmt_u32/i64/hex64), random.{h,c} (splitmix64)
    koordinat/ kotak.{h,c} (indeks a1=0..h8=63, konversi karakter FEN)
    posisi/    bitboard.{h,c} (tabel serangan runtime; ray+nearest-blocker)
devices/     abstraction channel + implementasi per platform
  channel.h  API: k_write/k_write_str/k_write_u32/k_write_i64/k_write_hex64/k_exit,
             makro K_WRITE/K_WRITE_LINE
  host/      start.c (_start, k_start_host), system.h/.c (syscall langsung),
             channel.c (k_write loop partial-write + k_exit)
  esp32s3/   start.c (_start, k_start_esp32s3), channel.c, linker.ld (peta memori)
tests/       main.c (k_main runner + registry statis), case_basic.c (primitif),
             acuan/bitboard.h (acuan uji bitboard, implementasi independen)
tools/       gate: check-nostd.sh, check-pure.sh, check-structure.sh,
             setup-toolchain.sh (xtensa-esp32s3, opsional)
```

Modul domain baru (posisi, langkah, hash) tumbuh sebagai subfolder baru di `core/` — bukan menumpuk file di akar `core/` — agar batas 5 file per folder dan 250 SLOC per file terjaga tanpa refactor struktural.

Aturan ketergantungan: `core` tidak tahu apa pun tentang `devices`; `devices`
memakai `core`; `tests` memakai keduanya. Maks **5 file per folder** dan **250
SLOC per file** (ditegakkan `make check`).

## Startup host (ringkas)

1. `_start` (asm di `devices/host/start.c`): `mov x0, sp; bl k_start_host`.
2. `k_start_host` membaca `sp[0]` sebagai argc dan `(char **)(sp+1)` sebagai argv,
   memanggil `k_main(argc, argv)`, lalu `k_exit(hasil)`.
3. `k_main` (tests/main.c): argumen pertama = penyaring nama kasus; berjalan
   memakai tabel registry statis `k_daftar`, mencetak `uji: <nama> ... LULUS`
   atau `GAGAL (n assertion)`; mengembalikan jumlah gagal sebagai kode keluar.

Tanpa libc, CRT, atau TLS. Semua format keluaran lewat `k_write` (loop dengan
penanganan partial-write dari syscall `write`).

## Startup firmware (ringkas)

`_start` ESP32-S3 menyalakan cache/stack sesuai `linker.ld`, lalu
`k_start_esp32s3` memanggil `k_main` yang sama; kanal keluaran serial-UART.
Toolchain: `tools/setup-toolchain.sh` (di luar repo), `make cross`.

## Kenapa maximal 5 file & 250 SLOC

Batas keras agar setiap modul tetap terbaca dan bisa direview; pelanggaran
ditangkap gate struktur, bukan manusia.

## Roadmap fondasi mesin (urut)

1. ✅ `core/koordinat/kotak` (indeks kotak) + `core/posisi/bitboard` (serangan) — selesai, `make check` hijau.
2. `core/posisi/papan.{h,c}`: posisi penuh (papan[64], giliran, castling, en-passant, hitungan langkah) + FEN baca/tulis.
3. Generator langkah legal + `perft` (kiwipete d5 = 197280) sebagai bukti kebenaran; `perft` diuji dengan divergensi test angka turunan.
4. Pencarian (alpha-beta + iteratif) dan evaluator PSQT `Penilai`; NNUE/policy
   masih blueprint — jangan diklaim ada sebelum implementasi terukur.
