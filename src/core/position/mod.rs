//! Position representation and move generation.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod board;
pub mod fen;
pub mod movegen;

pub use board::execution;
pub use board::position::Position;
pub use board::square::*;