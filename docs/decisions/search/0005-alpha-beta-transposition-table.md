# ADR 0005 — Alpha-Beta Search with Transposition Table

- Status: accepted — the search design stands; the C-era module paths and the quiescence exclusion are superseded by ADR 0008
- Date: 2026-12-14
- Supersedes: —
- Related: 0004 (PSQT PeSTO evaluator) as scoring function

## Context

Engine must pick a move from a legal position. Alternatives: full minimax (exponential, unfit for depth > 4) or simple one-ply search (too weak for training labels). First-generation goal: deterministic self-play with stable score labels, not maximum strength — but architecture must accommodate upgrades (NNUE, LMR) without rewrite.

## Decision

Negamax alpha-beta full-width in `core/search/`, with:

1. **No quiescence search** — horizon managed by depth limit; `PLY_MAX` protects stack.
2. **Transposition table** `tt` fixed 4096 entries (`TT_LOG2 = 12` slots of 16 bytes), always-replace policy; probe returns score only at `depth > 0` so mate scores stay relative to node; hash move always used for ordering even at depth 0.
3. **Move ordering** MVV-LVA only (no killer, no history, no null-move pruning).
4. **Move ordering from TT** treated as first candidate.
5. **No futility pruning, no null-move pruning** — not implemented.
6. **Iterative deepening** in driver `search_root_path`; root legal moves generated once per iteration.
7. **Hard ply limit** `PLY_MAX` on negamax to protect stack; consistency tested by comparing nodes/score/move of two searches on same fixture.

## Consequences

- Self-play labels (score `i32` cp) stable: no quiescence means no sharp value jumps; depth limit provides consistent horizon.
- Determinism kept: no real time on default path (`time_ms` and `nodes_max` may be 0), so dataset bitwise-reproducible — proven by two identical runs (`cmp` equal).
- Ply limit hit becomes explicit game result (`RESULT_INCOMPLETE`) that stops game loop; bug "hang at ply limit" occurred because sentinel was identical to "no decision yet" and now fixed with `kbool` return status from one game move.
- Sizing: search 1 ply per move enough for generation-1 dataset; depth can be raised without changing record format.

## Tests

- `tests/perft.rs` — perft correctness (legal movegen)
- `tests/nnue.rs` — KNN1 inference tests
- `tests/smoke.rs` — end-to-end engine sanity

## Current state

The engine is now Rust (ADR 0001, ADR 0008). The search lives in
`src/core/search/`: the iterative-deepening driver in `negamax.rs`, the
recursive node in `negamax/node.rs`, the quiescence search in
`negamax/quiescence.rs`, and the transposition table in `table.rs`.

Two decisions from this record changed with the rewrite:

- **Quiescence is now part of the search.** The exclusion below was a
  generation-1 simplification for stable labels; the Rust search has a
  stand-pat quiescence with capture and promotion chains, so the horizon no
  longer cuts through a tactical sequence.
- **The search now honours real limits.** Depth, node budget, and the stop
  signal are passed through `SearchLimits` and a stop callback, so a search
  can be bounded by time, by nodes, or by an external stop request.

The transposition table design stands: 4096 fixed slots, always-replace
policy, mate scores never stored, hash move used for ordering.