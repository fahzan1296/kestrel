# Kestrel engine architecture

<p align="center">
  <img src="assets/header/mesin/header-architecture.jpg" alt="Kestrel engine architecture" width="100%" />
</p>

Target: **the strongest and most efficient model**. Rust was rejected in favour
of freestanding C (ADR 0001) — fully understood toolchain, one host compiler, no
libc, no allocator. The foundation stays deterministic and host-testable, then
grows to a full engine.

## Layers

```
core/    inti/      types.h (basic types: k_u8..k_u64, kbool, K_SWAP, K_ARRAY_LEN),
                     basic.h/.c (mem*/k_mem*_words, k_ctz/k_clz/k_popcount/k_lsb,
                     k_bswap32/64, k_strlen/k_streq)
    dukungan/  format.{h,c} (k_fmt_u32/i64/hex64), random.{h,c} (splitmix64)
    koordinat/ kotak.{h,c} (index a1=0..h8=63, FEN character conversion)
    posisi/    bitboard/  (runtime attack tables; ray + nearest-blocker)
               papan/    {papan.h,basic,FEN}, langkah/, eksekusi/ (make/unmake + Zobrist),
               movegen/   (legal move generation: pseudo-legal + legality filter)
    evaluasi/  {tabel, nilai} — PSQT PeSTO evaluator "Penilai"
    model/     {model.h, model.c} — int8 value network "KNN1" (optional evaluator)
    selfplay/  selfplay.{h,c} — deterministic self-play games + dataset records
    dataset/   dataset.{h,c} — KMRCDS01 binary record writer
    pencarian/{pencarian.c driver}, urut.c (move ordering), waktu.c, info.c,
               inti/{inti.h, terminal.c, kuiesens.c, negamax.c}, tabel.c
               (transposition table; ADR 0005)
devices/  channel abstraction + host implementation
  channel.h   API: k_write/k_write_str/k_write_u32/k_write_i64/k_write_hex64/k_exit,
              K_WRITE/K_WRITE_LINE macros, sub-command dispatch (devices/mesin/mesin.c)
  host/       start.c (_start, k_start_host), system.h/.c (direct syscalls),
              channel.c (partial-write loop + k_exit), model/berkas.c
              (loads and validates `.knn` files)
  mesin/      mesin.c (sub-commands: versi, eval, cari, selfplay, duel),
              duel.c (PSQT/model duel harness)
tests/    main.c (k_main runner + static registry), kasus/*.c (per-module cases),
          acuan/bitboard.h (independent bitboard test reference)
tools/    gates: check-nostd.sh, check-pure.sh, check-structure.sh
          latih/  numpy trainer for the int8 network (see
                  docs/training-architecture.md), including pemantauan/
                  (run-folder manifest + epoch log), orkestrasi/ (depth-12
                  shard generation + SHA-256 index), and promosi/ (the
                  two-colour duel + holdout promotion gate)
          orkestrator/ selection gate (host Python): gate (holdout metrics),
                  duel (sign test), bukti (provenance), pemilih (CLI),
                  uji_pemilih (tests)
docs/     architecture.md, training-architecture.md, decisions/ (ADRs)
```

New domain modules grow as new subfolders under `core/` — never as more files at
the `core/` root — so the "5 files per folder / 250 SLOC per file" limits hold
without structural refactoring.

Dependency rules: `core` knows nothing about `devices`; `devices` uses `core`;
`tests` use both. Gates enforce the limits in `make check`.

## Current state

| Area | State |
| --- | --- |
| Coordinates / bitboards / attacks | done, `perft` cross-checked |
| Position, FEN, move encoding | done |
| make/unmake, incremental Zobrist | done |
| Legal movegen | done (`core/posisi/movegen`) |
| Evaluator | PSQT PeSTO (`Penilai`, ADR 0004) |
| Search | alpha-beta + quiescence + transposition table (ADR 0005) |
| Self-play | deterministic, writes `KMRCDS01` |
| int8 value network | optional evaluator, `.knn` (`KNN1`) |
| `duel` harness | PSQT vs model / model vs model, colors swapped per game |
| Selection gate | holdout metrics + duel, promotes only on no regression |
| Closed loop (host) | depth-12 shard generation with SHA-256 index, manifest-first runs, two-colour promotion gate (`tools/latih/orkestrasi/`, `tools/latih/promosi/`) |
| NNUE full-network eval, policy head, distributed training | blueprint only — not implemented; the shipped evaluator is the int8 `KNN1` value network above |

## Host startup (short)

1. `_start` (asm in `devices/host/start.c`): `mov x0, sp; bl k_start_host`.
2. `k_start_host` reads `sp[0]` as argc and `(char **)(sp+1)` as argv, calls
   `k_main(argc, argv)`, then `k_exit(hasil)`.
3. `k_main` dispatches the sub-command (`devices/mesin/mesin.c`); `tests/main.c`
   is the same entry shape for the test binary: first argument = case name
   filter, then a static registry table prints `uji: <nama> ... LULUS` or
   `GAGAL (n assertion)` and returns the failure count as exit status.

No libc, CRT, or TLS. All output goes through `k_write` (loop handling partial
writes from the `write` syscall).

## Why 5 files / 250 SLOC

Hard limits so every module stays readable and reviewable; violations are
caught by the structure gate, not by humans.

## Codegraph (Trailmark)

Graph snapshots are regenerated after structural changes:

```bash
trailmark analyze . -l c --preanalysis --json > .trailmark/codegraph.json
```

- `.trailmark/codegraph.json` — full graph (function/file nodes, `calls` edges).
- Used for: blast radius per change, entry-point inventory, architectural review
  (graph diff between commits).

## Next steps

1. Self-play volume + Kaggle training runs (CPU) to ship the first trained
   `KNN1`, with duel/SPRT evidence.
2. Search depth/time controls per game, then a real opening book for games.
3. NNUE/policy head only after generation-1 evidence justifies the complexity.