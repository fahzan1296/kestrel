//! Attack detection: does a side attack a square?
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::position::movegen::attacks as at;
use crate::core::types::types::*;

/// True when any enemy piece attacks `sq_index`.
#[inline(always)]
pub fn is_attacked_by_enemy(pos: &Position, sq_index: u32x) -> boolx {
    let enemy = sq::color_flip(pos.turn);
    is_attacked_by(pos, sq_index, enemy)
}

/// True when `color` attacks `sq_index`.
pub fn is_attacked_by(pos: &Position, sq_index: u32x, color: u8x) -> boolx {
    let occupied = pos.occupied;

    if at::pawn_attacks(sq_index, sq::color_flip(color)) & pos.by_piece[sq::make_piece(color, sq::PIECE_PAWN)] != 0 {
        return TRUE;
    }
    if at::knight_attacks(sq_index) & pos.by_piece[sq::make_piece(color, sq::PIECE_KNIGHT)] != 0 {
        return TRUE;
    }
    if at::king_attacks(sq_index) & pos.by_piece[sq::make_piece(color, sq::PIECE_KING)] != 0 {
        return TRUE;
    }
    if at::bishop_attacks(sq_index, occupied) & (pos.by_piece[sq::make_piece(color, sq::PIECE_BISHOP)]
        | pos.by_piece[sq::make_piece(color, sq::PIECE_QUEEN)]) != 0
    {
        return TRUE;
    }
    if at::rook_attacks(sq_index, occupied) & (pos.by_piece[sq::make_piece(color, sq::PIECE_ROOK)]
        | pos.by_piece[sq::make_piece(color, sq::PIECE_QUEEN)]) != 0
    {
        return TRUE;
    }
    FALSE
}