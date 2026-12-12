//! Kestrel MK1 — jaringan evaluasi: akumulator HalfK-style, kepala WDL,
//! dan kepala policy, semuanya `no_std`.
//!
//! Rencana modul (diisi pada tahap penulisan kode):
//! - `akumulator` — vektor akumulator ukuran tetap (box di array/`alloc`),
//!   pembaruan inkremental per gerakan (tambah/hapus fitur bidak), refresh
//!   penuh saat raja pindah bucket.
//! - `jaringan` — lapisan tersembunyi + kepala WDL (menang/remis/kalah) dan
//!   sigmoid/softmax; kuantisasi int8/i16 seperti format `.kestrel`.
//! - `model_io` — format biner KST3: header, dimensi, bobot terkuantisasi;
//!   muat/simpan; uji roundtrip + penolakan berkas rusak.
//! - `policy` — kepala policy berbasis embedding asal/tujuan, peringkat
//!   langkah untuk ordering pencarian.
//!
//! Catatan: pembacaan berkas model (I/O) hanya boleh ada pada lapisan std
//! (`kestrel-cli`); krat ini menyediakan decode/encode atas slice byte.
//!
#![no_std]
extern crate alloc;

#[cfg(test)]
extern crate std;

#[cfg(test)]
mod uji;
