//! Int8 quantization and KNN1 export format.

use super::model::Network;
use crate::FEATURE_COUNT;

/// KNN1 magic header.
pub const KNN1_HEADER_MAGIC: [u8; 4] = *b"KNN1";
/// KNN1 format version.
pub const KNN1_VERSION: u32 = 1;

/// Quantized network ready for inference.
#[derive(Debug, Clone)]
pub struct QuantizedNetwork {
    pub hidden: usize,
    /// Input -> hidden weights (int8) [hidden][FEATURE_COUNT]
    pub w1: Vec<i8>,
    /// Hidden bias (int32)
    pub b1: Vec<i32>,
    /// Hidden -> WDL weights (int8) [3][hidden]
    pub w_wdl: Vec<i8>,
    /// WDL bias (int32) [3]
    pub b_wdl: Vec<i32>,
    /// Hidden -> CP weight (int8) [hidden]
    pub w_cp: Vec<i8>,
    /// CP bias (int32)
    pub b_cp: i32,
    /// Quantization scales
    pub scale_w1: f32,
    pub scale_b1: f32,
    pub scale_w_wdl: f32,
    pub scale_b_wdl: f32,
    pub scale_w_cp: f32,
    pub scale_b_cp: f32,
}

impl QuantizedNetwork {
    /// Quantize a full-precision network to int8.
    pub fn from_network(net: &Network) -> Self {
        let hidden = net.config.hidden;

        // Find scales for symmetric quantization
        let (w1_q, scale_w1) = quantize_symmetric(&net.w1, hidden * FEATURE_COUNT);
        let (b1_q, scale_b1) = quantize_symmetric_i32(&net.b1, hidden);
        let (w_wdl_q, scale_w_wdl) = quantize_symmetric(&net.w_wdl, 3 * hidden);
        let (b_wdl_q, scale_b_wdl) = quantize_symmetric_i32(&net.b_wdl, 3);
        let (w_cp_q, scale_w_cp) = quantize_symmetric(&net.w_cp, hidden);
        let (b_cp_q, scale_b_cp) = quantize_symmetric_i32(&[net.b_cp], 1);

        Self {
            hidden,
            w1: w1_q,
            b1: b1_q,
            w_wdl: w_wdl_q,
            b_wdl: b_wdl_q,
            w_cp: w_cp_q,
            b_cp: b_cp_q[0],
            scale_w1,
            scale_b1,
            scale_w_wdl,
            scale_b_wdl,
            scale_w_cp,
            scale_b_cp,
        }
    }

    /// Export to KNN1 binary format.
    pub fn to_knn1(&self) -> Vec<u8> {
        let hidden = self.hidden;
        let feature_count = FEATURE_COUNT;

        // Calculate sizes
        let w1_size = hidden * feature_count;
        let b1_size = hidden;
        let w_wdl_size = 3 * hidden;
        let b_wdl_size = 3;
        let w_cp_size = hidden;
        let b_cp_size = 1;
        let scales_count = 6;

        // Header: magic(4) + version(4) + hidden(4) + features(4) + scales_count(4) = 20 bytes
        let header_size = 20;
        let weights_size = w1_size + b1_size * 4 + w_wdl_size + b_wdl_size * 4 + w_cp_size + b_cp_size * 4;
        let scales_size = scales_count * 4;
        let total_size = header_size + weights_size + scales_size;

        let mut buf = Vec::with_capacity(total_size);

        // Header
        buf.extend_from_slice(&KNN1_HEADER_MAGIC);
        buf.extend_from_slice(&KNN1_VERSION.to_le_bytes());
        buf.extend_from_slice(&(hidden as u32).to_le_bytes());
        buf.extend_from_slice(&(feature_count as u32).to_le_bytes());
        buf.extend_from_slice(&(scales_count as u32).to_le_bytes());

        // Weights (int8) - cast to u8 for byte slice
        {
            let w1_u8 = unsafe { core::slice::from_raw_parts(self.w1.as_ptr() as *const u8, self.w1.len()) };
            buf.extend_from_slice(w1_u8);
        }
        // Biases (int32)
        for &v in &self.b1 {
            buf.extend_from_slice(&v.to_le_bytes());
        }
        {
            let wwdl_u8 = unsafe { core::slice::from_raw_parts(self.w_wdl.as_ptr() as *const u8, self.w_wdl.len()) };
            buf.extend_from_slice(wwdl_u8);
        }
        for &v in &self.b_wdl {
            buf.extend_from_slice(&v.to_le_bytes());
        }
        {
            let wcp_u8 = unsafe { core::slice::from_raw_parts(self.w_cp.as_ptr() as *const u8, self.w_cp.len()) };
            buf.extend_from_slice(wcp_u8);
        }
        buf.extend_from_slice(&self.b_cp.to_le_bytes());

        // Scales (float32)
        buf.extend_from_slice(&self.scale_w1.to_le_bytes());
        buf.extend_from_slice(&self.scale_b1.to_le_bytes());
        buf.extend_from_slice(&self.scale_w_wdl.to_le_bytes());
        buf.extend_from_slice(&self.scale_b_wdl.to_le_bytes());
        buf.extend_from_slice(&self.scale_w_cp.to_le_bytes());
        buf.extend_from_slice(&self.scale_b_cp.to_le_bytes());

        buf
    }

