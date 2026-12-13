{
  "total_nodes": 395,
  "functions": 202,
  "classes": 0,
  "proxies": 117,
  "call_edges": 1122,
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

Dibangkitkan: 2026-12-13T23:56:00Z
Sumber lengkap: .trailmark/codegraph.json (nodes+edges JSON).

Modul baru sejak revisi sebelumnya: `core/pencarian/inti/tabel.c`
(transposition table; k_tt_bersihkan/k_tt_cari/k_tt_simpan/k_tt_skor_baca)
dipanggil dari `negamax.c` dan `pencarian.c`; `k_pencarian_gen_urut`
(kini menerima parameter `hash_move`) memanggil
`k_pencarian_skor_langkah`.