# Architecture Decision Records

<p align="center">
  <img src="../assets/header/repository/header-decisions.jpg" alt="Architecture decision records" width="100%" />
</p>

Each ADR records one decision: the context, the options considered, the choice, and its consequences. Records are immutable once accepted — a changed decision gets a new ADR.

| ADR | Domain | Decision |
|---|---|---|
| [0001](core/0001-rust-2024-no-std-core.md) | Core | Rust 2024 edition, freestanding core with no `std` and no `core` |
| [0002](core/0002-host-link-page-size-flag.md) | Core | Host link flag `-Wl,-z,max-page-size=4096` |
| [0003](coordinates/0003-ray-direction-index-scheme.md) | Coordinates | Direction/line index scheme |
| [0004](evaluation/0004-psqt-pesto-evaluator.md) | Evaluation | PSQT PeSTO evaluator |
| [0005](search/0005-alpha-beta-transposition-table.md) | Search | Alpha-beta with transposition table |
| [0006](evaluation/0006-combined-evaluation-table-inline-path.md) | Evaluation | Combined evaluation table on the inline path |
| [0007](distribution/0007-kestrel-1-release-and-weights.md) | Distribution | Kestrel 1 release and weight distribution |
| [0008](core/0008-uci-host-binary.md) | Core | UCI host binary and the Rust build layout |
| [0009](tooling/0009-rust-tool-crates.md) | Tooling | Rust crates replace the Python training pipeline |

Domain folders: `core/`, `coordinates/`, `evaluation/`, `search/`, `distribution/`, `tooling/`.

## Superseded records

ADR 0004 and ADR 0005 describe the C-era API surface (`eval_white` / `eval_side_to_move`, `core/search/`, `core/eval/`). The engine is now Rust; the equivalent decisions live in ADR 0008 and in the current source tree. The original records are kept unchanged because they document why the design was chosen.
