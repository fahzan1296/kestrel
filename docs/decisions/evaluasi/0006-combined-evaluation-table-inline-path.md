# ADR 0006: Single combined evaluation table and inlined contribution path

- Status: accepted
- Date: 2026-12-15
- Supersedes: — (extends 0004, storage shape only)
- Related: 0004 (PeSTO PSQT evaluator), 0005 (alpha-beta search with TT)

## Context

The evaluator shipped by 0004 stored its values in four parallel tables
(`psqt_mg`, `psqt_eg`, material per phase, phase weights) plus two signs and a
square mirror for black. Every `k_kontribusi` call therefore performed several
array lookups, a conditional mirror `kotak ^ 56` and a sign flip per piece —
the single hottest read-only path in the engine, executed for every square on
every make/unmake.

The measured objective for this generation is Elo per node: the evaluator is
pure integer arithmetic, so any change must be value-preserving — bit-identical
static evaluation on every reachable position — or it invalidates the
determinism fingerprint that every duel and training run is measured against.

## Decision

Flatten the four tables into one `k_eval_gabung[kode_bidak][kotak]` (16 x 64
entries, 8 bytes each: mg, eg, phase contribution, two reserved bytes), where
`kode_bidak = (warna << 3) | jenis`, white entries are positive, black entries
negative and already square-mirrored. Material + PSQT + colour + mirror are
precomputed at build time by the host tool `tools/gabung-tabel/gabungkan_tabel.py`,
which re-parses its output and asserts all 1024 entries equal the old formula
(`git show d53eefe:core/evaluasi/tabel.c` reproduces the shipped table
byte-identically).

Consequences in the hot path:

- `k_kontribusi` becomes a single 64-bit word read from the combined table;
  no branch on colour, no mirror, no second lookup.
- `k_kontribusi`, `k_evaluasi_sesuaikan` and `k_evaluasi_putih` are declared
  inline in `nilai.h` (not just hinted), so call sites fold them into the
  make/unmake loop.
- The final interpolation uses signed 32-bit arithmetic instead of the clamped
  16-bit accumulator; every table value fits, so the result is unchanged.

## Consequences

- Static evaluation is bit-identical on 20/20 reference FEN (including a
  63-queen board) and search node counts are identical 6/6 measured
  positions, so the determinism fingerprint and every prior duel result stay
  valid. The change is a speed claim only: wall time 0.905–0.930x previous
  build (min-of-5 interleaved on an isolated core).
- Editing one entry by hand now silently desynchronises the precomputed
  sign/mirror invariant. The rule is written into `tabel.c`: regenerate the
  whole table from the formula instead of patching entries; the generator takes
  the pre-merge table as input and verifies its own output.
- The engine gains a Python file on the host side (the generator), which is why
  `tools/check-pure.sh` exempts `tools/gabung-tabel/` with the same rationale
  as `tools/latih/` and `tools/kaggle/`. It is never invoked by `make` or by
  the binary.
- The two reserved bytes per entry are future-proofing only; nothing reads them
  yet, and filling them without a measured win is out of scope for this
  generation.

## Alternatives rejected

- Keep four tables and only inline the accessors: no mirror-branch removal,
  and the measured win would have been smaller (not benchmarked).
- Store the mirror as a second copy for white/black: doubles table size for no
  gain over the sign flip already baked into the entry.
- Clamp to 16-bit as before: unnecessary, and the clamp costs an instruction in
  the hottest loop for a condition that cannot occur.