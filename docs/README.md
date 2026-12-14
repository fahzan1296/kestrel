# Dokumentasi Kestrel MK1

Dokumentasi ini dibagi berdasarkan tujuan:

- [Arsitektur](architecture.md) — gambaran lapisan kode dan status implementasi.
- [Keputusan arsitektur](decisions/) — alasan keputusan lintas versi.

## Urutan bacaan

1. Mulai dari [README proyek](../README.md) untuk persyaratan dan perintah dasar.
2. Baca [arsitektur](architecture.md) untuk memahami batas modul dan alur proses.
3. Gunakan daftar ADR berikut bila butuh konteks keputusan implementasi:

| ADR | Topik |
| --- | --- |
| [0001](decisions/0001-bahasa-c-freestanding-no-std.md) | C11 freestanding dan no_std |
| [0002](decisions/0002-flag-tautan-host-max-page-size.md) | Pengaturan tautan host |
| [0003](decisions/0003-skema-indeks-arah-garis.md) | Indeks arah dan ray bitboard |
| [0004](decisions/0004-eval-psqt-pesto.md) | Evaluasi PeSTO |
| [0005](decisions/0005-pencarian-alpha-beta-tabel-transposisi.md) | Pencarian dan tabel transposisi |
