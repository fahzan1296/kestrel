//! Training configuration and per-epoch metrics.

#[derive(Debug, Clone)]
pub struct TrainingConfig {
    pub epochs: usize,
    pub learning_rate: f32,
    pub batch_size: usize,
    pub holdout_fraction: f32,
    pub seed: u64,
}

impl Default for TrainingConfig {
    fn default() -> Self {
        Self {
            epochs: 10,
            learning_rate: 0.001,
            batch_size: 256,
            holdout_fraction: 0.1,
            seed: 0x9e3779b97f4a7c15,
        }
    }
}

#[derive(Debug, Clone)]
pub struct TrainingMetrics {
    pub epoch: usize,
    pub train_loss: f32,
    pub train_wdl_loss: f32,
    pub train_cp_loss: f32,
    pub holdout_loss: f32,
    pub holdout_wdl_loss: f32,
    pub holdout_cp_loss: f32,
    pub holdout_wdl_accuracy: f32,
}

impl TrainingMetrics {
    pub fn to_json_line(&self) -> String {
        format!(
            r#"{{"epoch":{},"train_loss":{:.6},"train_wdl_loss":{:.6},"train_cp_loss":{:.6},"holdout_loss":{:.6},"holdout_wdl_loss":{:.6},"holdout_cp_loss":{:.6},"holdout_wdl_accuracy":{:.6}}}"#,
            self.epoch,
            self.train_loss,
            self.train_wdl_loss,
            self.train_cp_loss,
            self.holdout_loss,
            self.holdout_wdl_loss,
            self.holdout_cp_loss,
            self.holdout_wdl_accuracy,
        )
    }
}
