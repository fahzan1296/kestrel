# ADR 0007 — Release “Kestrel 1” and weight distribution

- Status: accepted (2026-12-15)
- Context: Kestrel 1 has a working engine (search + PSQT + optional int8
  network), a training pipeline, and a selection gate. The first public
  release must ship a single, reproducible artifact set: engine source, the
  trained weights file, and the evidence that the gates were green at tag
  time. Two integration lines existed: `main` (rebuilt, rebased history with
  the full orchestrator) and the user's `feat/model-evaluator-nilai-int8`
  branch (older, unrelated history plus the trained `kestrel-final.knn`).
- Decision:
  - Release is cut from `main` only; the user's branch is **not** merged.
    Its unique content already exists on `main` (evaluator, pipeline, duel),
    so merging would only re-add stale files; its genuinely new commits
    (trainer fixes) are tracked for a follow-up, outside the release.
  - The trained weights ship inside the repository at
    `models/kestrel-1.knn` (copied verbatim from the training output) and
    additionally as a GitHub release asset, so the release is usable without
    network access. The Hugging Face model repository
    `Fahzan1096/kestrel-1` mirrors the same file for the hub users, and the
    self-play datasets stay on the existing `kestrel-positions-selfplay`
    dataset repository.
  - Tag `kestrel-1` marks the first release, named Stockfish-style: the
    generation number is the version differentiator (`kestrel-1`, `kestrel-2`,
    …), no SemVer prefix and no vendor/mark suffix. The repository stays
    `kestrel` across generations.
  - Weights never change inside a tag: a retrained network is a new tag with
    a new provenance manifest, never an edit to a released file.
  - Licensing: the engine source and tooling stay under Apache 2.0; the
    trained weights are distributed under CC BY 4.0
    (`https://creativecommons.org/licenses/by/4.0/`) so they can be reused
    and adapted with attribution. Both statements are recorded in `NOTICE`.
- Consequences:
  - `make check` must be green at tag time; release notes carry the gate
    output (no_std purity, pure-Python check, structure gate, 9/9 tests).
  - Distribution details live in `models/README.md`; the format lives in
    `docs/training-architecture.md`.
  - If the weights file ever needs to be regenerated without a new release,
    the provenance manifest from the run folder is the audit trail.