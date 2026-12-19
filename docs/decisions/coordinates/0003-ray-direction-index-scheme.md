# ADR 0003 — Bitboard ray direction index scheme

- Status: accepted
- Date: 2026-12-12
- Related: 0008 (the Rust build layout)
- Context: tables `ray_rook[64][4]` and `ray_bishop[64][4]` store full rays per square per direction. The nearest blocker search must know which direction indexes have increasing square indices (take lowest bit with `ctz`) and which have decreasing (`63 - clz`). Relying on "looks right" ordering already produced a hidden bug when `bb_between()` was rewritten (XOR picked wrong opposite direction) — and that bug passed compilation, only caught by exponential comparative test.

## Decision

- Direction index follows fixed **up, down, up, down** pattern:
  - `ray_rook`: 0 = N (+8), 1 = S (-8), 2 = E (+1), 3 = W (-1)
  - `ray_bishop`: 0 = NE (+9), 1 = SE (-7), 2 = NW (+7), 3 = SW (-9)
- `dir_up[4] = {true, false, true, false}` is the single source of truth; up-index slots (0 and 2) used as const `63 - clz` for down slots (1 and 3).
- Opposite direction pairs always have XOR difference: **1** for orthogonal sliders (N↔S, E↔W) and **3** for diagonal (NE↔SW, SE↔NW). Opposite direction operations MUST use these constants explicitly, not `dir ^ opposite` at the same call site (that asserts `dir ^ (dir ^ 1) == 1`, not opposite direction).
- Rays do NOT include origin square; slider attacks trigger on blocker square (that square is still attackable/capturable).

## Consequences

- Wrong-direction-index bugs only caught by comparative test against a differently implemented reference (`tests/reference/bitboard.h`), not by compiler or partial hand-coded tests. Therefore `tests/reference/` is mandatory for every derived ray function; do not shrink to static tables without updating reference.
- If later replaced with magic bitboards, this contract shrinks to eight-direction map; `nearest`/consumers unchanged.

## Current state

Implemented in the Rust core. The attack tables live in
`src/core/position/movegen/attacks.rs` and the masks in
`src/core/position/movegen/masks.rs`; the direction-index contract and the
explicit opposite-pair constants stand unchanged. The C-era reference
implementation this record mentions (`tests/reference/bitboard.h`) does not
exist in the Rust tree — `tests/perft.rs` is the correctness gate now, and a
differently implemented reference would have to be written in Rust before
that rule can be enforced.