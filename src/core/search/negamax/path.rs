//! Repetition tracking for the search path.
//!
//! The path keeps the Zobrist keys visited since the last irreversible move.
//! A key seen twice inside that window is a repetition and scores as a draw.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// Maximum plies the search descends before evaluating statically.
pub const PLY_MAX: u32x = 128;

/// Keys of the positions on the current search path.
pub struct Path {
    /// Position keys, oldest first.
    keys: [u64x; PLY_MAX as usizex],
    /// Number of live keys.
    len: usizex,
    /// First key that may repeat; everything before it is irreversible.
    window_start: usizex,
}

impl Path {
    /// Empty path.
    pub fn new() -> Self {
        Self {
            keys: [0; PLY_MAX as usizex],
            len: 0,
            window_start: 0,
        }
    }

    /// Record a visited position.
    pub fn push(&mut self, key: u64x, irreversible: boolx) {
        if irreversible {
            self.window_start = self.len;
        }
        if self.len < PLY_MAX as usizex {
            self.keys[self.len] = key;
            self.len += 1;
        }
    }

    /// Forget the newest position.
    pub fn pop(&mut self) {
        if self.len > 0 {
            self.len -= 1;
        }
    }

    /// True when `key` already occurred inside the current repetition window.
    pub fn repeats(&self, key: u64x) -> boolx {
        let mut i = self.window_start;
        while i < self.len {
            if self.keys[i] == key {
                return TRUE;
            }
            i += 1;
        }
        FALSE
    }
}

impl Default for Path {
    fn default() -> Self {
        Self::new()
    }
}
