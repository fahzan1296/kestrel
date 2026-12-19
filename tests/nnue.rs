//! NNUE/KNN model tests.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]
#![allow(missing_docs)]
#![allow(clippy::cast_possible_truncation, clippy::cast_possible_wrap)]

use kestrel_core::core::types::types::TRUE;
use kestrel_core::core::model::knn::{validate, load_into, KnnModel, FEATURES};
use kestrel_core::core::model::k3sg::{K3_FILE_LEN, K3sgModel, load_into as load_k3sg, validate as validate_k3sg};
use kestrel_core::core::model::k3sg_eval::evaluate_k3sg;
use kestrel_core::core::model::nnue::evaluate;
use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::position::fen::parse;
use kestrel_core::core::types::types::{u8x, usizex, u32x, i32x};
fn shipped_bytes() -> Vec<u8x> {
    std::fs::read("models/kestrel-1.knn").expect("could not read models/kestrel-1.knn")
}

fn le32(data: &[u8x], offset: usizex) -> u32x {
    (data[offset] as u32x)
        | ((data[offset + 1] as u32x) << 8)
        | ((data[offset + 2] as u32x) << 16)
        | ((data[offset + 3] as u32x) << 24)
}

fn valid_model_bytes(hidden: usizex) -> Vec<u8x> {
    let mut data = Vec::with_capacity(32 + FEATURES * hidden + 4 * hidden + 2 * hidden + 8);
    data.extend_from_slice(b"KNN1");
    data.extend_from_slice(&1u32.to_le_bytes());
    data.extend_from_slice(&(hidden as u32).to_le_bytes());
    data.extend_from_slice(&770u32.to_le_bytes());
    data.extend_from_slice(&1u32.to_le_bytes());
    data.extend_from_slice(&1048576u32.to_le_bytes());
    data.extend_from_slice(&0i32.to_le_bytes());
    data.extend_from_slice(&1048576u32.to_le_bytes());
    let w1_len = FEATURES * hidden;
    data.extend(vec![0u8; w1_len]);
    data.extend(vec![0u8; hidden * 4]);
    data.extend(vec![0u8; 2 * hidden]);
    data.extend(vec![0u8; 8]);
    data
}

fn synthetic_model() -> Vec<u8x> {
    let hidden: usizex = 4;
    let mut data = valid_model_bytes(hidden);
    let w1_off = 32;
    data[w1_off + 12 * hidden] = 1;
let w2_off = 32 + FEATURES * hidden + hidden * 4;
    data[w2_off] = 1;
    data
}

#[test]
fn knn1_shipped_header_fields() {
    let data = shipped_bytes();
    assert!(validate(&data).is_some(), "shipped KNN1 header must be valid");
    assert_eq!(le32(&data, 8), 128, "hidden width must be 128");
    assert_eq!(le32(&data, 12), 770, "feature count must be 770");
    assert_eq!(le32(&data, 16), 14159, "scale1 must be 14159");
    assert_eq!(le32(&data, 20), 13202, "scale2 must be 13202");
    assert_eq!(le32(&data, 24) as i32x, -88781, "output weight must be -88781");
    assert_eq!(le32(&data, 28), 400, "cp clip must be 400");
}

#[test]
fn knn1_shipped_file_size() {
    let data = shipped_bytes();
    let expected = 32 + 770 * 128 + 4 * 128 + 2 * 128 + 8;
    assert_eq!(data.len(), 99368, "shipped model file must be 99368 bytes");
    assert_eq!(data.len(), expected, "file size must match header layout");
}

#[test]
fn knn_load_shipped_model() {
    let data = shipped_bytes();
    let mut model = KnnModel::empty();
    assert!(load_into(&data, &mut model), "shipped model should load");
    assert_eq!(model.loaded, TRUE, "loaded model must be marked loaded");
    assert_eq!(model.hidden, 128, "hidden width must be 128");
    assert_eq!(model.scale1, 14159, "scale1 must be 14159");
    assert_eq!(model.scale2, 13202, "scale2 must be 13202");
    assert_eq!(model.output_weight, -88781, "output weight must be -88781");
    assert_eq!(model.cp_clip, 400, "cp clip must be 400");
}

#[test]
fn knn_evaluate_startpos_deterministic() {
    let data = shipped_bytes();
    let mut model = KnnModel::empty();
    assert!(load_into(&data, &mut model), "shipped model should load");
    let mut pos = Position::new();
    let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    assert_eq!(parse(&mut pos, fen), TRUE, "start position FEN must parse");
    let first = evaluate(&model, &pos);
    let second = evaluate(&model, &pos);
    assert_eq!(first, second, "white-to-move evaluation must be deterministic");
    let mut black = Position::new();
    let fenb = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1";
    assert_eq!(parse(&mut black, fenb), TRUE, "black-to-move FEN must parse");
    let third = evaluate(&model, &black);
    let fourth = evaluate(&model, &black);
    assert_eq!(third, fourth, "black-to-move evaluation must be deterministic");
    println!("knn startpos white-to-move cp: {}", first);
    println!("knn startpos black-to-move cp: {}", third);
}

