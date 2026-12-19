//! Network model definition: input (770) -> hidden (ReLU) -> WDL head (3) + CP head (1).

use crate::FEATURE_COUNT;
use crate::sha256::Sha256;

/// Default hidden layer width.
pub const DEFAULT_HIDDEN: usize = 256;

/// Network configuration.
#[derive(Debug, Clone, Copy)]
pub struct NetworkConfig {
    pub hidden: usize,
}

impl Default for NetworkConfig {
    fn default() -> Self {
        Self { hidden: DEFAULT_HIDDEN }
    }
}

/// Full-precision network weights.
#[derive(Debug, Clone)]
pub struct Network {
    pub config: NetworkConfig,
    /// Input -> hidden weights [hidden][FEATURE_COUNT]
    pub w1: Vec<f32>,
    /// Hidden bias [hidden]
    pub b1: Vec<f32>,
    /// Hidden -> WDL weights [3][hidden]
    pub w_wdl: Vec<f32>,
    /// WDL bias [3]
    pub b_wdl: Vec<f32>,
    /// Hidden -> CP weight [hidden]
    pub w_cp: Vec<f32>,
    /// CP bias [1]
    pub b_cp: f32,
}

impl Network {
    /// Create a new network with Xavier initialization.
    pub fn new(config: NetworkConfig, rng: &mut SplitMix64) -> Self {
        let hidden = config.hidden;
        let fan_in = FEATURE_COUNT;
        let fan_out_wdl = 3;
        let fan_out_cp = 1;

        // Xavier initialization for input -> hidden
        let scale1 = (6.0 / (fan_in + hidden) as f32).sqrt();
        let mut w1 = vec![0.0f32; hidden * FEATURE_COUNT];
        for v in &mut w1 {
            *v = (rng.next_f32() * 2.0 - 1.0) * scale1;
        }
        let b1 = vec![0.0f32; hidden];

        // Xavier for hidden -> WDL
        let scale_wdl = (6.0 / (hidden + fan_out_wdl) as f32).sqrt();
        let mut w_wdl = vec![0.0f32; 3 * hidden];
        for v in &mut w_wdl {
            *v = (rng.next_f32() * 2.0 - 1.0) * scale_wdl;
        }
        let b_wdl = vec![0.0f32; 3];

        // Xavier for hidden -> CP
        let scale_cp = (6.0 / (hidden + fan_out_cp) as f32).sqrt();
        let mut w_cp = vec![0.0f32; hidden];
        for v in &mut w_cp {
            *v = (rng.next_f32() * 2.0 - 1.0) * scale_cp;
        }
        let b_cp = 0.0f32;

        Self {
            config,
            w1,
            b1,
            w_wdl,
            b_wdl,
            w_cp,
            b_cp,
        }
    }

    /// Forward pass: compute WDL logits and CP value from active features.
    ///
    /// Returns (wdl_logits[3], cp_value)
    pub fn forward(&self, active_features: &[usize]) -> ([f32; 3], f32) {
        let hidden = self.config.hidden;

        // Accumulator: input -> hidden
        let mut hidden_act = vec![0.0f32; hidden];
        for &feat_idx in active_features {
            if feat_idx >= FEATURE_COUNT {
                continue;
            }
            let base = feat_idx * hidden;
            for h in 0..hidden {
                hidden_act[h] += self.w1[base + h];
            }
        }
        // Add bias and ReLU
        for h in 0..hidden {
            hidden_act[h] = (hidden_act[h] + self.b1[h]).max(0.0);
        }

        // WDL head
        let mut wdl_logits = [0.0f32; 3];
        for c in 0..3 {
            let mut sum = self.b_wdl[c];
            let base = c * hidden;
            for h in 0..hidden {
                sum += hidden_act[h] * self.w_wdl[base + h];
            }
            wdl_logits[c] = sum;
        }

        // CP head
        let mut cp_value = self.b_cp;
        for h in 0..hidden {
            cp_value += hidden_act[h] * self.w_cp[h];
        }

        (wdl_logits, cp_value)
    }

    /// Forward pass with dense input vector (for batch training).
    pub fn forward_dense(&self, input: &[f32; FEATURE_COUNT]) -> ([f32; 3], f32) {
        let hidden = self.config.hidden;

        let mut hidden_act = vec![0.0f32; hidden];
        for (feat_idx, &val) in input.iter().enumerate() {
            if val == 0.0 {
                continue;
            }
            let base = feat_idx * hidden;
            for h in 0..hidden {
                hidden_act[h] += val * self.w1[base + h];
            }
        }
        for h in 0..hidden {
            hidden_act[h] = (hidden_act[h] + self.b1[h]).max(0.0);
        }

        let mut wdl_logits = [0.0f32; 3];
        for c in 0..3 {
            let mut sum = self.b_wdl[c];
            let base = c * hidden;
            for h in 0..hidden {
                sum += hidden_act[h] * self.w_wdl[base + h];
            }
            wdl_logits[c] = sum;
        }

        let mut cp_value = self.b_cp;
        for h in 0..hidden {
            cp_value += hidden_act[h] * self.w_cp[h];
        }

        (wdl_logits, cp_value)
    }

