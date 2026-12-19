use crate::http::Client;
use crate::json::Json;
use crate::uci::Engine;

use super::{BotArgs, Game, budget_ms, engine_position, post_retry, side_to_move};

pub fn apply_state(
    client: &Client,
    engine: &mut Engine,
    game: &mut Game,
    st: &Json,
    args: &BotArgs,
) -> bool {
    let text = st.get("moves").and_then(|m| m.as_str()).unwrap_or("");
    let parts: Vec<&str> = text.split_whitespace().collect();
    if parts.len() > game.moves.len() {
        game.moves = parts.iter().map(|s| s.to_string()).collect();
    }
    let status = st.get("status").and_then(|s| s.as_str()).unwrap_or("");
    let terminal = matches!(
        status,
        "mate"
            | "resign"
            | "stalemate"
            | "timeout"
            | "draw"
            | "outoftime"
            | "cheat"
            | "noStart"
            | "aborted"
            | "unknownFinish"
            | "variantEnd"
            | "insufficientMaterialClaim"
    );
    if terminal {
        game.done = true;
    }
    let draw_offered = st.get("wdraw").and_then(|d| d.as_bool()).unwrap_or(false)
        || st.get("bdraw").and_then(|d| d.as_bool()).unwrap_or(false);
    if draw_offered && !game.draw_declined {
        game.draw_declined = true;
        eprintln!("decline draw offer {}", game.id);
        let out = post_retry(client, &format!("/api/bot/game/{}/draw/no", game.id), &[]);
        if out.fatal() {
            eprintln!("api failure draw {} {}", game.id, out.code);
            return true;
        }
    }
    let takeback_offered = st
        .get("wtakeback")
        .and_then(|d| d.as_bool())
        .unwrap_or(false)
        || st
            .get("btakeback")
            .and_then(|d| d.as_bool())
            .unwrap_or(false);
    if takeback_offered && !game.takeback_declined {
        game.takeback_declined = true;
        eprintln!("decline takeback offer {}", game.id);
        let out = post_retry(
            client,
            &format!("/api/bot/game/{}/takeback/no", game.id),
            &[],
        );
        if out.fatal() {
            eprintln!("api failure takeback {} {}", game.id, out.code);
            return true;
        }
    }
    if !game.done {
        let stop = send_if_turn(client, engine, game, st, args);
        return stop;
    }
    false
}

fn send_if_turn(
    client: &Client,
    engine: &mut Engine,
    game: &mut Game,
    st: &Json,
    args: &BotArgs,
) -> bool {
    let side = side_to_move(game.moves.len());
    match game.bot_color {
        Some(c) => {
            if c != side {
                return false;
            }
        }
        None => return false,
    }
    let mut budget = budget_ms(st, side, args.movetime);
    let exp = st.get("expiration");
    if let Some(e) = exp {
        let idle = e.get("idleMillis").and_then(|v| v.as_int()).unwrap_or(0);
        let next = e.get("millisToMove").and_then(|v| v.as_int()).unwrap_or(0);
        if idle > 0 && next > 300 {
            budget = budget.min((next - 300) as u64);
        }
    }
    let pos_cmd = engine_position(game);
    engine.send(&pos_cmd);
    let go = format!(
        "go movetime {} depth {} nodes {}",
        budget, args.depth_cap, args.nodes_cap
    );
    engine.send(&go);
    let best = engine.go_best(budget + 8000);
    let mv = match best {
        Some(m) => m,
        None => return false,
    };
    if mv == "0000" {
        return false;
    }
    eprintln!("play {} in {}", mv, game.id);
    let url = format!("/api/bot/game/{}/move/{}", game.id, mv);
    let out = post_retry(client, &url, &[]);
    if out.fatal() {
        eprintln!("api failure move {} {}", game.id, out.code);
        return true;
    }
    if out.code != 200 {
        eprintln!("move rejected {} {}", out.code, out.body.trim());
    }
    false
}
