//! Feed-forward value network with WDL and centipawn heads, int8 quantization, and KNN1 export.

pub mod model;
pub mod quant;
pub mod train;

pub use model::{Network, NetworkConfig};
pub use train::{evaluate_holdout, train_epoch, TrainingConfig, TrainingMetrics};
pub use quant::{quantize, QuantizedNetwork, KNN1_HEADER_MAGIC, KNN1_VERSION};