//! FEN parsing and rendering.
//!
//! Only the essential fields are parsed: piece placement, side to move,
//! castling rights, en-passant square, and the two clocks. Anything else is
//! rejected rather than guessed at.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::position::{Position, MAX_PLY};
use crate::core::position::board::square as sq;
use crate::core::types::types::*;

/// Parse a FEN record into `pos`. Returns false on any malformed field.
pub fn parse(pos: &mut Position, fen: &[u8x]) -> boolx {
    pos.clear();
    let mut i: usizex = 0;

    let mut rank: u32x = 7;
    let mut file: u32x = 0;
    loop {
        if i >= fen.len() {
            return FALSE;
        }
        let c = fen[i];
        i += 1;
        if c == b' ' || c == 0 {
            break;
        }
        if c == b'/' {
            if file != 8 || rank == 0 {
                return FALSE;
            }
            rank -= 1;
            file = 0;
            continue;
        }
        if (b'1'..=b'8').contains(&c) {
            file += (c - b'0') as u32x;
            if file > 8 {
                return FALSE;
            }
            continue;
        }
        let piece = sq::char_to_piece(c);
        if piece == sq::PIECE_NONE || file >= 8 {
            return FALSE;
        }
        place(pos, piece, sq::square_of(file, rank));
        file += 1;
    }
    if file != 8 || rank != 0 {
        return FALSE;
    }

    while i < fen.len() && fen[i] == b' ' {
        i += 1;
    }
    if i >= fen.len() {
        return FALSE;
    }
    pos.turn = if fen[i] == b'w' { sq::COLOR_WHITE } else { sq::COLOR_BLACK };
    i += 1;

    while i < fen.len() && fen[i] == b' ' {
        i += 1;
    }
    pos.castling = 0;
    while i < fen.len() && fen[i] != b' ' {
        match fen[i] {
            b'K' => pos.castling |= sq::CASTLE_WK,
            b'Q' => pos.castling |= sq::CASTLE_WQ,
            b'k' => pos.castling |= sq::CASTLE_BK,
            b'q' => pos.castling |= sq::CASTLE_BQ,
            b'-' => {}
            _ => return FALSE,
        }
        i += 1;
    }

    while i < fen.len() && fen[i] == b' ' {
        i += 1;
    }
    pos.ep = sq::SQ_NONE;
    if i < fen.len() && fen[i] == b'-' {
        i += 1;
    } else if i < fen.len() && i + 1 < fen.len() {
        let file = fen[i].wrapping_sub(b'a');
        let rank = fen[i + 1].wrapping_sub(b'1');
        if file < 8 && rank < 8 {
            pos.ep = sq::square_of(file as u32x, rank as u32x);
        }
        i += 2;
    }

    while i < fen.len() && fen[i] == b' ' {
        i += 1;
    }
    pos.halfmove_clock = read_number(fen, &mut i) as u16x;
    pos.fullmove_number = if pos.halfmove_clock == 0 && i == 0 { 1 } else { read_number(fen, &mut i) as u16x };
    if pos.fullmove_number == 0 {
        pos.fullmove_number = 1;
    }

    pos.key = crate::core::position::fen::key_of(pos);
    pos.undo_len = 0;
    pos.repetition_start = 0;
    TRUE
}

/// Render `pos` into `out`, returning the number of bytes written.
pub fn render(pos: &Position, out: &mut [u8x; 96]) -> usizex {
    let mut n = 0;
    for rank in 0..8 {
        if rank > 0 {
            out[n] = b'/';
            n += 1;
        }
        let mut empties = 0;
        for file in 0..8 {
            let sq_index = sq::square_of(file, 7 - rank);
            let piece = pos.board_of[sq_index as usizex];
            if piece == sq::PIECE_NONE {
                empties += 1;
                continue;
            }
            if empties > 0 {
                out[n] = b'0' + empties as u8x;
                n += 1;
                empties = 0;
            }
            out[n] = piece_letter(piece);
            n += 1;
        }
        if empties > 0 {
            out[n] = b'0' + empties as u8x;
            n += 1;
        }
    }
    out[n] = b' ';
    n += 1;
    out[n] = sq::color_to_char(pos.turn);
    n += 1;
    out[n] = b' ';
    n += 1;
    if pos.castling == 0 {
        out[n] = b'-';
        n += 1;
    } else {
        if pos.castling & sq::CASTLE_WK != 0 {
            out[n] = b'K';
            n += 1;
        }
        if pos.castling & sq::CASTLE_WQ != 0 {
            out[n] = b'Q';
            n += 1;
        }
        if pos.castling & sq::CASTLE_BK != 0 {
            out[n] = b'k';
            n += 1;
        }
        if pos.castling & sq::CASTLE_BQ != 0 {
            out[n] = b'q';
            n += 1;
        }
    }
    out[n] = b' ';
    n += 1;
    if pos.ep < sq::SQ_NONE {
        out[n] = b'a' + sq::file_of(pos.ep) as u8x;
        n += 1;
        out[n] = b'1' + sq::rank_of(pos.ep) as u8x;
        n += 1;
    } else {
        out[n] = b'-';
        n += 1;
    }
    out[n] = b' ';
    n += 1;
    n = write_number(out, n, pos.halfmove_clock as u32x);
    out[n] = b' ';
    n += 1;
    n = write_number(out, n, pos.fullmove_number as u32x);
    n
}

