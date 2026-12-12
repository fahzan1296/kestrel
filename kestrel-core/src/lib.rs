//! Kestrel MK1 — krate inti `no_std`: representasi papan, langkah, dan
//! legalitas gerak.
//!
//! Rencana modul (diisi pada tahap penulisan kode):
//! - `papan` — papan 8x8 copy-make, `Copy`, giliran, rokade, en passant,
//!   penghitung repetition path.
//! - `petak`/`bidak` — tipe petak (0..63) dan bidak (P,N,B,R,Q,K per warna).
//! - `langkah` — encode langkah bit-packed (from, to, flag promosi/castle/ep),
//!   pembangkit pseudo-legal + apply-and-test legality (pin & en passant).
//! - `zobrist` — hash inkremental deterministik (splitmix64 seeding) untuk
//!   bidak, giliran, rokade, file en passant; uji kesetaraan dengan hitung
//!   penuh.
//! - `fen` — parser/serializer FEN tanpa std (str core, tanpa alloc berlebih).
//! - `table` — transposition table fixed-capacity berbasis `alloc::vec`.
//!
#![no_std]
extern crate alloc;

#[cfg(test)]
extern crate std;

#[cfg(test)]
mod uji;
