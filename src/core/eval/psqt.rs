//! Evaluation: material plus a simple piece-square gradient, in centipawns.
//!
//! The score is side-relative: positive means the side to move is ahead. This
//! is the hand-crafted fallback used while the network is being developed.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::types::types::*;
/// Pawn value in centipawns.
pub const VALUE_PAWN: i32x = 100;
/// Knight value in centipawns.
pub const VALUE_KNIGHT: i32x = 320;
/// Bishop value in centipawns.
pub const VALUE_BISHOP: i32x = 330;
/// Rook value in centipawns.
pub const VALUE_ROOK: i32x = 500;
/// Queen value in centipawns.
pub const VALUE_QUEEN: i32x = 900;
/// King value in centipawns (not used in evaluation, king safety handled separately).
pub const VALUE_KING: i32x = 0;
/// Nb [m]oved O[riented] s[quare] table: rank gradient per piece kind.
const NOS: [[i16x; 64]; 6] = [
    [
        0, 0, 0, 0, 0, 0, 0, 0,
        98, 134, 61, 95, 68, 126, 34, -11,
        -6, 7, 26, 31, 65, 56, 25, -20,
        -14, 13, 6, 21, 23, 12, 17, -23,
        -27, -2, -5, 12, 17, 6, 10, -25,
        -26, -4, -4, -10, 3, 3, 33, -12,
        -35, -1, -20, -23, -15, 24, 38, -22,
        0, 0, 0, 0, 0, 0, 0, 0,
    ],
    [
        -167, -89, -34, -49, 61, -97, -15, -107,
        -73, -41, 72, 36, 23, 62, 7, -17,
        -47, 60, 37, 65, 84, 129, 73, 44,
        -9, 17, 19, 53, 37, 69, 18, 22,
        -13, 4, 16, 13, 28, 19, 21, -8,
        -49, 7, -7, 9, 22, 32, 11, -13,
        -6, 14, 16, 19, 26, 3, 14, -16,
        -167, -89, -34, -49, 61, -97, -15, -107,
    ],
    [
        -29, 4, -82, -37, -25, -42, 7, -8,
        -26, 16, -18, -13, 30, 59, 18, -47,
        -16, 37, 43, 40, 35, 50, 37, -2,
        -4, 5, 19, 50, 37, 37, 7, -2,
        -6, 13, 13, 26, 34, 12, 10, 4,
        0, 15, 15, 15, 14, 27, 18, 10,
        4, 15, 16, 0, 7, 21, 33, 1,
        -33, -3, -14, -21, -13, -12, -39, -21,
    ],
    [
        32, 42, 32, 51, 63, 9, 31, 43,
        27, 32, 58, 62, 80, 67, 26, 44,
        -5, 19, 26, 36, 17, 45, 61, 16,
        -24, -11, 7, 26, 24, 35, -8, -20,
        -36, -26, -12, -1, 9, -7, 6, -23,
        -45, -25, -16, -17, 3, 0, -5, -33,
        -44, -16, -20, -9, -1, 11, -6, -71,
        -19, -13, 1, 17, 16, 7, -37, -26,
    ],
    [
        28, 24, 63, 66, 46, 74, 45, 62,
        -15, 3, 22, 28, 20, 46, 46, 39,
        9, 19, 25, 32, 41, 62, 45, 27,
        -8, 4, 5, 17, 22, 34, 24, 17,
        -3, 0, -4, 16, 17, 15, 16, 9,
        -9, -7, 0, 3, 12, 7, 9, -2,
        -20, -10, -7, 5, 4, 8, 11, -11,
        -19, -12, 1, 8, 14, -3, 3, -25,
    ],
    [
        -65, 23, 16, -15, -56, -34, 2, 13,
        29, -1, -20, -7, -8, -4, -38, -29,
        -9, 24, 2, -16, -20, 6, 22, -22,
        -17, -20, -12, -27, -30, -25, -14, -36,
        -49, -1, -27, -39, -46, -44, -33, -51,
        -14, -14, -22, -46, -44, -30, -15, -27,
        1, 7, -8, -64, -43, -16, 9, 8,
        -15, 36, 12, -54, 8, -28, 24, 14,
    ],
];

/// Centipawn score of the side to move.
pub fn evaluate(pos: &Position) -> i32x {
    let mut score: i32x = 0;
    for piece in 0..sq::PIECE_KINDS {
        let kind_value = match piece {
            sq::PIECE_KNIGHT => VALUE_KNIGHT,
            sq::PIECE_BISHOP => VALUE_BISHOP,
            sq::PIECE_ROOK => VALUE_ROOK,
            sq::PIECE_QUEEN => VALUE_QUEEN,
            sq::PIECE_KING => VALUE_KING,
            _ => VALUE_PAWN,
        };
        let white = pos.by_piece[piece];
        let black = pos.by_piece[piece + sq::PIECE_KINDS];
        let mut w = white;
        while w != 0 {
            let sq_index = ctz(w);
            w &= w - 1;
            score += kind_value + NOS[piece][flip(sq_index)] as i32x;
        }
        let mut b = black;
        while b != 0 {
            let sq_index = ctz(b);
            b &= b - 1;
            score -= kind_value + NOS[piece][sq_index as usizex] as i32x;
        }
    }
    if pos.turn == sq::COLOR_BLACK {
        score = -score;
    }
    score
}

#[inline(always)]
fn ctz(x: u64x) -> usizex {
    crate::core::types::intrinsics::ctz64(x) as usizex
}

#[inline(always)]
fn flip(sq_index: usize) -> usize {
    sq_index ^ 56
}