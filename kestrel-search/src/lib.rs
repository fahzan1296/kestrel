//! Kestrel MK1 — pencarian inti `no_std`: negamax PVS dengan transposition
//! table, quiescence, pruning, dan ordering berbasis policy.
//!
//! Rencana modul (diisi pada tahap penulisan kode):
//! - `akar` — driver pencarian (iterative deepening), pemilihan langkah
//!   terbaik, PV line.
//! - `quiescence` — stand-pat di luar skak, ekstensi seluruh gerakan di skak,
//!   tanpa alokasi per simpul (stack eksplisit).
//! - `pruning` — null-move (verifikasi search), reverse futility, probcut,
//!   futility, history/futility based pruning berbasis statistik gerak.
//! - `pemangkasan_sikal` — late move reduction berbasis kedalaman dan statistik
//!   (history heuristic + countermove), disetel berbasis benchmark.
//! - `urutan` — pengurutan langkah: TT move, kaptur MVV-LVA, promosi, killer,
//!   history, lalu policy.
//!
//! Batas keras: nol alokasi heap di jalur panas; semua buffer milik struct
//! pencari yang dialokasikan sekali (arena `alloc::vec`).
//!
#![no_std]
extern crate alloc;

#[cfg(test)]
extern crate std;

#[cfg(test)]
mod uji;
