//! Position: the whole searchable game state in one fixed-size struct.
//!
//! Occupancy is kept per piece and per colour plus a flat `board_of` map, so
//! the three views never disagree. All updates happen through the execution
//! module (`do_move` / `undo_move`) which maintains the Zobrist key and the
//! undo stack incrementally; nothing here allocates.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::move_ as mv;
use crate::core::position::board::square as sq;
use crate::core::types::types::*;

/// Maximum plies kept in the undo stack; deep enough for perpetual search.
pub const MAX_PLY: usizex = 1024;

/// One undo record: everything a move changes that cannot be recomputed.
#[derive(Clone, Copy)]
pub struct UndoRecord {
    /// Zobrist hash key before the move.
    pub key: u64x,
    /// Castling rights before the move.
    pub castling: u8x,
    /// En-passant square before the move (encoded as u32 for alignment).
    pub ep: u32x,
    /// Halfmove clock before the move.
    pub halfmove_clock: u16x,
    /// Fullmove number before the move.
    pub fullmove_number: u16x,
    /// Captured piece kind (PIECE_NONE if quiet).
    pub captured: usizex,
    /// The move that was made.
    pub m: mv::Move,
}
impl UndoRecord {
    const fn blank() -> Self {
        Self {
            key: 0,
            castling: 0,
            ep: sq::SQ_NONE,
            halfmove_clock: 0,
            fullmove_number: 0,
            captured: sq::PIECE_NONE,
            m: 0,
        }
    }
}

/// The searchable position.
pub struct Position {
    /// Piece bitboards (indexed by PIECE_* constants).
    pub by_piece: [u64x; sq::PIECE_COUNT],
    /// Color bitboards (indexed by COLOR_* constants).
    pub by_color: [u64x; sq::COLOR_COUNT],
    /// Combined occupancy (all pieces).
    pub occupied: u64x,
    /// Mailbox board: piece index for each square (PIECE_NONE if empty).
    pub board_of: [usizex; sq::SQ_COUNT as usizex],
    /// Side to move (COLOR_WHITE or COLOR_BLACK).
    pub turn: u8x,
    /// Castling rights bitmask.
    pub castling: u8x,
    /// En-passant target square (encoded as u32 for alignment).
    pub ep: u32x,
    /// Halfmove clock for fifty-move rule.
    pub halfmove_clock: u16x,
    /// Fullmove number (starts at 1, increments after Black).
    pub fullmove_number: u16x,
    /// Zobrist hash key.
    pub key: u64x,
    /// Undo stack for take-back.
    pub undo: [UndoRecord; MAX_PLY],
    /// Number of valid entries in `undo`.
    pub undo_len: usizex,
    /// Index in `undo` where the current repetition window starts.
    pub repetition_start: usizex,
}

impl Position {
    /// A position with no pieces, white to move, no castling rights.
    pub const fn new() -> Self {
        Self {
            by_piece: [0; sq::PIECE_COUNT],
            by_color: [0; sq::COLOR_COUNT],
            occupied: 0,
            board_of: [sq::PIECE_NONE; sq::SQ_COUNT as usizex],
            turn: sq::COLOR_WHITE,
            castling: 0,
            ep: sq::SQ_NONE,
            halfmove_clock: 0,
            fullmove_number: 1,
            key: 0,
            undo: [UndoRecord::blank(); MAX_PLY],
            undo_len: 0,
            repetition_start: 0,
        }
    }

    /// Remove every piece and reset the side/counters.
    pub fn clear(&mut self) {
        self.by_piece = [0; sq::PIECE_COUNT];
        self.by_color = [0; sq::COLOR_COUNT];
        self.occupied = 0;
        self.board_of = [sq::PIECE_NONE; sq::SQ_COUNT as usizex];
        self.turn = sq::COLOR_WHITE;
        self.castling = 0;
        self.ep = sq::SQ_NONE;
        self.halfmove_clock = 0;
        self.fullmove_number = 1;
        self.key = 0;
        self.undo_len = 0;
        self.repetition_start = 0;
    }

    /// Piece sitting on `sq`, `PIECE_NONE` when empty.
    #[inline(always)]
    pub fn piece_at(&self, sq_index: u32x) -> usizex {
        self.board_of[(sq_index & 63) as usizex]
    }

    /// Square holding the king of `color`.
    #[inline(always)]
    pub fn king_square(&self, color: u8x) -> u32x {
        let king = sq::make_piece(color, sq::PIECE_KING);
        ctz64(self.by_piece[king])
    }

    /// Occupancy of `color`.
    #[inline(always)]
    pub fn color_bb(&self, color: u8x) -> u64x {
        self.by_color[color as usizex]
    }

    /// Set the side to move, updating only the key.
    #[inline(always)]
    pub fn set_turn(&mut self, color: u8x) {
        if color != self.turn {
            self.key ^= crate::core::position::movegen::zobrist::turn_key();
        }
        self.turn = color;
    }

    /// True when the side to move is in check.
    #[inline(always)]
    pub fn in_check(&self) -> boolx {
        crate::core::position::board::execution::check::is_attacked_by_enemy(self, self.king_square(self.turn))
    }

    /// True when `color` has any pseudo-legal move available.
    pub fn has_any_move(&self) -> boolx {
        let mut list = mv::MoveList::new();
        crate::core::position::movegen::generate::generate_legal(self, &mut list);
        list.count > 0
    }

    /// True when the side to move has been checkmated.
    #[inline(always)]
    pub fn is_mate(&self) -> boolx {
        self.in_check() && !self.has_any_move()
    }

    /// True when the side to move is stalemated or mated.
    #[inline(always)]
    pub fn is_game_over(&self) -> boolx {
        !self.has_any_move()
    }

    /// True when the current position repeats one from the undo stack.
    /// Only positions after the last irreversible move are scanned, so a
    /// capture or a pawn move can never look like a repeat.
    pub fn is_repetition(&self) -> boolx {
        let mut i = self.undo_len;
        while i > self.repetition_start {
            i -= 1;
            if self.undo[i].key == self.key {
                return TRUE;
            }
        }
        FALSE
    }

    /// Side-relative evaluation in centipawns.
    #[inline(always)]
    pub fn score(&self) -> i32x {
        crate::core::eval::psqt::evaluate(self)
    }
}
impl Default for Position {
    fn default() -> Self {
        Self::new()
    }
}

#[inline(always)]
fn ctz64(x: u64x) -> u32x {
    crate::core::types::intrinsics::ctz64(x)
}