//! KMRCDS01 dataset manifest for a shard.

use std::path::Path;

#[derive(Debug, Clone)]
pub struct Manifest {
    pub timestamp: String,
    pub commit: String,
    pub config: RunConfig,
    pub shard_file: String,
    pub sha256: String,
    pub size_bytes: u64,
    pub record_count: u64,
    pub format_name: String,
    pub format_version: u32,
}

#[derive(Debug, Clone)]
pub struct RunConfig {
    pub games: u32,
    pub depth: u32,
    pub seed: u64,
    pub ply_random: u32,
    pub label: String,
}

impl Manifest {
    pub fn write_json<P: AsRef<Path>>(&self, path: P) -> std::io::Result<()> {
        let json = self.to_json();
        std::fs::write(path, json)
    }

    fn to_json(&self) -> String {
        format!(
            r#"{{
  "timestamp": "{}",
  "commit": "{}",
  "config": {{
    "games": {},
    "depth": {},
    "seed": "0x{:x}",
    "ply_random": {},
    "label": "{}"
  }},
  "shard_file": "{}",
  "sha256": "{}",
  "size_bytes": {},
  "record_count": {},
  "format_name": "{}",
  "format_version": {}
}}"#,
            self.timestamp,
            self.commit,
            self.config.games,
            self.config.depth,
            self.config.seed,
            self.config.ply_random,
            escape_json(&self.config.label),
            self.shard_file,
            self.sha256,
            self.size_bytes,
            self.record_count,
            self.format_name,
            self.format_version,
        )
    }
}

fn escape_json(s: &str) -> String {
    s.replace('\\', "\\\\")
        .replace('"', "\\\"")
        .replace('\n', "\\n")
        .replace('\r', "\\r")
        .replace('\t', "\\t")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_manifest_json() {
        let manifest = Manifest {
            timestamp: "2024-01-01T00:00:00Z".to_string(),
            commit: "abc123".to_string(),
            config: RunConfig {
                games: 10,
                depth: 4,
                seed: 0x1234,
                ply_random: 5,
                label: "test".to_string(),
            },
            shard_file: "selfplay-20240101-000000.bin".to_string(),
            sha256: "deadbeef".to_string(),
            size_bytes: 112,
            record_count: 1,
            format_name: "KMRCDS01".to_string(),
            format_version: 1,
        };
        let json = manifest.to_json();
        assert!(json.contains("timestamp"));
        assert!(json.contains("abc123"));
        assert!(json.contains("10"));
        assert!(json.contains("4"));
        assert!(json.contains("0x1234"));
        assert!(json.contains("5"));
        assert!(json.contains("test"));
        assert!(json.contains("deadbeef"));
        assert!(json.contains("112"));
        assert!(json.contains("KMRCDS01"));
        assert!(json.contains("1"));
    }
}
