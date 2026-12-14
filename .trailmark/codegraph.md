{
  "total_nodes": 366,
  "functions": 198,
  "classes": 0,
  "proxies": 95,
  "call_edges": 1096,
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
    "core/posisi/eksekusi/zobrist.h",
    "tests/acuan/bitboard.h"
  ]
}

# Codegraph Kestrel MK1 (Trailmark v0.10.0)

Dibangkitkan: 2026-12-14T00:00:00Z
Sumber lengkap: .trailmark/codegraph.json (nodes+edges JSON).

Modul baru sejak revisi sebelumnya:
`core/posisi/movegen/legal.c` (helper `k_posisi_dicek`) dipanggil dari
`core/pencarian/inti/kuiesens.c`; `k_pencarian_quiescence` kini memakai
parameter `dicek` untuk memilih generator
(`hanya_tangkap_promo=K_TRUE` biasa, `K_FALSE` saat evasi penuh) serta
melewati stand-pat/delta pruning saat dalam cek.
Sumber JSON diperbarui dengan `trailmark analyze . --language c
--preanalysis --json`.