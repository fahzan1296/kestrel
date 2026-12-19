//! Move ordering: cheapest passisable heuristics only.
//!
//! MVV-LVA is enough to recover most of the alpha-beta gain; the iterative
//! killers and history table come with the PVS increment.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::types::types::*;

/// Score a move: captures by victim value, promotions by the gain.
pub fn score_move(pos: &Position, m: mv::Move) -> i32x {
    let flag = mv::move_flag(m);
    if flag == mv::FLAG_EP {
        return 200;
    }
    let to = mv::move_to(m);
    let victim = pos.piece_at(to);
    if mv::is_capture(m) {
        let attacker = pos.piece_at(mv::move_from(m));
        return 1000 + piece_value(victim) - piece_value(attacker) / 16;
    }
    if mv::is_promo(m) {
        return 800 + piece_value(sq::make_piece(pos.turn, mv::promo_kind(m))) / 4;
    }
    0
}

fn piece_value(piece: usizex) -> i32x {
    match sq::piece_kind(piece) {
        sq::PIECE_KNIGHT => 320,
        sq::PIECE_BISHOP => 330,
        sq::PIECE_ROOK => 500,
        sq::PIECE_QUEEN => 900,
        sq::PIECE_KING => 20_000,
        _ => 100,
    }
}

/// Selection sort the list in place, highest score first.
pub fn sort(list: &mut mv::MoveList) {
    let mut i = 0;
    while i + 1 < list.count {
        let mut best = i;
        let mut best_score = list.scores[i];
        let mut j = i + 1;
        while j < list.count {
            if list.scores[j] > best_score {
                best = j;
                best_score = list.scores[j];
            }
            j += 1;
        }
        if best != i {
            list.moves.swap(i, best);
            list.scores.swap(i, best);
        }
        i += 1;
    }
}

/// Fill the score array and sort.
pub fn score_and_sort(pos: &Position, list: &mut mv::MoveList) {
    let mut i = 0;
    while i < list.count {
        list.scores[i] = score_move(pos, list.moves[i]);
        i += 1;
    }
    sort(list);
}