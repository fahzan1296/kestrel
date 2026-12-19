use std::io::{BufRead, BufReader, Read};
use std::process::{Child, ChildStdout, Command, Stdio};
use std::sync::atomic::{AtomicU32, Ordering};

pub const BASE: &str = "https://lichess.org";

pub struct Client {
    pub token: String,
}

impl Client {
    pub fn bearer(&self) -> String {
        format!("Authorization: Bearer {}", self.token)
    }
    pub fn post(&self, url: &str, form: &[(&str, &str)]) -> PostOut {
        let mut args: Vec<String> = vec![
            "-sS".to_string(),
            "-X".to_string(),
            "POST".to_string(),
            "-w".to_string(),
            "\n%{http_code}".to_string(),
            "-H".to_string(),
            self.bearer(),
        ];
        for (k, v) in form {
            args.push("--data".to_string());
            args.push(format!("{}={}", k, v));
        }
        args.push(format!("{}{}", BASE, url));
        self.run(&args)
    }
    pub fn get(&self, url: &str) -> PostOut {
        let args = vec![
            "-sS".to_string(),
            "-w".to_string(),
            "\n%{http_code}".to_string(),
            "-H".to_string(),
            self.bearer(),
            format!("{}{}", BASE, url),
        ];
        self.run(&args)
    }
    fn run(&self, args: &[String]) -> PostOut {
        static N: AtomicU32 = AtomicU32::new(0);
        let n = N.fetch_add(1, Ordering::Relaxed);
        let header_path =
            std::env::temp_dir().join(format!("lichess-bot-hdr-{}-{}.txt", std::process::id(), n));
        let mut cmd = Command::new("curl");
        cmd.args(args)
            .arg("-D")
            .arg(&header_path)
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        let out = cmd.output();
        let mut headers = String::new();
        if let Ok(mut f) = std::fs::File::open(&header_path) {
            let _ = f.read_to_string(&mut headers);
        }
        let _ = std::fs::remove_file(&header_path);
        match out {
            Ok(o) => {
                let text = String::from_utf8_lossy(&o.stdout).into_owned();
                split_out(&text, &headers)
            }
            Err(e) => PostOut {
                code: 0,
                body: String::new(),
                retry_after: None,
                error: Some(e.to_string()),
            },
        }
    }
    pub fn spawn_stream(&self, url: &str) -> Option<Stream> {
        let args = vec![
            "-sS".to_string(),
            "-N".to_string(),
            "-H".to_string(),
            self.bearer(),
            format!("{}{}", BASE, url),
        ];
        let mut cmd = Command::new("curl");
        cmd.args(&args).stdout(Stdio::piped()).stderr(Stdio::null());
        let mut child = cmd.spawn().ok()?;
        let stdout = child.stdout.take()?;
        Some(Stream {
            child,
            reader: BufReader::new(stdout),
        })
    }
}

pub struct PostOut {
    pub code: i32,
    pub body: String,
    pub retry_after: Option<u64>,
    pub error: Option<String>,
}

impl PostOut {
    pub fn fatal(&self) -> bool {
        self.code == 429
            || (self.code == 0 && self.error.is_some())
            || self.code >= 500
    }
}

fn split_out(text: &str, headers: &str) -> PostOut {
    let lines: Vec<&str> = text.lines().collect();
    let mut code: i32 = 0;
    if let Some(last) = lines.last() {
        code = last.trim().parse().unwrap_or(0);
    }
    let body_lines: Vec<&str> = lines[..lines.len().saturating_sub(1)].to_vec();
    let mut body = body_lines.join("\n");
    if !body.is_empty() {
        body.push('\n');
    }
    let mut retry_after = None;
    for line in headers.lines() {
        let low = line.to_ascii_lowercase();
        if let Some(val) = low.strip_prefix("retry-after:") {
            retry_after = val.trim().split('.').next().and_then(|s| s.parse().ok());
        }
    }
    PostOut {
        code,
        body,
        retry_after,
        error: None,
    }
}

pub struct Stream {
    pub child: Child,
    reader: BufReader<ChildStdout>,
}

impl Stream {
    pub fn line(&mut self) -> Option<String> {
        let mut line = String::new();
        match self.reader.read_line(&mut line) {
            Ok(0) => None,
            Ok(_) => {
                while line.ends_with('\n') || line.ends_with('\r') {
                    line.pop();
                }
                Some(line)
            }
            Err(_) => None,
        }
    }
}

impl Drop for Stream {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
