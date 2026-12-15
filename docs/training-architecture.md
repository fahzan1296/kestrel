# Training architecture (generation 1)

<p align="center">
  <img src="assets/header/rilis/header-training-pipeline.jpg" alt="Training pipeline" width="100%" />
</p>

This document describes the data path from `selfplay` to a dueled `.knn`
model: dataset format, feature contract, network layout, export contract,
and the training loop. It is the companion to
[`architecture.md`](architecture.md) (engine architecture) and the ADRs in
[`decisions/`](decisions/).

## 1. Pipeline overview

```mermaid
flowchart LR
  A[selfplay] -->|KMRCDS01 records| B[dataset files]
  B -->|FEN + labels| C[tools/latih/latih.py]
  C -->|numpy, CPU| D[.knn KNN1]
  D -->|--model| E[cari / eval / selfplay]
  E --> F[duel]
  F -->|Elo/win-rate evidence| A
```

Everything is deterministic: same dataset + same seed → same `.knn`. No
network dependency, no GPU, no distributed training (blueprint only).

## 2. Dataset: `KMRCDS01`

Written by `core/dataset/dataset.c` through `k_dataset_mulai` /
`k_dataset_rekam` / `k_dataset_selesai`. Fixed-size records so the trainer can
read them without any library:

| Offset | Field | Meaning |
| --- | --- | --- |
| 0 | magic `KMRCDS01` (8B) | format marker |
| 8 | `u32` version | trainer rejects anything but 1 |
| 16 | two `u32` + padding | header padding to 32B |
| 32 | record 0 (112B) | see below |

Record layout (`k_rekam_posisi`, 112 bytes, `_Static_assert`-locked):

- `u64 kunci` — Zobrist key (dedup / prefetch)
- `char fen[96]` — full FEN, NUL-terminated; the trainer needs the position,
  not just a hash
- `i32 skor` — search score in centipawns, from the moving side
- `u8 giliran` — side to move
- `u8 hasil` — `K_HASIL_*`: 0 unfinished, 1 white, 2 black, 3 draw
- `u8 ply` — move number in the game
- `u8 cadangan` — padding / room to grow

`selfplay` runs games with varied deterministic openings (seed per game, plus
`ply_acak` for extra random plies from the CLI) and records every non-terminal
position; the game result is only known at the end, so positions are buffered
per game (max 400 ply) and written in one pass.

Known data-quality issue in the 2026-12-13 snapshot: 250/135457 records had
`bidak > 32` (corrupt FENs from a memory-adjacent bug since fixed). The
trainer refuses records whose piece count is out of range; regenerate shards
with a fixed engine build rather than patching records.

## 3. Feature contract

The single source of truth for feature indices is `k_model_fitur` in
`core/model/model.c`. `tools/latih/fitur.py` mirrors it exactly and
cross-tests against it (`tools/latih/uji_peta.py`).

- 768 physical one-hots: `kind * 64 + square`, `kind` 0..5 white P N B R Q K,
  6..11 black
- 768 side-to-move (black to move), 769 halfmove — always 0, kept for
  determinism
- Positions are normalized to the mover's point of view (mirror rows with
  `square ^ 56`, swap colors when black moves), so network output is
  relative to the side to move
- Active features per position are sparse: max 32 squares + 1 side feature,
  so batches carry `idx` of shape (N, 33) `int16` instead of a dense (N, 770)
  matrix

## 4. Network: `KNN1`

Small value network, integer-only at inference:

```
770 features → H (≤256) hidden (int8 matmul, Q0.20 scales) → 2 heads
head 0: cp value, head 1: game-outcome logit
output = head0 + bobot_hasil * head1
```

`core/model/model.h` documents the binary layout; the trainer-side twin is
`tools/latih/jaringan.py`:

| Section | Type |
| --- | --- |
| 0..3 | magic `KNN1` |
| 4 | `u32` version |
| 8 | `u32` H (≤ 256) |
| 12 | `u32` features = 770 |
| 16 | `i32` `skala1`, `skala2`, `bobot_hasil`, `cp_klip` (Q0.20) |
| 32 | `int8 w1[H][770]` |
| … | `i32 b1[H]` (Q0.20) |
| … | `int8 w2[2][H]` |
| … | `i32 b2[2]` (Q0.20) |

Engine evaluation is pure integer math in `k_model_nilai`: no float, no libc,
no allocation. `H ≤ 256` keeps the accumulator on the stack.

## 5. Training loop

`tools/latih/latih.py` (numpy, CPU, reproducible):