/// The standard start position.
pub fn start_position() -> [u8x; 64] {
    let mut arr = [0u8; 64];
    let bytes = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    let mut i = 0;
    while i < 64 && i < bytes.len() {
        arr[i] = bytes[i];
        i += 1;
    }
    arr
}

/// Recompute the Zobrist key from scratch.
pub fn key_of(pos: &Position) -> u64x {
    let mut key = 0u64;
    for sq_index in 0..64u32 {
        let piece = pos.board_of[sq_index as usizex];
        if piece != sq::PIECE_NONE {
            key ^= crate::core::position::movegen::zobrist::piece_key(piece, sq_index);
        }
    }
    key ^= crate::core::position::movegen::zobrist::castling_key(pos.castling);
    key ^= crate::core::position::movegen::zobrist::ep_key(pos.ep);
    if pos.turn != sq::COLOR_WHITE { key ^= crate::core::position::movegen::zobrist::turn_key(); }
    key
}

/// Put a piece on a square and refresh the three occupancy views.
pub fn place(pos: &mut Position, piece: usizex, sq_index: u32x) {
    let bit = 1u64 << (sq_index & 63);
    pos.by_piece[piece] |= bit;
    pos.by_color[sq::piece_color(piece) as usizex] |= bit;
    pos.occupied |= bit;
    pos.board_of[(sq_index & 63) as usizex] = piece;
}

/// Take the piece on a square off the board.
pub fn lift(pos: &mut Position, sq_index: u32x) -> usizex {
    let idx = (sq_index & 63) as usizex;
    let piece = pos.board_of[idx];
    if piece == sq::PIECE_NONE { return sq::PIECE_NONE; }
    let bit = 1u64 << (sq_index & 63);
    pos.by_piece[piece] ^= bit;
    pos.by_color[sq::piece_color(piece) as usizex] ^= bit;
    pos.occupied ^= bit;
    pos.board_of[idx] = sq::PIECE_NONE;
    piece
}

fn piece_letter(piece: usizex) -> u8x {
    let white = sq::piece_color(piece) == sq::COLOR_WHITE;
    let c = match sq::piece_kind(piece) {
        sq::PIECE_KNIGHT => b'n',
        sq::PIECE_BISHOP => b'b',
        sq::PIECE_ROOK => b'r',
        sq::PIECE_QUEEN => b'q',
        sq::PIECE_KING => b'k',
        _ => b'p',
    };
    if white { c - 32 } else { c }
}

fn read_number(text: &[u8x], i: &mut usizex) -> u32x {
    let mut n = 0u32;
    while *i < text.len() && text[*i] >= b'0' && text[*i] <= b'9' {
        n = n * 10 + (text[*i] - b'0') as u32x;
        *i += 1;
    }
    n
}

fn write_number(out: &mut [u8x; 96], mut n: usizex, mut v: u32x) -> usizex {
    if v == 0 { out[n] = b'0'; return n + 1; }
    let mut digits = [0u8; 10];
    let mut len = 0;
    while v > 0 {
        digits[len] = b'0' + (v % 10) as u8x;
        v /= 10;
        len += 1;
    }
    while len > 0 {
        len -= 1;
        out[n] = digits[len];
        n += 1;
    }
    n
}

const _: usizex = MAX_PLY;