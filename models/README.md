# KNN1 weights — Kestrel 1

<p align="center">
  <img src="../docs/assets/header/engine/header-benchmarks.jpg" alt="Model benchmarks" width="100%" />
</p>

`kestrel-1.knn` is the trained int8 value network shipped with the first
Kestrel release. The loader lives in `src/core/model/knn.rs` and validates the
file before any weight is used.

## Artifact

| Property | Value |
|---|---|
| File | `models/kestrel-1.knn` |
| Size | 99 368 bytes |
| Format | `KNN1`, version 1 |
| Hidden width | 128 |
| Input features | 770 |
| Quantization | int8 weights, Q0.20 fixed-point scales |
| SHA-256 | `aa1e0cbe600fa89a6a609b6927d139d11d60fd0d0ac66df30f081bf7e0b0cfe1` |

The same file is published as a GitHub release asset and in the Hugging Face
model repository [`Fahzan1096/kestrel-1`](https://huggingface.co/Fahzan1096/kestrel-1).

## File format

All fields are little-endian. The header is 32 bytes:

| Offset | Size | Field | Constraint |
|---|---|---|---|
| 0 | 4 | magic | `"KNN1"` |
| 4 | 4 | version | `1` |
| 8 | 4 | hidden width `H` | `2 <= H <= 256` |
| 12 | 4 | feature count | `770` |
| 16 | 4 | `scale1` | `> 0`, Q0.20 |
| 20 | 4 | `scale2` | `> 0`, Q0.20 |
| 24 | 4 | `output_weight` | Q0.20, signed |
| 28 | 4 | `cp_clip` | `>= 0` |

The body follows immediately:

| Block | Layout | Size |
|---|---|---|
| `w1` | `[770][H]` int8, feature-major (`w1[f * H + j]`) | `770 * H` |
| `b1` | `[H]` int32, Q0.20 | `4 * H` |
| `w2` | `[2][H]` int8 | `2 * H` |
| `b2` | `[2]` int32, Q0.20 | `8` |

Total size is `32 + 770 * H + 4 * H + 2 * H + 8`, which is 99 368 bytes for
`H = 128`. A file whose length disagrees with its header is rejected.

## Feature map

770 sparse binary features, all from the side-to-move perspective:

| Index | Meaning |
|---|---|
| `0 .. 768` | Piece-on-square features |
| `768` | Active when Black is to move |
| `769` | Reserved, always zero |

A piece feature is `f = (kind + 6 * rel_colour) * 64 + rel_sq`, where `kind`
is `0..5` for pawn, knight, bishop, rook, queen, king. For Black to move the
square is mirrored (`rel_sq = sq ^ 56`) and the colour is flipped
(`rel_colour = colour ^ 1`), so the same position scores the same regardless
of whose turn it is.

## Forward pass

Accumulation is done in 64-bit integers:

```
acc[j]    = sum of w1[f * H + j] over occupied squares, plus feature 768 when Black is to move
hidden[j] = max(0, acc[j] * scale1 + b1[j])
v[k]      = ((sum of hidden[j] * w2[k * H + j]) * scale2) >> 20 + b2[k]
value     = v[0] + ((output_weight * v[1]) >> 20)
cp        = (value * cp_clip) >> 20
```

The result is in centipawns from the side-to-move perspective.

## Provenance

- Architecture: `KNN1`, 770 sparse features, one hidden layer of width 128
  with a ReLU activation, and two output heads combined by `output_weight` —
  the centipawn value head and the game-result head.
- Training data: self-play games, collected on Hugging Face as
  [`Fahzan1096/kestrel-positions-selfplay`](https://huggingface.co/datasets/Fahzan1096/kestrel-positions-selfplay).
- Quantization: int8 weights with a Q0.20 scale per matrix, produced by the
  quantizer in `tools/training_core/src/network/`. The trainer and the engine
  run the same arithmetic, so their outputs agree within rounding error.
- Weights license: Creative Commons Attribution 4.0 (CC BY 4.0),
  <https://creativecommons.org/licenses/by/4.0/> — the engine source stays
  Apache 2.0.

## Usage

The host owns file I/O and hands the bytes to the core loader:

```rust
let bytes = std::fs::read("models/kestrel-1.knn")?;
let model = kestrel_core::core::model::knn::load(&bytes).ok_or("invalid KNN1 file")?;
let cp = kestrel_core::core::model::knn::evaluate(&model, &position);
```

The test binary `tests/nnue.rs` loads this exact file and checks the header,
the size, the feature mapping, and a deterministic forward pass.

The host loader (`src/uci/main.rs`) tries `models/kestrel-3-tsg-sgm.k3sg` first
and falls back to `models/kestrel-1.knn`; both weights files are tracked.

## Regenerating

Retrain with the Rust training crate (`tools/training/`); see
[`docs/architecture.md`](../docs/architecture.md) for the pipeline layout. Every
run writes a `manifest.json` (shard SHA-256, configuration, repository commit,
output `.knn` fingerprint, holdout metrics) and a per-epoch `epoch.jsonl` into
the results root, so a released weights file can always be traced back to the
run that produced it.
