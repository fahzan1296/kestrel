//! Board masks: files, ranks, and their bit arithmetic.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// File A mask.
pub const FILE_A: u64x = 0x0101_0101_0101_0101;
/// File B mask.
pub const FILE_B: u64x = FILE_A << 1;
/// File C mask.
pub const FILE_C: u64x = FILE_A << 2;
/// File D mask.
pub const FILE_D: u64x = FILE_A << 3;
/// File E mask.
pub const FILE_E: u64x = FILE_A << 4;
/// File F mask.
pub const FILE_F: u64x = FILE_A << 5;
/// File G mask.
pub const FILE_G: u64x = FILE_A << 6;
/// File H mask.
pub const FILE_H: u64x = FILE_A << 7;
/// Rank 1 mask.
pub const RANK_1: u64x = 0x0000_0000_0000_00FF;
/// Rank 2 mask.
pub const RANK_2: u64x = RANK_1 << 8;
/// Rank 3 mask.
pub const RANK_3: u64x = RANK_1 << 16;
/// Rank 4 mask.
pub const RANK_4: u64x = RANK_1 << 24;
/// Rank 5 mask.
pub const RANK_5: u64x = RANK_1 << 32;
/// Rank 6 mask.
pub const RANK_6: u64x = RANK_1 << 40;
/// Rank 7 mask.
pub const RANK_7: u64x = RANK_1 << 48;
/// Rank 8 mask.
pub const RANK_8: u64x = RANK_1 << 56;
/// Mask of `file` (0..7).
#[inline(always)]
pub fn file_mask(file: u32x) -> u64x {
    FILE_A << (file & 7)
}

/// Mask of `rank` (0..7).
#[inline(always)]
pub fn rank_mask(rank: u32x) -> u64x {
    RANK_1 << ((rank & 7) * 8)
}

/// Mask of everything except `file`.
#[inline(always)]
pub fn not_file(file: u32x) -> u64x {
    !file_mask(file)
}

/// Squares strictly between two squares on the same rank or file.
#[inline(always)]
pub fn between(a: u32x, b: u32x) -> u64x {
    let ka = 1u64 << (a & 63);
    let kb = 1u64 << (b & 63);
    let (lo, hi) = if ka < kb { (ka, kb) } else { (kb, ka) };
    (hi - lo) & !ka & !kb & full_board()
}

/// The whole board.
pub const fn full_board() -> u64x {
    0xFFFF_FFFF_FFFF_FFFF
}

/// Light or dark squares: `bit & 1` selects the colour.
#[inline(always)]
pub fn square_color(sq_index: u32x) -> u64x {
    1u64 << (sq_index & 63)
}