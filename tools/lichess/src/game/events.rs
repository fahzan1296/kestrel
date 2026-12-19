use crate::http::{Client, LineEvent, Stream};
use crate::json::{Json, parse};
use crate::uci::Engine;

use super::play::run_game;
use super::post_retry;
use super::{BotArgs, Game};

pub fn event_loop(
    client: &Client,
    engine: &mut Engine,
    stream: &mut Stream,
    args: &BotArgs,
    current: &mut Game,
    bot_user: Option<&str>,
) -> bool {
    loop {
        let line = match stream.poll_line() {
            LineEvent::Line(l) => l,
            LineEvent::Closed => {
                eprintln!("event stream closed");
                return true;
            }
            LineEvent::Shutdown => {
                eprintln!("shutdown signal received");
                return true;
            }
            LineEvent::Timeout => continue,
        };
        if crate::uci::shutdown_requested() {
            eprintln!("shutdown signal received");
            return true;
        }
        if line.is_empty() {
            continue;
        }
        let val = match parse(&line) {
            Some(v) => v,
            None => continue,
        };
        let kind = val.get("type").and_then(|t| t.as_str()).unwrap_or("");
        match kind {
            "gameStart" => {
                let id = val
                    .get("game")
                    .and_then(|g| g.get("id"))
                    .and_then(|i| i.as_str())
                    .unwrap_or("")
                    .to_string();
                if id.is_empty() {
                    continue;
                }
                if crate::uci::shutdown_requested() {
                    return true;
                }
                eprintln!("game start {id}");
                *current = Game::empty();
                current.id = id.clone();
                let stop = run_game(client, engine, &current.id, bot_user, args);
                *current = Game::empty();
                if stop {
                    return true;
                }
                return false;
            }
            "challenge" => {
                if handle_challenge(client, &val) {
                    return true;
                }
            }
            "gameFinish" => {
                let id = val
                    .get("game")
                    .and_then(|g| g.get("id"))
                    .and_then(|i| i.as_str())
                    .unwrap_or("");
                eprintln!("game finish {id}");
                *current = Game::empty();
            }
            _ => {}
        }
    }
}

fn handle_challenge(client: &Client, val: &Json) -> bool {
    let ch = match val.get("challenge") {
        Some(c) => c,
        None => return false,
    };
    let id = ch
        .get("id")
        .and_then(|i| i.as_str())
        .unwrap_or("")
        .to_string();
    if id.is_empty() {
        return false;
    }
    let variant = ch
        .get("variant")
        .and_then(|v| v.get("key"))
        .and_then(|k| k.as_str())
        .unwrap_or("");
    if crate::uci::shutdown_requested() {
        eprintln!("decline challenge shutdown {id}");
        let out = post_retry(
            client,
            &format!("/api/challenge/{id}/decline"),
            &[("reason", "later")],
        );
        if out.fatal() {
            eprintln!("api failure decline {id} {}", out.code);
        }
        return true;
    }
    if variant != "standard" {
        eprintln!("decline nonstandard variant {variant}");
        let out = post_retry(
            client,
            &format!("/api/challenge/{id}/decline"),
            &[("reason", "variant")],
        );
        if out.fatal() {
            eprintln!("api failure decline {id} {}", out.code);
            return true;
        }
        return false;
    }
    eprintln!("accept challenge {id}");
    let out = post_retry(client, &format!("/api/challenge/{id}/accept"), &[]);
    if out.fatal() {
        eprintln!("api failure accept {id} {}", out.code);
        return true;
    }
    if out.code != 200 {
        eprintln!("accept failed {} {}", out.code, out.body.trim());
    }
    false
}
