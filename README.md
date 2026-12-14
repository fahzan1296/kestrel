# Kestrel

[![gate](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml/badge.svg)](https://github.com/fahzan1296/kestrel/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![lang](https://img.shields.io/badge/language-C11-brightgreen)
![std](https://img.shields.io/badge/std-no__std-blueviolet)
![heap](https://img.shields.io/badge/heap-zero-success)

A chess engine written from scratch in freestanding C — no `std`, no libc, no
allocator ([ADR 0001](docs/decisions/inti/0001-bahasa-c-freestanding-no-std.md)) —
with one goal: **the strongest and most efficient model**.

> **Status: search, self-play, and the training pipeline run end to end.**
> Working today: bitboards and attack tables, position and FEN, move encoding,
> make/unmake with incremental Zobrist, legal movegen proven by `perft`, the
> PSQT evaluator (`Penilai`), a transposition-table alpha-beta search with
> null-move pruning, deterministic self-play that writes the `KMRCDS01`
> dataset, the optional int8 value network (`KNN1`, loaded with `--model`),
> and the `duel` command to measure two evaluators against each other.
> Blueprint only, not implemented: NNUE/PST extensions, policy head, and
> distributed training.

## Release — Kestrel 1 (generation 1)

First public release: freestanding C11 engine, PSQT evaluator plus optional
int8 value network, self-play dataset generator, training pipeline, and a
selection gate that promotes a new model only on a genuine win.

| Artifact | Where |
|---|---|
| Source + docs | this repository, tag `kestrel-1` |
| Trained weights `models/kestrel-mk1.knn` (97 KB, int8) | in-repo `models/`, GitHub release asset, Hugging Face model repo `Fahzan1096/kestrel-mk1` |
| Linux host binary `kestrel-mk1-linux-aarch64` | GitHub release asset, built from the tagged commit |
| Self-play datasets | Hugging Face `Fahzan1096/kestrel-positions-selfplay` |

Try it with the trained evaluator:

```sh
./kestrel-mk1-linux-aarch64 cari --model kestrel-mk1.knn \
  "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6
```

Release notes and gate evidence: [CHANGELOG — Kestrel 1](docs/CHANGELOG.md).
What the weights are and how they were produced:
[models/README.md](models/README.md). Distribution decision:
[ADR 0007](docs/decisions/distribusi/0007-rilise-kestrel-1.md). Weights
never change inside a tag: a retrained network ships as a new tag, never as an
edit to a released file.

## Quick start

```sh
make test     # build and run the freestanding host tests
make mesin    # build the host CLI (build/mesin-host)
make check    # all gates (no_std, purity, structure) + tests
```

Only the host `gcc` is required. The gate output is the verdict — see CI for
x86_64 and arm64 runs.

## Usage

```sh
./build/mesin-host versi
./build/mesin-host eval "8/8/8/4k3/8/8/8/4K3 w - - 0 1"                     # static evaluation
./build/mesin-host cari "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6                   # search + best line
./build/mesin-host selfplay /tmp/ds.bin 1000 5                              # dataset generation
./build/mesin-host duel 20 5 --model-putih model.knn                        # model vs PSQT
./build/mesin-host duel 20 5 --model-putih a.knn --model-hitam b.knn
```

`duel` refuses PSQT-vs-PSQT and needs at least one `--model-*`. `eval`/`cari`
accept `--model` to use the trained network; the argument is validated, not
trusted (`devices/host/model/berkas.c`).

For engine-vs-engine regression duels (PSQT-vs-PSQT included), the host
orchestrator plays two binaries against each other:

```sh
python3 tools/orkestrator/duel_ab/duel_ab.py \
  --putih ./build/mesin-host --hitam /tmp/bench/mesin-baseline \
  --n 10 --kedalaman 3 --benih 7 --keluaran pgn
```

## Repository layout

```
core/          pure engine core (no I/O): inti, dukungan, koordinat,
               posisi/{bitboard,papan,langkah,eksekusi}, pencarian,
               selfplay, dataset, evaluasi, model
devices/       channel abstraction + host/ (implementation) + mesin/ (CLI)
tests/         k_main runner (tests/main.c) + cases (tests/kasus/*.c)
tools/          rule gates (check-nostd.sh, check-pure.sh, check-structure.sh)
               + latih/ (numpy trainer for the int8 network)
               + orkestrator/ (gate seleksi + duel)
               + gabung-tabel/ (one-shot evaluasi table migration tool)
docs/          architecture.md, training architecture, decisions/ (ADRs)
models/        trained weights shipped with a release + their README
.github/       CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, ISSUE_TEMPLATE/,
               pull_request_template.md, workflows/
build/         artifacts (not committed)
```

Gates, not humans, enforce the rules:

- max **5 files per folder** and max **250 SLOC per source file** — `make check-structure`
- no standard `<...>` headers and no libc calls on the core path — `make check-nostd`
- no Python or other tools on the build path — `make check-pure`
- comments, docs, and identifiers use Indonesian; code and docs follow their
  own conventions (`CONTRIBUTING` in `.github/`)

## Training pipeline (generation 1)

1. `selfplay` writes `KMRCDS01` records (FEN + search labels + game result) to
   one binary file.
2. `tools/latih/latih.py` trains a 770 → h(≤256) → 2-head network with numpy
   (MSE on cp and game result, Adam, then an int8-aware straight-through
   refinement).
3. The exported `.knn` is the format the engine reads directly: a 32-byte header
   plus int8 weights sharing an output scale (`KNN1`).
4. Every run archives evidence: `tools/latih/pemantauan/` writes (before
   training starts) a `manifest.json` with shard SHA-256 fingerprints, the
   configuration, the repository commit, the `.knn` fingerprint and holdout
   metrics, and appends one fsynced epoch line to `epoch.jsonl`, so a run
   killed mid-training still leaves readable evidence.
   `ringkas.py` prints an index of every run.
5. `duel` is the only accepted measure of strength.

Training runs on Kaggle (CPU-only) — see
[docs/training architecture](docs/training-architecture.md).

## Host link note

Host builds **must** pass `-Wl,-z,max-page-size=4096`. Without it, `ld` makes
64 KiB-aligned RW LOAD segments whose `p_vaddr`/`p_offset` page congruence
breaks, so the kernel maps `.bss` wrongly → **SIGBUS at exec before the first
instruction** (diagnosis in
[ADR 0002](docs/decisions/inti/0002-flag-tautan-host-max-page-size.md)).

## Lichess token (operational security rule)

The token is read from `LICHESS_TOKEN`, then `./.env`, then
`$HOME/secrets/.env`. It is never printed, committed to code, logged, or
included in answers.

## Community

- Contributing: [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md)
- Code of conduct: [.github/CODE_OF_CONDUCT.md](.github/CODE_OF_CONDUCT.md)
- Security policy: [.github/SECURITY.md](.github/SECURITY.md)

## License

Apache License 2.0 — terms in [LICENSE](LICENSE), project attribution in
[NOTICE](NOTICE).