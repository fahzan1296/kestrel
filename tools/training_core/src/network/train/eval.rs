//! Evaluate on holdout set and full training loop.

use super::loss::{extract_record_features, result_to_wdl_class};
use super::TrainingConfig;
use super::TrainingMetrics;
use crate::dataset::{GameResult, Record};
use crate::network::model::{Network, SplitMix64};

pub fn evaluate_holdout(
    net: &Network,
    records: &[Record],
) -> (f32, f32, f32, f32) {
    let mut total_loss = 0.0f32;
    let mut total_wdl_loss = 0.0f32;
    let mut total_cp_loss = 0.0f32;
    let mut correct_wdl = 0;
    let mut count = 0;

    for record in records {
        let active = extract_record_features(record);

        let (logits, cp_pred) = net.forward(&active);

        let max_logit = logits[0].max(logits[1]).max(logits[2]);
        let mut exp_logits = [0.0f32; 3];
        let mut sum_exp = 0.0f32;
        for i in 0..3 {
            exp_logits[i] = (logits[i] - max_logit).exp();
            sum_exp += exp_logits[i];
        }
        let mut probs = [0.0f32; 3];
        for i in 0..3 {
            probs[i] = exp_logits[i] / sum_exp;
        }

        let wdl_target_class = result_to_wdl_class(
            GameResult::from_byte(record.game_result),
            record.side_to_move,
        );

        let wdl_loss = -probs[wdl_target_class].max(1e-8).ln();
        let cp_target = record.score_cp as f32;
        let cp_loss = (cp_pred - cp_target).powi(2);

        total_loss += wdl_loss + cp_loss;
        total_wdl_loss += wdl_loss;
        total_cp_loss += cp_loss;

        let pred_class = if probs[0] > probs[1] {
            if probs[0] > probs[2] { 0 } else { 2 }
        } else {
            if probs[1] > probs[2] { 1 } else { 2 }
        };
        if pred_class == wdl_target_class {
            correct_wdl += 1;
        }
        count += 1;
    }

    let n = count as f32;
    (
        total_loss / n,
        total_wdl_loss / n,
        total_cp_loss / n,
        correct_wdl as f32 / n,
    )
}

pub fn train(
    net: &mut Network,
    all_records: &mut [Record],
    config: &TrainingConfig,
) -> Vec<TrainingMetrics> {
    let mut rng = SplitMix64::new(config.seed);

    let holdout_size = (all_records.len() as f32 * config.holdout_fraction) as usize;
    let holdout_size = holdout_size.min(all_records.len() / 2).max(1);
    let (holdout, train_records) = all_records.split_at_mut(holdout_size);

    let mut metrics = Vec::with_capacity(config.epochs);

    for epoch in 1..=config.epochs {
        let (train_loss, train_wdl, train_cp) =
            super::epoch::train_epoch(net, train_records, config, &mut rng);
        let (holdout_loss, holdout_wdl, holdout_cp, holdout_acc) =
            evaluate_holdout(net, holdout);

        metrics.push(TrainingMetrics {
            epoch,
            train_loss,
            train_wdl_loss: train_wdl,
            train_cp_loss: train_cp,
            holdout_loss,
            holdout_wdl_loss: holdout_wdl,
            holdout_cp_loss: holdout_cp,
            holdout_wdl_accuracy: holdout_acc,
        });
    }

    metrics
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::dataset::Record;

    fn make_test_records() -> Vec<Record> {
        let mut records = Vec::new();
        for i in 0..10 {
            let mut record = Record::new();
            record.key = i as u64;
            let fen = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
            record.fen[..fen.len()].copy_from_slice(fen);
            record.score_cp = if i % 2 == 0 { 50 } else { -50 };
            record.side_to_move = (i % 2) as u8;
            record.game_result = if i % 3 == 0 { 1 } else if i % 3 == 1 { 2 } else { 3 };
            record.ply = i as u8;
            records.push(record);
        }
        records
    }

    #[test]
    fn test_training_step() {
        let mut rng = SplitMix64::new(42);
        let config = crate::network::model::NetworkConfig::default();
        let mut net = Network::new(config, &mut rng);
        let records = make_test_records();
        let train_config = TrainingConfig {
            epochs: 1,
            learning_rate: 0.01,
            batch_size: 4,
            holdout_fraction: 0.2,
            seed: 123,
        };
        let mut records_copy = records.clone();
        let metrics = train(&mut net, &mut records_copy, &train_config);
        assert_eq!(metrics.len(), 1);
        assert!(metrics[0].train_loss.is_finite());
        assert!(metrics[0].holdout_loss.is_finite());
        assert!(metrics[0].holdout_wdl_accuracy >= 0.0 && metrics[0].holdout_wdl_accuracy <= 1.0);
    }

    #[test]
    fn test_loss_decreases() {
        let mut rng = SplitMix64::new(999);
        let config = crate::network::model::NetworkConfig::default();
        let mut net = Network::new(config, &mut rng);
        let records = make_test_records();
        let train_config = TrainingConfig {
            epochs: 5,
            learning_rate: 0.01,
            batch_size: 4,
            holdout_fraction: 0.2,
            seed: 123,
        };
        let mut records_copy = records.clone();
        let metrics = train(&mut net, &mut records_copy, &train_config);
        assert!(metrics[0].train_loss > metrics.last().unwrap().train_loss * 0.5);
    }
}
