# ADR 0008 — UCI host binary and the Rust build layout

- Status: accepted (2026-12-18)
- Supersedes: the C-era host layout described in ADR 0001 and ADR 0005
- Related: 0001 (Rust 2024 freestanding core), 0002 (host link flag), 0004 (PSQT evaluator), 0007 (release and weights)

## Context

The engine core was rewritten in Rust 2024 as a freestanding crate: no standard library, no `core` crate, no heap, every table a fixed-size array. That makes the core ideal for the chess path, but it means the core cannot open files, measure time, or talk to a GUI. Those responsibilities need a host layer.

The repository also needs one build system that can build the engine, the tests, and the tooling without three different build graphs.

## Decision

**Split the engine into a freestanding core and a standard-library host.**

- `src/core/` is the `kestrel_core` crate: `#![no_std]`, no `alloc`, no `core`
  crate imports, no heap. It owns chess: position, move generation, evaluation,
  model inference, and search. It returns results in plain data structures.
- `src/uci/` is the host: ordinary `std` Rust. It owns file I/O, time
  measurement, option handling, and the UCI conversation. It links the core
  rlib and never re-implements chess logic.
- The core is compiled by `rustc` directly into `build/libkestrel_core.rlib`.
  No Cargo, no build script, no dependency resolution on the engine path. The
  host binary and every test binary are compiled by `rustc` as well, linking
  the rlib with `--extern kestrel_core=…`.
- The tool crates under `tools/` are Cargo crates in the root workspace. Cargo
  is used where it earns its keep (dependency resolution, release profiles) and
  nowhere on the engine path.
- The `host` feature cfg selects the runtime items. The freestanding build
  needs its own panic and runtime glue; the host build reuses the standard
  library's. One source tree, two link modes.

**The host speaks UCI and nothing else.**

The command surface is the standard one: `uci`, `isready`, `ucinewgame`,
`position`, `go`, `stop`, `quit`, `setoption`. The previous generation's
bespoke commands (`cari`, `eval`, `selfplay`, `duel`) are not carried over:
they were engine-specific wrappers around a search that UCI already exposes,
and every GUI and bot that drives an engine speaks UCI.

**The gate is the definition of done.**

`make check` runs four gates — structure, no-std, purity, clippy — plus the
test binaries. The Makefile builds the host binary and the UCI protocol test
so that a change to the host cannot pass the gate without being executed.

## Consequences

- The core stays measurable: search-path code can be benchmarked without any
  I/O in the loop, and the host cannot accidentally allocate on the chess path.
- The core cannot read a `.knn` file itself. The host reads the bytes and
  hands them to the loader; the loader validates magic, version, scales, and
  body length before any weight is read.
- `rustc` invocations are explicit in the Makefile, so a build failure names
  the exact command that failed. The cost is that the tool crates cannot be
  built by the same command as the engine.
- Two link modes mean the core is compiled twice in different configurations
  during development. The `host` cfg is the only difference, and the no-std
  gate scans the source rather than the artifact.
- A UCI-only surface means the C-era CLI conveniences (`selfplay`, `duel`) have
  no home in the host. Self-play and duel logic belong to the tool crates
  under `tools/`, where they can run for hours without touching the engine
  build.
