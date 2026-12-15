<a id="readme-top"></a>

<p align="center">
  <img src="docs/assets/banner/hero-banner.jpg" alt="Kestrel chess engine" width="100%" />
</p>

# Kestrel

[![gate](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml/badge.svg)](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/fahzan1296/kestrel)](https://github.com/fahzan1296/kestrel/releases/tag/kestrel-1)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![lang](https://img.shields.io/badge/language-C11-brightgreen)
![std](https://img.shields.io/badge/std-no__std-blueviolet)
![heap](https://img.shields.io/badge/heap-zero-success)
![model](https://img.shields.io/badge/model-KNN1%20int8-ff69b4)

**A chess engine written from scratch in freestanding C — no `std`, no libc,
no allocator — with one goal: the strongest and most efficient model.**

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
  - [Engine-vs-engine duels](#engine-vs-engine-duels)
- [Project Structure](#project-structure)
  - [Repository layout](#repository-layout)
  - [Engineering gates](#engineering-gates)
  - [Host link note](#host-link-note)
  - [Lichess token](#lichess-token)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)
- [Acknowledgments](#acknowledgments)

</details>

## About The Project

<p align="center">
  <img src="docs/assets/header/mesin/header-features.jpg" alt="Engine features" width="100%" />
</p>

Kestrel is a chess engine written from scratch in freestanding C11
([ADR 0001](docs/decisions/inti/0001-bahasa-c-freestanding-no-std.md)). The
engine core uses no standard headers, no libc, and no heap: bitboards, attack
tables, FEN, incremental Zobrist make/unmake, movegen proven by `perft`, and an
alpha-beta search with a transposition table, null-move pruning, futility
pruning, and quiescence with SEE-pruned capture filtering.

Two evaluators are available. The built-in PSQT (`Penilai`, PeSTO material +
phase-tapered PSQT) needs no external file. The optional int8 value network
`KNN1` is trained on self-play data and loaded with `--model`; the file is
validated on load, never trusted
([`devices/host/model/berkas.c`](devices/host/model/berkas.c)).

The project exists to build **the strongest and most efficient model**, so the
training path is a first-class component: deterministic self-play writes
`KMRCDS01` datasets, a numpy trainer fits the network, and a selection gate
promotes a candidate only on a genuine win — never on a hopeful loss.

> **Why freestanding?** A minimal engine footprint makes every cycle count and
> removes the standard library as a hiding place for accidental allocation,
> hidden I/O, and non-determinism. The rules are enforced by gates, not by
> discipline alone.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Built With

- **C11** — freestanding engine core, no libc, no heap
- **Python 3 + numpy** — trainer, holdout metrics, run manifests
- **Bash + awk** — repository gates (no_std purity, build purity, structure)
- **GitHub Actions** — x86_64 and arm64 gate runs
- **Kaggle** — CPU training runs for the int8 network
- **Hugging Face** — dataset hosting and model distribution

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Release — Kestrel 1

<p align="center">
  <img src="docs/assets/header/rilis/header-changelog.jpg" alt="Kestrel 1 release" width="100%" />
</p>

First public release, generation 1. Releases are named by generation,
Stockfish-style: **Kestrel 1**, then **Kestrel 2**, and so on.

| Artifact | Where |
|---|---|
| Source + docs | this repository, tag [`kestrel-1`](https://github.com/fahzan1296/kestrel/releases/tag/kestrel-1) |
| Trained weights `models/kestrel-1.knn` (97 KB, int8) | in-repo `models/`, GitHub release asset, [Hugging Face](https://huggingface.co/Fahzan1096/kestrel-1) |
| Linux host binary `kestrel-1-linux-aarch64` | GitHub release asset, built from the tagged commit |
| Self-play datasets | [Hugging Face dataset](https://huggingface.co/datasets/Fahzan1096/kestrel-positions-selfplay) |

```sh
./kestrel-1-linux-aarch64 cari --model kestrel-1.knn \
  "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6
```

Weights never change inside a tag: a retrained network ships as a new tag with
a new provenance manifest, never as an edit to a released file. Distribution
rationale: [ADR 0007](docs/decisions/distribusi/0007-rilise-kestrel-1.md).
Weights documentation: [`models/README.md`](models/README.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Status

> **Status: search, self-play, and the training pipeline run end to end.**
> Working today: bitboards and attack tables, position and FEN, move encoding,
> make/unmake with incremental Zobrist, legal movegen proven by `perft`, the
> PSQT evaluator (`Penilai`), a transposition-table alpha-beta search with
> null-move pruning, deterministic self-play that writes the `KMRCDS01`
> dataset, the optional int8 value network (`KNN1`, loaded with `--model`),
> and the `duel` command to measure two evaluators against each other.
> Blueprint only, not implemented: NNUE/PST extensions, policy head, and
> distributed training.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Getting Started

<p align="center">
  <img src="docs/assets/header/rilis/header-installation.jpg" alt="Getting started" width="100%" />
</p>

### Prerequisites

- **gcc** with C11 support and `make` — the only hard requirement for the
  engine and its gates
- **Python 3 + numpy** — only for training, metrics, and orchestration
  (pytest is not used; every test file is standalone `python3 <file>.py`)
- Optional: Kaggle for training runs, a Hugging Face account for dataset and
  model hosting

### Installation

Build from source (the gate output is the verdict):

```sh
git clone https://github.com/fahzan1296/kestrel.git
cd kestrel
make check    # no_std + purity + structure gates, then the host tests
make mesin    # build the host CLI -> build/mesin-host
```

Or download the release assets:

```sh
gh release download kestrel-1 --repo fahzan1296/kestrel
chmod +x kestrel-1-linux-aarch64
./kestrel-1-linux-aarch64 versi
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Usage

### Engine CLI

```sh
./build/mesin-host versi
./build/mesin-host eval "8/8/8/4k3/8/8/8/4K3 w - - 0 1"                     # static evaluation
./build/mesin-host cari "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6                   # search + best line
./build/mesin-host selfplay /tmp/ds.bin 1000 5                              # dataset generation
./build/mesin-host duel 20 5 --model-putih model.knn                        # model vs PSQT
./build/mesin-host duel 20 5 --model-putih a.knn --model-hitam b.knn
```

`duel` refuses PSQT-vs-PSQT and needs at least one `--model-*`; engine-vs-engine
regression duels belong to the orchestrator below.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Using the trained model

<p align="center">
  <img src="docs/assets/header/mesin/header-benchmarks.jpg" alt="Model benchmarks" width="100%" />
</p>

```sh
./build/mesin-host eval --model models/kestrel-1.knn "8/8/8/4k3/8/8/8/4K3 w - - 0 1"
./build/mesin-host cari --model models/kestrel-1.knn "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6
```

`eval` and `cari` accept `--model` to use the trained network; the argument is
validated, not trusted. Shipped model quality (holdout): MAE 373 cp versus
652.5 cp for the PSQT, Pearson correlation 0.851; fixed-opening duels show no
regression. Elo claims require the randomized opening protocol, not fixed
pairs. Details: [`models/README.md`](models/README.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Training pipeline

<p align="center">
  <img src="docs/assets/header/rilis/header-training-pipeline.jpg" alt="Training pipeline" width="100%" />
</p>

1. `selfplay` writes `KMRCDS01` records (FEN + search labels + game result)
   into one binary file.
2. `tools/latih/latih.py` trains a 770 → h(≤256) → 2-head network with numpy
   (MSE on cp and game result, Adam, then an int8-aware straight-through
   refinement).
3. The exported `.knn` is the format the engine reads directly: a 32-byte
   header plus int8 weights sharing an output scale (`KNN1`).
4. Every run archives evidence: `tools/latih/pemantauan/` writes a
   `manifest.json` (shard SHA-256, configuration, repository commit, `.knn`
   fingerprint, and holdout metrics on the seeded validation split) before
   training starts and appends one fsynced epoch line to `epoch.jsonl`, so a
   run killed mid-training still leaves readable evidence. `ringkas.py`
   prints an index of every run. By default the exported `.knn` lands inside
   the run folder (`--keluaran` overrides it; `--hasil`/`--run-dir` picks the
   archive root, `--label` names the run).
5. `tools/latih/orkestrasi/` closes the local loop: it generates shards with
   the engine `selfplay` at fixed depth 12, records a SHA-256 index of every
   shard, then invokes the trainer — same commit + seed + shard hashes
   reproduce a byte-identical `.knn`.
6. Promotion is gated, never assumed: `tools/latih/promosi/gate.py` duels the
   candidate against the incumbent in both colour assignments (swapped
   `--model-putih`/`--model-hitam`, per-mille scores) and requires a win in
   both plus better recorded holdout metrics before copying the candidate
   anywhere; a non-promotion exits non-zero. `duel` remains the only accepted
   measure of strength.

Training runs on Kaggle (CPU-only) — see
[docs/training architecture](docs/training-architecture.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Engine-vs-engine duels

The host orchestrator plays two binaries against each other, which is the
regression path for search changes:

```sh
python3 tools/orkestrator/duel_ab/duel_ab.py \
  --putih ./build/mesin-host --hitam /tmp/bench/mesin-baseline \
  --n 10 --kedalaman 3 --benih 7 --keluaran pgn
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Project Structure

<p align="center">
  <img src="docs/assets/header/repo/header-repository-layout.jpg" alt="Repository layout" width="100%" />
</p>

### Repository layout

```
core/          pure engine core (no I/O): inti, dukungan, koordinat,
               posisi/{bitboard,papan,langkah,eksekusi}, pencarian,
               selfplay, dataset, evaluasi, model
devices/       channel abstraction + host/ (implementation) + mesin/ (CLI)
tests/         k_main runner (tests/main.c) + cases (tests/kasus/*.c)
tools/         rule gates (check-nostd.sh, check-pure.sh, check-structure.sh)
               + latih/ (numpy trainer for the int8 network)
               + orkestrator/ (selection gate + duel)
               + kaggle/ (notebook kernels for dataset and training)
               + gabung-tabel/ (one-shot evaluation-table migration tool)
docs/          architecture.md, training-architecture.md, decisions/ (ADRs)
models/        trained weights shipped with a release + their README
.github/       CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, ISSUE_TEMPLATE/,
               pull_request_template.md, workflows/
build/         artifacts (not committed)
```

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Engineering gates

Gates, not humans, enforce the rules:

- max **5 files per folder** and max **250 SLOC per source file** —
  `make check-structure`
- no standard `<...>` headers and no libc calls on the core path —
  `make check-nostd`
- no Python or other tools on the build path — `make check-pure`
- comments, docs, and identifiers use Indonesian; documentation is English
  (`CONTRIBUTING` in `.github/`)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Host link note

Host builds **must** pass `-Wl,-z,max-page-size=4096`. Without it, `ld` makes
64 KiB-aligned RW LOAD segments whose `p_vaddr`/`p_offset` page congruence
breaks, so the kernel maps `.bss` wrongly → **SIGBUS at exec before the first
instruction** (diagnosis in
[ADR 0002](docs/decisions/inti/0002-flag-tautan-host-max-page-size.md)).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

### Lichess token

<p align="center">
  <img src="docs/assets/header/repo/header-lichess-bot.jpg" alt="Lichess bot integration" width="100%" />
</p>

The token is read from `LICHESS_TOKEN`, then `./.env`, then
`$HOME/secrets/.env`. It is never printed, committed to code, logged, or
included in answers.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Documentation

<p align="center">
  <img src="docs/assets/header/mesin/header-documentation.jpg" alt="Documentation" width="100%" />
</p>

| Document | Covers |
|---|---|
| [`docs/architecture.md`](docs/architecture.md) | Engine core layout, data flow, evaluation and search structure |
| [`docs/training-architecture.md`](docs/training-architecture.md) | Self-play datasets, the `KNN1` network, trainer, selection gate |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Release ledger, starting with **Kestrel 1** |
| [`docs/decisions/`](docs/decisions/) | Architecture Decision Records (ADR 0001–0007) |
| [`models/README.md`](models/README.md) | Shipped weights: provenance, usage, measurements |

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Roadmap

<p align="center">
  <img src="docs/assets/pisah/divider-ornament.jpg" alt="" width="60%" />
</p>

- [x] Freestanding C11 core with bitboards, movegen proven by `perft`
- [x] PSQT (PeSTO) evaluator and alpha-beta search with transposition table
- [x] Deterministic self-play writing `KMRCDS01` datasets
- [x] int8 value network `KNN1`, trainer, holdout metrics, run manifests
- [x] Selection gate: promote a candidate model only on a genuine win
- [x] **Kestrel 1** release — engine, weights, docs, GitHub + Hugging Face
- [ ] Principal variation search + late move reduction, gated by the duel
- [ ] NNUE/PST evaluator extensions
- [ ] Policy head
- [ ] Distributed training

See the [open issues](https://github.com/fahzan1296/kestrel/issues) for the full
list of proposals and known issues.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contributing

<p align="center">
  <img src="docs/assets/header/repo/header-contributing.jpg" alt="Contributing to Kestrel" width="100%" />
</p>

Contributions are welcome. Please read
[.github/CONTRIBUTING.md](.github/CONTRIBUTING.md) first — it defines the
language split (English documentation, Indonesian code comments and
identifiers), the folder/SLOC limits, and the review gates.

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
