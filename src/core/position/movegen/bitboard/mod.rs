//! Bitboard helper functions used by move generation.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// Pop the least significant bit index from `x` and clear it.
#[inline(always)]
pub fn pop_lsb(x: &mut u64x) -> u32x {
    let b = lsb64(*x);
    *x ^= b;
    ctz64(b)
}

/// Population count of a 64-bit integer (const fn for use in constants).
#[inline(always)]
pub const fn popcount64(x: u64x) -> u32x {
    let mut n = 0;
    let mut v = x;
    while v != 0 {
        v &= v - 1;
        n += 1;
    }
    n
}

/// Index of the least significant set bit.
#[inline(always)]
pub const fn ctz64(x: u64x) -> u32x {
    x.trailing_zeros()
}

/// Mask of the least significant set bit (0 when `x == 0`).
#[inline(always)]
pub const fn lsb64(x: u64x) -> u64x {
    x.isolate_lowest_one()
}