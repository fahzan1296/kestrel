//! Fixed-width integer aliases and constants used by the engine.
//!
//! The core never allocates and never takes a pointer to a heap block, so the
//! whole engine speaks in these plain integers.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

/// Unsigned 8-bit integer.
pub type u8x = u8;
/// Signed 8-bit integer.
pub type i8x = i8;
/// Unsigned 16-bit integer.
pub type u16x = u16;
/// Signed 16-bit integer.
pub type i16x = i16;
/// Unsigned 32-bit integer.
pub type u32x = u32;
/// Signed 32-bit integer.
pub type i32x = i32;
/// Unsigned 64-bit integer.
pub type u64x = u64;
/// Signed 64-bit integer.
pub type i64x = i64;
/// Pointer-sized unsigned integer.
pub type usizex = usize;
/// Pointer-sized signed integer.
pub type isizex = isize;
/// Boolean.
pub type boolx = bool;

/// Boolean true value.
pub const TRUE: boolx = true;
/// Boolean false value.
pub const FALSE: boolx = false;

/// Null pointer constant. `0 as *mut ()` is the canonical no_std spelling;
/// `ptr::null_mut()` is not available without a `core::` path.
#[allow(clippy::zero_ptr)]
pub const NULL: *mut () = 0 as *mut ();

/// Value of a score that is still unknown (search upper/lower bound, unset).
pub const SCORE_NONE: i32x = 100_000;

/// Infinite score for aspiration windows (still an integer, not a float).
pub const SCORE_INF: i32x = 30_000;

/// Score of a mate found in `n` plies.
#[inline(always)]
pub fn mate_in(plies: i32x) -> i32x {
    SCORE_INF - plies
}