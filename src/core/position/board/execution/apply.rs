//! Field-level make/unmake helpers used by the execution module.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::position::Position;
use crate::core::types::types::*;

/// Recompute every derived view of the board from `board_of`.
pub fn refresh(pos: &mut Position) {
    pos.by_piece = [0; crate::core::position::board::square::PIECE_COUNT];
    pos.by_color = [0; crate::core::position::board::square::COLOR_COUNT];
    pos.occupied = 0;
    for sq_index in 0..64u32 {
        let piece = pos.piece_at(sq_index);
        if piece == crate::core::position::board::square::PIECE_NONE {
            continue;
        }
        let bit = 1u64 << sq_index;
        pos.by_piece[piece] |= bit;
        pos.by_color[crate::core::position::board::square::piece_color(piece) as usizex] |= bit;
        pos.occupied |= bit;
    }
    pos.key = crate::core::position::fen::key_of(pos);
}