# ADR 0001 — Implementation language: Rust 2024 edition, `no_std`, no `core`

- Status: accepted (2026-12-18)
- Context: originally scaffolded as C11 freestanding. Target engine single backend: host (testing, no libc). Full rewrite to Rust 2024 edition with nightly toolchain 1.102, using `no_std` and no `core`; all std/core-provided facilities must be replaced with alternatives.
- Related: 0008 (UCI host binary and the Rust build layout), 0009 (Rust tool crates)

## Decision

Full pivot to **Rust 2024 edition, `no_std`, no `core`** for all core code, device layer, and test runner. No libc, runtime, or external libraries; all primitives written manually.

## Rationale

1. Single toolchain for host: no runtime differences, no cross-links to manage and test.
2. Startup and linking fully in our control: explicit `_start` entry and direct syscalls (host). Prerequisite for smallest binary size engine.
3. English + English technical terms used consistently; build gate (`make check`) enforces rules without depending on other language tooling.

## Consequences

- No allocator: no `malloc`/heap in core paths (see gate `tools/check-nostd.sh`).
- Host tests run as static ELF `-static -no-pie`; must use link flag `-Wl,-z,max-page-size=4096` (see ADR 0002).
- `make check` = three gates + tests: nostd, purity (no Python/C tooling in repo), structure (max 5 files/folder, max 250 SLOC/file).
- All tools under `tools/` rewritten as Rust crates (Cargo workspaces or `rustc` builds). Python tooling removed entirely.

## Current state

Implemented. The core crate (`src/core/`, crate `kestrel_core`) is built
directly by `rustc` into an rlib with `#![no_std]`, no `alloc`, and no `core`
crate paths; the gate `tools/check-nostd.sh` enforces that on every change.
The standard-library host (`src/uci/`) links the rlib and owns I/O, timing,
and the UCI conversation (ADR 0008). Every tool under `tools/` is a Cargo
crate (ADR 0009). The C implementation and the Python tooling are gone.