//! Move generation.
//!
//! Currently only the pseudo-legal pawn and king moves plus castling are
//! produced; the full piece move set is the next increment.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::execution::check;
use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::position::movegen::attacks as at;
use crate::core::position::movegen::bi;
use crate::core::position::movegen::masks as mk;
use crate::core::types::types::*;

/// Append every legal move of the side to move.
pub fn generate_legal(pos: &Position, list: &mut mv::MoveList) {
    list.count = 0;
    generate_pseudo(pos, list);
    let mut scratch = Position::new();
    let mut i = 0;
    let mut kept = 0;
    while i < list.count {
        let m = list.moves[i];
        i += 1;
        if legal_move_with(pos, m, &mut scratch) {
            list.moves[kept] = m;
            kept += 1;
        }
    }
    list.count = kept;
}

/// Append pseudo-legal moves without checking king safety.
pub fn generate_pseudo(pos: &Position, list: &mut mv::MoveList) {
    let us = pos.turn;
    let them = sq::color_flip(us);
    let own = pos.by_color[us as usizex];
    let occ = pos.occupied;
    let enemy_bb = pos.by_color[them as usizex];

    // King moves (non-castling)
    let king_sq = pos.king_square(us);
    let mut targets = at::king_attacks(king_sq) & !own;
    while targets != 0 {
        let to = bi::pop_lsb(&mut targets);
        let flag = if pos.piece_at(to) != sq::PIECE_NONE {
            mv::FLAG_CAPTURE
        } else {
            mv::FLAG_QUIET
        };
        list.push(mv::make_move(king_sq, to, flag));
    }

    // Pawn moves
    let pawn_bb = pos.by_piece[sq::make_piece(us, sq::PIECE_PAWN)];
    let shift = if us == sq::COLOR_WHITE { 8 } else { -8 };
    let start_rank = if us == sq::COLOR_WHITE { mk::RANK_2 } else { mk::RANK_7 };
    let promo_rank = if us == sq::COLOR_WHITE { mk::RANK_8 } else { mk::RANK_1 };
    let mut rest = pawn_bb;
    while rest != 0 {
        let from = bi::pop_lsb(&mut rest);
        // Single push
        let one = shift_square(from, shift);
        if one < 64 && pos.piece_at(one) == sq::PIECE_NONE {
            if (1u64 << one) & promo_rank != 0 {
                list.push(mv::make_move(from, one, mv::FLAG_PROMO_N));
                list.push(mv::make_move(from, one, mv::FLAG_PROMO_B));
                list.push(mv::make_move(from, one, mv::FLAG_PROMO_R));
                list.push(mv::make_move(from, one, mv::FLAG_PROMO_Q));
            } else {
                list.push(mv::make_move(from, one, mv::FLAG_QUIET));
                // Double push
                let two = shift_square(from, shift * 2);
                if (pawn_bb & (1u64 << from) & start_rank) != 0 && two < 64 && pos.piece_at(two) == sq::PIECE_NONE {
                    list.push(mv::make_move(from, two, mv::FLAG_DOUBLE));
                }
            }
        }
        // Captures
        let mut caps = at::pawn_attacks(from, us) & enemy_bb;
        while caps != 0 {
            let to = bi::pop_lsb(&mut caps);
            if (1u64 << to) & promo_rank != 0 {
                list.push(mv::make_move(from, to, mv::FLAG_PROMO_N_CAPTURE));
                list.push(mv::make_move(from, to, mv::FLAG_PROMO_B_CAPTURE));
                list.push(mv::make_move(from, to, mv::FLAG_PROMO_R_CAPTURE));
                list.push(mv::make_move(from, to, mv::FLAG_PROMO_Q_CAPTURE));
            } else {
                list.push(mv::make_move(from, to, mv::FLAG_CAPTURE));
            }
        }
        // En passant
        if pos.ep < sq::SQ_NONE {
            let ep_bb = 1u64 << pos.ep;
            if at::pawn_attacks(from, us) & ep_bb != 0 {
                let expected_rank = if us == sq::COLOR_WHITE { 5 } else { 2 };
                let victim = if us == sq::COLOR_WHITE { pos.ep - 8 } else { pos.ep + 8 };
                let victim_ok = ((1u64 << victim) & pos.by_color[them as usizex]) != 0
                    && pos.piece_at(victim) == sq::make_piece(them, sq::PIECE_PAWN);
                let target_ok = (1u64 << pos.ep) & pos.occupied == 0;
                let rank_ok = sq::rank_of(pos.ep) == expected_rank;
                if target_ok && rank_ok && victim_ok {
                    list.push(mv::make_move(from, pos.ep, mv::FLAG_EP));
                }
            }
        }
    }

    // Knight moves
    let knight_bb = pos.by_piece[sq::make_piece(us, sq::PIECE_KNIGHT)];
    rest = knight_bb;
    while rest != 0 {
        let from = bi::pop_lsb(&mut rest);
        let mut targets = at::knight_attacks(from) & !own;
        while targets != 0 {
            let to = bi::pop_lsb(&mut targets);
            let flag = if pos.piece_at(to) != sq::PIECE_NONE {
                mv::FLAG_CAPTURE
            } else {
                mv::FLAG_QUIET
            };
            list.push(mv::make_move(from, to, flag));
        }
    }

    // Bishop moves
    let bishop_bb = pos.by_piece[sq::make_piece(us, sq::PIECE_BISHOP)];
    rest = bishop_bb;
    while rest != 0 {
        let from = bi::pop_lsb(&mut rest);
        let mut targets = at::bishop_attacks(from, occ) & !own;
        while targets != 0 {
            let to = bi::pop_lsb(&mut targets);
            let flag = if pos.piece_at(to) != sq::PIECE_NONE {
                mv::FLAG_CAPTURE
            } else {
                mv::FLAG_QUIET
            };
            list.push(mv::make_move(from, to, flag));
        }
    }

    // Rook moves
    let rook_bb = pos.by_piece[sq::make_piece(us, sq::PIECE_ROOK)];
    rest = rook_bb;
    while rest != 0 {
        let from = bi::pop_lsb(&mut rest);
        let mut targets = at::rook_attacks(from, occ) & !own;
        while targets != 0 {
            let to = bi::pop_lsb(&mut targets);
            let flag = if pos.piece_at(to) != sq::PIECE_NONE {
                mv::FLAG_CAPTURE
            } else {
                mv::FLAG_QUIET
            };
            list.push(mv::make_move(from, to, flag));
        }
    }

    // Queen moves
    let queen_bb = pos.by_piece[sq::make_piece(us, sq::PIECE_QUEEN)];
    rest = queen_bb;
    while rest != 0 {
        let from = bi::pop_lsb(&mut rest);
        let mut targets = at::queen_attacks(from, occ) & !own;
        while targets != 0 {
            let to = bi::pop_lsb(&mut targets);
            let flag = if pos.piece_at(to) != sq::PIECE_NONE {
                mv::FLAG_CAPTURE
            } else {
                mv::FLAG_QUIET
            };
            list.push(mv::make_move(from, to, flag));
        }
    }

    // Castling
    generate_castling(pos, us, list);
}


