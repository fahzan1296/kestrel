# Contributing to Kestrel

Thanks for contributing. This repository enforces hard rules — read them first
so the same work isn't done twice.

## Non-negotiable rules

MANDATORY: docs are English; code, comments, identifiers, tests, logs, and commit messages are Indonesian with standard technical terms in English.

1. **Structure**: max **5 files per folder** (subfolders don't count), max
   **250 SLOC per source file**. Enforced by `make check-structure`.
2. **Freestanding**: no `<...>` standard headers and no libc calls on the core
   path (`core/`). Gate: `make check-nostd`.
3. **Build purity**: no Python or other tools on the build path. Gate:
   `make check-pure`.
4. **Codebase language**: code, comments, identifiers, tests, and log messages
   use Indonesian; standard technical terms (bitboard, hash, transposition,
   epoch, dataset) stay in English. This document and other docs are English.

## Workflow

1. Open an issue first; agree on the design before writing code.
2. Branch from `main`: `feat/<name>`, `fix/<name>`, `docs/<name>`.
3. Conventional Commits in Indonesian, one logical change per commit.
4. Run `make check` before pushing — CI runs the same gate.
5. Pull request: fill in the template, include verification evidence (command +
   numbers), link the issue.
6. PR descriptions and docs must be written in English; code review happens on
   the repo gate results, not on opinions.

## "Done" requires evidence

Every behavior change must include the commands actually run and their output.
Without evidence the change is not done.

## Model strength testing

Changes to search, evaluation, or training must be measured, not imagined: duel
`./build/mesin-host duel <games> <depth> --model-white <a>` against the
baseline, with identical search settings on both sides.