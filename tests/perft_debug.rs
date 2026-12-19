// Temporary diagnostic: per-root subtree counts. DELETE AFTER USE.
use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::board::move_ as mv;
use kestrel_core::core::position::board::execution::{do_move, undo_move};
use kestrel_core::core::position::fen;
use kestrel_core::core::position::movegen::{generate_legal, perft};

#[test]
fn perft_debug_root() {
    let cases: &[(&str, u8)] = &[
        ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", 3),
        ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", 3),
        ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", 2),
    ];
    for (fen, depth) in cases {
        let mut pos = Position::new();
        assert!(fen::parse(&mut pos, fen.as_bytes()));
        let mut list = mv::MoveList::new();
        generate_legal(&pos, &mut list);
        let mut total: u64 = 0;
        for &m in list.moves.iter().take(list.count) {
            let _ = do_move(&mut pos, m);
            let n = perft(&mut pos, depth - 1) as u64;
            undo_move(&mut pos);
            total += n;
            println!(
                "DEBUG {} {} flag={} d{} = {}",
                mv::move_from(m),
                mv::move_to(m),
                mv::move_flag(m),
                depth,
                n
            );
        }
        println!("DEBUG TOTAL d{} = {}", depth, total);
    }
}
