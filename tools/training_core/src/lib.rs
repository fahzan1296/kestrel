//! Kestrel training core: dataset format, feature extraction, neural network, and utilities.

pub mod dataset;
pub mod features;
pub mod network;
pub mod sha256;

pub use features::FEATURE_COUNT;