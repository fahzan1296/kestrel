//! Board module: position state, square encoding, move encoding.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod execution;
pub mod move_;
pub mod position;
pub mod square;

pub use move_::Move;
pub use position::Position;
pub use square::*;