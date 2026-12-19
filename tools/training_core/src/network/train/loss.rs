//! Loss targets and record feature helpers.

use crate::dataset::{GameResult, Record};

pub(super) fn result_to_wdl_class(result: GameResult, side_to_move: u8) -> usize {
    match result {
        GameResult::WhiteWin => {
            if side_to_move == 0 { 0 } else { 2 }
        }
        GameResult::BlackWin => {
            if side_to_move == 1 { 0 } else { 2 }
        }
        GameResult::Draw => 1,
        GameResult::Unfinished => 1,
    }
}

pub(super) fn parse_record_fen(record: &Record) -> String {
    let end = record.fen.iter().position(|&b| b == 0).unwrap_or(96);
    core::str::from_utf8(&record.fen[..end]).unwrap_or("").to_string()
}

pub(super) fn extract_record_features(record: &Record) -> Vec<usize> {
    let fen = parse_record_fen(record);
    crate::features::extract_features(fen.as_bytes())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dataset::GameResult;

    #[test]
    fn test_result_to_wdl_class() {
        assert_eq!(result_to_wdl_class(GameResult::WhiteWin, 0), 0);
        assert_eq!(result_to_wdl_class(GameResult::WhiteWin, 1), 2);
        assert_eq!(result_to_wdl_class(GameResult::BlackWin, 1), 0);
        assert_eq!(result_to_wdl_class(GameResult::BlackWin, 0), 2);
        assert_eq!(result_to_wdl_class(GameResult::Draw, 0), 1);
        assert_eq!(result_to_wdl_class(GameResult::Draw, 1), 1);
    }
}
