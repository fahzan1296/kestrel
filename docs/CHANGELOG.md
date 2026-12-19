# Changelog

All notable changes to Kestrel. Releases are named by generation,
Stockfish-style: **Kestrel 1**, **Kestrel 2**, and so on. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Architecture decisions live in [`decisions/`](decisions/). The current design
is described in [`architecture.md`](architecture.md).

## Unreleased

The Rust 2024 edition rewrite: the engine and the entire training pipeline
are now Rust, and the C and Python generations are gone.

### Added
- **Rust 2024 freestanding core** (ADR 0001): the engine core is an rlib
  built directly by `rustc` — no standard library, no `core` crate, no heap.
  It covers bitboards and attack tables, position and FEN parsing, move
  encoding, make/unmake with incremental Zobrist hashing, legal move
  generation, the PSQT PeSTO evaluator, and the search.
- **Search**: negamax with iterative deepening, principal variation search, a
  fixed 4096-entry transposition table with bound flags, quiescence search,
  repetition detection, and the fifty-move rule.
- **Model**: the `KNN1` int8 value network — header validation, the 770
  feature map, a ReLU hidden layer of width 128, and two output heads
  combined into a centipawn score. The loader rejects any file whose length
  disagrees with its header.
- **UCI host** (ADR 0008): `src/uci/` speaks `uci`, `isready`, `ucinewgame`,
  `position`, `go`, `stop`, `quit`, and `setoption` for `Hash` and `Threads`.
- **Rust tool crates** (ADR 0009): `tools/training_core/` (dataset format,
  feature extraction, network, training, quantization), `tools/generator/`
  (self-play dataset generation), and `tools/training/` (the training binary
  with per-run manifests and epoch logs).
- **Repository gates**: `tools/check-structure.sh` (max 5 files per folder,
  max 250 SLOC per file), `tools/check-nostd.sh` (no `std`/`alloc` in the
  core), `tools/check-pure.sh` (Rust and shell only), and a clippy gate with
  warnings denied.
- **Standard project layout**: `Cargo.toml` (workspace plus the `kestrel-core`
  package), `Makefile`, `rust-toolchain.toml` (nightly 1.102), `LICENSE`,
  `NOTICE`, `README.md`, `docs/`, and `models/`.

### Changed
- **Build system**: the core, the host binary, and the test binaries are
  compiled by `rustc`; the tool crates are Cargo workspace members. `make
  check` runs every gate plus the test binaries and builds the host.
- **Repository layout**: `src/core/` (engine), `src/uci/` (host), `tests/`
  (perft, smoke, model, UCI protocol), `tools/` (crates and gate scripts),
  `docs/` (architecture, changelog, decisions, assets), and `models/`
  (released weights).
- **Model format**: `KNN1` replaces the previous weight container; the
  released `models/kestrel-1.knn` is 99 368 bytes and is documented in
  [`models/README.md`](../models/README.md).

### Removed
- **C11 freestanding implementation**: every `.c` and `.h` file, the old
  evaluator API, and the static ELF link flags.
- **Python tooling**: every `.py` file under `tools/`, including the NumPy
  trainer, the dataset scripts, and the Kaggle orchestration. The pipeline is
  Rust crates now; no other language runtime remains on the build path.
- **Engine-specific CLI commands**: `cari`, `eval`, `selfplay`, and `duel`.
  The host speaks UCI; the tooling that needs more lives in the tool crates.

### Fixed

- **Lichess bot**: SIGINT/SIGTERM shutdown now resigns an active game, or
  claims victory when the opponent is gone, and exits 0 on signal.

## Kestrel 1 — 2026-12-15

First public release, generation 1: a freestanding engine with a PSQT
evaluator plus an optional int8 value network, a self-play dataset generator,
a training pipeline, and a selection gate. The release was cut from the C
generation; the current tree is the Rust rewrite described above.

### Added
- **Trained model weights** `models/kestrel-1.knn` (int8, 99 368 bytes): the
  `KNN1` value network trained on self-play data, distributed under CC BY 4.0
  while the source stays under Apache 2.0.
- **Release assets**: the Linux aarch64 host binary, published from the
  tagged commit.

### Notes
- The released binary speaks the generation-1 command set. The engine on
  `main` is the Rust rewrite and is built from source with `make engine`.
