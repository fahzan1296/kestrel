//! UCI command handling: dispatch, K3SG/KNN evaluation wiring, and clock management.

use std::io::Write;
use std::process;
use std::sync::atomic::Ordering;
use std::time::Instant;

use kestrel_core::core::position::board::move_::{FLAG_NONE, MoveList, move_to_uci, uci_to_move};
use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::board::square as sq;
use kestrel_core::core::position::execution::do_move;
use kestrel_core::core::position::fen::parse as fen_parse;
use kestrel_core::core::position::movegen::generate::generate_legal;
use kestrel_core::core::search::negamax::node::EvalBackend;
use kestrel_core::core::search::negamax::search_with_eval;
use kestrel_core::core::search::table::Table;
use kestrel_core::core::search::types::{SearchLimits, SearchStats};
use kestrel_core::core::types::types::u8x;

use crate::engine::state::{DEADLINE_MS, Engine, ModelStore, STOP_REQUESTED, now_ms, search_stopped};
use crate::protocol::{UciCommand, parse_command};

const STARTPOS_FEN: &[u8x] = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

fn set_position(pos: &mut Position, fen: Option<&str>) {
    match fen {
        Some(f) => {
            fen_parse(pos, f.as_bytes());
        }
        None => {
            fen_parse(pos, STARTPOS_FEN);
        }
    }
}

fn apply_moves(pos: &mut Position, moves: &[String]) {
    let mut list = MoveList::new();
    for text in moves {
        generate_legal(pos, &mut list);
        let mv = uci_to_move(text.as_bytes(), &list);
        if mv != FLAG_NONE {
            do_move(pos, mv);
        }
    }
}

fn print_line(line: &str) {
    let mut out = std::io::stdout();
    let _ = writeln!(out, "{line}");
    let _ = out.flush();
}

fn run_search(
    pos: &mut Position,
    table: &mut Table,
    models: &ModelStore,
    limits: &SearchLimits,
) {
    let eval = if models.k3sg.loaded {
        EvalBackend::K3sg(&models.k3sg)
    } else if models.knn.loaded {
        EvalBackend::Knn(&models.knn)
    } else {
        EvalBackend::Psqt
    };

    let mut stats = SearchStats::new();
    let start = Instant::now();
    let mut result = search_with_eval(pos, limits, search_stopped, table, &mut stats, eval);
    result.elapsed_ms = start.elapsed().as_millis() as u64;

    let best = if result.best_move == FLAG_NONE {
        let mut list = MoveList::new();
        generate_legal(pos, &mut list);
        if list.count == 0 {
            print_line("bestmove 0000");
            return;
        }
        list.moves[0]
    } else {
        result.best_move
    };

    let mut buf = [0u8; 6];
    let len = move_to_uci(best, &mut buf);
    let text = std::str::from_utf8(&buf[..len]).unwrap_or("0000");
    let ms = result.elapsed_ms.max(1);
    let nps = result.nodes.saturating_mul(1000) / ms;
    print_line(&format!(
        "info depth {} score cp {} nodes {} time {} nps {} pv {}",
        result.depth.max(1),
        result.score,
        result.nodes,
        ms,
        nps,
        text
    ));
    print_line(&format!("bestmove {text}"));
}

fn compute_budget_ms(
    turn: u8x,
    movetime: Option<u64>,
    wtime: Option<u64>,
    btime: Option<u64>,
) -> Option<u64> {
    if let Some(mt) = movetime {
        return Some(mt);
    }
    let rem = if turn == sq::COLOR_WHITE { wtime } else { btime };
    rem.map(|ms| (ms / 25).clamp(10, ms.saturating_sub(15).max(1)))
}

/// Dispatch one UCI command line.
pub fn handle_command(engine: &Engine, line: &str) {
    match parse_command(line) {
        UciCommand::Uci => {
            print_line("id name Kestrel 3 TSG-SGM");
            print_line("id author fahzan1296");
            print_line("option name EvalFile type string default models/kestrel-3-tsg-sgm.k3sg");
            print_line("uciok");
        }
        UciCommand::IsReady => {
            print_line("readyok");
        }
        UciCommand::UciNewGame => {
            engine.stop_and_join();
            let mut pos = engine.pos.lock().unwrap_or_else(|e| e.into_inner());
            set_position(&mut pos, None);
            drop(pos);
            let mut table = engine.table.lock().unwrap_or_else(|e| e.into_inner());
            *table = Table::new();
        }
        UciCommand::Quit => {
            engine.stop_and_join();
            process::exit(0);
        }
        UciCommand::Stop => {
            STOP_REQUESTED.store(true, Ordering::Relaxed);
        }
        UciCommand::Go {
            depth,
            movetime,
            wtime,
            btime,
            infinite,
            nodes,
        } => {
            engine.stop_and_join();
            STOP_REQUESTED.store(false, Ordering::Relaxed);
            let turn = engine.pos.lock().unwrap_or_else(|e| e.into_inner()).turn;
            let budget = compute_budget_ms(turn, movetime, wtime, btime);
            let deadline = budget.map_or(u64::MAX, |ms| now_ms() + ms);
            DEADLINE_MS.store(deadline, Ordering::Relaxed);
            let limits = SearchLimits {
                depth_max: depth.unwrap_or(0),
                nodes_max: nodes.unwrap_or(0),
                time_ms: 0,
                move_time_ms: budget.unwrap_or(0),
                infinite,
            };
            let pos = engine.pos.clone();
            let table = engine.table.clone();
            let models = engine.models.clone();
            let handle = std::thread::spawn(move || {
                let mut pos = pos.lock().unwrap_or_else(|e| e.into_inner());
                let mut table = table.lock().unwrap_or_else(|e| e.into_inner());
                let models = models.lock().unwrap_or_else(|e| e.into_inner());
                run_search(&mut pos, &mut table, &models, &limits);
            });
            let mut guard = engine.search_handle.lock().unwrap_or_else(|e| e.into_inner());
            *guard = Some(handle);
        }
        UciCommand::Position { fen, moves } => {
            engine.stop_and_join();
            let mut pos = engine.pos.lock().unwrap_or_else(|e| e.into_inner());
            set_position(&mut pos, fen.as_deref());
            apply_moves(&mut pos, &moves);
        }
        UciCommand::SetOption { name, value } => {
            if name.eq_ignore_ascii_case("EvalFile") && !value.is_empty() {
                engine.stop_and_join();
                if let Ok(bytes) = std::fs::read(&value) {
                    engine.load_model(&bytes);
                }
            }
        }
        UciCommand::Unknown(_) => {}
    }
}
