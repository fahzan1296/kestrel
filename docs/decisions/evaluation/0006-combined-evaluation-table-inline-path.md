# ADR 0006 — Single combined evaluation table and inlined contribution path

- Status: accepted (2026-12-15) — **ADR-only, not implemented**; the C-era paths in this record are superseded by ADR 0008
- Supersedes: — (extends 0004, storage shape only)
- Related: 0004 (PeSTO PSQT evaluator), 0005 (alpha-beta search with TT)

The evaluator shipped by 0004 stored its values in four parallel tables (`psqt_mg`, `psqt_eg`, material per phase, phase weights) plus two signs and a square mirror for black. Every `contribution` call therefore performed several array lookups, a conditional mirror `square ^ 56` and a sign flip per piece — the single hottest read-only path in the engine, executed for every square on every make/unmake.

The measured objective for this generation is Elo per node: the evaluator is pure integer arithmetic, so any change must be value-preserving — bit-identical static evaluation on every reachable position — or it invalidates the determinism fingerprint that every duel and training run is measured against.

## Decision

Flatten the four tables into one `eval_combined[piece_code][square]` (16 x 64 entries, 8 bytes each: mg, eg, phase contribution, two reserved bytes), where `piece_code = (color << 3) | type`, white entries are positive, black entries negative and already square-mirrored. Material + PSQT + colour + mirror are precomputed at build time by a host tool, which re-parses its output and asserts all 1024 entries equal the old formula.

Consequences in the hot path:

- `contribution` becomes a single 64-bit word read from the combined table; no branch on colour, no mirror, no second lookup.
- The contribution, adjustment, and white-perspective accessors are declared `inline` (not just hinted), so call sites fold them into the make/unmake loop.
- The final interpolation uses signed 32-bit arithmetic instead of the clamped 16-bit accumulator; every table value fits, so the result is unchanged.

## Consequences

- Static evaluation is bit-identical on 20/20 reference FEN (including a 63-queen board) and search node counts are identical 6/6 measured positions, so the determinism fingerprint and every prior duel result stay valid. The change is a speed claim only: wall time 0.905–0.930x previous build (min-of-5 interleaved on an isolated core).
- Editing one entry by hand now silently desynchronises the precomputed sign/mirror invariant. The rule is to regenerate the whole table from the formula instead of patching entries; the generator takes the pre-merge table as input and verifies its own output.
- The engine gains a host-side tool (the generator), which lives outside the freestanding core and is never invoked by `make` or by the binary.
- The two reserved bytes per entry are future-proofing only; nothing reads them yet, and filling them without a measured win is out of scope for this generation.

## Rejected alternatives

- Keep four tables and only inline the accessors: no mirror-branch removal, and the measured win would have been smaller (not benchmarked).
- Store the mirror as a second copy for white/black: doubles table size for no gain over the sign flip already baked into the entry.
- Clamp to 16-bit as before: unnecessary, and the clamp costs an instruction in the hottest loop for a condition that cannot occur.

## Current state

Not implemented. The engine is now Rust (ADR 0001, ADR 0008), and the
evaluator in `src/core/eval/psqt.rs` still uses the four-table layout from ADR
0004: material per phase, phase weights, and the white-perspective PSQT, with
the colour flip and square mirror applied per piece.

The idea in this record is still worth measuring: a single precomputed
`[piece_code][square]` table would remove the mirror branch and the sign flip
from the hottest read path. It is a speed claim, so it needs a benchmark
before it is adopted — and any such change must be bit-identical in
evaluation, or every duel fingerprint and training label is invalidated.

The host tool that would generate the table (`tools/combine_tables/`) does not
exist in the Rust tree. If it is revived, it belongs under `tools/` as a Rust
crate, and the purity gate exemption this record relied on is no longer
needed.