# Kestrel Architecture

<p align="center">
  <img src="assets/header/engine/header-architecture.jpg" alt="Kestrel architecture" width="100%" />
</p>

## Overview

Kestrel is a chess engine written in **Rust 2024 edition** (nightly 1.102) with a
freestanding `no_std` core and no heap allocation anywhere in the engine path.
The core is built directly with `rustc` into an rlib (`kestrel_core`); a
standard-library host binary (`src/uci/`) links that rlib and speaks UCI.

Two rules shape every module boundary:

- The core never touches `std`, `alloc`, or the `core` crate. Everything it
  needs — integer aliases, `ctz`, panic handling — is written in
  `src/core/types/`.
- Every table is a fixed-size array. Positions, move lists, search paths, and
  the transposition table are sized at compile time, so a search allocates
  nothing.

## Repository Layout

```
kestrel/
├── Cargo.toml              # Workspace + kestrel-core package metadata
├── Makefile                # Build and gate entry points
├── rust-toolchain.toml     # nightly-2026-12-15
├── LICENSE                 # Apache-2.0
├── NOTICE                  # Apache-2.0 source, CC BY 4.0 weights
├── README.md               # Project landing page
├── docs/                   # Architecture, changelog, decisions, assets
├── models/                 # Released weights (kestrel-1.knn) and provenance
├── src/
│   ├── lib.rs              # Core crate root, #![no_std]
│   ├── core/
│   │   ├── mod.rs
│   │   ├── types/          # Integer aliases, intrinsics, runtime items
│   │   ├── position/
│   │   │   ├── board/      # Position state, squares, moves, make/unmake
│   │   │   ├── fen.rs      # FEN import and export
│   │   │   └── movegen/    # Bitboards, attack tables, legal moves, Zobrist
│   │   ├── eval/           # PSQT (PeSTO) evaluator
│   │   ├── model/          # KNN1 int8 network: parse and evaluate
│   │   └── search/         # Negamax, quiescence, ordering, TT
│   └── uci/                # std host binary: protocol and engine state
├── tests/                  # Standalone test binaries (rustc --test)
└── tools/
    ├── check-structure.sh  # Max 5 files/folder, 250 SLOC/file
    ├── check-nostd.sh      # No std/alloc/core in the core
    ├── check-pure.sh       # Rust + shell only
    ├── generator/          # Self-play dataset generator crate
    ├── training/           # Training binary crate
    └── training_core/      # Shared training library crate
```

## Core Modules

### `src/core/types/`

The vocabulary of the engine.

- `types.rs` — fixed-width aliases (`u8x`…`isizex`, `boolx`), `TRUE`/`FALSE`,
  `SCORE_NONE`, `SCORE_INF`, and `mate_in(plies)`.
- `intrinsics.rs` — the bit primitives the core needs (`ctz64`, leading/trailing
  zero counts, population count) implemented without the `core` crate.
- `lang.rs` — the runtime items the freestanding build needs; compiled only
  when the `host` feature is off.

### `src/core/position/board/`

Position representation and mutation.

- `position.rs` — `Position`: piece bitboards per kind and per colour, a
  mailbox board, side to move, castling rights, en-passant square, halfmove and
  fullmove clocks, the Zobrist key, and a fixed undo stack (1024 records).
- `square.rs` — square, colour, and piece encodings. Squares are `a1 = 0` …
  `h8 = 63`; pieces are `colour * 6 + kind`, so a colour flip is `^ 6`.
- `move_.rs` — 16-bit move encoding (6 bits from, 6 bits to, 4 bits flag) and
  the fixed-capacity `MoveList` (256 entries) with its parallel score array.
- `execution/` — `do_move` / `undo_move`: apply, unmake, and check detection.
  The Zobrist key is updated incrementally on every move and restored on undo.

### `src/core/position/movegen/`

- `bitboard/` — bitboard helpers (`pop_lsb`, set/clear, iteration).
- `attacks.rs` — knight and king masks built at compile time; bishop, rook, and
  queen attacks computed on demand by ray walk. Magic bitboards are a drop-in
  replacement for the same entry points.
- `masks.rs` — file, rank, and between-masks.
- `generate.rs` — pseudo-legal generation plus the king-safety filter that
  produces the legal move list, and the `perft` driver.
- `zobrist.rs` — deterministic keys materialised at compile time from
  SplitMix64, so hashes are identical on every platform and every run.

### `src/core/position/fen.rs`

FEN import and export. The six standard fields are parsed strictly: a
malformed field is rejected instead of guessed at.

### `src/core/eval/`

- `psqt.rs` — the static evaluator: material plus a PeSTO piece-square
  gradient, returned in centipawns from the side-to-move perspective. The
  score is negated for Black so a positive value always means "the side to
  move is ahead".

### `src/core/model/`

- `knn.rs` — the `KNN1` int8 value network: header parsing, load, and the
  forward pass (accumulator → ReLU hidden layer → two-head output). The format
  is documented in [models/README.md](../models/README.md).

### `src/core/search/`

- `negamax.rs` — iterative-deepening driver. Root moves are generated once per
  iteration; the first move is searched full window, later moves are searched
  as a scout and re-searched when they beat alpha (principal variation search).
- `negamax/node.rs` — the recursive node: transposition-table probe with
  bound flags, fifty-move detection, repetition detection, and the hard ply
  limit that bounds stack usage.
- `negamax/quiescence.rs` — stand-pat plus capture and promotion chains, so
  the horizon does not cut through a tactical sequence.
- `negamax/path.rs` — the repetition window: position keys since the last
  irreversible move, with a fixed 128-ply key buffer.
