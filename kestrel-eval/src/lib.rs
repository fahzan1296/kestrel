//! Kestrel MK1 — evaluasi `no_std`: mengubah keluaran jaringan (WDL) menjadi
//! skor sentipawn, plus koreksi lokal.
//!
//! Rencana modul (diisi pada tahap penulisan kode):
//! - `wdl` — konversi P(menang/remis/kalah) → centipawn
//!   `V = 400 * ln((Pw + 0.5*Pd) / (Pl + 0.5*Pd))`, teruji terhadap nilai
//!   batas (Pw=Pl → 0).
//! - `koreksi` — koreksi riwayat (correction history) dengan gravity teredam
//!   antar simpul tenang, direset saat model berganti.
//! - `material` — fallback material/posisi terkalibrasi bila model absen,
//!   menjaga mesin tetap dapat bermain tanpa `.kestrel`.
//!
//! Catatan: hasil evaluasi WAJIB deterministik untuk input identik; tanpa
//! sumber keacakan, tanpa waktu, tanpa IO.
//!
#![no_std]
extern crate alloc;

#[cfg(test)]
extern crate std;

#[cfg(test)]
mod uji;
