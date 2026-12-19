//! Kestrel UCI host binary.
//!
//! Links `kestrel_core` and provides a std-based UCI interface over stdin/stdout.
//! Automatically loads `models/kestrel-3-tsg-sgm.k3sg`, falling back to
//! `models/kestrel-1.knn` when absent.

mod engine;
mod protocol;

use engine::Engine;
use engine::commands::handle_command;
use std::io::{self, BufRead};

fn load_default_model(engine: &Engine) {
    for path in ["models/kestrel-3-tsg-sgm.k3sg", "models/kestrel-1.knn"] {
        if let Ok(bytes) = std::fs::read(path)
            && engine.load_model(&bytes)
        {
            return;
        }
    }
}

fn main() {
    let engine = Engine::new();
    load_default_model(&engine);
    let stdin = io::stdin();

    for line in stdin.lock().lines() {
        let line = match line {
            Ok(l) => l,
            Err(_) => break,
        };
        handle_command(&engine, &line);
    }
    engine.stop_and_join();
}
