//! Kestrel: a freestanding chess engine core.
//!
//! The crate is `no_std` and allocation-free: every table is a fixed-size
//! array and every hot loop is a plain integer loop. Host binaries (UCI,
//! tools) link this crate as an `rlib` and add their own `std` on top.
#![no_std]
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]
#![deny(missing_docs)]

pub mod core;