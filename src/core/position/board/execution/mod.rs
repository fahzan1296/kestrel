//! Move execution: apply, undo, and check detection.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod apply;
pub mod check;
pub mod make;
pub mod unmake;

use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::types::types::*;

/// Apply a move. Returns the key before the move for undo use.
pub fn do_move(pos: &mut Position, m: mv::Move) -> boolx {
    let key = pos.key;
    make::push_undo(pos, m, key);
    make::make_move(pos, m);
    key != pos.key
}

/// Undo the move recorded last.
pub fn undo_move(pos: &mut Position) {
    unmake::undo_move(pos);
}

/// Number of undo records currently stacked.
pub fn ply(pos: &Position) -> usizex {
    pos.undo_len
}