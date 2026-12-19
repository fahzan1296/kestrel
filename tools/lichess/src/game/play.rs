use std::sync::mpsc::{self, RecvTimeoutError};
use std::thread;
use std::time::{Duration, Instant};

use crate::http::{Client, LineEvent};
use crate::uci::Engine;

use super::state::apply_state;
use super::{BotArgs, Game, post_retry};

pub fn run_game(
    client: &Client,
    engine: &mut Engine,
    game_id: &str,
    bot_user: Option<&str>,
    args: &BotArgs,
) -> bool {
    let url = format!("/api/bot/game/stream/{game_id}");
    let mut stream = match client.spawn_stream(&url) {
        Some(s) => s,
        None => {
            eprintln!("game stream failed");
            return false;
        }
    };
    let (tx, rx) = mpsc::channel::<String>();
    let tx2 = tx.clone();
    thread::spawn(move || {
        loop {
            match stream.poll_line() {
                LineEvent::Line(l) => {
                    if tx2.send(l).is_err() {
                        break;
                    }
                }
                LineEvent::Closed => break,
                LineEvent::Shutdown => break,
                LineEvent::Timeout => {
                    if crate::uci::shutdown_requested() {
                        break;
                    }
                }
            }
        }
    });
    let mut game = Game::empty();
    let mut stop = false;
    game.id = game_id.to_string();
    let mut pending_claim: Option<Instant> = None;
    let mut gone_state = false;
    loop {
        if crate::uci::shutdown_requested() {
            stop = true;
            break;
        }
        let left = match pending_claim {
            Some(t) => {
                let d = t.saturating_duration_since(Instant::now());
                if d.is_zero() {
                    if gone_state && !game.claimed {
                        eprintln!("claim victory {}", game.id);
                        let out = post_retry(
                            client,
                            &format!("/api/bot/game/{}/claim-victory", game.id),
                            &[],
                        );
                        if out.fatal() {
                            eprintln!("api failure claim {} {}", game.id, out.code);
                            stop = true;
                            break;
                        }
                        game.claimed = true;
                    }
                    pending_claim = None;
                    Duration::from_millis(500)
                } else {
                    d
                }
            }
            None => Duration::from_millis(500),
        };
        let line = match rx.recv_timeout(left) {
            Ok(l) => l,
            Err(RecvTimeoutError::Disconnected) => {
                stop = true;
                break;
            }
            Err(_) => continue,
        };
        if line.is_empty() {
            continue;
        }
        let val = match crate::json::parse(&line) {
            Some(v) => v,
            None => continue,
        };
        let kind = val.get("type").and_then(|t| t.as_str()).unwrap_or("");
        match kind {
            "gameFull" => {
                game.id = val
                    .get("id")
                    .and_then(|i| i.as_str())
                    .unwrap_or("")
                    .to_string();
                game.fen = val
                    .get("initialFen")
                    .and_then(|f| f.as_str())
                    .unwrap_or("")
                    .to_string();
                let white_id = val
                    .get("white")
                    .and_then(|p| p.get("id"))
                    .and_then(|i| i.as_str())
                    .unwrap_or("");
                let black_id = val
                    .get("black")
                    .and_then(|p| p.get("id"))
                    .and_then(|i| i.as_str())
                    .unwrap_or("");
                if let Some(u) = bot_user {
                    if white_id == u {
                        game.bot_color = Some(true);
                    } else if black_id == u {
                        game.bot_color = Some(false);
                    }
                }
                let state = val.get("state").cloned();
                if let Some(st) = state {
                    let state_stop = apply_state(client, engine, &mut game, &st, args);
                    if state_stop {
                        stop = true;
                        break;
                    }
                }
            }
            "gameState" => {
                let state_stop = apply_state(client, engine, &mut game, &val, args);
                if state_stop {
                    stop = true;
                    break;
                }
                if game.done {
                    eprintln!("game {} over", game.id);
                    break;
                }
            }
            "opponentGone" => {
                let gone = val.get("gone").and_then(|g| g.as_bool()).unwrap_or(false);
                let secs = val
                    .get("claimWinInSeconds")
                    .and_then(|s| s.as_int())
                    .unwrap_or(0);
                gone_state = gone;
                if gone && secs > 0 && !game.claimed {
                    pending_claim = Some(Instant::now() + Duration::from_secs(secs as u64));
                } else if !gone {
                    pending_claim = None;
                }
            }
            "chatLine" => {}
            _ => {}
        }
    }
    if crate::uci::shutdown_requested() {
        if gone_state && !game.claimed {
            let out = post_retry(
                client,
                &format!("/api/bot/game/{}/claim-victory", game.id),
                &[],
            );
            if out.fatal() {
                eprintln!("api failure claim {} {}", game.id, out.code);
            } else {
                game.claimed = true;
            }
        } else if !game.done && !game.claimed {
            let out = client.post(&format!("/api/bot/game/{}/resign", game.id), &[]);
            if out.fatal() {
                eprintln!("resign failed {} {}", game.id, out.code);
            } else {
                eprintln!("resigned {} shutdown", game.id);
            }
        }
    }
    eprintln!("game session {} ended", game.id);
    stop
}
