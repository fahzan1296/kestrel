//! Kestrel training pipeline: dataset loading, epoch training, quantization, and run output.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::Path;

use kestrel_training_core::dataset::{compute_sha256, DatasetReader, Record};
use kestrel_training_core::network::model::SplitMix64;
use kestrel_training_core::network::{
    evaluate_holdout, quantize, train_epoch, Network, NetworkConfig, TrainingConfig,
    TrainingMetrics,
};
use kestrel_training_core::sha256::{hash, to_hex};

mod manifest;
pub use manifest::{Manifest, ShardEntry};

pub const DEFAULT_EPOCHS: usize = 10;
pub const DEFAULT_LEARNING_RATE: f32 = 0.001;
pub const DEFAULT_BATCH_SIZE: usize = 256;
pub const DEFAULT_HOLDOUT_FRACTION: f32 = 0.1;
pub const DEFAULT_SEED: u64 = 0x9e3779b97f4a7c15;

pub struct RunConfig {
    pub dataset_dir: String,
    pub output_dir: String,
    pub epochs: usize,
    pub learning_rate: f32,
    pub batch_size: usize,
    pub holdout_fraction: f32,
    pub seed: u64,
}

impl Default for RunConfig {
    fn default() -> Self {
        Self {
            dataset_dir: String::new(),
            output_dir: String::new(),
            epochs: DEFAULT_EPOCHS,
            learning_rate: DEFAULT_LEARNING_RATE,
            batch_size: DEFAULT_BATCH_SIZE,
            holdout_fraction: DEFAULT_HOLDOUT_FRACTION,
            seed: DEFAULT_SEED,
        }
    }
}

pub fn load_records(
    dataset_dir: &Path,
) -> std::io::Result<(Vec<Record>, Vec<ShardEntry>)> {
    let mut records = Vec::new();
    let mut shards = Vec::new();
    let mut entries: Vec<_> = std::fs::read_dir(dataset_dir)?
        .filter_map(|e| e.ok())
        .collect();
    entries.sort_by_key(|e| e.file_name());
    for entry in entries {
        let path = entry.path();
        if path.extension().and_then(|s| s.to_str()) != Some("bin") {
            continue;
        }
        let name = path.file_name().unwrap().to_string_lossy().to_string();
        let sha256 = compute_sha256(&path)?;
        let mut reader = DatasetReader::open(&path)?;
        for record in reader.by_ref() {
            records.push(record);
        }
        shards.push(ShardEntry { name, sha256 });
    }
    Ok((records, shards))
}

pub fn run(cfg: &RunConfig) -> std::io::Result<()> {
    let dataset_dir = Path::new(&cfg.dataset_dir);
    let output_dir = Path::new(&cfg.output_dir);
    std::fs::create_dir_all(output_dir)?;

    let (all_records, shards) = load_records(dataset_dir)?;
    if all_records.is_empty() {
        return Err(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "No training records found",
        ));
    }

    let holdout_size = (all_records.len() as f32 * cfg.holdout_fraction) as usize;
    let holdout_size = holdout_size.min(all_records.len() / 2).max(1);
    let (holdout, train_records) = all_records.split_at(holdout_size);

    let mut net = Network::new(NetworkConfig::default(), &mut SplitMix64::new(cfg.seed));
    let mut rng = SplitMix64::new(cfg.seed);

    let epoch_path = output_dir.join("epoch.jsonl");
    let mut epoch_file = BufWriter::new(File::create(&epoch_path)?);

    let mut holdout_loss = 0.0f32;
    let mut holdout_wdl_loss = 0.0f32;
    let mut holdout_cp_loss = 0.0f32;
    let mut holdout_wdl_accuracy = 0.0f32;

    for epoch in 1..=cfg.epochs {
        let (train_loss, train_wdl, train_cp) = train_epoch(
            &mut net,
            train_records,
            &TrainingConfig {
                epochs: 1,
                learning_rate: cfg.learning_rate,
                batch_size: cfg.batch_size,
                holdout_fraction: cfg.holdout_fraction,
                seed: cfg.seed,
            },
            &mut rng,
        );
        let (hl, hwl, hcl, hwa) = evaluate_holdout(&net, holdout);
        holdout_loss = hl;
        holdout_wdl_loss = hwl;
        holdout_cp_loss = hcl;
        holdout_wdl_accuracy = hwa;

        let metrics = TrainingMetrics {
            epoch,
            train_loss,
            train_wdl_loss: train_wdl,
            train_cp_loss: train_cp,
            holdout_loss,
            holdout_wdl_loss,
            holdout_cp_loss,
            holdout_wdl_accuracy,
        };
        writeln!(epoch_file, "{}", metrics.to_json_line())?;
        epoch_file.flush()?;
        epoch_file.get_ref().sync_all()?;
    }
    drop(epoch_file);

    let qnet = quantize(&net);
    let knn_path = output_dir.join("model.knn");
    qnet.write_knn1(&knn_path)?;
    let knn_bytes = std::fs::read(&knn_path)?;
    let knn_sha256 = to_hex(&hash(&knn_bytes));

    let manifest = Manifest {
        timestamp: manifest::get_utc_timestamp(),
        commit: manifest::get_commit_hash(),
        epochs: cfg.epochs,
        learning_rate: cfg.learning_rate,
        batch_size: cfg.batch_size,
        holdout_fraction: cfg.holdout_fraction,
        seed: cfg.seed,
        input_shards: shards,
        output_knn: "model.knn".to_string(),
        output_knn_sha256: knn_sha256,
        holdout_loss,
        holdout_wdl_loss,
        holdout_cp_loss,
        holdout_wdl_accuracy,
    };
    manifest.write_json(output_dir.join("manifest.json"))?;

    Ok(())
}
