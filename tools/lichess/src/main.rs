mod args;
mod game;
mod http;
mod json;
mod uci;

use std::path::Path;
use std::process::exit;
use std::thread;
use std::time::Duration;

use crate::args::{fetch_bot_user, parse_args, read_token};
use crate::game::events::event_loop;
use crate::game::{BotArgs, Game};
use crate::http::Client;
use crate::uci::{Engine, shutdown_requested};

fn shutdown_exit(code: i32) -> ! {
    if shutdown_requested() {
        exit(0);
    }
    exit(code)
}

fn main() {
    if !crate::uci::install_shutdown_signals() {
        eprintln!("shutdown signal install failed");
        exit(1);
    }
    let args = parse_args();
    let token = match read_token() {
        Some(t) => t,
        None => {
            eprintln!("no LICHESS_TOKEN found");
            shutdown_exit(1);
        }
    };
    eprintln!("token loaded");
    let client = Client { token };
    let bot_user = fetch_bot_user(&client);
    if bot_user.is_none() {
        eprintln!("bot account unresolved");
        shutdown_exit(1);
    }
    eprintln!("bot account resolved");
    let mut engine = match Engine::spawn(&args.engine) {
        Some(e) => e,
        None => {
            eprintln!("engine binary missing");
            shutdown_exit(1);
        }
    };
    engine.send("uci");
    if !engine.expect("uciok", 5000) {
        eprintln!("engine handshake failed");
        shutdown_exit(1);
    }
    if Path::new(&args.model).exists() {
        engine.send(&format!("setoption name EvalFile value {}", args.model));
    }
    engine.send("isready");
    if !engine.expect("readyok", 5000) {
        eprintln!("engine not ready");
        shutdown_exit(1);
    }
    let bot_args = BotArgs {
        movetime: args.movetime,
        depth_cap: args.depth_cap,
        nodes_cap: args.nodes_cap,
    };
    let mut current = Game::empty();
    loop {
        if shutdown_requested() {
            break;
        }
        eprintln!("opening event stream");
        let mut stream = match client.spawn_stream("/api/stream/event") {
            Some(s) => s,
            None => {
                eprintln!("event stream spawn failed");
                thread::sleep(Duration::from_secs(5));
                continue;
            }
        };
        let done = event_loop(
            &client,
            &mut engine,
            &mut stream,
            &bot_args,
            &mut current,
            bot_user.as_deref(),
        );
        drop(stream);
        if done {
            break;
        }
        thread::sleep(Duration::from_secs(3));
    }
    drop(engine);
    eprintln!("bot loop stopped");
}
