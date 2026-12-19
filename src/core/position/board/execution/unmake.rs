//! Undo: restore the position from the last pushed record.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::{Position, MAX_PLY};
use crate::core::position::board::square as sq;
use crate::core::position::fen as fen;

/// Push the record for the move about to be applied.
pub fn push_undo_record(pos: &mut Position, m: mv::Move) {
    let record = crate::core::position::board::position::UndoRecord {
        key: pos.key,
        castling: pos.castling,
        ep: pos.ep,
        halfmove_clock: pos.halfmove_clock,
        fullmove_number: pos.fullmove_number,
        captured: sq::PIECE_NONE,
        m,
    };
    if pos.undo_len < MAX_PLY {
        pos.undo[pos.undo_len] = record;
        pos.undo_len += 1;
    }
}

/// Undo the move recorded last.
pub fn undo_move(pos: &mut Position) {
    if pos.undo_len == 0 {
        return;
    }
    pos.undo_len -= 1;
    let record = pos.undo[pos.undo_len];
    let m = record.m;

    let enemy = pos.turn;
    let us = sq::color_flip(enemy);
    pos.turn = us;

    let from = mv::move_from(m);
    let to = mv::move_to(m);
    let flag = mv::move_flag(m);

    let moved = fen::lift(pos, to);
    if moved != sq::PIECE_NONE {
        if mv::is_promo(m) {
            let pawn = sq::make_piece(us, sq::PIECE_PAWN);
            fen::place(pos, pawn, from);
        } else {
            fen::place(pos, moved, from);
        }
    }

    if flag == mv::FLAG_EP {
        let victim = if us == sq::COLOR_WHITE { to - 8 } else { to + 8 };
        let captured = record.captured;
        if captured != sq::PIECE_NONE && victim < 64 {
            fen::place(pos, captured, victim);
        }
    } else {
        let captured = record.captured;
        if captured != sq::PIECE_NONE {
            fen::place(pos, captured, to);
        }
    }

    if flag == mv::FLAG_CASTLE_K || flag == mv::FLAG_CASTLE_Q {
        let (rook_from, rook_to) = if to > from { (to + 1, to - 1) } else { (to - 2, to + 1) };
        if rook_from < 64 && rook_to < 64 {
            let rook_piece = fen::lift(pos, rook_to);
            if rook_piece != sq::PIECE_NONE {
                fen::place(pos, rook_piece, rook_from);
            }
        }
    }

    pos.castling = record.castling;
    pos.ep = record.ep;
    pos.halfmove_clock = record.halfmove_clock;
    pos.fullmove_number = record.fullmove_number;
    pos.key = record.key;
}