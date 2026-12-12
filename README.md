# Kestrel MK1

Engine catur inti **murni Rust + inline asm** (tanpa Python sebagai jalur
implementasi), berbasis **Rust `no_std`**, ditulis/dipelihara **Fahzan
Dewantara**. Merupakan pembangunan ulang arsitektur Kestrel ke workspace
bersih: krat inti hanya bergantung pada `core` + `alloc`, tanpa std, tanpa
tokio/reqwest/rayon, tanpa alokasi heap di jalur panas pencarian.
Satu-satunya krat ber-std adalah `kestrel-cli` (IO, argumen, pemuatan berkas
model).

Python **dilarang** menjadi jalur implementasi proyek ini (siapa pun yang
menambahkan berkas `.py` atau memanggil `python` di repo ini gagal
`make cek-pure`); pipa latih hanya boleh bergantung pada alat CUDA-side di
worker beban GPU terdistribusi, sedangkan target inti, ukuran binari, dan
portabilitas kerja di sini.

Tujuan kerja spesifik MK1 menyusul; sementara ini yang dikunci adalah aturan
arsiteknya di bawah.

## Struktur

| Krat | Peran |
|---|---|
| `kestrel-core` | papan, langkah+legalitas, zobrist, FEN, transposition table |
| `kestrel-nnue` | akumulator HalfK-style, kepala WDL, kepala policy, format `.kestrel` (KST3) |
| `kestrel-search` | negamax PVS, quiescence, pruning, ordering |
| `kestrel-eval` | WDL→centipawn, koreksi riwayat, fallback material |
| `kestrel-cli` | binari: `uci`/`bench`/`perft` (ber-std) |

## Aturan arsitektur (wajib)

1. Krat inti `#![no_std]` + `extern crate alloc`; tanpa `std::`, tanpa
   dependensi eksternal — dijaga `make cek-nostd`.
2. Nol alokasi heap per simpul pencarian; buffer pencari dialokasikan sekali
   (arena), seluruh buffer gilik eksplisit atau array tetap.
3. Determinisme: input identik → keluaran identik; tanpa waktu, tanpa IO, tanpa
   sumber keacakan di krat inti.
4. Batas file: ≤250 SLOC per berkas, ≤5 berkas per folder.
5. Bahasa Indonesia: pengidentifikasi, komentar, pesan galat, commit.
6. **Murni Rust + inline asm**: krat inti hanya boleh memakai `core`/`alloc` dan
   `core::arch` intrinsics (mis. NEON/SVE pada `aarch64`) di jalur panas, dengan
   komentar `SAFETY` untuk setiap blok asm/intrinsics dan bukti NPS sebelum
   sesudahnya; berkas `.py` atau referensi `python` dalam repo gagal `make cek-pure`.

## Kebijakan optimasi (agresif, terukur)

- Profil rilis: `opt-level=3`, `lto="fat"`, `codegen-units=1`,
  `panic="abort"`, `strip="symbols"` — kunci di `Cargo.toml`.
- `make build-native` → `-C target-cpu=native` (+AES/SSE4.2) untuk mesin ini
  saja; **tidak portabel**, jadi bukan default (biner dikirim ke worker latih
  heterogen). Ukur selisih NPS sebelum dipakai; kalau <2%, jangan dipakai.
- PGO (profil-guided): rencana eksplisit — build instrumen (`-Cprofile-generate`),
  jalankan `bench` representatif, `llvm-profdata merge`, rebuild
  (`-Cprofile-use`). Dokumentasikan delta NPS sebelum menjadikan default.
- Hot path pencarian: tanpa `clone`, tanpa `dyn`, tanpa `format!`, tanpa
  `unwrap()`; telemetri NPS wajib dilampirkan pada setiap claim kecepatan.

## Verifikasi

```sh
make build        # cargo build --release -p kestrel-cli (portabel)
make build-native # opsi agresif spesifik-mesin
make test         # cargo test --workspace
make cek-nostd    # gate arsitektur (grep std:: pada krat inti)
make cek-pure     # gate arsitektur (Python/`.py`/`python` dilarang di repo ini)
make clippy       # cargo clippy --workspace --all-targets -- -D warnings
```

## Status

Setup arsitektur selesai (scaffold kosong + gate + profil agresif).
Implementasi modul di atas `kestrel-core`…`kestrel-eval` menyusul.