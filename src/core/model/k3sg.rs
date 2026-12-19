//! Kestrel-3 TSG-SGM (`K3SG` v2) Super-GM scale model: validate and load.
//!
//! Format: 56-byte header + 13,656,384-byte payload = 13,656,440 bytes total.
//! Architecture: KB=32 (4x8 half-board), H_K=512, H_G=512, PHASES=8, MB=8,
//! MLP 1024 -> 32 -> 32 -> 1 + Direct Skip + King-PSQT.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// Number of king buckets (4 files x 8 ranks half-board).
pub const K3_KB: usizex = 32;
/// Number of global piece-square features (12 pieces x 64 squares).
pub const K3_FB: usizex = 768;
/// Total king-relative input features (`32 * 768 = 24,576`).
pub const K3_IN_K: usizex = K3_KB * K3_FB;
/// Hidden width of Stream A (king-relative).
pub const K3_H_K: usizex = 512;
/// Hidden width of Stream B (global dense).
pub const K3_H_G: usizex = 512;
/// Combined fused activation width (`512 * 2 = 1024`).
pub const K3_L1_IN: usizex = K3_H_K * 2;
/// First hidden MLP width.
pub const K3_L1_OUT: usizex = 32;
/// Second hidden MLP width.
pub const K3_L2_OUT: usizex = 32;
/// Number of phase-gate buckets.
pub const K3_PHASES: usizex = 8;
/// Number of material layer stacks.
pub const K3_MB: usizex = 8;
/// Exact `.k3sg` header length in bytes.
pub const K3_HEADER_LEN: usizex = 56;
/// Exact `.k3sg` file size in bytes (including 32-byte alignas(64) pad after b3).
pub const K3_FILE_LEN: usizex = 13_656_440;

/// Fixed-size, freestanding `Kestrel-3 TSG-SGM` weight container (~13.02 MiB).
///
/// Always allocate on the heap (e.g. `Box`) or in static storage on host
/// targets to avoid exceeding thread stack limits.
pub struct K3sgModel {
    /// Whether a valid `K3SG` file has been loaded.
    pub loaded: boolx,
    /// Stream A king-relative weights `[IN_K * H_K]`.
    pub w_k: [i8x; K3_IN_K * K3_H_K],
    /// Stream A bias `[H_K]`.
    pub b_k: [i16x; K3_H_K],
    /// Stream B global dense weights `[FB * H_G]`.
    pub w_g: [i8x; K3_FB * K3_H_G],
    /// Stream B bias `[H_G]`.
    pub b_g: [i16x; K3_H_G],
    /// Stream C phase-conditioned gate `[PHASES * H_G]`.
    pub w_gate: [i8x; K3_PHASES * K3_H_G],
    /// King-relative PSQT shortcut `[IN_K * MB]`.
    pub w_psqt: [i16x; K3_IN_K * K3_MB],
    /// Layer 1 weights transposed to `[MB][L1_IN][L1_OUT]` for sparse-NNZ SIMD.
    pub w1_t: [i8x; K3_MB * K3_L1_IN * K3_L1_OUT],
    /// Layer 1 bias `[MB * L1_OUT]`.
    pub b1: [i32x; K3_MB * K3_L1_OUT],
    /// Layer 2 weights `[MB * L2_OUT * L1_OUT]`.
    pub w2: [i8x; K3_MB * K3_L2_OUT * K3_L1_OUT],
    /// Layer 2 bias `[MB * L2_OUT]`.
    pub b2: [i32x; K3_MB * K3_L2_OUT],
    /// Layer 3 weights `[MB * L2_OUT]`.
    pub w3: [i8x; K3_MB * K3_L2_OUT],
    /// Layer 3 bias `[MB]`.
    pub b3: [i32x; K3_MB],
    /// Direct residual skip weights `[MB * L1_IN]`.
    pub w_skip: [i8x; K3_MB * K3_L1_IN],
}

