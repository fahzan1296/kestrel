pub mod events;
pub mod play;
pub mod state;

use std::thread;
use std::time::Duration;

use crate::http::{Client, PostOut};
use crate::json::Json;

pub struct Game {
    pub id: String,
    pub fen: String,
    pub moves: Vec<String>,
    pub done: bool,
    pub draw_declined: bool,
    pub takeback_declined: bool,
    pub claimed: bool,
    pub bot_color: Option<bool>,
}

impl Game {
    pub fn empty() -> Game {
        Game {
            id: String::new(),
            fen: String::new(),
            moves: Vec::new(),
            done: false,
            draw_declined: false,
            takeback_declined: false,
            claimed: false,
            bot_color: None,
        }
    }
}

pub struct BotArgs {
    pub movetime: u64,
    pub depth_cap: u32,
    pub nodes_cap: u64,
}

pub fn post_retry(client: &Client, url: &str, form: &[(&str, &str)]) -> PostOut {
    let mut attempt = 0;
    loop {
        let out = client.post(url, form);
        if out.code == 429 {
            let wait = out.retry_after.unwrap_or(2).min(60);
            thread::sleep(Duration::from_secs(wait));
            attempt += 1;
            if attempt > 8 {
                return out;
            }
            continue;
        }
        if out.code == 0 && out.error.is_some() {
            attempt += 1;
            if attempt > 8 {
                return out;
            }
            thread::sleep(Duration::from_secs(2u64.pow(attempt.min(5))));
            continue;
        }
        if out.code >= 500 {
            attempt += 1;
            if attempt > 8 {
                return out;
            }
            thread::sleep(Duration::from_secs(2u64.pow(attempt.min(5))));
            continue;
        }
        return out;
    }
}

fn int_of(st: &Json, key: &str) -> Option<i64> {
    st.get(key).and_then(|v| v.as_int())
}

fn budget_ms(st: &Json, white_to_move: bool, fallback: u64) -> u64 {
    let w = int_of(st, "wtime").unwrap_or(0);
    let b = int_of(st, "btime").unwrap_or(0);
    let winc = int_of(st, "winc").unwrap_or(0);
    let binc = int_of(st, "binc").unwrap_or(0);
    let (rem, inc) = if white_to_move { (w, winc) } else { (b, binc) };
    if rem <= 0 {
        return fallback;
    }
    let est = ((rem / 25) + (inc * 3 / 4)) as u64;
    let est = est.clamp(10, 30000);
    let safe = rem.saturating_sub(20).max(10) as u64;
    est.min(safe)
}

fn side_to_move(moves: usize) -> bool {
    moves % 2 == 0
}

fn engine_position(game: &Game) -> String {
    let moves_part = if game.moves.is_empty() {
        String::new()
    } else {
        format!(" moves {}", game.moves.join(" "))
    };
    if game.fen.is_empty() || game.fen == "startpos" {
        format!("position startpos{}", moves_part)
    } else {
        format!("position fen {}{}", game.fen, moves_part)
    }
}
