//! The recursive alpha-beta node with TT bounds, check extension, and LMR.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::model::k3sg::K3sgModel;
use crate::core::model::k3sg_eval::evaluate_k3sg;
use crate::core::model::knn::KnnModel;
use crate::core::model::nnue::evaluate as evaluate_knn;
use crate::core::position::board::execution;
use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::position::movegen::generate;
use crate::core::search::negamax::path::{PLY_MAX, Path};
use crate::core::search::negamax::quiescence::quiescence;
use crate::core::search::ordering as ord;
use crate::core::search::table::{FLAG_EXACT, FLAG_LOWER, FLAG_UPPER, Table};
use crate::core::search::types::{NODE_STOP_INTERVAL, SearchStats};
use crate::core::types::types::*;

/// Scores within this margin of the infinite score are mate scores.
pub const MATE_MARGIN: i32x = 1000;

/// Halfmove clock that ends the game by the fifty-move rule.
const FIFTY_MOVE_LIMIT: u16x = 100;

/// Active static evaluation backend used at leaf and quiescence nodes.
#[derive(Clone, Copy)]
pub enum EvalBackend<'a> {
    /// Fallback handcrafted PSQT evaluation.
    Psqt,
    /// Legacy `KNN1` network.
    Knn(&'a KnnModel),
    /// Super-GM `K3SG` v2 Tri-Stream Cross-Gated network.
    K3sg(&'a K3sgModel),
}

/// Bundles the search context so the recursive node stays compact and `no_std`.
pub struct SearchCtx<'a> {
    /// Transposition table for positions reached in this search.
    pub table: &'a mut Table,
    /// Running node counter shared with the host budget.
    pub stats: &'a mut SearchStats,
    /// Line stack for repetition detection during the search.
    pub path: &'a mut Path,
    /// Active evaluation network or PSQT fallback.
    pub eval: EvalBackend<'a>,
    /// Node budget cap (0 = unlimited).
    pub nodes_max: u64x,
    /// Host-owned stop callback polled periodically.
    pub stop: fn() -> bool,
    /// Sticky abort flag preventing corrupted scores or TT writes on stop.
    pub stopped: boolx,
}

/// Evaluate `pos` using the configured backend in `ctx`.
#[inline(always)]
pub fn eval_position(pos: &Position, ctx: &SearchCtx) -> i32x {
    match ctx.eval {
        EvalBackend::K3sg(m) if m.loaded => evaluate_k3sg(m, pos),
        EvalBackend::Knn(m) if m.loaded => evaluate_knn(m, pos),
        _ => pos.score(),
    }
}

/// Poll stop conditions and latch `ctx.stopped`.
#[inline(always)]
pub fn check_abort(ctx: &mut SearchCtx) -> boolx {
    if ctx.stopped {
        return TRUE;
    }
    if ctx.nodes_max > 0 && ctx.stats.nodes >= ctx.nodes_max {
        ctx.stopped = TRUE;
        return TRUE;
    }
    if (ctx.stats.nodes & (NODE_STOP_INTERVAL - 1)) == 0 && (ctx.stop)() {
        ctx.stopped = TRUE;
        return TRUE;
    }
    FALSE
}

/// Search one node and return its score for the side to move.
pub fn negamax(
    pos: &mut Position,
    depth: u32x,
    alpha: i32x,
    beta: i32x,
    ply: u32x,
    ctx: &mut SearchCtx,
) -> i32x {
    ctx.stats.nodes += 1;
    if check_abort(ctx) {
        return 0;
    }
    if ply >= PLY_MAX {
        return eval_position(pos, ctx);
    }
    if pos.halfmove_clock >= FIFTY_MOVE_LIMIT || ctx.path.repeats(pos.key) {
        return 0;
    }

    ctx.path.push(pos.key, pos.halfmove_clock == 0);
    let score = node(pos, depth, alpha, beta, ply, ctx);
    ctx.path.pop();
    score
}

fn node(
    pos: &mut Position,
    mut depth: u32x,
    mut alpha: i32x,
    mut beta: i32x,
    ply: u32x,
    ctx: &mut SearchCtx,
) -> i32x {
    let in_check = pos.in_check();
    if in_check && ply < PLY_MAX - 2 && depth < 16 {
        depth += 1;
    }

    // Always extract TT best_move for ordering even when entry.depth < depth.
    let mut tt_move: u16x = 0;
    if let Option::Some(entry) = ctx.table.probe(pos.key) {
        tt_move = entry.best_move;
        if entry.depth as u32x >= depth && entry.score.abs() < SCORE_INF - MATE_MARGIN {
            match entry.flag {
                FLAG_EXACT => return entry.score,
                FLAG_LOWER => {
                    if entry.score > alpha {
                        alpha = entry.score;
                    }
                    if alpha >= beta {
                        return alpha;
                    }
                }
                FLAG_UPPER => {
                    if entry.score < beta {
                        beta = entry.score;
                    }
                    if alpha >= beta {
                        return beta;
                    }
                }
                _ => {}
            }
        }
    }

    if depth == 0 {
        return quiescence(pos, alpha, beta, ply, ctx);
    }

    let mut list = mv::MoveList::new();
    generate::generate_legal(pos, &mut list);
    if list.count == 0 {
        return if in_check { -mate_in(ply as i32x) } else { 0 };
    }
    ord::score_and_sort(pos, &mut list);
    if tt_move != 0 {
        move_to_front(&mut list, tt_move);
    }

    let alpha_start = alpha;
    let mut best_score = -SCORE_INF;
    let mut best_move: u16x = 0;
    let mut i = 0;
    while i < list.count {
        let m = list.moves[i];
        let is_quiet = !mv::is_capture(m) && !mv::is_promo(m);
        execution::do_move(pos, m);

        let score = if i == 0 {
            -negamax(pos, depth - 1, -beta, -alpha, ply + 1, ctx)
        } else {
            let mut red: u32x = 0;
            if depth >= 3 && i >= 4 && is_quiet && !in_check && !pos.in_check() {
                red = if i >= 10 && depth >= 5 { 2 } else { 1 };
            }
            let mut sc = -negamax(pos, depth - 1 - red, -(alpha + 1), -alpha, ply + 1, ctx);
            if !ctx.stopped && sc > alpha && red > 0 {
                sc = -negamax(pos, depth - 1, -(alpha + 1), -alpha, ply + 1, ctx);
            }
            if !ctx.stopped && sc > alpha && sc < beta {
                sc = -negamax(pos, depth - 1, -beta, -alpha, ply + 1, ctx);
            }
            sc
        };

        execution::undo_move(pos);
        if ctx.stopped {
            return 0;
        }
        i += 1;

        if score > best_score {
            best_score = score;
            best_move = m;
        }
        if score > alpha {
            alpha = score;
        }
        if alpha >= beta {
            break;
        }
    }

    let flag = if best_score >= beta {
        FLAG_LOWER
    } else if best_score <= alpha_start {
        FLAG_UPPER
    } else {
        FLAG_EXACT
    };
    if best_score.abs() < SCORE_INF - MATE_MARGIN {
        ctx.table.store(pos.key, best_score, depth as u16x, flag, best_move);
    }
    best_score
}

pub(crate) fn move_to_front(list: &mut mv::MoveList, m: u16x) {
    let mut i = 0;
    while i < list.count {
        if list.moves[i] == m {
            list.moves.swap(0, i);
            list.scores.swap(0, i);
            return;
        }
        i += 1;
    }
}
