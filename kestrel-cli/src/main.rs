//! Kestrel MK1 — binari mesin (satu-satunya krat ber-std).
//!
//! Rencana perintah (diisi tahap kode): `uci`, `bench`, `perft`,
//! `model-latih`. Argumen dan proses ditangani di sini; seluruh logika inti
//! memakai krat `no_std` di atasnya.
//!
//! Kebijakan: tanpa `.unwrap()` di jalur proses, pesan galat eksplisit,
//! exit code 1 saat galat, 0 saat sukses.

use std::process::ExitCode;

fn main() -> ExitCode {
    match jalankan() {
        Ok(()) => ExitCode::SUCCESS,
        Err(galat) => {
            eprintln!("kestrel: {galat}");
            ExitCode::FAILURE
        }
    }
}

/// Titik masuk internal; dipisah agar `main` bebas logika dan mudah diuji.
fn jalankan() -> Result<(), String> {
    println!(
        "kestrel-mk1 {} (inti no_std; kode menyusul)",
        env!("CARGO_PKG_VERSION")
    );
    Ok(())
}
