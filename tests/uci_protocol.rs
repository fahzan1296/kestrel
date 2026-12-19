//! UCI protocol parsing tests.

use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::fen::{parse as fen_parse, render as fen_render};
use kestrel_core::core::position::board::move_::{move_to_uci, uci_to_move, MoveList};
use kestrel_core::core::model::knn::{validate as knn_validate};


#[path = "../src/uci/protocol.rs"]
mod protocol;

#[test]
fn test_parse_uci_move_valid() {
    assert_eq!(protocol::parse_uci_move("e2e4"), Some((12, 28, None)));
    assert_eq!(protocol::parse_uci_move("e7e8q"), Some((52, 60, Some('q'))));
    assert_eq!(protocol::parse_uci_move("a1h8"), Some((0, 63, None)));
}

#[test]
fn test_parse_uci_move_invalid() {
    assert_eq!(protocol::parse_uci_move("e2"), None);
    assert_eq!(protocol::parse_uci_move("i2e4"), None);
    assert_eq!(protocol::parse_uci_move("e2i4"), None);
    assert_eq!(protocol::parse_uci_move("e2e4x"), None);
}

#[test]
fn test_format_uci_move() {
    assert_eq!(protocol::format_uci_move(12, 28, None), "e2e4");
    assert_eq!(protocol::format_uci_move(52, 60, Some('q')), "e7e8q");
    assert_eq!(protocol::format_uci_move(0, 63, None), "a1h8");
}

#[test]
fn test_parse_uci_command_uci() {
    assert_eq!(protocol::parse_command("uci"), protocol::UciCommand::Uci);
    assert_eq!(protocol::parse_command("  uci  "), protocol::UciCommand::Uci);
}

#[test]
fn test_parse_uci_command_isready() {
    assert_eq!(protocol::parse_command("isready"), protocol::UciCommand::IsReady);
}

#[test]
fn test_parse_uci_command_ucinewgame() {
    assert_eq!(protocol::parse_command("ucinewgame"), protocol::UciCommand::UciNewGame);
}

#[test]
fn test_parse_uci_command_position_startpos() {
    match protocol::parse_command("position startpos") {
        protocol::UciCommand::Position { fen, moves } => {
            assert!(fen.is_none());
            assert!(moves.is_empty());
        }
        _ => panic!("expected Position"),
    }
}

#[test]
fn test_parse_uci_command_position_startpos_moves() {
    match protocol::parse_command("position startpos moves e2e4 e7e5") {
        protocol::UciCommand::Position { fen, moves } => {
            assert!(fen.is_none());
            assert_eq!(moves, vec!["e2e4", "e7e5"]);
        }
        _ => panic!("expected Position"),
    }
}

#[test]
fn test_parse_uci_command_position_fen() {
    let fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    match protocol::parse_command(&format!("position fen {}", fen)) {
        protocol::UciCommand::Position { fen: f, moves } => {
            assert_eq!(f, Some(fen.to_string()));
            assert!(moves.is_empty());
        }
        _ => panic!("expected Position"),
    }
}

#[test]
fn test_parse_uci_command_go_depth() {
    match protocol::parse_command("go depth 10") {
        protocol::UciCommand::Go { depth, movetime, wtime, btime, infinite, nodes } => {
            assert_eq!(depth, Some(10));
            assert!(movetime.is_none());
            assert!(wtime.is_none());
            assert!(btime.is_none());
            assert!(!infinite);
            assert!(nodes.is_none());
        }
        _ => panic!("expected Go"),
    }
}

#[test]
fn test_parse_uci_command_go_movetime() {
    match protocol::parse_command("go movetime 5000") {
        protocol::UciCommand::Go { depth, movetime, wtime, btime, infinite, nodes } => {
            assert!(depth.is_none());
            assert_eq!(movetime, Some(5000));
            assert!(wtime.is_none());
            assert!(btime.is_none());
            assert!(!infinite);
            assert!(nodes.is_none());
        }
        _ => panic!("expected Go"),
    }
}

#[test]
fn test_parse_uci_command_go_infinite() {
    match protocol::parse_command("go infinite") {
        protocol::UciCommand::Go { depth, movetime, wtime, btime, infinite, nodes } => {
            assert!(depth.is_none());
            assert!(movetime.is_none());
            assert!(wtime.is_none());
            assert!(btime.is_none());
            assert!(infinite);
            assert!(nodes.is_none());
        }
        _ => panic!("expected Go"),
    }
}

#[test]
fn test_parse_uci_command_stop() {
    assert_eq!(protocol::parse_command("stop"), protocol::UciCommand::Stop);
}

#[test]
fn test_parse_uci_command_quit() {
    assert_eq!(protocol::parse_command("quit"), protocol::UciCommand::Quit);
}

#[test]
fn test_parse_uci_command_setoption() {
    match protocol::parse_command("setoption name Hash value 128") {
        protocol::UciCommand::SetOption { name, value } => {
            assert_eq!(name, "Hash");
            assert_eq!(value, "128");
        }
        _ => panic!("expected SetOption"),
    }
}

#[test]
fn test_fen_roundtrip_startpos() {
    let mut pos = Position::new();
    let start_fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    assert!(fen_parse(&mut pos, start_fen));
    let mut buf = [0u8; 96];
    let len = fen_render(&pos, &mut buf);
    let rendered = std::str::from_utf8(&buf[..len]).unwrap();
    assert_eq!(rendered, std::str::from_utf8(start_fen).unwrap());
}

#[test]
fn test_move_encoding_roundtrip() {
    let mov = (12u16) | ((28u16) << 6);
    let mut buf = [0u8; 6];
    let len = move_to_uci(mov, &mut buf);
    let uci = std::str::from_utf8(&buf[..len]).unwrap();
    let mut move_list = MoveList::new();
    move_list.push(mov);
    let parsed = uci_to_move(uci.as_bytes(), &move_list);
    assert_eq!(parsed, mov);
    assert_eq!(protocol::format_uci_move(12, 28, None), uci);
}


#[test]
fn test_knn_validate_and_load() {
    let garbage = b"GARBAGE";
    assert!(knn_validate(garbage).is_none());

    let too_short = b"KNN1";
    assert!(knn_validate(too_short).is_none());

    let mut valid = vec![0u8; 816];
    valid[0..4].copy_from_slice(b"KNN1");
    valid[4..8].copy_from_slice(&1u32.to_le_bytes());
    valid[8..12].copy_from_slice(&1u32.to_le_bytes());
    valid[12..16].copy_from_slice(&770u32.to_le_bytes());
    valid[16..20].copy_from_slice(&1u32.to_le_bytes());
    valid[20..24].copy_from_slice(&1u32.to_le_bytes());
    valid[24..28].copy_from_slice(&1u32.to_le_bytes());
    valid[28..32].copy_from_slice(&1u32.to_le_bytes());
    assert_eq!(knn_validate(&valid), Some(1));

    let mut wrong_len = vec![0u8; 32];
    wrong_len[0..4].copy_from_slice(b"KNN1");
    wrong_len[4..8].copy_from_slice(&1u32.to_le_bytes());
    wrong_len[8..12].copy_from_slice(&1u32.to_le_bytes());
    wrong_len[12..16].copy_from_slice(&770u32.to_le_bytes());
    wrong_len[16..20].copy_from_slice(&1u32.to_le_bytes());
    wrong_len[20..24].copy_from_slice(&1u32.to_le_bytes());
    wrong_len[24..28].copy_from_slice(&1u32.to_le_bytes());
    wrong_len[28..32].copy_from_slice(&1u32.to_le_bytes());
    assert!(knn_validate(&wrong_len).is_none());
}
