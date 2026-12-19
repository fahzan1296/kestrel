//! Kestrel-3 TSG-SGM (`K3SG` v2) exact fixed-point integer inference.
//!
//! Implements Tri-Stream Cross-Gated Fusion (`512 + 512 -> 1024`),
//! Sparse-NNZ L1 zero-skipping, 8 material layer stacks, direct residual skip,
//! and King-PSQT shortcut with zero floating-point operations.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::model::k3sg::{
    K3_FB, K3_H_G, K3_H_K, K3_L1_IN, K3_L1_OUT, K3_L2_OUT, K3_MB, K3_PHASES, K3sgModel,
};
use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::types::intrinsics::ctz64;
use crate::core::types::types::*;

#[inline(always)]
fn clamp_i32(x: i32x, lo: i32x, hi: i32x) -> i32x {
    if x < lo {
        lo
    } else if x > hi {
        hi
    } else {
        x
    }
}

/// Evaluate `pos` from the side-to-move perspective in centipawns using `K3sgModel`.
#[allow(clippy::cast_possible_truncation)]
pub fn evaluate_k3sg(model: &K3sgModel, pos: &Position) -> i32x {
    let stm = pos.turn;
    let wk = pos.king_square(sq::COLOR_WHITE);
    let bk = pos.king_square(sq::COLOR_BLACK);

    let k_s = if stm == sq::COLOR_WHITE { wk } else { bk ^ 56 };
    let mir_s: u32x = if (k_s & 7) >= 4 { 7 } else { 0 };
    let ks = k_s ^ mir_s;
    let kb_s = (((ks >> 3) << 2) | (ks & 3)) as usizex;

    let k_n = if stm == sq::COLOR_WHITE { bk ^ 56 } else { wk };
    let mir_n: u32x = if (k_n & 7) >= 4 { 7 } else { 0 };
    let kn = k_n ^ mir_n;
    let kb_n = (((kn >> 3) << 2) | (kn & 3)) as usizex;

    let mut ak_s: [i16x; K3_H_K] = model.b_k;
    let mut ak_n: [i16x; K3_H_K] = model.b_k;
    let mut ag_s: [i16x; K3_H_G] = model.b_g;
    let mut ag_n: [i16x; K3_H_G] = model.b_g;

    let piece_count = pos.occupied.count_ones() as i32x;
    let mb = clamp_i32((piece_count - 2) / 4, 0, (K3_MB - 1) as i32x) as usizex;
    let ph = clamp_i32((piece_count - 2) / 4, 0, (K3_PHASES - 1) as i32x) as usizex;

    let mut ps: i32x = 0;
    let mut pn: i32x = 0;
    let flip_stm: usizex = if stm == sq::COLOR_WHITE { 0 } else { 1 };

    let mut piece: usizex = 0;
    while piece < sq::PIECE_COUNT {
        let mut bb = pos.by_piece[piece];
        let p_s = if flip_stm == 0 {
            piece
        } else if piece < 6 {
            piece + 6
        } else {
            piece - 6
        };
        let p_n = if flip_stm == 0 {
            if piece < 6 { piece + 6 } else { piece - 6 }
        } else {
            piece
        };

        while bb != 0 {
            let s = ctz64(bb);
            bb &= bb - 1;
            let sq_s = (if flip_stm == 0 { s } else { s ^ 56 }) ^ mir_s;
            let sq_n = (if flip_stm == 0 { s ^ 56 } else { s }) ^ mir_n;

            let fg_s = p_s * 64 + sq_s as usizex;
            let fk_s = kb_s * K3_FB + fg_s;
            let fg_n = p_n * 64 + sq_n as usizex;
            let fk_n = kb_n * K3_FB + fg_n;

            ps += model.w_psqt[fk_s * K3_MB + mb] as i32x;
            pn += model.w_psqt[fk_n * K3_MB + mb] as i32x;

            let wks = &model.w_k[fk_s * K3_H_K..(fk_s + 1) * K3_H_K];
            let wkn = &model.w_k[fk_n * K3_H_K..(fk_n + 1) * K3_H_K];
            let wgs = &model.w_g[fg_s * K3_H_G..(fg_s + 1) * K3_H_G];
            let wgn = &model.w_g[fg_n * K3_H_G..(fg_n + 1) * K3_H_G];

            let mut j = 0;
            while j < K3_H_K {
                ak_s[j] += wks[j] as i16x;
                ak_n[j] += wkn[j] as i16x;
                ag_s[j] += wgs[j] as i16x;
                ag_n[j] += wgn[j] as i16x;
                j += 1;
            }
        }
        piece += 1;
    }

    // Cross-Stream Hadamard Fusion -> z[1024]
    let gate = &model.w_gate[ph * K3_H_G..(ph + 1) * K3_H_G];
    let mut z: [u8x; K3_L1_IN] = [0; K3_L1_IN];
    let mut j = 0;
    while j < K3_H_K {
        let g_w = gate[j] as i32x;
        let ks_v = clamp_i32(ak_s[j] as i32x, 0, 64);
        let gs_v = clamp_i32(((ag_s[j] as i32x) * g_w) >> 6, -32, 64);
        z[j] = ((ks_v * (64 + gs_v) + 32) >> 6) as u8x;

        let kn_v = clamp_i32(ak_n[j] as i32x, 0, 64);
        let gn_v = clamp_i32(((ag_n[j] as i32x) * g_w) >> 6, -32, 64);
        z[j + K3_H_K] = ((kn_v * (64 + gn_v) + 32) >> 6) as u8x;
        j += 1;
    }

    // Direct linear skip + Sparse-NNZ L1 (transposed W1_T skips ~75% zero inputs)
    let w_skip = &model.w_skip[mb * K3_L1_IN..(mb + 1) * K3_L1_IN];
    let mut l1_acc: [i32x; K3_L1_OUT] = [0; K3_L1_OUT];
    let b1_base = mb * K3_L1_OUT;
    let mut o = 0;
    while o < K3_L1_OUT {
        l1_acc[o] = model.b1[b1_base + o];
        o += 1;
    }

    let mut skip: i32x = 0;
    let w1_mb_base = mb * K3_L1_IN * K3_L1_OUT;
    let mut i = 0;
    while i < K3_L1_IN {
        let zv = z[i] as i32x;
        if zv != 0 {
            skip += zv * (w_skip[i] as i32x);
            let row = &model.w1_t[w1_mb_base + i * K3_L1_OUT..w1_mb_base + (i + 1) * K3_L1_OUT];
            let mut k = 0;
            while k < K3_L1_OUT {
                l1_acc[k] += zv * (row[k] as i32x);
                k += 1;
            }
        }
        i += 1;
    }

    let mut h1: [u8x; K3_L1_OUT] = [0; K3_L1_OUT];
    o = 0;
    while o < K3_L1_OUT {
        h1[o] = clamp_i32((l1_acc[o] + 32) >> 6, 0, 128) as u8x;
        o += 1;
    }

    // Layer 2 (32 -> 32)
    let mut h2: [u8x; K3_L2_OUT] = [0; K3_L2_OUT];
    let w2_mb_base = mb * K3_L2_OUT * K3_L1_OUT;
    let b2_base = mb * K3_L2_OUT;
    o = 0;
    while o < K3_L2_OUT {
        let row = &model.w2[w2_mb_base + o * K3_L1_OUT..w2_mb_base + (o + 1) * K3_L1_OUT];
        let mut s = model.b2[b2_base + o];
        let mut k = 0;
        while k < K3_L1_OUT {
            s += (h1[k] as i32x) * (row[k] as i32x);
            k += 1;
        }
        h2[o] = clamp_i32((s + 32) >> 6, 0, 128) as u8x;
        o += 1;
    }

    // Layer 3 (32 -> 1) + skip + PSQT
    let w3_row = &model.w3[mb * K3_L2_OUT..(mb + 1) * K3_L2_OUT];
    let mut out = model.b3[mb] + (skip >> 6);
    o = 0;
    while o < K3_L2_OUT {
        out += (h2[o] as i32x) * (w3_row[o] as i32x);
        o += 1;
    }

    let mlp_cp = if out >= 0 {
        (out * 400 + 2048) / 4096
    } else {
        (out * 400 - 2048) / 4096
    };
    (ps - pn) / 2 + mlp_cp
}
