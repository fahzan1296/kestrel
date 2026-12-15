# KNN1 weights — Kestrel 1

<p align="center">
  <img src="../docs/assets/header/mesin/header-benchmarks.jpg" alt="Model benchmarks" width="100%" />
</p>

`kestrel-1.knn` is the trained int8 value network shipped with the first
Kestrel release. It is loaded by the engine with `--model` and replaces the
PSQT evaluator (`Penilai`) when present — nothing else changes in the search.

## Provenance

- Architecture: `KNN1`, two heads (centipawn value + game result), about 770
  one-hot features per position following the contract in
  [docs/training-architecture.md](../docs/training-architecture.md).
- Training data: self-play games written by the `selfplay` command in the
  `KMRCDS01` record layout, collected on Hugging Face as
  `Fahzan1096/kestrel-positions-selfplay`.
- Quantization: int8 with a scale per matrix (`skala1`, `skala2`,
  `Q0.20`), fine-tuned with a quantization-aware (STE) pass; the engine's
  forward pass and the trainer's emulation must agree within rounding error.
- Weights license: Creative Commons Attribution 4.0 (CC BY 4.0),
  <https://creativecommons.org/licenses/by/4.0/> — the engine source stays
  Apache 2.0.

## Usage

```sh
./build/mesin-host versi                                     # shows the model route as optional
./build/mesin-host eval --model models/kestrel-1.knn "8/8/8/4k3/8/8/8/4K3 w - - 0 1"
./build/mesin-host cari --model models/kestrel-1.knn "8/8/8/4k3/8/8/8/4K3 w - - 0 1" 6
./build/mesin-host duel 20 5 --model-putih models/kestrel-1.knn
```

The file argument is validated, never trusted: magic, header layout, matrix
strides, and bound checks all run at load time
(`devices/host/model/berkas.c`).

## Measured quality (holdout, release checks)

| Metric | KNN1 (this file) | PSQT baseline |
|---|---|---|
| MAE | 373 cp | 652.5 cp |
| Pearson correlation | 0.851 | — |
| Duel vs PSQT, depth 3 (n=20, colors swapped) | 55% – 45% | — |
| Duel vs PSQT, depth 4 (n=20, colors swapped) | 50% – 50% | — |
| Duel vs PSQT, depth 6 (n=6, colors swapped) | 4W–1L–1U | — |

Interpretation: the model evaluator is at least as strong as the PSQT
evaluator in these protocols and is the fuller evaluator shipped by this
release. Deterministic duels at fixed opening pairs prove "no regression",
not an Elo gain; Elo claims require the randomized opening protocol in
`tools/orkestrator/duel_ab/`.

## Regenerating

Re-train with `tools/latih/latih.py` (see
[docs/training-architecture.md](../docs/training-architecture.md)); every run
writes a `manifest.json` (shard SHA-256, config, commit, output `.knn`
fingerprint, holdout metrics) and per-epoch `epoch.jsonl` into the results
root, so a released weights file can always be traced back to its run.