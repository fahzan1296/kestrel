use crate::http::{Client, Stream};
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
    while let Some(line) = stream.line() {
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
                eprintln!("game start {id}");
                *current = Game::empty();
                current.id = id.clone();
                run_game(client, engine, &current.id, bot_user, args);
                *current = Game::empty();
                return false;
            }
            "challenge" => {
                handle_challenge(client, &val);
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
    eprintln!("event stream closed");
    false
}

fn handle_challenge(client: &Client, val: &Json) {
    let ch = match val.get("challenge") {
        Some(c) => c,
        None => return,
    };
    let id = ch
        .get("id")
        .and_then(|i| i.as_str())
        .unwrap_or("")
        .to_string();
    if id.is_empty() {
        return;
    }
    let variant = ch
        .get("variant")
        .and_then(|v| v.get("key"))
        .and_then(|k| k.as_str())
        .unwrap_or("");
    if variant != "standard" {
        eprintln!("decline nonstandard variant {variant}");
        let _ = post_retry(
            client,
            &format!("/api/challenge/{id}/decline"),
            &[("reason", "variant")],
        );
        return;
    }
    eprintln!("accept challenge {id}");
    let out = post_retry(client, &format!("/api/challenge/{id}/accept"), &[]);
    if out.code != 200 {
        eprintln!("accept failed {} {}", out.code, out.body.trim());
    }
}
