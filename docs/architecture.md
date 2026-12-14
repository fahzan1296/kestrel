# Arsitektur Kestrel MK1

Mesin catur target: **paling kuat dan paling efisien**. Rust → C freestanding
(ADR 0001). Tujuan fase ini: fondasi deterministik tanpa libc yang bisa diuji di
host, lalu tumbuh ke mesin penuh.

## Lapisan

```
core/    inti/      types.h (tipe dasar: k_u8..k_u64, kbool, K_SWAP, K_ARRAY_LEN),
               basic.h/.c (mem*/k_mem*_words, k_ctz/k_clz/k_popcount/k_lsb,
               k_bswap32/64, k_strlen/k_streq)
    dukungan/  format.{h,c} (k_fmt_u32/i64/hex64), random.{h,c} (splitmix64)
    koordinat/ kotak.{h,c} (indeks a1=0..h8=63, konversi karakter FEN)
    posisi/    bitboard/  (tabel serangan runtime; ray+nearest-blocker)
               papan/    {papan.h,basic,FEN}, langkah/, eksekusi/ (make/unmake + Zobrist)
pencarian/  {pencarian.c driver}, urut.c (move ordering), waktu.c,
               inti/{inti.h, terminal.c, kuiesens.c, negamax.c}
devices/     abstraction channel + implementasi host
  channel.h  API: k_write/k_write_str/k_write_u32/k_write_i64/k_write_hex64/k_exit,
             makro K_WRITE/K_WRITE_LINE
  host/      start.c (_start, k_start_host), system.h/.c (syscall langsung),
             channel.c (k_write loop partial-write + k_exit)
tests/       main.c (k_main runner + registry statis), kasus/*.c (uji per modul),
             acuan/bitboard.h (acuan uji bitboard, implementasi independen)
tools/       gate: check-nostd.sh, check-pure.sh, check-structure.sh
```

Modul domain baru (posisi, langkah, hash, movegen) tumbuh sebagai subfolder baru
di `core/` — bukan menumpuk file di akar `core/` — agar batas 5 file per folder dan
250 SLOC per file terjaga tanpa refactor struktural.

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

## Kenapa maximal 5 file & 250 SLOC

Batas keras agar setiap modul tetap terbaca dan bisa direview; pelanggaran
ditangkap gate struktur, bukan manusia.

## Codegraph (Trailmark)

Snapshot graf kode dibangkitkan dengan Trailmark dan diperbarui setiap perubahan
struktur:

```bash
trailmark analyze . -l c --json --output .trailmark/codegraph.json
```

- `.trailmark/codegraph.json` — graf penuh (node fungsi/file, edge `calls`).
- Dipakai untuk: blast radius tiap perubahan, daftar entry point, dan review
  arsitektural (graph diff antar commit).

## Roadmap fondasi mesin (urut)

1. ✅ `core/koordinat/kotak` (indeks kotak) + `core/posisi/bitboard` (serangan) — selesai, `make check` hijau.
2. ✅ `core/posisi/papan` (posisi penuh + FEN baca/tulis) dan `core/posisi/eksekusi` (make/unmake + Zobrist).
3. `core/posisi/movegen` + `perft` (kiwipete d1=48, d2=2039, d3=97862, d4=4085603, d5=197280) sebagai bukti kebenaran; `perft` diuji dengan divergensi test angka turunan.
4. ✅ `core/pencarian` (pencarian.c driver iterative deepening + aspiration, `urut.c` move ordering MVV-LVA/killer/history, `inti/` berisi negamax alpha-beta + quiescence capture/promo + penilaian terminal). Loop langkah root kini dikelola driver `k_pencarian_lintasan_akar` (bangkit langkah root legal sekali/iterasi, best move = indeks daftar → legal by construction, tanpa kanal `langkah_root`); batas ply keras `K_PLY_MAKS` (128) berlaku pada negamax + quiescence. Dan evaluator PSQT PeSTO `Penilai`. Sisa: transposition table, perkuatan quiescence (check evasion), lalu harness self-play determinis.
5. Pipeline data NNUE (lihat docs/arsitektur); NNUE/policy masih blueprint — jangan diklaim ada sebelum implementasi terukur.