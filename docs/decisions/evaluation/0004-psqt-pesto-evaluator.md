# ADR 0004 — Initial static evaluation: PeSTO material + phase-tapered PSQT

- Status: accepted — the evaluation model stands; the C-era function names are superseded by ADR 0008
- Date: 2026-12-12
- Context: Kestrel needs a first static evaluation for self-play and meaningful comparison before search exists. Requirements: deterministic, no heap allocation, freestanding `no_std`, fast execution (high NPS), and measurable enough not to become noise.

## Decision

Use PeSTO tables (Ronald Friederichsen, permissive license) with white-perspective variables exactly as defined, not the "vertical mirror" variant commonly used by other engines. Two-phase interpolation:

```
phase  = min(24, sum(phase_weight[piece_type]))             /* 0..24, heavy on top */
score  = (mg * phase + eg * (24 - phase)) / 24             /* C: truncation toward zero */
```

Phase weight per piece: $Q=4, R=2, B=1, N=1$; phase = sum of non-pawn piece type weights (all pieces on board, not just living), clamped to 24; no pawn-count offset.
PP (king-proximity pawn) and king safety remain per-phase per original tables.

Evaluator exports two decisions: `eval_white` (cp, white perspective) and `eval_side_to_move` (relative to side to move). No turn tempo — identical positions always score the same so search is stable and harvest/selfplay stays quiet.

## Consequences

- Initial evaluation far below modern engine Elo; this is a measurable foundation, not the final product. Extensions (mobility, rook pairs, pawn structure, king threats) enter after self-play data exists.
- Mirror symmetry NOT maintained: PeSTO tables vertically asymmetric (e.g., queen mg a1 = -20 vs h8 = -17), so colour-swapped position score ≠ negative of original. What tests lock: king-queen-only symmetry (0), literal reference values per reference test, and tempo does not affect board score.
- Table delta vs "mirror" original cannot be validated from total score (same bit memory); tests use literal reference values, not cumulative scores that can drift.
- NNUE/policy head remains out of scope until data training stage.

## Rejected alternatives

- Material-only evaluation: fast, but self-play trains model degenerating into only material total; PSQT gives positional signal from start.
- Custom HCE hand-written: needs many tuning experiments to match PeSTO; no pre-print empirical evidence.
- Vertical mirror PeSTO evaluation: cell-identical but confuses review trail (well, I already decided to use white version as-is for mirror parity).

## Current state

The engine is now Rust (ADR 0001, ADR 0008). The evaluator lives in
`src/core/eval/psqt.rs` and exposes one score from the side-to-move
perspective; the C-era `eval_white` and `eval_side_to_move` entry points are
gone. The PeSTO tables, the phase interpolation, and the absence of a tempo
term all stand unchanged — the score is still identical for the same board
regardless of whose turn it is.