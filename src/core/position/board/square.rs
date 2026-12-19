//! Square, colour, and piece encodings shared by the whole engine.
//!
//! Squares are `a1 = 0` … `h8 = 63` so that `rank = sq >> 3` and
//! `file = sq & 7`. Pieces are `colour * 6 + kind`, which keeps the white and
//! black index ranges adjacent and lets a colour flip be a `^ 6`.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

pub use crate::core::types::{SQ_COUNT, file_of, rank_of, square_of};

/// White side.
pub const COLOR_WHITE: u8x = 0;
/// Black side.
pub const COLOR_BLACK: u8x = 1;
/// Number of colors (white and black).
pub const COLOR_COUNT: usizex = 2;

/// Pawn piece kind.
pub const PIECE_PAWN: usizex = 0;
/// Knight piece kind.
pub const PIECE_KNIGHT: usizex = 1;
/// Bishop piece kind.
pub const PIECE_BISHOP: usizex = 2;
/// Rook piece kind.
pub const PIECE_ROOK: usizex = 3;
/// Queen piece kind.
pub const PIECE_QUEEN: usizex = 4;
/// King piece kind.
pub const PIECE_KING: usizex = 5;
/// No piece (empty square).
pub const PIECE_NONE: usizex = 12;
/// Total combined pieces (2 colors × 6 kinds).
pub const PIECE_COUNT: usizex = 12;
/// Number of piece kinds (excluding NONE).
pub const PIECE_KINDS: usizex = 6;

/// White king-side castling right.
pub const CASTLE_WK: u8x = 1;
/// White queen-side castling right.
pub const CASTLE_WQ: u8x = 2;
/// Black king-side castling right.
pub const CASTLE_BK: u8x = 4;
/// Black queen-side castling right.
pub const CASTLE_BQ: u8x = 8;
/// All castling rights.
pub const CASTLE_ALL: u8x = 15;

/// Square a1 (index 0).
pub const SQ_A1: u32x = 0;
/// Square b1 (index 1).
pub const SQ_B1: u32x = 1;
/// Square c1 (index 2).
pub const SQ_C1: u32x = 2;
/// Square d1 (index 3).
pub const SQ_D1: u32x = 3;
/// Square e1 (index 4).
pub const SQ_E1: u32x = 4;
/// Square f1 (index 5).
pub const SQ_F1: u32x = 5;
/// Square g1 (index 6).
pub const SQ_G1: u32x = 6;
/// Square h1 (index 7).
pub const SQ_H1: u32x = 7;
/// Square a8 (index 56).
pub const SQ_A8: u32x = 56;
/// Square b8 (index 57).
pub const SQ_B8: u32x = 57;
/// Square c8 (index 58).
pub const SQ_C8: u32x = 58;
/// Square d8 (index 59).
pub const SQ_D8: u32x = 59;
/// Square e8 (index 60).
pub const SQ_E8: u32x = 60;
/// Square f8 (index 61).
pub const SQ_F8: u32x = 61;
/// Square g8 (index 62).
pub const SQ_G8: u32x = 62;
/// Square h8 (index 63).
pub const SQ_H8: u32x = 63;
/// Square a2 (index 8).
pub const SQ_A2: u32x = 8;
/// Square b2 (index 9).
pub const SQ_B2: u32x = 9;
/// Square c2 (index 10).
pub const SQ_C2: u32x = 10;
/// Square d2 (index 11).
pub const SQ_D2: u32x = 11;
/// Square e2 (index 12).
pub const SQ_E2: u32x = 12;
/// Square f2 (index 13).
pub const SQ_F2: u32x = 13;
/// Square g2 (index 14).
pub const SQ_G2: u32x = 14;
/// Square h2 (index 15).
pub const SQ_H2: u32x = 15;
/// Square a3 (index 16).
pub const SQ_A3: u32x = 16;
/// Square b3 (index 17).
pub const SQ_B3: u32x = 17;
/// Square c3 (index 18).
pub const SQ_C3: u32x = 18;
/// Square d3 (index 19).
pub const SQ_D3: u32x = 19;
/// Square e3 (index 20).
pub const SQ_E3: u32x = 20;
/// Square f3 (index 21).
pub const SQ_F3: u32x = 21;
/// Square g3 (index 22).
pub const SQ_G3: u32x = 22;
/// Square h3 (index 23).
pub const SQ_H3: u32x = 23;
/// Square a4 (index 24).
pub const SQ_A4: u32x = 24;
/// Square b4 (index 25).
pub const SQ_B4: u32x = 25;
/// Square c4 (index 26).
pub const SQ_C4: u32x = 26;
/// Square d4 (index 27).
pub const SQ_D4: u32x = 27;
/// Square e4 (index 28).
pub const SQ_E4: u32x = 28;
/// Square f4 (index 29).
pub const SQ_F4: u32x = 29;
/// Square g4 (index 30).
pub const SQ_G4: u32x = 30;
/// Square h4 (index 31).
pub const SQ_H4: u32x = 31;
/// Square a5 (index 32).
pub const SQ_A5: u32x = 32;
/// Square b5 (index 33).
pub const SQ_B5: u32x = 33;
/// Square c5 (index 34).
pub const SQ_C5: u32x = 34;
/// Square d5 (index 35).
pub const SQ_D5: u32x = 35;
/// Square e5 (index 36).
pub const SQ_E5: u32x = 36;
/// Square f5 (index 37).
pub const SQ_F5: u32x = 37;
/// Square g5 (index 38).
pub const SQ_G5: u32x = 38;
/// Square h5 (index 39).
pub const SQ_H5: u32x = 39;
/// Square a6 (index 40).
pub const SQ_A6: u32x = 40;
/// Square b6 (index 41).
pub const SQ_B6: u32x = 41;
/// Square c6 (index 42).
pub const SQ_C6: u32x = 42;
/// Square d6 (index 43).
pub const SQ_D6: u32x = 43;
/// Square e6 (index 44).
pub const SQ_E6: u32x = 44;
/// Square f6 (index 45).
pub const SQ_F6: u32x = 45;
/// Square g6 (index 46).
pub const SQ_G6: u32x = 46;
/// Square h6 (index 47).
pub const SQ_H6: u32x = 47;
/// Square a7 (index 48).
pub const SQ_A7: u32x = 48;
/// Square b7 (index 49).
pub const SQ_B7: u32x = 49;
/// Square c7 (index 50).
pub const SQ_C7: u32x = 50;
/// Square d7 (index 51).
pub const SQ_D7: u32x = 51;
/// Square e7 (index 52).
pub const SQ_E7: u32x = 52;
/// Square f7 (index 53).
pub const SQ_F7: u32x = 53;
/// Square g7 (index 54).
pub const SQ_G7: u32x = 54;
/// Square h7 (index 55).
pub const SQ_H7: u32x = 55;
/// Invalid square sentinel.
pub const SQ_NONE: u32x = 64;
/// Opposite side to move.
#[inline(always)]
pub fn color_flip(c: u8x) -> u8x {
    c ^ 1
}

