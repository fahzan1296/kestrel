use kestrel_training_core::dataset::VERSION;
use std::fs;
use std::path::Path;
pub struct ShardEntry {
    pub name: String,
    pub sha256: String,
}

pub struct Manifest {
    pub timestamp: String,
    pub commit: String,
    pub epochs: usize,
    pub learning_rate: f32,
    pub batch_size: usize,
    pub holdout_fraction: f32,
    pub seed: u64,
    pub input_shards: Vec<ShardEntry>,
    pub output_knn: String,
    pub output_knn_sha256: String,
    pub holdout_loss: f32,
    pub holdout_wdl_loss: f32,
    pub holdout_cp_loss: f32,
    pub holdout_wdl_accuracy: f32,
}

pub fn get_commit_hash() -> String {
    if let Ok(commit) = std::env::var("KESTREL_COMMIT")
        && !commit.is_empty()
    {
        return commit;
    }
    if let Ok(output) = std::process::Command::new("git")
        .args(["rev-parse", "HEAD"])
        .output()
        && output.status.success()
    {
        return String::from_utf8_lossy(&output.stdout).trim().to_string();
    }
    "unknown".to_string()
}

pub fn get_utc_timestamp() -> String {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .expect("Time went backwards")
        .as_secs();
    let mut secs = now as i64;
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

    let mut buf = [0u8; 15];
    let mut idx = 0;
    write_u32_fixed(&mut buf, &mut idx, year, 4);
    write_u32_fixed(&mut buf, &mut idx, month, 2);
    write_u32_fixed(&mut buf, &mut idx, day, 2);
    buf[idx] = b'-';
    idx += 1;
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

fn escape_json(s: &str) -> String {
    s.replace('\\', "\\\\")
        .replace('"', "\\\"")
        .replace('\n', "\\n")
        .replace('\r', "\\r")
        .replace('\t', "\\t")
}

impl Manifest {
    pub fn write_json<P: AsRef<Path>>(&self, path: P) -> std::io::Result<()> {
        let mut shards_json = String::new();
        for (i, shard) in self.input_shards.iter().enumerate() {
            if i > 0 {
                shards_json.push(',');
            }
            shards_json.push_str(&format!(
                "{{ \"name\": \"{}\", \"sha256\": \"{}\" }}",
                escape_json(&shard.name),
                shard.sha256
            ));
        }
        let json = format!(
            r#"{{
  "timestamp": "{}",
  "commit": "{}",
  "config": {{
    "epochs": {},
    "learning_rate": {},
    "batch_size": {},
    "holdout_fraction": {},
    "seed": "0x{:x}"
  }},
  "input_shards": [{}],
  "output_knn": "{}",
  "output_knn_sha256": "{}",
  "holdout_loss": {:.6},
  "holdout_wdl_loss": {:.6},
  "holdout_cp_loss": {:.6},
  "holdout_wdl_accuracy": {:.6},
  "format_name": "KMRCDS01",
  "format_version": {}
}}"#,
            self.timestamp,
            self.commit,
            self.epochs,
            self.learning_rate,
            self.batch_size,
            self.holdout_fraction,
            self.seed,
            shards_json,
            self.output_knn,
            self.output_knn_sha256,
            self.holdout_loss,
            self.holdout_wdl_loss,
            self.holdout_cp_loss,
            self.holdout_wdl_accuracy,
            VERSION
        );
        fs::write(path, json)
    }
}
