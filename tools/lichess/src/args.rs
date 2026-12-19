use std::fs;
use std::thread;
use std::time::Duration;

pub struct Args {
    pub engine: String,
    pub model: String,
    pub movetime: u64,
    pub depth_cap: u32,
    pub nodes_cap: u64,
}

pub fn parse_args() -> Args {
    let mut a = Args {
        engine: "build/engine".to_string(),
        model: "models/kestrel-3-tsg-sgm.k3sg".to_string(),
        movetime: 30000,
        depth_cap: 12,
        nodes_cap: 3_000_000,
    };
    let raw: Vec<String> = std::env::args().collect();
    let mut i = 1;
    while i + 1 < raw.len() {
        match raw[i].as_str() {
            "--engine" => {
                a.engine = raw[i + 1].clone();
                i += 2;
            }
            "--model" => {
                a.model = raw[i + 1].clone();
                i += 2;
            }
            "--movetime" => {
                if let Ok(v) = raw[i + 1].parse() {
                    a.movetime = v;
                }
                i += 2;
            }
            "--depth-cap" => {
                if let Ok(v) = raw[i + 1].parse() {
                    a.depth_cap = v;
                }
                i += 2;
            }
            "--nodes-cap" => {
                if let Ok(v) = raw[i + 1].parse() {
                    a.nodes_cap = v;
                }
                i += 2;
            }
            other => {
                eprintln!("unknown argument {other}");
                i += 2;
            }
        }
    }
    a
}

pub fn read_token() -> Option<String> {
    if let Ok(v) = std::env::var("LICHESS_TOKEN")
        && !v.is_empty()
    {
        return Some(v);
    }
    for path in ["./.env".to_string(), format!("{}/secrets/.env", home())] {
        if let Ok(text) = fs::read_to_string(&path) {
            for line in text.lines() {
                let t = line.trim();
                if let Some(rest) = t.strip_prefix("LICHESS_TOKEN=") {
                    let v = rest.trim().trim_matches('"').trim_matches('\'').to_string();
                    if !v.is_empty() {
                        return Some(v);
                    }
                }
            }
        }
    }
    None
}

pub fn home() -> String {
    std::env::var("HOME").unwrap_or_else(|_| "/root".to_string())
}

pub fn fetch_bot_user(client: &crate::http::Client) -> Option<String> {
    for _ in 0..5 {
        let out = client.get("/api/account");
        if out.fatal() {
            let wait = out.retry_after.unwrap_or(2).min(60);
            thread::sleep(Duration::from_secs(wait));
            continue;
        }
        if out.code == 200
            && let Some(v) = crate::json::parse(&out.body)
        {
            let id = v
                .get("id")
                .and_then(|i| i.as_str())
                .unwrap_or("")
                .to_string();
            if !id.is_empty() {
                return Some(id);
            }
        }
        thread::sleep(Duration::from_secs(2));
    }
    None
}
