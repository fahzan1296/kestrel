# ADR 0003: Skema indeks arah garis bitboard

- Status: diterima
- Tanggal: 2026-12-12
- Konteks: tabel `k_garis_benteng[64][4]` dan `k_garis_gajah[64][4]` menyimpan
  ray penuh per kotak per arah. Kode pencari blokir terdekat harus tahu arah
  mana yang indeks kotaknya naik (ambil bit terendah dengan `k_ctz`) dan mana
  yang turun (`63 - k_clz`). Mengandalkan urutan yang "kelihatan benar" sudah
  menghasilkan bug tersembunyi saat `k_bb_antara()` ditulis ulang (XOR lawan
  arah salah pilih) — dan bug itu lulus kompilasi, hanya tertangkap uji
  komparatif eksponensial.

## Keputusan

- Indeks arah mengikuti pola tetap **naik, turun, naik, turun**:
  - k_garis_benteng: 0 = N (+8), 1 = S (-8), 2 = E (+1), 3 = W (-1)
  - k_garis_gajah: 0 = NE (+9), 1 = SE (-7), 2 = NW (+7), 3 = SW (-9)
- `k_arah_naik[4] = {K_TRUE, K_FALSE, K_TRUE, K_FALSE}` adalah satu-satunya
  sumber kebenaran; slot indeks-naik (0 dan 2) dipakai sebagai constensi
  `63 - k_clz` untuk slot turun (1 dan 3).
- Pasangan arah berlawanan selalu selisih XOR: **1** untuk slider kartesian
  (N↔S, E↔W) dan **3** untuk diagonal (NE↔SW, SE↔NW). Operasi lawan arah
  HARUS memakai konstanta selisih ini secara eksplisit, bukan `arah ^ lawan`
  di tempat yang sama (itu menegak `arah ^ (arah ^ 1) == 1`, bukan arah lawan).
- Ray TIDAK memuat kotak asal; serangan slider memicu kotak pemblok (kotak itu
  masih bisa diserang/diambil).

## Konsekuensi

- Bug salah-indeks arah hanya tertangkap uji komparatif terhadap implementasi
  acuan yang berjalan berbeda (`tests/acuan/bitboard.h`), bukan oleh compiler
  maupun uji nilai tangan sebagian. Because itu `tests/acuan/` wajib dipakai
  untuk setiap fungsi turunan garis; jangan diperkecil menjadi tabel tetap
  tanpa memperbarui acuan.
- Bila nanti diganti magic bitboard, kontrak ini menyusut jadi peta delapan
  arah; kode `k_terdekat`/pemakai tetap tanpa perubahan.