//! Move generation: masks, attack tables, and piece generators.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod attacks;
pub mod bitboard;
pub mod generate;
pub mod masks;
pub mod zobrist;
pub use generate::perft;
pub use generate::generate_legal;

pub use bitboard as bi;