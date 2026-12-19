<a id="readme-top"></a>

<p align="center">
  <img src="docs/assets/banner/hero-banner.jpg" alt="Kestrel chess engine" width="100%" />
</p>

# Kestrel

[![gate](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml/badge.svg)](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/fahzan1296/kestrel)](https://github.com/fahzan1296/kestrel/releases/tag/kestrel-1)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![lang](https://img.shields.io/badge/language-Rust-orange)
![std](https://img.shields.io/badge/std-no__std-blueviolet)
![heap](https://img.shields.io/badge/heap-zero-success)
![model](https://img.shields.io/badge/model-KNN1%20int8-ff69b4)

**A chess engine written in Rust with a freestanding `no_std` core — no heap in the engine, no standard library on the chess path — with one goal: the strongest and most efficient model.**

[Release **Kestrel 1**](https://github.com/fahzan1296/kestrel/releases/tag/kestrel-1)
·
[Model on Hugging Face](https://huggingface.co/Fahzan1096/kestrel-1)
·
[Datasets on Hugging Face](https://huggingface.co/datasets/Fahzan1096/kestrel-positions-selfplay)
·
[Report an issue](https://github.com/fahzan1296/kestrel/issues/new/choose)
·
[Changelog](docs/CHANGELOG.md)

## Table of Contents

<details>
<summary>Table of Contents</summary>

- [About The Project](#about-the-project)
  - [Built With](#built-with)
  - [Release — Kestrel 1](#release--kestrel-1)
  - [Status](#status)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
- [Usage](#usage)
  - [Engine CLI](#engine-cli)
  - [Using the trained model](#using-the-trained-model)
  - [Training pipeline](#training-pipeline)
- [Project Structure](#project-structure)
  - [Repository layout](#repository-layout)
  - [Engineering gates](#engineering-gates)
- [Documentation](#documentation)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)
- [Acknowledgments](#acknowledgments)

</details>

## About The Project

<p align="center">
  <img src="docs/assets/header/engine/header-features.jpg" alt="Engine features" width="100%" />
</p>

Kestrel is a chess engine written in Rust 2024 edition with a freestanding
`no_std` core ([ADR 0001](docs/decisions/core/0001-rust-2024-no-std-core.md)).
The core uses no standard library, no `core` crate, and no heap: bitboards,
attack tables, FEN, incremental Zobrist make/unmake, legal move generation
proven by `perft`, a PSQT static evaluator, and a negamax search with a fixed
4096-entry transposition table, principal variation search, quiescence search,
repetition detection, and the fifty-move rule.

The network format is `KNN1`: an int8 value network over 770 features with a
ReLU hidden layer. The loader validates the header and the body length before
any weight is used, and the shipped file is `models/kestrel-1.knn` — see
[`models/README.md`](models/README.md) for the format and the provenance.

The project exists to build **the strongest and most efficient model**. Self-play
data generation and model fitting are Rust crates under `tools/`, and training
runs on Kaggle CPU. See [`docs/architecture.md`](docs/architecture.md) for the
design.

> **Why freestanding?** A minimal engine footprint makes every cycle count and
> removes the standard library as a hiding place for accidental allocation,
> hidden I/O, and non-determinism. The rules are enforced by gates, not by
> discipline alone.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Built With

- **Rust 2024** — freestanding engine core, no heap, no standard library
- **Rust** — training core library, training binary, self-play generator
- **Bash + awk** — repository gates (structure, no-std, purity)
- **GitHub Actions** — x86_64 and arm64 gate runs
- **Kaggle** — CPU training runs for the int8 network
- **Hugging Face** — dataset hosting and model distribution

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Release — Kestrel 1

<p align="center">
  <img src="docs/assets/header/release/header-changelog.jpg" alt="Kestrel 1 release" width="100%" />
</p>

First public release, generation 1. Releases are named by generation,
Stockfish-style: **Kestrel 1**, then **Kestrel 2**, and so on.

| Artifact | Where |
|---|---|
| Source + docs | this repository, tag [`kestrel-1`](https://github.com/fahzan1296/kestrel/releases/tag/kestrel-1) |
| Trained weights `models/kestrel-1.knn` (99 368 bytes, int8) | in-repo `models/`, GitHub release asset, [Hugging Face](https://huggingface.co/Fahzan1096/kestrel-1) |
| Linux host binary `kestrel-1-linux-aarch64` | GitHub release asset, built from the tagged commit |
| Self-play datasets | [Hugging Face dataset](https://huggingface.co/datasets/Fahzan1096/kestrel-positions-selfplay) |

Weights never change inside a tag: a retrained network ships as a new tag with
a new provenance manifest, never as an edit to a released file. Distribution
rationale: [ADR 0007](docs/decisions/distribution/0007-kestrel-1-release-and-weights.md).
Weights documentation: [`models/README.md`](models/README.md).

> The released host binary belongs to generation 1 and speaks its own command
> set. The engine on `main` is the Rust rewrite described below; build it from
> source with `make engine`.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Status

> **Status: the Rust engine core, the UCI host, and the Rust training
> pipeline are implemented; the self-play data scale and the selection gate
> are next.**
> Implemented: bitboards and attack tables, position and FEN parsing, move
> encoding, make/unmake with incremental Zobrist, legal move generation proven
> by `perft`, the PSQT evaluator, negamax search with iterative deepening,
> principal variation search, a 4096-entry transposition table with bound flags,
> quiescence search, repetition and fifty-move detection, `KNN1` parsing and
> inference, the UCI host binary, and the Rust tool crates for dataset
> generation and training.
> In progress: the self-play dataset scale and the model selection gate.
> Not implemented: the randomized-opening duel and SPRT promotion gate, a
> policy head, distributed training, and the Lichess bot.

The host loader tries `models/kestrel-3-tsg-sgm.k3sg` first and falls back to
`models/kestrel-1.knn`; both weights files are tracked in the repo.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Getting Started

<p align="center">
  <img src="docs/assets/header/release/header-installation.jpg" alt="Getting started" width="100%" />
</p>

### Prerequisites

- **rustc** (nightly 1.102+, pinned by `rust-toolchain.toml`) and **make** —
  the only hard requirement for the engine and its gates
- **cargo** — used for the tool crates under `tools/` and for the clippy gate
- Optional: Kaggle for training runs, a Hugging Face account for dataset and
  model hosting

### Installation

Build from source (the gate output is the verdict):

```sh
git clone https://github.com/fahzan1296/kestrel.git
cd kestrel
make check    # structure, no-std, purity, clippy, and the test binaries
make engine    # the UCI host binary, build/engine
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Usage

### Engine CLI

The UCI host binary (`src/uci/`) reads commands from stdin and writes the UCI
responses to stdout:

```sh
make engine
printf 'uci\nposition startpos\ngo depth 8\nquit\n' | ./build/engine
```

Supported commands: `uci`, `isready`, `ucinewgame`, `position`
(`startpos`/`fen` plus `moves`), `go` (`depth`, `movetime`, `nodes`,
`infinite`), `stop`, `quit`, and `setoption` for `Hash` and `Threads`.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Using the trained model

`models/kestrel-1.knn` is the released `KNN1` int8 value network. The loader
lives in `src/core/model/knn.rs`; it validates the magic, the version, the
scales, and the body length before any weight is read, and the file is never
trusted. The format, the feature map, and the quantization are documented in
[`models/README.md`](models/README.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Training pipeline

<p align="center">
  <img src="docs/assets/header/release/header-training-pipeline.jpg" alt="Training pipeline" width="100%" />
</p>

The pipeline is rewritten in Rust; the previous Python tooling is gone.

| Crate | Role |
|---|---|
| `tools/training_core/` | Shared library: dataset loading, feature extraction, network, training, quantization |
| `tools/generator/` | Self-play dataset generator |
| `tools/training/` | Training binary: epochs, run manifests, holdout metrics |

Every training run writes a run folder with a `manifest.json` (shard SHA-256,
configuration, repository commit, output `.knn` fingerprint, holdout metrics)
and one `epoch.jsonl` per epoch, flushed and fsynced, so an interrupted run
still leaves a trace.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Project Structure

<p align="center">
  <img src="docs/assets/header/repository/header-repository-layout.jpg" alt="Repository layout" width="100%" />
</p>

### Repository layout

```
src/core/      freestanding engine core: types, position, movegen, eval, model, search
src/uci/       UCI host binary (std): protocol parsing and engine state
tests/         test binaries: perft, smoke, nnue (model), uci_protocol
tools/         Rust tool crates (generator, training, training_core) + the gate scripts
docs/          architecture.md, CHANGELOG.md, decisions/ (ADRs), assets/
models/        released weights and their provenance
.github/       contributing guide, security policy, issue and PR templates, CI
build/         build artifacts (not committed)
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Engineering gates

Gates, not humans, enforce the rules:

- max **5 files per folder** and max **250 SLOC per source file** —
  `make check-structure`
- no `std`, `alloc`, or `core` usage in `src/core/` — `make check-nostd`
- no other language runtime on the build path — `make check-pure`
- no clippy warnings — `make check-clippy`
- all code, identifiers, tests, logs, and documentation in English
  (`CONTRIBUTING` in `.github/`)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Documentation

<p align="center">
  <img src="docs/assets/header/engine/header-documentation.jpg" alt="Documentation" width="100%" />
</p>

| Document | Covers |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | Engine core layout, build system, gates, implementation status |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Release ledger, starting with **Kestrel 1** |
| [`docs/decisions/`](docs/decisions/) | Architecture Decision Records (ADR 0001–0009) |
| [`models/README.md`](models/README.md) | Shipped weights: format, provenance, usage |

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Roadmap

<p align="center">
  <img src="docs/assets/divider/divider-ornament.jpg" alt="" width="60%" />
</p>

- [x] Rust freestanding core with bitboards, movegen proven by `perft`
- [x] PSQT evaluator, negamax with transposition table and PVS
- [x] Quiescence search, repetition detection, fifty-move rule
- [x] `KNN1` model parsing and inference
- [x] UCI protocol host binary
- [x] Self-play data generation in Rust
- [x] Training pipeline (dataset writer, trainer, quantization)
- [ ] Model selection gate and the self-play dataset scale
- [ ] Randomized-opening duel and SPRT promotion gate
- [ ] Late move reduction and other search extensions, gated by SPRT
- [ ] Policy head
- [ ] Distributed training

See the [open issues](https://github.com/fahzan1296/kestrel/issues) for the full
list of proposals and known issues.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contributing

<p align="center">
  <img src="docs/assets/header/repository/header-contributing.jpg" alt="Contributing to Kestrel" width="100%" />
</p>

Contributions are welcome. Please read
[.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) first — it defines the
language (English for code and documentation), the folder/SLOC limits, and the
review gates.

1. Fork the repository and create a feature branch.
2. Make the change; keep the gates green (`make check`).
3. Open a pull request with the verification output (commands + numbers).

Branches are integrated by **rebasing onto `main`** — never by merge commits.
Every behavioural change needs a linked issue and evidence.

Community health files: [code of conduct](.github/CODE_OF_CONDUCT.md),
[security policy](.github/SECURITY.md), issue and PR templates in
[`.github/`](.github/).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## License

Distributed under the Apache License 2.0 — terms in [LICENSE](LICENSE),
attribution in [NOTICE](NOTICE).

The shipped model weights are licensed separately under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): reuse, adaptation,
and redistribution are allowed with attribution to "Kestrel contributors".

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contact

Project and issues: [github.com/fahzan1296/kestrel](https://github.com/fahzan1296/kestrel)
— use the issue templates in `.github/ISSUE_TEMPLATE/` so reports arrive with
the context needed to reproduce them.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Acknowledgments

- [Stockfish](https://github.com/official-stockfish/Stockfish) — the reference
  for search design, the generational release naming, and the discipline that
  a change must prove itself before it ships.
- [Shields.io](https://shields.io) — badge rendering used in this README.
- [Kaggle](https://www.kaggle.com) — compute for the CPU training runs.
- [Hugging Face](https://huggingface.co) — dataset and model hosting.
- The Best
  [README Template](https://github.com/othneildrew/Best-README-Template) — the
  layout of this document.

<p align="center">
  <img src="docs/assets/banner/footer-banner.jpg" alt="Kestrel chess engine" width="100%" />
</p>

<p align="right">(<a href="#readme-top">back to top</a>)</p>
