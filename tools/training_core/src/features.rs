//! Feature extraction: FEN to 770 piece-square feature indices.

use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::fen::parse;

/// Total number of input features (64 squares × 12 piece types = 768, plus 2 for side-to-move = 770).
pub const FEATURE_COUNT: usize = 770;

/// Feature indices for the two side-to-move features.
pub const SIDE_TO_MOVE_WHITE: usize = 768;
pub const SIDE_TO_MOVE_BLACK: usize = 769;

/// Extract active feature indices from a FEN string.
///
/// Returns a sorted vector of active feature indices. The features are:
/// - 0..767: piece-square features (piece * 64 + square)
///   - piece = color * 6 + kind (0..11)
///   - square = 0..63 (a1=0, h8=63)
/// - 768: side to move is white
/// - 769: side to move is black
///
/// Extract active feature indices from a FEN string.
///
// Returns a sorted vector of active feature indices. The features are:
/// - 0..767: piece-square features (piece * 64 + square)
///   - piece = color * 6 + kind (0..11)
///   - square = 0..63 (a1=0, h8=63)
/// - 768: side to move is white
/// - 769: side to move is black
pub fn extract_features(fen: &[u8]) -> Vec<usize> {
    let mut pos = Position::new();
    if !parse(&mut pos, fen) {
        panic!("Failed to parse FEN: {}", core::str::from_utf8(fen).unwrap_or("invalid utf8"));
    }
    extract_features_from_position(&pos)
}

/// Extract active feature indices from a Position.
pub fn extract_features_from_position(pos: &Position) -> Vec<usize> {
    let mut features = Vec::with_capacity(32); // typical active features ~32

    // Piece-square features: iterate 12 piece types and their bitboards
    for (piece_type, &bb_init) in pos.by_piece.iter().enumerate() {
        let mut bb = bb_init;
        while bb != 0 {
            let sq = bb.trailing_zeros() as usize;
            bb &= bb - 1;
            let feature_idx = piece_type * 64 + sq;
            features.push(feature_idx);
        }
    }

    // Side-to-move feature
    if pos.turn == kestrel_core::core::position::board::square::COLOR_WHITE {
        features.push(SIDE_TO_MOVE_WHITE);
    } else {
        features.push(SIDE_TO_MOVE_BLACK);
    }

    features.sort_unstable();
    features
}

/// Convert active feature indices to a dense input vector (for training).
pub fn features_to_input(active: &[usize]) -> [f32; FEATURE_COUNT] {
    let mut input = [0.0f32; FEATURE_COUNT];
    for &idx in active {
        if idx < FEATURE_COUNT {
            input[idx] = 1.0;
        }
    }
    input
}

/// Verify feature count matches the model expectation.
pub const fn verify_feature_count() -> bool {
    FEATURE_COUNT == kestrel_core::core::model::knn::FEATURES
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_start_position_features() {
        let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
        let features = extract_features(fen);

        // Should have 32 pieces + 1 side-to-move = 33 features
        assert_eq!(features.len(), 33);
        assert!(features.contains(&SIDE_TO_MOVE_WHITE));
        assert!(!features.contains(&SIDE_TO_MOVE_BLACK));

        // Check a few known pieces
        // White pawns on rank 2 (squares 8-15), piece = 0*6+0 = 0
        for sq in 8..16 {
            assert!(features.contains(&sq), "white pawn on {}", sq);
        }
        // Black pawns on rank 7 (squares 48-55), piece = 1*6+0 = 6
        for sq in 48..56 {
            assert!(features.contains(&(6 * 64 + sq)), "black pawn on {}", sq);
        }
    }

    #[test]
    fn test_side_to_move_black() {
        let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1";
        let features = extract_features(fen);
        assert!(features.contains(&SIDE_TO_MOVE_BLACK));
        assert!(!features.contains(&SIDE_TO_MOVE_WHITE));
    }

    #[test]
    fn test_feature_count_constant() {
        assert!(verify_feature_count());
        assert_eq!(FEATURE_COUNT, 770);
    }

    #[test]
    fn test_features_to_input() {
        let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
        let features = extract_features(fen);
        let input = features_to_input(&features);

        let mut sum = 0.0f32;
        for &v in &input {
            sum += v;
        }
        assert_eq!(sum, 33.0); // 32 pieces + 1 side-to-move
    }

    #[test]
    fn test_deterministic() {
        let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
        let f1 = extract_features(fen);
        let f2 = extract_features(fen);
        assert_eq!(f1, f2);
    }
}