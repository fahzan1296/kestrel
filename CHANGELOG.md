# Catatan perubahan

Format mengikuti [Keep a Changelog](https://keepachangelog.com/id/1.1.0/), dan
proyek ini memakai [Semantic Versioning](https://semver.org/lang/id/) — selama
fase fondasi (belum ada rilis) entri masuk ke bagian **Belum Dirilis**.

## [Belum Dirilis]

### Ditambah

- Fondasi inti C freestanding `no_std` untuk host: `core/inti/`
  (tipe dasar + primitif memori/bit/teks, termasuk `memcpy`/`memset`/`memcmp`
  ABI C karena GCC memanggilnya saat kompilasi freestanding) dan
  `core/dukungan/` (pemformat angka `k_fmt_*`, pembangkit acak determinis
  splitmix64).
- Abstraksi keluaran `devices/channel` dengan implementasi host (syscall
  `write`/`exit` langsung) plus startup `_start` custom.
- Runner uji `tests/` dengan registry kasus statis: `./build/test-host
  [penyaring]`.
- Gate arsitektur: `make check` menjalankan `tools/check-nostd.sh`,
  `tools/check-pure.sh` (tanpa Python di jalur build), dan
  `tools/check-structure.sh` (maks 5 file/folder, maks 250 SLOC/file).
- `core/posisi/eksekusi/` (make/unmake) + Zobrist: `eksekusi.c` melakukan
  korban en-passant, promosi, geser benteng castling, hitungan
  separuh/penuh, dan kunci inkremental XOR; `zobrist.c` membangkitkan tabel
  determinis (splitmix64) dan `k_zobrist_kunci()` menghitung kunci penuh dari
  papan/giliran/castling/ep.
- `k_zobrist_siapkan()` + pemanggilannya dari `k_posisi_kosong`,
  `k_posisi_awal`, dan `k_fen_baca` agar tabel siap tanpa urutan init manual.
- Fondasi bitboard + koordinat kotak: `core/koordinat/kotak.{h,c}` (a1=0 .. h8=63; baris 0 = rank 1, lajur 0 = 'a') dan `core/posisi/bitboard.{h,c}` (tabel serangan dibangun runtime oleh `k_bb_init()`; metode 'ray + nearest blocker' agar bisa ditukar ke magic bitboard tanpa mengubah pemakainya).
- `core/evaluasi/` (nilai + tabel PeSTO, dua fase bergabung): material +
  PSQT pipa fase dengan fasa 0..24; `k_evaluasi_putih` (cp, sudut pandang
  putih) dan `k_evaluasi_giliran` (relatif pihak berjalan); tanpa tempo
  giliran sehingga posisi identik selalu bernilai sama. Lihat
  `docs/decisions/0004-eval-psqt-pesto.md`.
- Dokumentasi: `docs/architecture.md`, ADR 0001 (bahasa C freestanding
  `no_std`), ADR 0002 (flag tautan host), dan CHANGELOG ini.

### Diubah

- `core/` dipecah menjadi subfolder `inti/` dan `dukungan/` agar akar `core/`
  tidak memenuhi batas 5 file/folder; Makefile kini mengumpulkan sumber core
  secara rekursif (`find`), sehingga modul domain baru tidak perlu diubah lagi.
- `tests/` mendapat subfolder `tests/acuan/bitboard.h`: implementasi acuan independen (jalan per kotak, bukan tabel garis) untuk memvalidasi modul secara eksponensial (64 kotak × 8 pola occupancy).
- Bidang target ESP32-S3 dihapus total (proyek dibatalkan: modal besar,
  margin tak sebesar perkiraan). Repo kini host-only; lintasan firmware,
  tautan silang, dan instalator tidak ada. Fokus pindah ke model
  (PSQT/NNUE) dan self-play.

### Diperbaiki

- SIGBUS saat menjalankan binari host `-O2`: halaman tautan ELF bawaan `ld`
  (64 KiB) membuat segmen LOAD RW tak sejajar mod halaman sehingga `.bss`
  dipetakan keliru. Tautan host sekarang memakai
  `-Wl,-z,max-page-size=4096` (diagnosis lengkap di ADR 0002).
- `tools/check-pure.sh` kini membangun daftar berkas dari `find` plus
  `grep -vxF`; versi glob sebelumnya bisa melewatkan berkas secara senyap.
- `tools/check-nostd.sh` memakai daftar dari `find` untuk alasan yang sama.
- `k_eksekusi_disorang()` salah menandai kotak diserang: ujung jalur slider
  yang hanya memblok ikut terhitung sebagai penyerang (kiwipete f3
  dilaporkan diserang oleh kuda hitam f6). Helper `k_ada_penyerang()` kini
  menyaring jenis penyerang pada benteng/ratu dan gajah/ratu; serangan pion
  memakai arah pion sisi yang diserang secara eksplisit.
- Target en-passant hanya ditulis bila ada pion lawan yang benar-benar bisa
  menangkap (`k_ep_bisa_ditangkap()`); dorongan tanpa korban tidak lagi
  membuka berkas ep sehingga kunci Zobrist tidak bercabang (repitisi dan
  transposition table tetap akurat).
- Kunci inkremental `k_eksekusi_make()` tidak membalik kontribusi giliran
  ketika hitam yang jalan (XOR hanya masuk, tak pernah keluar). Kini XOR
  tepat sekali per make karena giliran selalu berganti.
- Uji `case_eksekusi.c`: `K_WRITE(s->nama)` memakai `sizeof` pointer sehingga
  mencetak byte sampah; nama variabel kini ditulis `k_write_str()`. Skenario
  lama juga punya harap FEN keliru (en-passant, castling hak benteng,
  nomor langkah penuh) dan perbandingan kunci memakai kunci pra-make;
  sekarang diuji terhadap hitungan penuh sesudah make.

### Status

Bitboard, posisi/FEN, dan make/unmake + Zobrist sudah jalan (`make check`
hijau). Generator langkah legal, `perft`, pencarian, evaluator PSQT, dan
pipeline NNUE belum ada — lihat [Roadmap](README.md#roadmap). NNUE/policy-head
masih blueprint, tidak boleh diklaim selesai sebelum implementasi terukur.