//! Search: alpha-beta over the position with a transposition table.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod negamax;
pub mod ordering;
pub mod table;
pub mod types;

pub use types::SearchLimits;