    /// Write KNN1 file.
    pub fn write_knn1<P: AsRef<std::path::Path>>(&self, path: P) -> std::io::Result<()> {
        let data = self.to_knn1();
        std::fs::write(path, data)
    }

    /// Verify the quantized network can be loaded by the engine.
    pub fn verify_loadable(&self) -> bool {
        let data = self.to_knn1();
        // Check magic
        if data.len() < 4 || &data[..4] != b"KNN1" {
            return false;
        }
        // Check version
        let version = u32::from_le_bytes([data[4], data[5], data[6], data[7]]);
        if version != KNN1_VERSION {
            return false;
        }
        // Check hidden matches
        let hidden = u32::from_le_bytes([data[8], data[9], data[10], data[11]]) as usize;
        if hidden != self.hidden {
            return false;
        }
        // Check feature count
        let features = u32::from_le_bytes([data[12], data[13], data[14], data[15]]) as usize;
        features == FEATURE_COUNT
    }
}

/// Symmetric quantization to int8: scale = max_abs / 127.
fn quantize_symmetric(weights: &[f32], count: usize) -> (Vec<i8>, f32) {
    let mut max_abs = 0.0f32;
    for &w in weights.iter().take(count) {
        max_abs = max_abs.max(w.abs());
    }
    let scale = if max_abs > 0.0 { max_abs / 127.0 } else { 1.0 };
    let mut q = Vec::with_capacity(count);
    for &w in weights.iter().take(count) {
        let v = (w / scale).round() as i32;
        q.push(v.clamp(-128, 127) as i8);
    }
    (q, scale)
}

/// Symmetric quantization to int32 for biases.
fn quantize_symmetric_i32(weights: &[f32], count: usize) -> (Vec<i32>, f32) {
    let mut max_abs = 0.0f32;
    for &w in weights.iter().take(count) {
        max_abs = max_abs.max(w.abs());
    }
    let scale = if max_abs > 0.0 { max_abs / 2147483647.0 } else { 1.0 };
    let mut q = Vec::with_capacity(count);
    for &w in weights.iter().take(count) {
        let v = (w / scale).round() as i64;
        q.push(v.clamp(-2147483648, 2147483647) as i32);
    }
    (q, scale)
}

/// Quantize a network (convenience function).
pub fn quantize(net: &Network) -> QuantizedNetwork {
    QuantizedNetwork::from_network(net)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::network::model::{Network, NetworkConfig, SplitMix64, DEFAULT_HIDDEN};

    #[test]
    fn test_quantization() {
        let mut rng = SplitMix64::new(42);
        let config = NetworkConfig::default();
        let net = Network::new(config, &mut rng);
        let qnet = QuantizedNetwork::from_network(&net);
        assert_eq!(qnet.hidden, DEFAULT_HIDDEN);
        assert_eq!(qnet.w1.len(), DEFAULT_HIDDEN * FEATURE_COUNT);
        assert_eq!(qnet.b1.len(), DEFAULT_HIDDEN);
        assert_eq!(qnet.w_wdl.len(), 3 * DEFAULT_HIDDEN);
        assert_eq!(qnet.b_wdl.len(), 3);
        assert_eq!(qnet.w_cp.len(), DEFAULT_HIDDEN);
    }

    #[test]
    fn test_knn1_export() {
        let mut rng = SplitMix64::new(123);
        let config = NetworkConfig::default();
        let net = Network::new(config, &mut rng);
        let qnet = QuantizedNetwork::from_network(&net);
        let data = qnet.to_knn1();
        assert!(data.len() > 20); // header + weights
        assert_eq!(&data[..4], b"KNN1");
        let version = u32::from_le_bytes([data[4], data[5], data[6], data[7]]);
        assert_eq!(version, KNN1_VERSION);
        assert!(qnet.verify_loadable());
    }

    #[test]
    fn test_quantize_symmetric() {
        let weights = [1.0f32, -2.0, 3.0, -4.0, 0.0];
        let (q, scale) = quantize_symmetric(&weights, 5);
        assert_eq!(q.len(), 5);
        assert!(scale > 0.0);
    }
}