fn u16_le(data: &[u8x], off: usizex) -> u16x {
    (data[off] as u16x) | ((data[off + 1] as u16x) << 8)
}

fn u32_le(data: &[u8x], off: usizex) -> u32x {
    (data[off] as u32x)
        | ((data[off + 1] as u32x) << 8)
        | ((data[off + 2] as u32x) << 16)
        | ((data[off + 3] as u32x) << 24)
}

/// Validate a raw byte buffer against the `K3SG` v2 specification.
pub fn validate(data: &[u8x]) -> boolx {
    if data.len() != K3_FILE_LEN {
        return FALSE;
    }
    if data[0] != b'K' || data[1] != b'3' || data[2] != b'S' || data[3] != b'G' {
        return FALSE;
    }
    if u32_le(data, 4) != 2
        || u32_le(data, 8) != K3_KB as u32x
        || u32_le(data, 12) != K3_FB as u32x
        || u32_le(data, 16) != K3_H_K as u32x
        || u32_le(data, 20) != K3_H_G as u32x
        || u32_le(data, 24) != K3_L1_OUT as u32x
        || u32_le(data, 28) != K3_L2_OUT as u32x
        || u32_le(data, 32) != K3_PHASES as u32x
        || u32_le(data, 36) != K3_MB as u32x
        || u32_le(data, 40) != 64
        || u32_le(data, 44) != 64
        || u32_le(data, 48) != 400
    {
        return FALSE;
    }
    TRUE
}

fn read_i8(data: &[u8x], off: &mut usizex, dst: &mut [i8x]) {
    let mut i = 0;
    while i < dst.len() {
        dst[i] = data[*off + i] as i8x;
        i += 1;
    }
    *off += dst.len();
}

fn read_i16(data: &[u8x], off: &mut usizex, dst: &mut [i16x]) {
    let mut i = 0;
    while i < dst.len() {
        dst[i] = u16_le(data, *off + i * 2) as i16x;
        i += 1;
    }
    *off += dst.len() * 2;
}

fn read_i32(data: &[u8x], off: &mut usizex, dst: &mut [i32x]) {
    let mut i = 0;
    while i < dst.len() {
        dst[i] = u32_le(data, *off + i * 4) as i32x;
        i += 1;
    }
    *off += dst.len() * 4;
}

/// Parse a validated `K3SG` v2 buffer into `model` in place.
pub fn load_into(data: &[u8x], model: &mut K3sgModel) -> boolx {
    if !validate(data) {
        return FALSE;
    }
    let mut off = K3_HEADER_LEN;
    read_i8(data, &mut off, &mut model.w_k);
    read_i16(data, &mut off, &mut model.b_k);
    read_i8(data, &mut off, &mut model.w_g);
    read_i16(data, &mut off, &mut model.b_g);
    read_i8(data, &mut off, &mut model.w_gate);
    read_i16(data, &mut off, &mut model.w_psqt);

    // Transpose W1 from [MB][L1_OUT][L1_IN] to [MB][L1_IN][L1_OUT]
    let mut mb = 0;
    while mb < K3_MB {
        let mut o = 0;
        while o < K3_L1_OUT {
            let mut i = 0;
            while i < K3_L1_IN {
                let dst_idx = (mb * K3_L1_IN + i) * K3_L1_OUT + o;
                model.w1_t[dst_idx] = data[off] as i8x;
                off += 1;
                i += 1;
            }
            o += 1;
        }
        mb += 1;
    }

    read_i32(data, &mut off, &mut model.b1);
    read_i8(data, &mut off, &mut model.w2);
    read_i32(data, &mut off, &mut model.b2);
    read_i8(data, &mut off, &mut model.w3);
    read_i32(data, &mut off, &mut model.b3);

    // 32-byte alignas(64) padding between b3 (32 bytes) and w_skip
    off += 32;
    read_i8(data, &mut off, &mut model.w_skip);

    model.loaded = TRUE;
    TRUE
}
