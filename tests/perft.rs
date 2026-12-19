//! Perft test: verify move generation counts against published reference values.

use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::fen;
use kestrel_core::core::position::movegen;

#[test]
fn perft_startpos() {
    let tests = [
        (1, 20u64),
        (2, 400u64),
        (3, 8902u64),
        (4, 197281u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}

#[test]
fn perft_kiwipete() {
    let tests = [
        (1, 48u64),
        (2, 2039u64),
        (3, 97862u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}

#[test]
fn perft_position3() {
    let tests = [
        (1, 14u64),
        (2, 191u64),
        (3, 2812u64),
        (4, 43238u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}

#[test]
fn perft_position4() {
    let tests = [
        (1, 6u64),
        (2, 264u64),
        (3, 9467u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}

#[test]
fn perft_position5() {
    let tests = [
        (1, 44u64),
        (2, 1486u64),
        (3, 62379u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}

#[test]
fn perft_position6() {
    let tests = [
        (1, 46u64),
        (2, 2079u64),
        (3, 89890u64),
    ];
    
    for (depth, expected) in tests {
        let mut pos = Position::new();
        let fen_str = b"r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10";
        assert!(fen::parse(&mut pos, fen_str));
        let result = movegen::perft(&mut pos, depth);
        assert_eq!(result, expected);
    }
}