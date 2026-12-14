{
  "total_nodes": 374,
  "functions": 201,
  "classes": 0,
  "proxies": 99,
  "call_edges": 1123,
  "dependencies": [
    "core/dukungan/format.h",
    "core/inti/types.h",
    "core/dukungan/random.h",
    "core/evaluasi/nilai.h",
    "core/evaluasi/tabel.h",
    "core/posisi/papan/papan.h",
    "core/koordinat/kotak.h",
    "core/inti/basic.h",
    "core/pencarian/pencarian.h",
    "devices/channel.h",
    "core/posisi/langkah/langkah.h",
    "core/pencarian/inti/inti.h",
    "core/posisi/eksekusi/eksekusi.h",
    "core/posisi/movegen/movegen.h",
    "devices/host/system.h",
    "core/posisi/bitboard/bitboard.h",
    "core/posisi/zobrist/zobrist.h",
    "tests/acuan/bitboard.h"
  ]
}

# Codegraph Kestrel MK1 (Trailmark v0.10.0)

Dibangkitkan: 2026-12-14T00:00:00Z
Sumber lengkap: .trailmark/codegraph.json (nodes+edges JSON).

Perubahan sejak revisi sebelumnya:
- `core/posisi/zobrist/` menjadi modul terpisah dari
  `core/posisi/eksekusi/` (2 file: `zobrist.{c,h}`).
- Unit baru `core/posisi/eksekusi/pemulih.c` memuat `k_eksekusi_unmake`
  dan `k_eksekusi_null`; `k_set_kotak` + `k_geser_benteng_rok` kini bertanda
  internal di `eksekusi.h` (dipakai `eksekusi.c` + `pemulih.c`).
- `core/pencarian/inti/negamax.c` memanggil `k_eksekusi_null`,
  `k_eksekusi_unmake`, `k_posisi_dicek`, `k_pencarian_evaluasi_giliran`
  untuk null-move pruning (helper baru `k_punya_material_non_pion`).
Sumber JSON diperbarui dengan `trailmark analyze . --language c
--preanalysis --json`.