#[test]
fn knn_feature_mapping_and_mirroring() {
    let mut model = KnnModel::empty();
    assert!(load_into(&synthetic_model(), &mut model), "synthetic model should load");
    let mut pos = Position::new();

    assert_eq!(parse(&mut pos, b"8/8/8/8/8/8/4P3/8 w - 0 1"), TRUE, "first FEN must parse");
    assert_eq!(evaluate(&model, &pos), 1, "white pawn on e2 maps to feature 12");

    assert_eq!(parse(&mut pos, b"8/4p3/8/8/8/8/8/8 b - 0 1"), TRUE, "second FEN must parse");
    assert_eq!(evaluate(&model, &pos), 1, "black pawn on e7 mirrors to feature 12");

    assert_eq!(parse(&mut pos, b"8/8/8/8/8/4P3/8/8 w - 0 1"), TRUE, "third FEN must parse");
    assert_eq!(evaluate(&model, &pos), 0, "e3 maps to a different feature");

    parse(&mut pos, b"8/8/8/8/8/8/4p3/8 w - 0 1");
    assert_eq!(evaluate(&model, &pos), 0, "opponent colour maps elsewhere");
}

#[test]
fn knn1_rejects_bad_magic() {
    let mut header = valid_model_bytes(4);
    header[0] = b'X';
    assert!(validate(&header).is_none(), "bad magic must be rejected");
    let mut model = KnnModel::empty();
    assert!(!load_into(&header, &mut model), "bad magic must be rejected");
}

#[test]
fn knn1_rejects_bad_version() {
    let mut header = valid_model_bytes(4);
    header[4] = 2;
    assert!(validate(&header).is_none(), "bad version must be rejected");
}

#[test]
fn knn1_rejects_zero_hidden() {
    let header = valid_model_bytes(0);
    assert!(validate(&header).is_none(), "zero hidden width must be rejected");
}

#[test]
fn knn1_rejects_bad_features() {
    let mut header = valid_model_bytes(4);
    header[12] = 0;
    assert!(validate(&header).is_none(), "wrong feature count must be rejected");
}

#[test]
fn knn1_rejects_zero_and_negative_scales() {
    let mut header = valid_model_bytes(4);
    header[16] = 0;
    assert!(validate(&header).is_none(), "zero scale1 must be rejected");
    let mut model = KnnModel::empty();
    assert!(!load_into(&header, &mut model), "zero scale1 must be rejected");

    let mut header = valid_model_bytes(4);
    header[20] = 255;
    header[21] = 255;
    header[22] = 255;
    header[23] = 255;
    assert!(validate(&header).is_none(), "negative scale2 must be rejected");
    let mut model = KnnModel::empty();
    assert!(!load_into(&header, &mut model), "negative scale2 must be rejected");
}

#[test]
fn knn1_rejects_wrong_length() {
    let base = valid_model_bytes(4);
    let mut truncated = base.clone();
    truncated.truncate(base.len() - 1);
    assert!(validate(&truncated).is_none(), "truncated file must be rejected");
    let mut model = KnnModel::empty();
    assert!(!load_into(&truncated, &mut model), "truncated file must be rejected");

    let mut extended = base.clone();
    extended.push(0);
    assert!(validate(&extended).is_none(), "file with trailing bytes must be rejected");
    let mut model = KnnModel::empty();
    assert!(!load_into(&extended, &mut model), "file with trailing bytes must be rejected");
}

#[test]
fn k3sg_shipped_file_validate_and_rejects() {
    let data = std::fs::read("models/kestrel-3-tsg-sgm.k3sg").expect("read k3sg");
    assert_eq!(data.len(), K3_FILE_LEN);
    assert!(validate_k3sg(&data), "shipped K3SG model must validate");
    let mut bad = data[..64].to_vec();
    bad[0] = b'X';
    assert!(!validate_k3sg(&bad));
    assert!(!validate_k3sg(&data[..K3_FILE_LEN - 1]));
}

#[test]
fn k3sg_load_and_evaluate_positions() {
    let data = std::fs::read("models/kestrel-3-tsg-sgm.k3sg").expect("read k3sg");
    let layout = std::alloc::Layout::new::<K3sgModel>();
    let ptr = unsafe { std::alloc::alloc_zeroed(layout) as *mut K3sgModel };
    assert!(!ptr.is_null());
    let mut model = unsafe { Box::from_raw(ptr) };
    assert!(load_k3sg(&data, &mut model));
    assert!(model.loaded);

    let mut start = Position::new();
    assert_eq!(parse(&mut start, b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"), TRUE);
    let e_start = evaluate_k3sg(&model, &start);
    assert_eq!(e_start, evaluate_k3sg(&model, &start));
    assert!((-100..=100).contains(&e_start), "startpos eval out of range: {e_start}");

    let mut q_up = Position::new();
    assert_eq!(parse(&mut q_up, b"rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"), TRUE);
    let e_qup = evaluate_k3sg(&model, &q_up);
    assert!(e_qup > e_start + 300, "extra queen must score much higher: {e_qup} vs {e_start}");

    let mut kiwi = Position::new();
    assert_eq!(parse(&mut kiwi, b"r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"), TRUE);
    let e_kiwi = evaluate_k3sg(&model, &kiwi);
    println!("k3sg evals -> startpos: {e_start} cp, kiwipete: {e_kiwi} cp, queen_up: {e_qup} cp");
}