1. **Load** — merge dataset files into `idx` (N,33) int16 + cp targets + z
   (game result), filtering invalid records.
2. **Forward/gradient** — `jaringan.depan` float forward, analytic MSE
   minibatch gradients for both heads. `cp` targets are clipped at
   `CP_MAKS = 3000` (mate scores are not trained raw) and scaled by
   `CP_UNIT = 400` cp per output unit.
3. **Optimize** — Adam minibatch over both heads with
   `BOBOT_Z = 0.25` weighting the outcome head relative to cp.
4. **Quantization-aware fine-tune (STE)** — `jaringan.ste` snaps weights to
   the int8 grid (straight-through estimator) and refines, so training
   accounts for the exact quantization the engine will use. The forward pass
   used for training is `jaringan.depan_kuant` =
   `depan(snap(w, s1, s2))`, the float twin of `k_model_nilai`: weights first
   snapped to the int8 grid, then the ordinary forward. Any other pairing (e.g.
   snapping inside the forward loop) double-scales `s1` and collapses the output;
   `uji_metrik_semua` and the emulator cross-check guard this.
5. **Export** — `jaringan.simpan` writes the `.knn`; `verifikasi` reads the
   file back and compares rounded weights against float originals
   (max/mean error reported).
6. **Quality report** — `pemantauan/metrik.py` measures MAE / RMS / correlation / bucket accuracy / int8 error of the
   **exported** (int8) model against the training targets, i.e. what the
   engine actually computes, not the float prototype. Metrics are computed on a holdout sample (full dataset when N ≤ 4096, else a strided sample).

`tools/latih/uji_peta.py` asserts the FEN→feature mapping stays identical to
`core/model/model.c`; a mismatch means the model trains on features the engine
never reads, so this test runs before any export.

## 6. Run monitoring

Every training run is archived, so a run that dies mid-training (Kaggle
session timeout, OOM) still leaves evidence. `tools/latih/pemantauan/`:

| Module | Role |
|---|---|
| `catatan.py` | `Run` object: writes `manifest.json` (atomic: tmp + rename) and appends one JSON line per epoch to `epoch.jsonl` (flush + fsync) |
| `metrik.py` | holdout metrics of the exported int8 model: MAE/RMS cp, agreement, bucket accuracy, Pearson correlation, int8 error (mean/max cp) |
| `ringkas.py` | CLI: index of all runs in a root as one table, plus a diff of the latest two |

The manifest is written **before** training starts and carries:

- run id (`run-<UTC timestamp>[-<label>]`) and directory; the archive root is
  `--hasil`, else `$KESTREL_HASIL`, else `/kaggle/working/hasil` when that
  directory exists, else `hasil/`
- input shard fingerprints (SHA-256 + size per file), so a run can be tied to
  exact bytes
- the full training configuration and the repository commit
- position count, per-epoch loss (train + validation), stage (`latih` or `ste`)
- output `.knn` fingerprint (SHA-256 + size) and the holdout metrics above
- status: `selesai` or `gagal` (message recorded); a crash still leaves the
  manifest plus every epoch already fsynced

Usage: `python3 tools/latih/pemantauan/ringkas.py <akar-hasil>`. Tests:
`python3 tools/latih/pemantauan/uji_pemantauan.py` (no pytest).

### Training backend: Kaggle primary, Colab fallback

Kaggle is the primary training backend; hyperparameters are NOT adjusted to compensate for the training location. A Colab fallback is **prepared** in `tools/orkestrator/siklus/colab/` but **not yet wired into `loop.py`** — the closed loop still runs on Kaggle only.

`ColabBackend` only prepares a notebook (`kestrel-colab.ipynb`) and `config.json` on the host (git clone at `KESTREL_COMMIT`, `make mesin`, selfplay shards, unchanged `tools/latih/latih.py` trainer, artifacts to Drive when mounted else summary). The notebook is run **manually in Colab** — clone/train/upload happen there, nothing is executed from the host and no Colab API/credentials are used. Non-dry execution requires `COLAB_ENABLED=1`; `--kering` validates an existing staging folder offline without overwriting it; `unduh()` reads manually downloaded local artifacts.

## 7. Accepted strength evidence

`duel` plays `KNN1` models against PSQT (or another `.knn`) from start
position + random plies with a per-game seed, reported in per-mille from
white's perspective, in a reproducible way:

```sh
./build/mesin-host duel 200 4 --model-putih model.knn   # ≥1500 games for SPRT
```

A model replaces PSQT as the default evaluator only with duel/SPRT evidence
at identical search settings on both sides. The window of the sequence:
`selfplay → train → export → duel → next generation`.