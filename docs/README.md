# Kestrel Documentation

<p align="center">
  <img src="assets/header/engine/header-documentation.jpg" alt="Kestrel documentation" width="100%" />
</p>

Everything written about the engine: how it is built, how the model is trained, and why each structural decision was made.

| Document | What it covers |
|---|---|
| [`architecture.md`](architecture.md) | Engine core layout, build system, gates, implementation status |
| [`CHANGELOG.md`](CHANGELOG.md) | Release ledger, starting with **Kestrel 1** |
| [`decisions/`](decisions/) | Architecture Decision Records (ADR 0001–0009) |
| [`assets/`](assets/) | Brand and documentation assets used across the docs |

## Decision records

ADRs are immutable records of a decision, grouped by domain:

| ADR | Domain | Decision |
|---|---|---|
| [0001](decisions/core/0001-rust-2024-no-std-core.md) | Core | Rust 2024 edition, freestanding core with no `std` and no `core` |
| [0002](decisions/core/0002-host-link-page-size-flag.md) | Core | Host link flag `-Wl,-z,max-page-size=4096` |
| [0003](decisions/coordinates/0003-ray-direction-index-scheme.md) | Coordinates | Direction/line index scheme |
| [0004](decisions/evaluation/0004-psqt-pesto-evaluator.md) | Evaluation | PSQT PeSTO evaluator |
| [0005](decisions/search/0005-alpha-beta-transposition-table.md) | Search | Alpha-beta with transposition table |
| [0006](decisions/evaluation/0006-combined-evaluation-table-inline-path.md) | Evaluation | Combined evaluation table on the inline path |
| [0007](decisions/distribution/0007-kestrel-1-release-and-weights.md) | Distribution | Kestrel 1 release and weight distribution |
| [0008](decisions/core/0008-uci-host-binary.md) | Core | UCI host binary and the Rust build layout |
| [0009](decisions/tooling/0009-rust-tool-crates.md) | Tooling | Rust crates replace the Python training pipeline |

## Conventions

- Documentation is English; code, identifiers, logs, and tests are English too, with standard technical terms kept in English.
- Documentation changes ship in the same pull request as the behaviour they describe, with the verification output attached.
