//! Move execution: board update without the undo record.
//!
//! Every field the move changes is written here; `unmake` restores the whole
//! position from the pushed record.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::{Position, UndoRecord};
use crate::core::position::board::square as sq;
use crate::core::position::movegen::zobrist as zb;
use crate::core::position::fen as fen;
use crate::core::types::types::*;

/// Push an undo record for the position as it stands right now.
pub fn push_undo(pos: &mut Position, m: mv::Move, key: u64x) {
    let captured = if mv::move_flag(m) == mv::FLAG_EP {
        let victim = if pos.turn == sq::COLOR_WHITE { mv::move_to(m) - 8 } else { mv::move_to(m) + 8 };
        if victim < 64 { pos.piece_at(victim) } else { sq::PIECE_NONE }
    } else {
        pos.piece_at(mv::move_to(m))
    };
    if pos.undo_len < crate::core::position::board::position::MAX_PLY {
        let record = UndoRecord {
            key,
            castling: pos.castling,
            ep: pos.ep,
            halfmove_clock: pos.halfmove_clock,
            fullmove_number: pos.fullmove_number,
            captured,
            m,
        };
        pos.undo[pos.undo_len] = record;
        pos.undo_len += 1;
    }
}

/// Apply a move to the board, updating the key and the clocks.
pub fn make_move(pos: &mut Position, m: mv::Move) {
    let us = pos.turn;
    let from = mv::move_from(m);
    let to = mv::move_to(m);
    let flag = mv::move_flag(m);

    let piece = fen::lift(pos, from);
    if piece == sq::PIECE_NONE {
        return;
    }
    pos.key ^= zb::piece_key(piece, from);

    let kind = sq::piece_kind(piece);
    let enemy = sq::color_flip(us);
    let mut captured = sq::PIECE_NONE;
    if flag == mv::FLAG_EP {
        let victim = if us == sq::COLOR_WHITE { to - 8 } else { to + 8 };
        if victim < 64 {
            captured = fen::lift(pos, victim);
            if captured != sq::PIECE_NONE {
                pos.key ^= zb::piece_key(captured, victim);
            }
        }
    } else {
        captured = fen::lift(pos, to);
        if captured != sq::PIECE_NONE {
            pos.key ^= zb::piece_key(captured, to);
        }
    }

    if mv::is_promo(m) {
        let promoted = sq::make_piece(us, mv::promo_kind(m));
        fen::place(pos, promoted, to);
        pos.key ^= zb::piece_key(promoted, to);
    } else {
        fen::place(pos, piece, to);
        pos.key ^= zb::piece_key(piece, to);
    }

    if flag == mv::FLAG_CASTLE_K || flag == mv::FLAG_CASTLE_Q {
        let (rook_from, rook_to) = if to > from {
            (to + 1, to - 1)
        } else {
            (to - 2, to + 1)
        };
        if rook_from < 64 && rook_to < 64 {
            let rook = fen::lift(pos, rook_from);
            if rook != sq::PIECE_NONE {
                pos.key ^= zb::piece_key(rook, rook_from);
                fen::place(pos, rook, rook_to);
                pos.key ^= zb::piece_key(rook, rook_to);
            }
        }
    }

    let mut rights = pos.castling;
    if kind == sq::PIECE_KING {
        rights &= if us == sq::COLOR_WHITE { !(sq::CASTLE_WK | sq::CASTLE_WQ) } else { !(sq::CASTLE_BK | sq::CASTLE_BQ) };
    }
    if from == 0 || to == 0 {
        rights &= !sq::CASTLE_WQ;
    }
    if from == 7 || to == 7 {
        rights &= !sq::CASTLE_WK;
    }
    if from == 56 || to == 56 {
        rights &= !sq::CASTLE_BQ;
    }
    if from == 63 || to == 63 {
        rights &= !sq::CASTLE_BK;
    }
    if rights != pos.castling {
        pos.key ^= zb::castling_key(pos.castling) ^ zb::castling_key(rights);
        pos.castling = rights;
    }

    pos.key ^= zb::ep_key(pos.ep);
    pos.ep = if flag == mv::FLAG_DOUBLE {
        (from + to) / 2
    } else {
        sq::SQ_NONE
    };
    pos.key ^= zb::ep_key(pos.ep);

    pos.key ^= zb::turn_key();
    pos.turn = enemy;

    if kind == sq::PIECE_PAWN || captured != sq::PIECE_NONE {
        pos.halfmove_clock = 0;
    } else {
        pos.halfmove_clock += 1;
    }
    if us == sq::COLOR_BLACK {
        pos.fullmove_number += 1;
    }
}