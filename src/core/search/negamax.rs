//! Alpha-beta search with iterative deepening and principal-variation search.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod node;
pub mod path;
pub mod quiescence;

use crate::core::position::board::execution;
use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::position::movegen::generate;
use crate::core::search::negamax::node::{EvalBackend, SearchCtx, move_to_front, negamax};
use crate::core::search::negamax::path::{PLY_MAX, Path};
use crate::core::search::ordering as ord;
use crate::core::search::table::Table;
use crate::core::search::types::{SearchLimits, SearchResult, SearchStats};
use crate::core::types::types::*;

/// Iterative deepening driver using PSQT evaluation (backwards-compatible entry).
pub fn search(
    pos: &mut Position,
    limits: &SearchLimits,
    stop: fn() -> bool,
    table: &mut Table,
    stats: &mut SearchStats,
) -> SearchResult {
    search_with_eval(pos, limits, stop, table, stats, EvalBackend::Psqt)
}

/// Iterative deepening driver honouring depth, node, stop, and neural eval backend.
pub fn search_with_eval(
    pos: &mut Position,
    limits: &SearchLimits,
    stop: fn() -> bool,
    table: &mut Table,
    stats: &mut SearchStats,
    eval: EvalBackend<'_>,
) -> SearchResult {
    let mut result = SearchResult::new();
    table.next_generation();

    let mut list = mv::MoveList::new();
    generate::generate_legal(pos, &mut list);
    if list.count == 0 {
        result.score = if pos.in_check() { -mate_in(0) } else { 0 };
        return result;
    }
    ord::score_and_sort(pos, &mut list);

    let mut path = Path::new();
    path.push(pos.key, FALSE);

    let mut ctx = SearchCtx {
        table,
        stats,
        path: &mut path,
        eval,
        nodes_max: limits.nodes_max,
        stop,
        stopped: FALSE,
    };

    let max_depth = if limits.depth_max > 0 {
        limits.depth_max
    } else {
        PLY_MAX
    };

    let mut depth: u32x = 1;
    while depth <= max_depth {
        if ctx.stopped || stop() {
            break;
        }
        if limits.nodes_max > 0 && ctx.stats.nodes >= limits.nodes_max {
            break;
        }
        if result.best_move != mv::FLAG_NONE {
            move_to_front(&mut list, result.best_move);
        }

        let mut best = mv::FLAG_NONE;
        let mut best_score = 0;
        let mut alpha = -SCORE_INF;
        let mut i = 0;
        while i < list.count {
            if ctx.stopped || stop() {
                ctx.stopped = TRUE;
                break;
            }
            let m = list.moves[i];
            execution::do_move(pos, m);
            let score = if i == 0 {
                -negamax(pos, depth - 1, -SCORE_INF, SCORE_INF, 1, &mut ctx)
            } else {
                let scout = -negamax(pos, depth - 1, -(alpha + 1), -alpha, 1, &mut ctx);
                if !ctx.stopped && scout > alpha && scout < SCORE_INF {
                    -negamax(pos, depth - 1, -SCORE_INF, -alpha, 1, &mut ctx)
                } else {
                    scout
                }
            };
            execution::undo_move(pos);
            i += 1;
            if score > best_score {
                best_score = score;
                best = m;
            }
            if score > alpha {
                alpha = score;
            }
            if ctx.stopped {
                break;
            }
        }
        if ctx.stopped && i == 0 {
            break;
        }
        result.best_move = best;
        result.score = best_score;
        result.depth = depth;
        result.nodes = ctx.stats.nodes;
        result.pv[0] = best;
        result.pv_len = 1;
        if alpha >= SCORE_INF {
            break;
        }
        if ctx.stopped {
            break;
        }
        if best_score.abs() > SCORE_INF - node::MATE_MARGIN {
            break;
        }
        depth += 1;
    }
    result
}