fn shift_square(sq_index: u32x, delta: i32x) -> u32x {
    let target = sq_index as i32x + delta;
    if !(0..=63).contains(&target) {
        64
    } else {
        let from_file = (sq_index & 7) as i32x;
        let to_file = (target & 7) as i32x;
        if (from_file - to_file).abs() > 1 {
            64
        } else {
            target as u32x
        }
    }
}
/// Castling move generation with full legality checks.
fn generate_castling(
    pos: &Position,
    us: u8x,
    list: &mut mv::MoveList,
) {
    let rights = pos.castling;
    let king_attacked = |sq: u32x| check::is_attacked_by(pos, sq, sq::color_flip(us));

    if us == sq::COLOR_WHITE {
        // White king-side castling
        if rights & sq::CASTLE_WK != 0 {
            let path = (1u64 << sq::SQ_F1) | (1u64 << sq::SQ_G1);
            if path & pos.occupied == 0 && !king_attacked(sq::SQ_E1) && !king_attacked(sq::SQ_F1) && !king_attacked(sq::SQ_G1) {
                list.push(mv::make_move(sq::SQ_E1, sq::SQ_G1, mv::FLAG_CASTLE_K));
            }
        }
        // White queen-side castling
        if rights & sq::CASTLE_WQ != 0 {
            let path = (1u64 << sq::SQ_D1) | (1u64 << sq::SQ_C1) | (1u64 << sq::SQ_B1);
            if path & pos.occupied == 0 && !king_attacked(sq::SQ_E1) && !king_attacked(sq::SQ_D1) && !king_attacked(sq::SQ_C1) {
                list.push(mv::make_move(sq::SQ_E1, sq::SQ_C1, mv::FLAG_CASTLE_Q));
            }
        }
    } else {
        // Black king-side castling
        if rights & sq::CASTLE_BK != 0 {
            let path = (1u64 << sq::SQ_F8) | (1u64 << sq::SQ_G8);
            if path & pos.occupied == 0 && !king_attacked(sq::SQ_E8) && !king_attacked(sq::SQ_F8) && !king_attacked(sq::SQ_G8) {
                list.push(mv::make_move(sq::SQ_E8, sq::SQ_G8, mv::FLAG_CASTLE_K));
            }
        }
        // Black queen-side castling
        if rights & sq::CASTLE_BQ != 0 {
            let path = (1u64 << sq::SQ_D8) | (1u64 << sq::SQ_C8) | (1u64 << sq::SQ_B8);
            if path & pos.occupied == 0 && !king_attacked(sq::SQ_E8) && !king_attacked(sq::SQ_D8) && !king_attacked(sq::SQ_C8) {
                list.push(mv::make_move(sq::SQ_E8, sq::SQ_C8, mv::FLAG_CASTLE_Q));
            }
        }
    }
}

/// True when `m` leaves the mover's king unattacked.
fn legal_move_with(pos: &Position, m: mv::Move, next: &mut Position) -> boolx {
    copy_position(pos, next);
    crate::core::position::board::execution::make::make_move(next, m);
    let king = next.king_square(pos.turn);
    !crate::core::position::board::execution::check::is_attacked_by(next, king, next.turn)
}

fn copy_position(src: &Position, dst: &mut Position) {
    dst.by_piece = src.by_piece;
    dst.by_color = src.by_color;
    dst.occupied = src.occupied;
    dst.board_of = src.board_of;
    dst.turn = src.turn;
    dst.castling = src.castling;
    dst.ep = src.ep;
    dst.halfmove_clock = src.halfmove_clock;
    dst.fullmove_number = src.fullmove_number;
    dst.key = src.key;
    dst.undo_len = 0;
    dst.repetition_start = 0;
}
/// Perft (performance test) - count nodes at given depth.
pub fn perft(pos: &mut Position, depth: u8) -> u64x {
    if depth == 0 {
        return 1;
    }

    let mut list = mv::MoveList::new();
    generate_legal(pos, &mut list);

    if depth == 1 {
        return list.count as u64x;
    }

    let mut nodes = 0u64;
    for &m in list.moves.iter().take(list.count) {
        crate::core::position::board::execution::do_move(pos, m);
        nodes += perft(pos, depth - 1);
        crate::core::position::board::execution::undo_move(pos);
    }
    nodes
}