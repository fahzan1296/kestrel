//! Quiescence search: stand-pat plus capture and promotion chains.
//!
//! Scores stay relative to the side to move at the node, so the caller
//! negates the result exactly like the main search does.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::position::board::execution;
use crate::core::position::board::move_ as mv;
use crate::core::position::board::position::Position;
use crate::core::position::movegen::generate;
use crate::core::search::negamax::node::{SearchCtx, check_abort, eval_position};
use crate::core::search::negamax::path::PLY_MAX;
use crate::core::search::ordering as ord;
use crate::core::types::types::*;

/// Search captures and promotions until the position is quiet.
pub fn quiescence(
    pos: &mut Position,
    mut alpha: i32x,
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

    let in_check = pos.in_check();
    let mut best_score = -SCORE_INF;
    if !in_check {
        let stand_pat = eval_position(pos, ctx);
        if stand_pat >= beta {
            return stand_pat;
        }
        best_score = stand_pat;
        if stand_pat > alpha {
            alpha = stand_pat;
        }
    }

    let mut list = mv::MoveList::new();
    generate::generate_legal(pos, &mut list);
    if list.count == 0 {
        return if in_check { -mate_in(ply as i32x) } else { 0 };
    }
    ord::score_and_sort(pos, &mut list);

    let mut i = 0;
    while i < list.count {
        let m = list.moves[i];
        i += 1;
        if !in_check && !mv::is_capture(m) && !mv::is_promo(m) {
            continue;
        }
        execution::do_move(pos, m);
        let score = -quiescence(pos, -beta, -alpha, ply + 1, ctx);
        execution::undo_move(pos);
        if ctx.stopped {
            return 0;
        }
        if score >= beta {
            return score;
        }
        if score > best_score {
            best_score = score;
        }
        if score > alpha {
            alpha = score;
        }
    }
    best_score
}
