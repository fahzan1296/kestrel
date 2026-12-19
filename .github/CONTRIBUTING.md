# Contributing to Kestrel

Thanks for contributing. This repository enforces hard rules — read them first
so the same work is not done twice.

## Non-negotiable rules

MANDATORY: all documentation, code, comments, identifiers, tests, logs, and
commit messages are in English. Standard technical terms (bitboard, hash,
transposition table, epoch, dataset) stay in English.

1. **Structure**: max **5 files per folder** (subfolders do not count), max
   **250 SLOC per source file**. Enforced by `make check-structure`.
2. **Freestanding core**: no `std`, `alloc`, or `core` crate usage anywhere in
   `src/core/`. Gate: `make check-nostd`.
3. **Build purity**: no Python or other language runtime on the build path.
   Gate: `make check-pure`.
4. **One implementation language**: the engine and every tool are Rust. The
   engine core is built directly with `rustc`; the crates under `tools/` are
   Cargo crates.
5. **Tooling lints**: the Cargo crates under `tools/` must build and lint
   clean. Gate: `make check-tools`.

## Repository map

| Path | Contents |
| --- | --- |
| `src/core/` | Freestanding engine core: types, position, movegen, evaluation, model, search |
| `src/uci/` | Standard-library host binary: UCI protocol and engine state |
| `tests/` | Standalone test binaries built with `rustc --test` |
| `tools/` | Cargo crates (`generator`, `training`, `training_core`) and the gate scripts |
| `models/` | Released network weights and their provenance |
| `docs/` | Architecture, changelog, and architecture decision records |

## Workflow

1. Open an issue first; agree on the design before writing code.
2. Branch from `main`: `feat/<name>`, `fix/<name>`, `docs/<name>`.
3. Conventional Commits in English, one logical change per commit.
4. Run `make check` before pushing — CI runs the same gate.
5. Pull request: fill in the template, include verification evidence (command
   plus numbers), link the issue.
6. Branches are integrated by rebasing onto `main`; merge commits are not used.

## "Done" requires evidence

Every behaviour change must include the commands actually run and their output.
Without evidence the change is not done.

## Measuring engine changes

Changes to search, evaluation, or the model are measured, not imagined. The
engine is driven over its UCI interface:

```sh
make engine
printf 'position startpos\ngo depth 8\nquit\n' | ./build/engine
```

Compare the reported depth, score, principal variation, and node count against
the incumbent build before and after the change, and attach both outputs to the
pull request. A strength claim needs a randomized-opening duel with SPRT; the
fixed-depth protocol above only proves that nothing regressed.
