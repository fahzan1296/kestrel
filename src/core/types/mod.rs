//! Core types: fixed-width integers, intrinsics, and runtime items.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod intrinsics;
#[cfg(not(feature = "host"))]
pub mod lang;
#[allow(clippy::module_inception)]
pub mod types;

pub use intrinsics::*;
pub use types::*;

/// Number of squares on a chess board.
pub const SQ_COUNT: u32x = 64;

/// Board file of a square, 0..8 (`a`..`h`).
#[inline(always)]
pub fn file_of(sq: u32x) -> u32x {
    sq & 7
}

/// Board rank of a square, 0..8 (`1`..`8`).
#[inline(always)]
pub fn rank_of(sq: u32x) -> u32x {
    sq >> 3
}

/// Square index from file and rank; no bounds check.
#[inline(always)]
pub fn square_of(file: u32x, rank: u32x) -> u32x {
    (rank << 3) | file
}

/// True when a square index is on the board.
#[inline(always)]
pub fn is_valid_square(sq: u32x) -> boolx {
    sq < SQ_COUNT
}