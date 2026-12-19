//! Zobrist keys: a fixed deterministic key for every position-relevant tuple.
//!
//! The arrays are filled at compile time from SplitMix64 seeded per slot, so
//! the keys are identical on every platform and every run — no entropy source
//! and no runtime initialisation cost.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::square as sq;
use crate::core::types::types::*;

const SQ_N: usizex = 64;
const SQ_OCC: usizex = 768;
const SQ_CASTLE: usizex = 16;
const SQ_EP: usizex = 64;
const SQ_SIDE: usizex = 1;
const KEY_COUNT: usizex = SQ_OCC + SQ_CASTLE + SQ_EP + SQ_SIDE;

const fn splitmix64(state: &mut u64x) -> u64x {
    *state = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

const fn build_keys() -> [u64x; KEY_COUNT] {
    let mut s = 0x0123_4567_89AB_CDEF_u64;
    let mut keys = [0u64; KEY_COUNT];
    let mut i = 0;
    while i < KEY_COUNT {
        keys[i] = splitmix64(&mut s);
        i += 1;
    }
    keys
}

/// The key table, materialised once in `.rodata`.
static KEYS: [u64x; KEY_COUNT] = build_keys();

/// Piece-square key for `piece` on `sq`, where `piece` includes the colour.
#[inline(always)]
pub fn piece_key(piece: usizex, sq_index: u32x) -> u64x {
    let _ = sq::PIECE_NONE;
    KEYS[piece * SQ_N + (sq_index & 63) as usizex]
}

/// Key for a castling-rights byte.
#[inline(always)]
pub fn castling_key(rights: u8x) -> u64x {
    KEYS[SQ_OCC + (rights & 15) as usizex]
}

/// Key for an en-passant file, `SQ_NONE` when there is no en-passant file.
#[inline(always)]
pub fn ep_key(ep: u32x) -> u64x {
    if ep >= sq::SQ_NONE {
        0
    } else {
        KEYS[SQ_OCC + SQ_CASTLE + sq::file_of(ep) as usizex]
    }
}

/// Key flipped when the side to move changes.
#[inline(always)]
pub fn turn_key() -> u64x {
    KEYS[KEY_COUNT - 1]
}

/// 64-bit hash for the host (files, cache tags); SplitMix64 of the key.
#[inline(always)]
pub fn mix64(x: u64x) -> u64x {
    let z = x.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB) ^ (z ^ (z >> 31))
}

/// `sq::SQ_NONE` is the only square above the board.
pub const EP_NONE: u32x = sq::SQ_NONE;