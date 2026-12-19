use std::env;
use std::process;

use kestrel_training::RunConfig;

const DEFAULT_OUTPUT_DIR: &str = "run";

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut dataset_dir = String::new();
    let mut output_dir = String::new();
    let mut epochs = RunConfig::default().epochs;
    let mut batch_size = RunConfig::default().batch_size;
    let mut holdout_fraction = RunConfig::default().holdout_fraction;
    let mut seed = RunConfig::default().seed;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--dataset" => {
                i += 1;
                if i < args.len() {
                    dataset_dir = args[i].clone();
                }
            }
            "--output" => {
                i += 1;
                if i < args.len() {
                    output_dir = args[i].clone();
                }
            }
            "--epochs" => {
                i += 1;
                if i < args.len() {
                    epochs = args[i].parse().unwrap_or(RunConfig::default().epochs);
                }
            }
            "--batch-size" => {
                i += 1;
                if i < args.len() {
                    batch_size = args[i].parse().unwrap_or(RunConfig::default().batch_size);
                }
            }
            "--holdout-fraction" => {
                i += 1;
                if i < args.len() {
                    holdout_fraction = args[i].parse().unwrap_or(RunConfig::default().holdout_fraction);
                }
            }
            "--seed" => {
                i += 1;
                if i < args.len() {
                    seed = args[i].parse().unwrap_or(RunConfig::default().seed);
                }
            }
            "--help" | "-h" => {
                print_help();
                process::exit(0);
            }
            _ => {}
        }
        i += 1;
    }

    if dataset_dir.is_empty() {
        eprintln!("Error: --dataset is required");
        print_help();
        process::exit(1);
    }
    if output_dir.is_empty() {
        output_dir = DEFAULT_OUTPUT_DIR.to_string();
    }

    let config = RunConfig {
        dataset_dir,
        output_dir,
        epochs,
        batch_size,
        holdout_fraction,
        seed,
        ..Default::default()
    };

    if let Err(e) = kestrel_training::run(&config) {
        eprintln!("Training failed: {}", e);
        process::exit(1);
    }
}

fn print_help() {
    println!("Kestrel training pipeline");
    println!();
    println!("Usage: training --dataset <dir> [options]");
    println!();
    println!("Options:");
    println!("  --dataset <dir>          Dataset directory containing .bin shards (required)");
    println!("  --output <dir>           Output run directory (default: run)");
    println!("  --epochs <n>             Number of training epochs (default: 10)");
    println!("  --batch-size <n>         Mini-batch size (default: 256)");
    println!("  --holdout-fraction <f>   Holdout fraction (default: 0.1)");
    println!("  --seed <u64>             RNG seed (default: 0x9e3779b97f4a7c15)");
    println!("  --help, -h               Show this help");
}
