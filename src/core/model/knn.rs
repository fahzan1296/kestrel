//! The int8 KNN1 model: parse, load, and evaluate.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

use crate::core::types::types::*;

/// Maximum hidden width supported by the model layout.
pub const HIDDEN_MAX: usizex = 256;
/// Default hidden width used by an empty model before loading.
pub const HIDDEN_DEFAULT: usizex = 32;
/// Number of NNUE input features.
pub const FEATURES: usizex = 770;
/// Feature index set when black is to move.
pub const SIDE_FEATURE: usizex = 768;

/// Header length in bytes of a KNN1 file.
const HEADER_LEN: usizex = 32;


/// A parsed model. The weight tables are sized to `HIDDEN_MAX` so the type is
/// a plain, fixed-size value; only `hidden` entries are meaningful.
pub struct KnnModel {
    /// Whether a model was successfully loaded.
    pub loaded: boolx,
    /// Hidden width (number of hidden units).
    pub hidden: usizex,
    /// First layer output scale.
    pub scale1: i32x,
    /// Second layer output scale.
    pub scale2: i32x,
    /// Second-layer output weight blending head 1.
    pub output_weight: i32x,
    /// Final centipawn clip scale.
    pub cp_clip: i32x,
    /// First-layer weights, feature-major: `w1[feature * hidden + j]`.
    pub w1: [i8x; FEATURES * HIDDEN_MAX],
    /// First-layer bias, Q0.20.
    pub b1: [i32x; HIDDEN_MAX],
    /// Second-layer weights, head-major: `w2[head * hidden + j]`.
    pub w2: [i8x; 2 * HIDDEN_MAX],
    /// Second-layer bias.
    pub b2: [i32x; 2],
}

impl KnnModel {
    /// A zeroed, unloaded model.
    pub const fn empty() -> Self {
        Self {
            loaded: FALSE,
            hidden: HIDDEN_DEFAULT,
            scale1: 0,
            scale2: 0,
            output_weight: 0,
            cp_clip: 0,
            w1: [0; FEATURES * HIDDEN_MAX],
            b1: [0; HIDDEN_MAX],
            w2: [0; 2 * HIDDEN_MAX],
            b2: [0; 2],
        }
    }
}

fn u32_le(data: &[u8x], offset: usizex) -> u32x {
    (data[offset] as u32x)
        | ((data[offset + 1] as u32x) << 8)
        | ((data[offset + 2] as u32x) << 16)
        | ((data[offset + 3] as u32x) << 24)
}

/// Validate `data` and return its hidden width, or `None` if it is not a
/// well-formed KNN1 file.
pub fn validate(data: &[u8x]) -> Option<usizex> {
    if data.len() < HEADER_LEN {
        return Option::None;
    }
    if data[0] != b'K' || data[1] != b'N' || data[2] != b'N' || data[3] != b'1' {
        return Option::None;
    }
    if u32_le(data, 4) != 1 {
        return Option::None;
    }
    let hidden = u32_le(data, 8) as usizex;
    if hidden == 0 || hidden > HIDDEN_MAX {
        return Option::None;
    }
    if u32_le(data, 12) != FEATURES as u32x {
        return Option::None;
    }
    let scale1 = u32_le(data, 16) as i32x;
    let scale2 = u32_le(data, 20) as i32x;
    let cp_clip = u32_le(data, 28) as i32x;
    if scale1 <= 0 || scale2 <= 0 || cp_clip < 0 {
        return Option::None;
    }
    let expected = HEADER_LEN + FEATURES * hidden + 4 * hidden + 2 * hidden + 8;
    if data.len() != expected {
        return Option::None;
    }
    Option::Some(hidden)
}

/// Parse `data` into the caller-provided `model` in place. Never builds or
/// assigns a fresh model, so the large weight arrays are not copied.
pub fn load_into(data: &[u8x], model: &mut KnnModel) -> boolx {
    let hidden = match validate(data) {
        Option::Some(h) => h,
        Option::None => return FALSE,
    };
    model.loaded = TRUE;
    model.hidden = hidden;
    model.scale1 = u32_le(data, 16) as i32x;
    model.scale2 = u32_le(data, 20) as i32x;
    model.output_weight = u32_le(data, 24) as i32x;
    model.cp_clip = u32_le(data, 28) as i32x;

    let mut i = 0;
    while i < FEATURES * hidden {
        model.w1[i] = data[HEADER_LEN + i] as i8x;
        i += 1;
    }
    let b1_off = HEADER_LEN + FEATURES * hidden;
    i = 0;
    while i < hidden {
        model.b1[i] = u32_le(data, b1_off + i * 4) as i32x;
        i += 1;
    }
    let w2_off = b1_off + hidden * 4;
    i = 0;
    while i < 2 * hidden {
        model.w2[i] = data[w2_off + i] as i8x;
        i += 1;
    }
    let b2_off = w2_off + 2 * hidden;
    i = 0;
    while i < 2 {
        model.b2[i] = u32_le(data, b2_off + i * 4) as i32x;
        i += 1;
    }
    TRUE
}
