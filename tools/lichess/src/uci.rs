use libc::{SIGINT, SIGTERM, sigaction, sigemptyset};
use std::io::{BufRead, BufReader, Write};
use std::os::raw::c_int;
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicI32, Ordering};
use std::sync::mpsc;
use std::thread;
use std::time::{Duration, Instant};

static SHUTDOWN: AtomicBool = AtomicBool::new(false);
static ENGINE_PID: AtomicI32 = AtomicI32::new(-1);
static WAKE_READ: AtomicI32 = AtomicI32::new(-1);
static WAKE_WRITE: AtomicI32 = AtomicI32::new(-1);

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
        let stdin = match child.stdin.take() {
            Some(s) => s,
            None => {
                let _ = child.kill();
                let _ = child.wait();
                return None;
            }
        };
        let stdout = match child.stdout.take() {
            Some(s) => s,
            None => {
                let _ = child.kill();
                let _ = child.wait();
                return None;
            }
        };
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
        ENGINE_PID.store(child.id() as i32, Ordering::SeqCst);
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
        ENGINE_PID.store(-1, Ordering::SeqCst);
    }
}

pub fn shutdown_requested() -> bool {
    SHUTDOWN.load(Ordering::SeqCst)
}

pub fn wake_fd() -> i32 {
    WAKE_READ.load(Ordering::SeqCst)
}

extern "C" fn on_shutdown_signal(_signum: c_int) {
    SHUTDOWN.store(true, Ordering::SeqCst);
    let pid = ENGINE_PID.load(Ordering::SeqCst);
    if pid >= 0 {
        unsafe {
            libc::kill(pid, libc::SIGKILL);
        }
    }
    let wfd = WAKE_WRITE.load(Ordering::SeqCst);
    if wfd >= 0 {
        let byte: [u8; 1] = [1];
        unsafe {
            libc::write(wfd, byte.as_ptr() as *const libc::c_void, 1);
        }
    }
}

pub fn install_shutdown_signals() -> bool {
    let mut fds = [-1; 2];
    let pair = unsafe {
        libc::socketpair(
            libc::AF_UNIX,
            libc::SOCK_STREAM | libc::SOCK_CLOEXEC,
            0,
            fds.as_mut_ptr(),
        )
    };
    if pair != 0 {
        eprintln!("shutdown wake socketpair failed");
        return false;
    }
    for fd in fds {
        unsafe {
            libc::fcntl(fd, libc::F_SETFL, libc::O_NONBLOCK);
        }
    }
    WAKE_READ.store(fds[0], Ordering::SeqCst);
    WAKE_WRITE.store(fds[1], Ordering::SeqCst);
    let mut action: sigaction = unsafe { std::mem::zeroed() };
    action.sa_sigaction = on_shutdown_signal as *const () as libc::sighandler_t;
    action.sa_flags = 0;
    action.sa_restorer = None;
    unsafe {
        sigemptyset(&mut action.sa_mask);
    }
    for signum in [SIGINT, SIGTERM] {
        let rc = unsafe { sigaction(signum, &action, std::ptr::null_mut()) };
        if rc != 0 {
            eprintln!("shutdown signal {signum} install failed");
            return false;
        }
    }
    true
}
