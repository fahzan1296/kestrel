mod args;
mod game;
mod rng;
mod shard;

use std::fs;
use std::path::Path;

use crate::args::parse_args;
use crate::game::play_game;
use crate::rng::SplitMix64;
use crate::shard::{write_manifest, write_shard};

fn main() {
    let args = parse_args();
    let output_dir = Path::new(&args.output_dir);
    fs::create_dir_all(output_dir).expect("failed to create output directory");
    let mut rng = SplitMix64::new(args.seed);
    let mut all_records: Vec<kestrel_training_core::dataset::Record> = Vec::new();
    let mut completed = 0u32;
    for _ in 0..args.games {
        if let Some((records, _result)) = play_game(&mut rng, args.depth, args.ply_random) {
            all_records.extend(records);
            completed += 1;
        }
    }
    let shard = write_shard(output_dir, &args, &all_records)
        .expect("failed to write shard");
    write_manifest(output_dir, &shard, &args)
        .expect("failed to write manifest");
    println!(
        "generated {} records from {} completed games into {}",
        all_records.len(),
        completed,
        shard.name
    );
}
