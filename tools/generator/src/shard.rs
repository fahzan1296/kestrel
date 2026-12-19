use std::env;
use std::fs;
use std::path::Path;
use std::process::Command;
use std::time::{SystemTime, UNIX_EPOCH};

use kestrel_training_core::dataset::{Manifest, Record, RunConfig, VERSION};
use kestrel_training_core::dataset::write::DatasetWriter;
use kestrel_training_core::sha256::{hash, to_hex};

use crate::args::Args;

pub struct ShardInfo {
    pub name: String,
    pub timestamp: String,
    pub commit: String,
    pub record_count: u64,
    pub size_bytes: u64,
    pub sha256: String,
}

pub fn get_commit_hash() -> String {
    if let Ok(commit) = env::var("KESTREL_COMMIT")
        && !commit.is_empty()
    {
        return commit;
    }
    if let Ok(output) = Command::new("git")
        .args(["rev-parse", "HEAD"])
        .output()
        && output.status.success()
    {
        return String::from_utf8_lossy(&output.stdout).trim().to_string();
    }
    "unknown".to_string()
}

pub fn get_utc_timestamp() -> String {
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .expect("Time went backwards")
        .as_secs();
    let mut secs = now as i64;
    let mut buf = [0u8; 15];
    let days = secs / 86400;
    secs %= 86400;
    let hour = (secs / 3600) as u32;
    secs %= 3600;
    let minute = (secs / 60) as u32;
    let second = secs as u32;

    let mut year = 1970u32;
    let mut day_of_year = days as u32;

    loop {
        let days_in_year = if is_leap_year(year) { 366 } else { 365 };
        if day_of_year < days_in_year {
            break;
        }
        day_of_year -= days_in_year;
        year += 1;
    }

    let (month, day) = day_of_year_to_month_day(day_of_year, is_leap_year(year));

    let mut idx = 0;
    write_u32_fixed(&mut buf, &mut idx, year, 4);
    write_u32_fixed(&mut buf, &mut idx, month, 2);
    write_u32_fixed(&mut buf, &mut idx, day, 2);
    buf[idx] = b'-'; idx += 1;
    write_u32_fixed(&mut buf, &mut idx, hour, 2);
    write_u32_fixed(&mut buf, &mut idx, minute, 2);
    write_u32_fixed(&mut buf, &mut idx, second, 2);

    std::str::from_utf8(&buf).unwrap().to_string()
}

fn is_leap_year(year: u32) -> bool {
    (year % 4 == 0) && (year % 100 != 0 || year % 400 == 0)
}

fn day_of_year_to_month_day(doy: u32, leap: bool) -> (u32, u32) {
    let mut days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if leap {
        days_in_month[1] = 29;
    }
    let mut remaining = doy + 1;
    for (month, &dim) in (1u32..).zip(days_in_month.iter()) {
        if remaining <= dim {
            return (month, remaining);
        }
        remaining -= dim;
    }
    (12, 31)
}

fn write_u32_fixed(buf: &mut [u8; 15], idx: &mut usize, val: u32, digits: usize) {
    let s = format!("{:0width$}", val, width = digits);
    for (i, ch) in s.bytes().enumerate() {
        buf[*idx + i] = ch;
    }
    *idx += digits;
}

pub fn write_shard(output_dir: &Path, args: &Args, records: &[Record]) -> std::io::Result<ShardInfo> {
    let timestamp = get_utc_timestamp();
    let shard_name = if args.label.is_empty() {
        format!("selfplay-{}.bin", timestamp)
    } else {
        format!("selfplay-{}-{}.bin", timestamp, args.label.replace(' ', "_"))
    };
    let shard_path = output_dir.join(&shard_name);
    let mut writer = DatasetWriter::new(&shard_path)?;
    for record in records {
        writer.write_record(record)?;
    }
    let record_count = writer.finish()?;
    let data = fs::read(&shard_path)?;
    let sha256_hex = to_hex(&hash(&data));
    Ok(ShardInfo {
        name: shard_name,
        timestamp,
        commit: get_commit_hash(),
        record_count,
        size_bytes: data.len() as u64,
        sha256: sha256_hex,
    })
}

pub fn write_manifest(output_dir: &Path, shard: &ShardInfo, args: &Args) -> std::io::Result<()> {
    let manifest = Manifest {
        timestamp: shard.timestamp.clone(),
        commit: shard.commit.clone(),
        config: RunConfig {
            games: args.games,
            depth: u32::from(args.depth),
            seed: args.seed,
            ply_random: args.ply_random,
            label: args.label.clone(),
        },
        shard_file: shard.name.clone(),
        sha256: shard.sha256.clone(),
        size_bytes: shard.size_bytes,
        record_count: shard.record_count,
        format_name: "KMRCDS01".to_string(),
        format_version: VERSION,
    };
    manifest.write_json(output_dir.join(format!("{}.manifest.json", shard.name)))
}
