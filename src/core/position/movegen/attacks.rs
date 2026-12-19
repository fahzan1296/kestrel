//! Attack tables for the leapers, plus slider attacks computed on demand.
//!
//! Knight and king masks are built at compile time. Bishop, rook and queen
//! attacks currently use the classic ray-walk; the magic-bitboard path is a
//! drop-in replacement for the same entry points.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::square as sq;
use crate::core::types::types::*;

/// Knight move offsets (rank × 8 + file).
pub const KNIGHT_OFFSETS: [i32x; 8] = [17, 15, 10, 6, -6, -10, -15, -17];
/// Bishop direction steps (rank × 8 + file).
pub const BISHOP_DIRS: [i32x; 4] = [9, 7, -7, -9];
/// Rook direction steps (rank × 8 + file).
pub const ROOK_DIRS: [i32x; 4] = [8, 1, -1, -8];

const fn step_mask(sq_index: u32x, steps: [i32x; 8]) -> u64x {
    let mut acc = 0u64;
    let mut i = 0;
    while i < 8 {
        let target = (sq_index as i32x).wrapping_add(steps[i]);
        if target >= 0 && target < 64 {
            let df = ((target & 7) as i32x) - ((sq_index & 7) as i32x);
            let dr = (target >> 3) - ((sq_index as i32x) >> 3);
            if df >= -1 && df <= 1 && dr >= -1 && dr <= 1 {
                acc |= 1u64 << target as u32x;
            }
        }
        i += 1;
    }
    acc
}

const fn knight_mask(sq_index: u32x) -> u64x {
    let mut acc = 0u64;
    let mut i = 0;
    while i < 8 {
        let target = (sq_index as i32x).wrapping_add(KNIGHT_OFFSETS[i]);
        if target >= 0 && target < 64 {
            let df = ((target & 7) as i32x) - ((sq_index & 7) as i32x);
            let dr = (target >> 3) - ((sq_index as i32x) >> 3);
            let adf = if df < 0 { -df } else { df };
            let adr = if dr < 0 { -dr } else { dr };
            if (adf == 1 && adr == 2) || (adf == 2 && adr == 1) {
                acc |= 1u64 << target as u32x;
            }
        }
        i += 1;
    }
    acc
}

const fn build_knight() -> [u64x; 64] {
    let mut arr = [0u64; 64];
    let mut i = 0;
    while i < 64 {
        arr[i] = knight_mask(i as u32x);
        i += 1;
    }
    arr
}

const fn king_mask(sq_index: u32x) -> u64x {
    step_mask(sq_index, [
        8, 9, 1, -7,
        -8, -9, -1, 7,
    ])
}

const fn build_king() -> [u64x; 64] {
    let mut arr = [0u64; 64];
    let mut i = 0;
    while i < 64 {
        arr[i] = king_mask(i as u32x);
        i += 1;
    }
    arr
}

static KNIGHT_ATTACKS: [u64x; 64] = build_knight();
static KING_ATTACKS: [u64x; 64] = build_king();

#[inline(always)]
/// Precomputed knight attacks for a square.
pub fn knight_attacks(sq_index: u32x) -> u64x {
    KNIGHT_ATTACKS[(sq_index & 63) as usizex]
}

#[inline(always)]
/// Precomputed king attacks for a square.
pub fn king_attacks(sq_index: u32x) -> u64x {
    KING_ATTACKS[(sq_index & 63) as usizex]
}

/// Squares from which pawns of `color` attack `target_sq`.
#[inline(always)]
pub fn pawn_attacks(target_sq: u32x, color: u8x) -> u64x {
    if color == sq::COLOR_WHITE {
        let rank = target_sq >> 3;
        if rank == 7 {
            return 0;
        }
        let mut attacks = 0u64;
        let file = target_sq & 7;
        if file > 0 {
            attacks |= 1u64 << (target_sq + 7);
        }
        if file < 7 {
            attacks |= 1u64 << (target_sq + 9);
        }
        attacks
    } else {
        let rank = target_sq >> 3;
        if rank == 0 {
            return 0;
        }
        let mut attacks = 0u64;
        let file = target_sq & 7;
        if file > 0 {
            attacks |= 1u64 << (target_sq - 9);
        }
        if file < 7 {
            attacks |= 1u64 << (target_sq - 7);
        }
        attacks
    }
}

/// Convert a direction step to (file_delta, rank_delta).
#[inline(always)]
const fn direction_delta(dir: i32x) -> (i32x, i32x) {
    match dir {
        8 => (0, 1),
        -8 => (0, -1),
        1 => (1, 0),
        -1 => (-1, 0),
        9 => (1, 1),
        7 => (-1, 1),
        -7 => (1, -1),
        -9 => (-1, -1),
        _ => (0, 0),
    }
}

/// Squares on the ray from `sq_index`, excluding the origin.
#[inline(always)]
pub fn ray(sq_index: u32x, dir: i32x) -> u64x {
    let (df, dr) = direction_delta(dir);
    let mut acc = 0u64;
    let mut f = (sq_index & 7) as i32x;
    let mut r = (sq_index >> 3) as i32x;
    loop {
        f += df;
        r += dr;
        if !(0..=7).contains(&f) || !(0..=7).contains(&r) {
            break;
        }
        acc |= 1u64 << ((r * 8 + f) as u32x);
    }
    acc
}

/// Diagonal slides from `sq_index`, stopping at the first blocker per ray.
#[inline(always)]
pub fn bishop_attacks(sq_index: u32x, occupied: u64x) -> u64x {
    slide(sq_index, occupied, BISHOP_DIRS)
}

/// Orthogonal slides from `sq_index`, stopping at the first blocker per ray.
#[inline(always)]
pub fn rook_attacks(sq_index: u32x, occupied: u64x) -> u64x {
    slide(sq_index, occupied, ROOK_DIRS)
}

/// Bishop or rook slides, selected by `king` (false = bishop).
#[inline(always)]
pub fn queen_attacks(sq_index: u32x, occupied: u64x) -> u64x {
    bishop_attacks(sq_index, occupied) | rook_attacks(sq_index, occupied)
}

fn slide(sq_index: u32x, occupied: u64x, dirs: [i32x; 4]) -> u64x {
    let mut acc = 0u64;
    let mut i = 0;
    while i < 4 {
        let (df, dr) = direction_delta(dirs[i]);
        let mut f = (sq_index & 7) as i32x;
        let mut r = (sq_index >> 3) as i32x;
        loop {
            f += df;
            r += dr;
            if !(0..=7).contains(&f) || !(0..=7).contains(&r) {
                break;
            }
            let bit = 1u64 << ((r * 8 + f) as u32x);
            acc |= bit;
            if occupied & bit != 0 {
                break;
            }
        }
        i += 1;
    }
    acc
}