/// Piece colour from a combined piece index.
#[inline(always)]
pub fn piece_color(p: usizex) -> u8x {
    if p >= PIECE_KINDS {
        COLOR_BLACK
    } else {
        COLOR_WHITE
    }
}

/// Piece kind (0..6, `PIECE_NONE` when empty) from a combined index.
#[inline(always)]
pub fn piece_kind(p: usizex) -> usizex {
    if p >= PIECE_NONE {
        PIECE_NONE
    } else {
        p % PIECE_KINDS
    }
}

/// Combined index of a piece kind for a colour.
#[inline(always)]
pub fn make_piece(color: u8x, kind: usizex) -> usizex {
    if color == COLOR_WHITE {
        kind
    } else {
        kind + PIECE_KINDS
    }
}

/// Mask with one bit set at `sq`.
#[inline(always)]
pub fn bit_of(sq: u32x) -> u64x {
    1u64 << (sq & 63)
}

/// Lowercase character for a piece, `.` for empty.
pub fn piece_to_char(p: usizex) -> u8x {
    match piece_kind(p) {
        PIECE_PAWN => b'p',
        PIECE_KNIGHT => b'n',
        PIECE_BISHOP => b'b',
        PIECE_ROOK => b'r',
        PIECE_QUEEN => b'q',
        PIECE_KING => b'k',
        _ => b'.',
    }
}

/// Uppercase character for a white piece, `.` for empty.
pub fn piece_to_upper(p: usizex) -> u8x {
    let c = piece_to_char(p);
    if c == b'.' {
        c
    } else {
        c - 32
    }
}

/// Combined piece index from a FEN character, `PIECE_NONE` when invalid.
pub fn char_to_piece(c: u8x) -> usizex {
    let color = if c >= b'a' { COLOR_BLACK } else { COLOR_WHITE };
    let kind = match c | 32 {
        b'p' => PIECE_PAWN,
        b'n' => PIECE_KNIGHT,
        b'b' => PIECE_BISHOP,
        b'r' => PIECE_ROOK,
        b'q' => PIECE_QUEEN,
        b'k' => PIECE_KING,
        _ => PIECE_NONE,
    };
    if kind == PIECE_NONE {
        PIECE_NONE
    } else {
        make_piece(color, kind)
    }
}

/// Colour name for logs: `w` or `b`.
pub fn color_to_char(c: u8x) -> u8x {
    if c == COLOR_WHITE {
        b'w'
    } else {
        b'b'
    }
}