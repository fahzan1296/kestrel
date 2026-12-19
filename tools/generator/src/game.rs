use kestrel_core::core::position::board::execution::do_move;
use kestrel_core::core::position::board::move_::MoveList;
use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::fen::{parse, render};
use kestrel_core::core::position::movegen::generate::generate_legal;
use kestrel_core::core::search::negamax::search;
use kestrel_core::core::search::table::Table;
use kestrel_core::core::search::types::{SearchLimits, SearchResult, SearchStats};
use kestrel_training_core::dataset::Record;

use crate::rng::SplitMix64;

const MAX_PLY: u32 = 254;

fn never_stop() -> bool {
    false
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[allow(dead_code)]
pub enum GameResult {
    Unfinished = 0,
    WhiteWin = 1,
    BlackWin = 2,
    Draw = 3,
}

pub fn play_game(
    rng: &mut SplitMix64,
    depth: u8,
    ply_random: u32,
) -> Option<(Vec<Record>, GameResult)> {
    let mut pos = Position::new();
    parse(&mut pos, b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");

    let mut table = Table::new();
    let mut records = Vec::new();
    let mut ply = 0u32;

    loop {
        let mut moves = MoveList::new();
        generate_legal(&pos, &mut moves);

        if moves.count == 0 {
            let result = if pos.in_check() {
                if pos.turn == 0 {
                    GameResult::BlackWin
                } else {
                    GameResult::WhiteWin
                }
            } else {
                GameResult::Draw
            };
            return Some((records, result));
        }

        if ply >= MAX_PLY {
            return None;
        }

        let chosen_move = if ply < ply_random {
            let idx = rng.next_range(moves.count as u32) as usize;
            moves.moves[idx]
        } else {
            let limits = SearchLimits {
                depth_max: depth as u32,
                nodes_max: 0,
                time_ms: 0,
                move_time_ms: 0,
                infinite: false,
            };
            let mut stats = SearchStats::new();
            let result: SearchResult = search(&mut pos, &limits, never_stop, &mut table, &mut stats);
            if result.best_move != 0x4000 {
                result.best_move
            } else {
                let idx = rng.next_range(moves.count as u32) as usize;
                moves.moves[idx]
            }
        };

        let mut fen_buf = [0u8; 96];
        let mut fen_out = [0u8; 96];
        let len = render(&pos, &mut fen_out);
        fen_buf[..len.min(95)].copy_from_slice(&fen_out[..len.min(95)]);

        let record = Record {
            key: pos.key,
            fen: fen_buf,
            score_cp: 0,
            side_to_move: pos.turn,
            game_result: 0,
            ply: ply as u8,
            _pad: [0; 5],
        };
        records.push(record);

        do_move(&mut pos, chosen_move);
        ply += 1;
    }
}