    /// Compute softmax of WDL logits.
    pub fn softmax(logits: &[f32; 3]) -> [f32; 3] {
        let max_logit = logits[0].max(logits[1]).max(logits[2]);
        let mut exp = [0.0f32; 3];
        let mut sum = 0.0f32;
        for i in 0..3 {
            exp[i] = (logits[i] - max_logit).exp();
            sum += exp[i];
        }
        for e in &mut exp {
            *e /= sum;
        }
        exp
    }

    /// Compute cross-entropy loss for WDL (target: [win, draw, loss] = [1.0, 0.5, 0.0] mapped to class).
    pub fn wdl_loss(&self, active_features: &[usize], target_class: usize) -> f32 {
        let (logits, _) = self.forward(active_features);
        let probs = Self::softmax(&logits);
        -probs[target_class].max(1e-8).ln()
    }

    /// Compute MSE loss for CP head.
    pub fn cp_loss(&self, active_features: &[usize], target_cp: f32) -> f32 {
        let (_, cp) = self.forward(active_features);
        let diff = cp - target_cp;
        diff * diff
    }

    /// Total loss (cross-entropy + MSE).
    pub fn total_loss(&self, active_features: &[usize], target_class: usize, target_cp: f32) -> f32 {
        self.wdl_loss(active_features, target_class) + self.cp_loss(active_features, target_cp)
    }

    /// Number of parameters.
    pub fn param_count(&self) -> usize {
        self.w1.len() + self.b1.len() + self.w_wdl.len() + self.b_wdl.len() + self.w_cp.len() + 1
    }
}

/// Deterministic seeded RNG (SplitMix64).
#[derive(Debug, Clone, Copy)]
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    /// Create from seed.
    pub const fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    /// Next u64.
    #[allow(clippy::should_implement_trait)]
    pub fn next(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }

    /// Next f32 in [0, 1).
    pub fn next_f32(&mut self) -> f32 {
        (self.next() >> 40) as f32 * (1.0 / (1u64 << 24) as f32)
    }

    /// Next f32 in [-1, 1).
    pub fn next_f32_signed(&mut self) -> f32 {
        self.next_f32() * 2.0 - 1.0
    }
}

/// Compute SHA-256 of network weights for verification.
pub fn network_hash(net: &Network) -> [u8; 32] {
    let mut hasher = Sha256::new();
    // Hash all weights in a deterministic order
    for &v in &net.w1 {
        hasher.update(&v.to_le_bytes());
    }
    for &v in &net.b1 {
        hasher.update(&v.to_le_bytes());
    }
    for &v in &net.w_wdl {
        hasher.update(&v.to_le_bytes());
    }
    for &v in &net.b_wdl {
        hasher.update(&v.to_le_bytes());
    }
    for &v in &net.w_cp {
        hasher.update(&v.to_le_bytes());
    }
    hasher.update(&net.b_cp.to_le_bytes());
    hasher.finalize()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_splitmix64() {
        let mut rng = SplitMix64::new(0x123456789abcdef0);
        let v1 = rng.next();
        let v2 = rng.next();
        assert_ne!(v1, v2);
    }

    #[test]
    fn test_network_creation() {
        let mut rng = SplitMix64::new(42);
        let config = NetworkConfig::default();
        let net = Network::new(config, &mut rng);
        assert_eq!(net.config.hidden, DEFAULT_HIDDEN);
        assert_eq!(net.w1.len(), DEFAULT_HIDDEN * FEATURE_COUNT);
        assert_eq!(net.b1.len(), DEFAULT_HIDDEN);
        assert_eq!(net.w_wdl.len(), 3 * DEFAULT_HIDDEN);
        assert_eq!(net.b_wdl.len(), 3);
        assert_eq!(net.w_cp.len(), DEFAULT_HIDDEN);
    }

    #[test]
    fn test_forward() {
        let mut rng = SplitMix64::new(123);
        let config = NetworkConfig::default();
        let net = Network::new(config, &mut rng);
        let features = vec![0, 100, 200, FEATURE_COUNT - 1];
        let (wdl, cp) = net.forward(&features);
        assert!(wdl[0].is_finite());
        assert!(wdl[1].is_finite());
        assert!(wdl[2].is_finite());
        assert!(cp.is_finite());
    }

    #[test]
    fn test_softmax() {
        let logits = [1.0, 2.0, 3.0];
        let probs = Network::softmax(&logits);
        let sum: f32 = probs.iter().sum();
        assert!((sum - 1.0).abs() < 1e-6);
        assert!(probs.iter().all(|&p| p > 0.0 && p < 1.0));
    }

    #[test]
    fn test_network_hash() {
        let mut rng = SplitMix64::new(999);
        let config = NetworkConfig::default();
        let net = Network::new(config, &mut rng);
        let hash = network_hash(&net);
        assert_eq!(hash.len(), 32);
    }
}