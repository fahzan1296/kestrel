//! Training loop: cross-entropy for WDL, MSE for CP, gradient descent.

pub mod config;
pub mod eval;
pub mod epoch;
pub mod loss;

pub use config::{TrainingConfig, TrainingMetrics};
pub use eval::{evaluate_holdout, train};
pub use epoch::train_epoch;
