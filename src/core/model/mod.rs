//! Neural value networks: legacy `KNN1` and Super-GM `K3SG` v2 (Tri-Stream Cross-Gated).
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

pub mod k3sg;
pub mod k3sg_eval;
pub mod knn;
pub mod nnue;

pub use k3sg::{K3_FILE_LEN, K3sgModel, load_into as load_k3sg_into, validate as validate_k3sg};
pub use k3sg_eval::evaluate_k3sg;
pub use knn::{FEATURES, HIDDEN_DEFAULT, HIDDEN_MAX, KnnModel, load_into, validate};
pub use nnue::evaluate;
