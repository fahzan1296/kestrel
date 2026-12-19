use std::io::{BufRead, BufReader, Write};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

pub struct Engine {
    child: Child,
    stdin: ChildStdin,
    rx: mpsc::Receiver<String>,
}

impl Engine {
    pub fn spawn(path: &str) -> Option<Engine> {
        let mut cmd = Command::new(path);
        cmd.stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null());
        let mut child = cmd.spawn().ok()?;
        let stdin = child.stdin.take()?;
        let stdout = child.stdout.take()?;
        let (tx, rx) = mpsc::channel();
        thread::spawn(move || {
            let reader = BufReader::new(stdout);
            for line in reader.lines() {
                match line {
                    Ok(l) => {
                        if tx.send(l).is_err() {
                            break;
                        }
                    }
                    Err(_) => break,
                }
            }
        });
        Some(Engine { child, stdin, rx })
    }
    pub fn send(&mut self, line: &str) {
        let mut data = line.to_string();
        data.push('\n');
        let _ = self.stdin.write_all(data.as_bytes());
        let _ = self.stdin.flush();
    }
    pub fn expect(&mut self, token: &str, timeout_ms: u64) -> bool {
        let deadline = Instant::now() + Duration::from_millis(timeout_ms);
        while Instant::now() < deadline {
            let left = deadline.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(line) => {
                    if line.starts_with(token) {
                        return true;
                    }
                }
                Err(_) => return false,
            }
        }
        false
    }
    pub fn go_best(&mut self, budget_ms: u64) -> Option<String> {
        let deadline = Instant::now() + Duration::from_millis(budget_ms + 5000);
        let mut best = None;
        while Instant::now() < deadline {
            let left = deadline.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(line) => {
                    if line.starts_with("bestmove") {
                        let mut it = line.split_whitespace();
                        it.next();
                        if let Some(m) = it.next() {
                            best = Some(m.to_string());
                        }
                        return best;
                    }
                }
                Err(_) => return best,
            }
        }
        best
    }
}
impl Drop for Engine {
    fn drop(&mut self) {
        let _ = self.stdin.write_all(b"quit\n");
        let _ = self.stdin.flush();
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}
