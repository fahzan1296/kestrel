# ADR 0009 — Rust crates replace the Python training pipeline

- Status: accepted (2026-12-18)
- Supersedes: the Python pipeline under `tools/latih/`, `tools/kaggle/`, `tools/orkestrator/`
- Related: 0001 (Rust 2024 freestanding core), 0007 (release and weights), 0008 (host binary and build layout)

## Context

The original pipeline was Python: NumPy for the tensors, a hand-written trainer
and quantizer, a Kaggle orchestration layer, and a dataset generator that
drove the C host. That stack had three problems.

1. **Two implementations of the same arithmetic.** The trainer computed the
   network forward pass in floating point and the engine computed it in fixed
   point. Quantization error was therefore a permanent, unmeasured gap
   between what was trained and what was played.
2. **No build-time guarantee that the tools still worked.** Python tooling has
   no compile step, so a broken import or a renamed function only surfaced
   when a Kaggle run failed hours later.
3. **The tools could not read the engine's own types.** The dataset generator
   reimplemented the move generator to produce positions, so the generated data
   could disagree with the engine's legal move list.

## Decision

**Every tool is a Rust crate in the root Cargo workspace, and the engine
remains the single source of truth for chess rules.**

- `tools/training_core/` — the shared library: dataset record parsing, feature
  extraction, network definition, training loop, losses, metrics, and the
  int8 quantizer. Its forward pass is the same fixed-point arithmetic the
  engine uses, so training and inference agree by construction rather than by
  convention.
- `tools/generator/` — the self-play dataset generator. It drives the UCI host
  binary as a subprocess and records the positions and outcomes the engine
  actually searched, so the data cannot disagree with the engine's move list.
- `tools/training/` — the training binary. It reads a dataset directory,
  trains, and writes the run artifacts.
- The engine core stays freestanding and is not linked into the tools. The
  generator talks to the host over UCI; the trainer needs only the format.

**A run leaves a trace, even when it dies.**

Every training run writes a run folder containing:

- `manifest.json` — written before training starts, holding the SHA-256 of
  every dataset shard, the full configuration, the repository commit, the
  SHA-256 of the produced `.knn`, and the holdout metrics. It is written
  independently of the training outcome, so a crashed run still identifies its
  inputs.
- `epoch.jsonl` — one line per epoch, flushed and fsynced, so an interrupted
  run leaves the epochs it completed.

**Labels follow one convention, everywhere.**

- A dataset record stores the game outcome in absolute terms — `game_result`
  is `WhiteWin`, `BlackWin`, `Draw`, or `Unfinished` — together with the
  `side_to_move` flag. The outcome *from the point of view of the side to
  move* is derived from those two fields, never stored as a separate
  absolute value. Every consumer derives it the same way.
- The WDL class order is `[win, draw, loss]` = `[1.0, 0.5, 0.0]`. Converting
  an outcome to a class index must not reverse that order.
- Training targets are centipawns (`score_cp`). A finished game's outcome is
  an optional value, because a self-play game that hits the ply limit has no
  result; such a game contributes no WDL target and is never auto-labelled as
  a draw.
- Datasets are partitioned by year, month, day, and hour, one slice per
  folder, each folder carrying its position count and full metadata. Filtered
  data has the same shape as unfiltered data.

## Consequences

- Training and inference share one arithmetic implementation, so the
  quantization error between them is measured rather than assumed.
- Every tool compiles. `cargo check --workspace` and `cargo clippy` gate the
  tools exactly as `make check` gates the engine, and a broken tool fails in
  seconds instead of hours into a Kaggle run.
- The generator depends on a host binary at runtime, so the pipeline has one
  external process boundary. That boundary is the UCI protocol, which is
  stable and testable.
- The crates pull in the Rust standard library and therefore do not run on the
  freestanding target. That is deliberate: the tools are not the engine.
- The manifest and epoch log make a run auditable, but they also mean the
  results directory grows. Run folders are per-run and are not committed.
- The pipeline can no longer be iterated on in a notebook. The offsetting
  gain is that a training run is reproducible from its manifest: the same
  shards, the same configuration, and the same commit give the same result.
