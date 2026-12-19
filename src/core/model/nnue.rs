//! KNN1 forward pass: accumulator, ReLU hidden layer, two-head output.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]
#![allow(missing_docs)]

use crate::core::model::knn::{HIDDEN_MAX, KnnModel, SIDE_FEATURE};
use crate::core::position::board::position::Position;
use crate::core::position::board::square as sq;
use crate::core::types::intrinsics::ctz64;
use crate::core::types::types::*;

#[allow(clippy::cast_possible_truncation)]
pub fn evaluate(model: &KnnModel, pos: &Position) -> i32x {
    let hidden = model.hidden;
    let mut acc: [i64x; HIDDEN_MAX] = [0; HIDDEN_MAX];
    let flip: usizex = if pos.turn == sq::COLOR_BLACK { 1 } else { 0 };
    let mut piece = 0;
    while piece < sq::PIECE_COUNT {
        let kind = piece % sq::PIECE_KINDS;
        let colour = piece / sq::PIECE_KINDS;
        let mut bb = pos.by_piece[piece];
        while bb != 0 {
            let square = ctz64(bb);
            bb &= bb - 1;
            let rel_colour = colour ^ flip;
            let rel_square = if flip != 0 { square ^ 56 } else { square };
            let feature = (kind + 6 * rel_colour) * 64 + rel_square as usizex;
            let mut j = 0;
            while j < hidden {
                acc[j] += model.w1[feature * hidden + j] as i64x;
                j += 1;
            }
        }
        piece += 1;
    }
    if flip != 0 {
        let mut j = 0;
        while j < hidden {
            acc[j] += model.w1[SIDE_FEATURE * hidden + j] as i64x;
            j += 1;
        }
    }
    let mut hidden_values: [i64x; HIDDEN_MAX] = [0; HIDDEN_MAX];
    let mut j = 0;
    while j < hidden {
        let mut value = acc[j] * (model.scale1 as i64x) + (model.b1[j] as i64x);
        if value < 0 {
            value = 0;
        }
        hidden_values[j] = value;
        j += 1;
    }
    let mut out: [i64x; 2] = [0; 2];
    let mut k = 0;
    while k < 2 {
        let mut sum: i64x = 0;
        let mut j = 0;
        while j < hidden {
            sum += hidden_values[j] * (model.w2[k * hidden + j] as i64x);
            j += 1;
        }
        out[k] = ((sum * (model.scale2 as i64x)) >> 20) + (model.b2[k] as i64x);
        k += 1;
    }
    let value = out[0] + (((model.output_weight as i64x) * out[1]) >> 20);
    let cp = (value * (model.cp_clip as i64x)) >> 20;
    cp as i32x
}
