# Kestrel Documentation

<p align="center">
  <img src="assets/header/mesin/header-documentation.jpg" alt="Kestrel documentation" width="100%" />
</p>

Everything written about the engine: how it is built, how the model is trained,
and why each structural decision was made.

| Document | What it covers |
|---|---|
| [`architecture.md`](architecture.md) | Engine core layout, data flow, evaluation and search structure |
| [`training-architecture.md`](training-architecture.md) | Self-play datasets, the `KNN1` network, trainer, and the selection gate |
| [`lichess-bot.md`](lichess-bot.md) | Lichess bot: challenge policy, bot-only auto-seek, engine bridge |
| [`CHANGELOG.md`](CHANGELOG.md) | Release ledger, starting with **Kestrel 1** |
| [`decisions/`](decisions/) | Architecture Decision Records (ADR 0001–0007) |
| [`assets/`](assets/) | Brand and documentation assets used across the docs |

## Decision records

ADRs are immutable records of a decision, grouped by domain:

| ADR | Domain | Decision |
|---|---|---|
| [0001](decisions/inti/0001-bahasa-c-freestanding-no-std.md) | Core | C, freestanding, no standard library |
| [0002](decisions/inti/0002-flag-tautan-host-max-page-size.md) | Core | Host link flag `-z max-page-size=4096` |
| [0003](decisions/koordinat/0003-skema-indeks-arah-garis.md) | Coordinates | Direction/line index scheme |
| [0004](decisions/evaluasi/0004-eval-psqt-pesto.md) | Evaluation | PSQT PeSTO evaluator |
| [0005](decisions/pencarian/0005-pencarian-alpha-beta-tabel-transposisi.md) | Search | Alpha-beta with transposition table |
| [0006](decisions/evaluasi/0006-combined-evaluation-table-inline-path.md) | Evaluation | Combined evaluation table on the inline path |
| [0007](decisions/distribusi/0007-rilise-kestrel-1.md) | Distribution | Kestrel 1 release and weight distribution |

## Conventions

- Documentation is English; code comments, identifiers, logs, and tests are
  Indonesian with standard technical terms kept in English.
- Documentation changes ship in the same pull request as the behaviour they
  describe, with the verification output attached.