- `ordering.rs` — MVV-LVA move ordering by victim value, with en-passant and
  promotion bonuses.
- `table.rs` — the transposition table: 4096 fixed slots, each carrying the
  key, score, depth, bound flag (`EXACT`/`LOWER`/`UPPER`), best move, and
  generation. Replacement prefers the current generation and the deeper entry.
  Mate scores are never stored, so a probed score is always relative to the
  node that stored it.
- `types.rs` — `SearchLimits`, `SearchStats`, and `SearchResult`.

Every score in the search is relative to the side to move at the node that
produced it. A checkmated side scores `-mate_in(ply)`, and the parent sees the
mate as a positive score.

## Host Binary (`src/uci/`)

The host is ordinary `std` Rust. It owns file I/O, time measurement, and the
UCI conversation; the core owns chess.

- `main.rs` — thin entry point: read a line from stdin, hand it to the engine,
  flush stdout.
- `engine/state.rs` — engine state: the current position, the transposition
  table, the model, the options, and the shared search control block.
- `engine/commands.rs` — one method per UCI command.
- `protocol.rs` — UCI command parsing and move formatting.

### Implemented UCI Commands

| Command | Behaviour |
|---------|-----------|
| `uci` | Identifies the engine and lists the `Hash` and `Threads` options |
| `isready` | Answers `readyok` |
| `ucinewgame` | Resets to the start position and clears the table |
| `position` | Applies `startpos` or `fen`, then a `moves` list |
| `go` | Searches with `depth`, `movetime`, `nodes`, or `infinite` |
| `stop` | Requests the search to stop |
| `quit` | Exits the process |
| `setoption` | Accepts `Hash` and `Threads` |

## Build System

The engine core is built with `rustc` directly — no Cargo, no build script, no
dependency resolution on the engine path. The crates under `tools/` are Cargo
crates and share the root workspace.

### `Makefile` Targets

| Target | Description |
|--------|-------------|
| `core` | Build `build/libkestrel_core.rlib` with `rustc` |
| `engine` | Build the UCI host binary `build/engine` |
| `test` | Build and run the test binaries |
| `check` | Full gate: core, structure, purity, no_std, clippy, tests |
| `check-core` | Core-only build check |
| `check-structure` | File/folder and SLOC limits |
| `check-nostd` | No `std`/`alloc`/`core` in `src/core/` |
| `check-pure` | Rust and shell only in the repository |
| `check-clippy` | `cargo clippy -p kestrel-core --all-targets -D warnings` |
| `check-tools` | `cargo check --workspace --all-targets` and workspace clippy |
| `clean` | Remove build artifacts |

### Core Build

```bash
rustc --edition 2024 \
  --crate-type=rlib \
  --crate-name=kestrel_core \
  --cfg 'feature="host"' \
  -D warnings \
  -o build/libkestrel_core.rlib \
  src/lib.rs
```

The `host` feature cfg is what lets the same core sources link into
standard-library binaries (the host and the tests) without the freestanding
runtime items.

### Host Build

```bash
rustc --edition 2024 \
  --cfg 'feature="host"' \
  --extern kestrel_core=build/libkestrel_core.rlib \
  -L build \
  --crate-name=kestrel_engine \
  -o build/engine \
  src/uci/main.rs
```

## Gates

`make check` runs five gates and the tests:

1. **Structure** (`tools/check-structure.sh`) — max 5 files per folder, max 250
   non-blank non-comment SLOC per source file.
2. **No-std** (`tools/check-nostd.sh`) — no `std`, `alloc`, or `core` usage
   anywhere in `src/core/`.
3. **Purity** (`tools/check-pure.sh`) — Rust and shell only; no other language
   runtime on the build path.
4. **Clippy** (`cargo clippy -p kestrel-core --all-targets -D warnings`) — no
   warnings in the engine core.
5. **Tools** (`cargo check --workspace --all-targets` plus workspace clippy) —
   the Cargo crates under `tools/` build and lint clean.
6. **Tests** — the standalone test binaries under `tests/`, plus the host
   binary build.

A change is not done until this gate is green and its output is attached to the
pull request.

## Model Artifact

`models/kestrel-1.knn` — the int8 `KNN1` value network, 99 368 bytes, hidden
width 128 over 770 features. The file layout, the quantization scheme, and the
provenance are documented in [`models/README.md`](../models/README.md). The
loader validates the header and the body length before use.

## Implementation Status

| Component | Status |
|-----------|--------|
| Coordinates, bitboards, attack tables | Complete |
| Position, FEN, incremental Zobrist | Complete |
| Move encoding, make/unmake | Complete |
| Legal move generation, perft | Complete |
| PSQT (PeSTO) evaluator | Complete |
| Negamax, PVS, TT with bound flags | Complete |
| Quiescence, repetition, fifty-move rule | Complete |
| KNN1 parsing and inference | Complete |
| UCI host binary | Complete |
| Test suite (perft, smoke, model, protocol) | Complete |
| Self-play dataset generator | Complete |
| Training pipeline (dataset writer, trainer, quantization) | Complete |
| Model selection gate and the self-play dataset scale | Not implemented |
| Randomized-opening duel and SPRT gate | Not implemented |
| Policy head, distributed training | Not implemented |
| Lichess bot | Complete |

## Conventions

- **Language**: all code, identifiers, comments, logs, tests, and documentation
  are English.
- **Structure**: max 5 files per folder, max 250 SLOC per file.
- **Freestanding core**: no `std`/`alloc`/`core` in `src/core/`; the host may
  use `std`.
- **Verification**: every behaviour change requires a green `make check` with
  the output attached.
- **Git**: rebase-only integration; `main` stays stable; conventional commits
  with linked issues.
