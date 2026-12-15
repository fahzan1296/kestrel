# Architecture Decision Records

<p align="center">
  <img src="docs/assets/header/repo/header-decisions.jpg" alt="Architecture decision records" width="100%" />
</p>

Each ADR records one decision: the context, the options considered, the choice,
and its consequences. Records are immutable once accepted — a changed decision
gets a new ADR.

| ADR | Domain | Decision |
|---|---|---|
| [0001](inti/0001-bahasa-c-freestanding-no-std.md) | Core | C, freestanding, no standard library |
| [0002](inti/0002-flag-tautan-host-max-page-size.md) | Core | Host link flag `-z max-page-size=4096` |
| [0003](koordinat/0003-skema-indeks-arah-garis.md) | Coordinates | Direction/line index scheme |
| [0004](evaluasi/0004-eval-psqt-pesto.md) | Evaluation | PSQT PeSTO evaluator |
| [0005](pencarian/0005-pencarian-alpha-beta-tabel-transposisi.md) | Search | Alpha-beta with transposition table |
| [0006](evaluasi/0006-combined-evaluation-table-inline-path.md) | Evaluation | Combined evaluation table on the inline path |
| [0007](distribusi/0007-rilise-kestrel-1.md) | Distribution | Kestrel 1 release and weight distribution |

Domain folders: `inti/` (core), `koordinat/` (coordinates), `evaluasi/`
(evaluation), `pencarian/` (search), `distribusi/` (distribution).
