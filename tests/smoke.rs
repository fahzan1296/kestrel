//! Smoke tests for basic functionality.

use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::board::move_::{MoveList, FLAG_NONE, move_to_uci, uci_to_move};
use kestrel_core::core::position::movegen::generate::generate_legal;
use kestrel_core::core::position::fen::{parse};
use kestrel_core::core::position::board::execution::{do_move, undo_move};

#[test]
fn fen_parse_startpos() {
    let mut pos = Position::new();
    let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    let ok = parse(&mut pos, fen);
    assert!(ok, "FEN parse should succeed");
}

#[test]
fn move_encoding_roundtrip() {
    let mut pos = Position::new();
    let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    let ok = parse(&mut pos, fen);
    assert!(ok);

    let mut list = MoveList::new();
    generate_legal(&pos, &mut list);
    assert!(list.count > 0, "should have legal moves");

    for i in 0..list.count {
        let m = list.moves[i];
        let mut buf = [0u8; 6];
        let len = move_to_uci(m, &mut buf);
        let uci = std::str::from_utf8(&buf[..len]).expect("valid utf8");

        let parsed = uci_to_move(uci.as_bytes(), &list);
        assert_ne!(parsed, FLAG_NONE, "uci_to_move should find the move: {}", uci);
        assert_eq!(parsed, m, "round-trip move encoding should match");
    }
}

#[test]
fn make_undo_move() {
    let mut pos = Position::new();
    let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    let ok = parse(&mut pos, fen);
    assert!(ok);

    let mut list = MoveList::new();
    generate_legal(&pos, &mut list);
    assert!(list.count > 0);

    let m = list.moves[0];
    let key_before = pos.key;
    let turn_before = pos.turn;

    do_move(&mut pos, m);
    assert_ne!(pos.key, key_before, "key should change after move");
    assert_ne!(pos.turn, turn_before, "turn should change after move");

    undo_move(&mut pos);
    assert_eq!(pos.key, key_before, "key should restore after undo");
    assert_eq!(pos.turn, turn_before, "turn should restore after undo");
}