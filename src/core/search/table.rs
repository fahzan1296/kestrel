//! Transposition table: a fixed array of bounded-depth entries.
//!
//! Every entry carries a bound flag so a probe can tell an exact score from
//! a lower or upper bound. Replacement prefers the current generation and the
//! deeper entry; the table never grows and never allocates.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// Number of buckets in the transposition table (power of two).
pub const TT_BUCKETS: usizex = 4096;
/// Empty generation marker.
pub const TT_EMPTY: u32x = 0;
/// The stored score is the exact value of the position.
pub const FLAG_EXACT: u8x = 0;
/// The stored score is a lower bound: the position is worth at least this much.
pub const FLAG_LOWER: u8x = 1;
/// The stored score is an upper bound: the position is worth at most this much.
pub const FLAG_UPPER: u8x = 2;

/// One table slot.
#[derive(Clone, Copy)]
pub struct Entry {
    /// Position key (Zobrist hash).
    pub key: u64x,
    /// Score in centipawns.
    pub score: i32x,
    /// Depth of the entry in plies.
    pub depth: u16x,
    /// Bound flag: exact, lower bound, or upper bound.
    pub flag: u8x,
    /// Best move found.
    pub best_move: u16x,
    /// Generation this entry belongs to.
    pub generation: u32x,
}

/// A fixed-size, never-growing transposition table.
pub struct Table {
    /// Array of table entries.
    pub entries: [Entry; TT_BUCKETS],
    /// Current generation (bumped to age out old entries).
    pub generation: u32x,
}

impl Table {
    /// Empty table.
    pub const fn new() -> Self {
        Self {
            entries: [Entry {
                key: 0,
                score: 0,
                depth: 0,
                flag: FLAG_EXACT,
                best_move: 0,
                generation: TT_EMPTY,
            }; TT_BUCKETS],
            generation: TT_EMPTY,
        }
    }

    /// Bump the generation so old entries are replaced first.
    pub fn next_generation(&mut self) {
        self.generation = self.generation.wrapping_add(1);
    }

    /// Slot index for a key.
    #[inline(always)]
    pub fn index_of(key: u64x) -> usizex {
        (key as usizex) & (TT_BUCKETS - 1)
    }

    /// Probe a slot; the key must match exactly.
    #[inline(always)]
    pub fn probe(&self, key: u64x) -> Option<Entry> {
        let slot = &self.entries[Table::index_of(key)];
        if slot.key == key {
            Option::Some(*slot)
        } else {
            Option::None
        }
    }

    /// Store a slot, replacing a weaker entry.
    pub fn store(&mut self, key: u64x, score: i32x, depth: u16x, flag: u8x, best_move: u16x) {
        let slot = &mut self.entries[Table::index_of(key)];
        let replace = slot.key != key
            || slot.generation != self.generation
            || depth >= slot.depth;
        if replace {
            slot.key = key;
            slot.score = score;
            slot.depth = depth;
            slot.flag = flag;
            slot.best_move = best_move;
            slot.generation = self.generation;
        }
    }

    /// Clear every slot at once.
    pub fn clear(&mut self) {
        let mut i = 0;
        while i < TT_BUCKETS {
            self.entries[i].key = 0;
            self.entries[i].depth = 0;
            self.entries[i].flag = FLAG_EXACT;
            self.entries[i].best_move = 0;
            self.entries[i].generation = TT_EMPTY;
            i += 1;
        }
        self.generation = TT_EMPTY;
    }
}

impl Default for Table {
    fn default() -> Self {
        Self::new()
    }
}
