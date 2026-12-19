//! Bit-twiddling, branch, and memory helpers.
//!
//! Every function is `#[inline(always)]` so the compiler emits the platform
//! instruction (CTZ, CLZ, CNT) instead of a call.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use super::types::*;

#[inline(always)]
/// Branch hint: condition is likely true.
pub fn likely(cond: boolx) -> boolx {
    cond
}

#[inline(always)]
/// Branch hint: condition is likely false.
pub fn unlikely(cond: boolx) -> boolx {
    cond
}

#[inline(always)]
/// Optimizer hint: condition is assumed true; UB if false.
pub fn assume(cond: boolx) {
    if !cond {
        crate::core::types::intrinsics::unreachable();
    }
}
/// Copy `count` bytes from `src` to `dst` (non-overlapping).
///
/// # Safety
///
/// `src` and `dst` must be valid for reads/writes of `count` bytes and must
/// not overlap.
pub unsafe fn copy_nonoverlapping_bytes(src: *const u8x, dst: *mut u8x, count: usizex) {
    unsafe {
        let mut i = 0;
        while i < count {
            *dst.add(i) = *src.add(i);
            i += 1;
        }
    }
}

#[inline(always)]
/// Fill `count` bytes at `dst` with `val`.
///
/// # Safety
///
/// `dst` must be valid for writes of `count` bytes.
pub unsafe fn write_bytes(dst: *mut u8x, val: u8x, count: usizex) {
    unsafe {
        let mut i = 0;
        while i < count {
            *dst.add(i) = val;
            i += 1;
        }
    }
}

/// Index of the least significant set bit.
#[inline(always)]
pub fn ctz64(x: u64x) -> u32x {
    x.trailing_zeros()
}

/// Index of the most significant set bit.
#[inline(always)]
pub fn clz64(x: u64x) -> u32x {
    x.leading_zeros()
}

/// Number of set bits.
#[inline(always)]
pub fn popcount64(x: u64x) -> u32x {
    x.count_ones()
}

/// Mask of the least significant set bit (0 when `x == 0`).
#[inline(always)]
pub fn lsb64(x: u64x) -> u64x {
    x.isolate_lowest_one()
}

/// Mask of the most significant set bit; `x` must not be zero.
#[inline(always)]
pub fn msb64(x: u64x) -> u64x {
    debug_assert!(x != 0);
    1u64 << (63 - clz64(x))
}

/// Index of the least significant set bit, clearing it from `x`.
#[inline(always)]
pub fn pop_lsb(x: &mut u64x) -> u32x {
    let b = lsb64(*x);
    *x ^= b;
    ctz64(b)
}
/// Unreachable marker for `assume(false)` paths.
#[inline(always)]
pub fn unreachable() -> ! {
    panic!("unreachable");
}