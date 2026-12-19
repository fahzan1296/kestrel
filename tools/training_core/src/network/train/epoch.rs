//! Train for one epoch: cross-entropy for WDL, MSE for CP, gradient descent.

use super::loss::{extract_record_features, result_to_wdl_class};
use super::TrainingConfig;
use crate::dataset::GameResult;
use crate::network::model::{Network, SplitMix64};
use crate::FEATURE_COUNT;

pub fn train_epoch(
    net: &mut Network,
    records: &[crate::dataset::Record],
    config: &TrainingConfig,
    rng: &mut SplitMix64,
) -> (f32, f32, f32) {
    let mut total_loss = 0.0f32;
    let mut total_wdl_loss = 0.0f32;
    let mut total_cp_loss = 0.0f32;
    let mut count = 0;

    let mut indices: Vec<usize> = (0..records.len()).collect();
    for i in (1..indices.len()).rev() {
        let j = (rng.next() as usize) % (i + 1);
        indices.swap(i, j);
    }

    for batch_start in (0..indices.len()).step_by(config.batch_size) {
        let batch_end = (batch_start + config.batch_size).min(indices.len());
        let batch_indices = &indices[batch_start..batch_end];

        let hidden = net.config.hidden;
        let mut grad_w1 = vec![0.0f32; hidden * FEATURE_COUNT];
        let mut grad_b1 = vec![0.0f32; hidden];
        let mut grad_w_wdl = vec![0.0f32; 3 * hidden];
        let mut grad_b_wdl = vec![0.0f32; 3];
        let mut grad_w_cp = vec![0.0f32; hidden];
        let mut grad_b_cp = 0.0f32;

        let mut batch_loss = 0.0f32;
        let mut batch_wdl_loss = 0.0f32;
        let mut batch_cp_loss = 0.0f32;

        for &idx in batch_indices {
            let record = &records[idx];
            let active = extract_record_features(record);

            let (logits, cp_pred) = net.forward(&active);

            let wdl_target_class = result_to_wdl_class(
                GameResult::from_byte(record.game_result),
                record.side_to_move,
            );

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

            let mut wdl_grad = probs;
            wdl_grad[wdl_target_class] -= 1.0;

            let cp_target = record.score_cp as f32;
            let cp_grad = 2.0 * (cp_pred - cp_target);

            let mut hidden_act = vec![0.0f32; hidden];
            for &feat_idx in &active {
                if feat_idx >= FEATURE_COUNT {
                    continue;
                }
                let base = feat_idx * hidden;
                for h in 0..hidden {
                    hidden_act[h] += net.w1[base + h];
                }
            }
            for h in 0..hidden {
                hidden_act[h] = (hidden_act[h] + net.b1[h]).max(0.0);
            }

            for c in 0..3 {
                grad_b_wdl[c] += wdl_grad[c];
                let base = c * hidden;
                for h in 0..hidden {
                    grad_w_wdl[base + h] += wdl_grad[c] * hidden_act[h];
                }
            }

            grad_b_cp += cp_grad;
            for h in 0..hidden {
                grad_w_cp[h] += cp_grad * hidden_act[h];
            }

            let mut hidden_grad = vec![0.0f32; hidden];
            for (c, &wg) in wdl_grad.iter().enumerate() {
                let base = c * hidden;
                for (h, hg) in hidden_grad.iter_mut().enumerate() {
                    *hg += wg * net.w_wdl[base + h];
                }
            }
            for h in 0..hidden {
                hidden_grad[h] += cp_grad * net.w_cp[h];
            }

            let mut pre_relu = vec![0.0f32; hidden];
            for &feat_idx in &active {
                if feat_idx >= FEATURE_COUNT {
                    continue;
                }
                let base = feat_idx * hidden;
                for h in 0..hidden {
                    pre_relu[h] += net.w1[base + h];
                }
            }
            for h in 0..hidden {
                pre_relu[h] += net.b1[h];
                if pre_relu[h] <= 0.0 {
                    hidden_grad[h] = 0.0;
                }
            }

            for &feat_idx in &active {
                if feat_idx >= FEATURE_COUNT {
                    continue;
                }
                let base = feat_idx * hidden;
                for h in 0..hidden {
                    grad_w1[base + h] += hidden_grad[h];
                }
            }
            for h in 0..hidden {
                grad_b1[h] += hidden_grad[h];
            }

            let wdl_loss = -probs[wdl_target_class].max(1e-8).ln();
            let cp_loss = (cp_pred - cp_target).powi(2);
            batch_loss += wdl_loss + cp_loss;
            batch_wdl_loss += wdl_loss;
            batch_cp_loss += cp_loss;
            count += 1;
        }

        let lr = config.learning_rate / batch_indices.len() as f32;
        for (w, g) in net.w1.iter_mut().zip(grad_w1) {
            *w -= lr * g;
        }
        for (b, g) in net.b1.iter_mut().zip(grad_b1) {
            *b -= lr * g;
        }
        for (w, g) in net.w_wdl.iter_mut().zip(grad_w_wdl) {
            *w -= lr * g;
        }
        for (b, g) in net.b_wdl.iter_mut().zip(grad_b_wdl) {
            *b -= lr * g;
        }
        for (w, g) in net.w_cp.iter_mut().zip(grad_w_cp) {
            *w -= lr * g;
        }
        net.b_cp -= lr * grad_b_cp;

        total_loss += batch_loss;
        total_wdl_loss += batch_wdl_loss;
        total_cp_loss += batch_cp_loss;
    }

    let n = count as f32;
    (total_loss / n, total_wdl_loss / n, total_cp_loss / n)
}
