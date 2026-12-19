//! Search limits and result reporting.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::move_::FLAG_NONE;
use crate::core::types::types::*;

/// Nodes between two polls of the host stop callback.
///
/// The core cannot read a clock, so it relies on the host's `stop` callback
/// and polls it every `NODE_STOP_INTERVAL` nodes instead of every node.
pub const NODE_STOP_INTERVAL: u64x = 1024;

/// Stopping conditions for a search.
pub struct SearchLimits {
    /// Maximum search depth (0 = unlimited).
    pub depth_max: u32x,
    /// Maximum nodes to search (0 = unlimited).
    pub nodes_max: u64x,
    /// Total time budget in milliseconds (0 = unlimited).
    pub time_ms: u64x,
    /// Time budget for a single move in milliseconds (0 = unlimited).
    pub move_time_ms: u64x,
    /// When true, search runs until explicitly stopped.
    pub infinite: boolx,
}

impl SearchLimits {
    /// No limit set: the caller stops the search itself.
    pub const fn new() -> Self {
        Self {
            depth_max: 0,
            nodes_max: 0,
            time_ms: 0,
            move_time_ms: 0,
            infinite: FALSE,
        }
    }
}

impl Default for SearchLimits {
    fn default() -> Self {
        Self::new()
    }
}

/// Counters collected while the search runs.
pub struct SearchStats {
    /// Total nodes visited, including quiescence nodes.
    pub nodes: u64x,
}

impl SearchStats {
    /// Zeroed counters.
    pub const fn new() -> Self {
        Self { nodes: 0 }
    }
}

impl Default for SearchStats {
    fn default() -> Self {
        Self::new()
    }
}

/// What the search chose and how it got there.
pub struct SearchResult {
    /// Best move found (FLAG_NONE = none).
    pub best_move: u16x,
    /// Score in centipawns from side-to-move perspective.
    pub score: i32x,
    /// Depth reached in plies.
    pub depth: u32x,
    /// Total nodes searched.
    pub nodes: u64x,
    /// Elapsed time in milliseconds.
    pub elapsed_ms: u64x,
    /// Principal variation line.
    pub pv: [u16x; 128],
    /// Number of moves in `pv`.
    pub pv_len: usizex,
}

impl SearchResult {
    /// No move found yet.
    pub const fn new() -> Self {
        Self {
            best_move: FLAG_NONE,
            score: 0,
            depth: 0,
            nodes: 0,
            elapsed_ms: 0,
            pv: [0; 128],
            pv_len: 0,
        }
    }

    /// Nodes per second; 0 when no time has elapsed.
    pub fn nps(&self) -> u64x {
        if self.elapsed_ms == 0 {
            0
        } else {
            (self.nodes * 1000).checked_div(self.elapsed_ms).unwrap_or_default()
        }
    }
}

impl Default for SearchResult {
    fn default() -> Self {
        Self::new()
    }
}
