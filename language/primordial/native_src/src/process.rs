// SPDX-License-Identifier: AGPL-3.0-or-later
//! Bounded Unix subprocesses. Configuration is supplied by the trusted host only.
use crate::diagnostic::{fail, Diagnostic, NResult};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::{Read, Write};
use std::os::fd::AsRawFd;
use std::os::unix::fs::DirBuilderExt;
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStderr, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::{
    atomic::{AtomicBool, AtomicU64, Ordering},
    Arc, Mutex,
};
use std::time::{Duration, Instant};

#[derive(Clone, Default)]
pub struct Cancellation {
    flag: Arc<AtomicBool>,
    parent: Option<Arc<Cancellation>>,
}
impl Cancellation {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn child(&self) -> Self {
        Self {
            flag: Arc::new(AtomicBool::new(false)),
            parent: Some(Arc::new(self.clone())),
        }
    }
    pub fn cancel(&self) {
        self.flag.store(true, Ordering::SeqCst);
    }
    pub fn is_set(&self) -> bool {
        self.flag.load(Ordering::SeqCst) || self.parent.as_ref().is_some_and(|p| p.is_set())
    }
}

#[derive(Clone)]
pub struct Budget {
    pub max_calls: u64,
    pub max_output: u64,
    /// Re-issue bounds (B2 step 2): host budgets, defaults 2; set after `new`.
    pub max_provider_faults: u64,
    pub max_invalid_answers: u64,
    pub deadline: Instant,
    parent: Option<Arc<Budget>>,
    usage: Arc<Mutex<(u64, u64)>>,
}
impl Budget {
    pub fn new(
        calls: impl TryInto<u64>,
        output_bytes: impl TryInto<u64>,
        seconds: f64,
    ) -> NResult<Self> {
        let calls = calls
            .try_into()
            .map_err(|_| Diagnostic::new("E_BUDGET", "Nonnegative integer budgets required"))?;
        let output_bytes = output_bytes
            .try_into()
            .map_err(|_| Diagnostic::new("E_BUDGET", "Nonnegative integer budgets required"))?;
        if !seconds.is_finite() || seconds <= 0.0 {
            return fail("E_BUDGET", "Positive deadline required");
        }
        let duration = Duration::try_from_secs_f64(seconds)
            .map_err(|_| Diagnostic::new("E_BUDGET", "Invalid deadline"))?;
        let deadline = Instant::now()
            .checked_add(duration)
            .ok_or_else(|| Diagnostic::new("E_BUDGET", "Invalid deadline"))?;
        Ok(Self {
            max_provider_faults: 2,
            max_invalid_answers: 2,
            max_calls: calls,
            max_output: output_bytes,
            deadline,
            parent: None,
            usage: Arc::new(Mutex::new((0, 0))),
        })
    }
    pub fn attenuate(&self, max_calls: i64, max_output_bytes: i64, timeout_ms: i64) -> NResult<Self> {
        if max_calls < 0 || max_output_bytes < 0 || timeout_ms < 0 {
            return fail("E_BUDGET", "Nonnegative integer child budgets required");
        }
        let calls = if max_calls > 0 {
            (max_calls as u64).min(self.max_calls)
        } else {
            self.max_calls
        };
        let output = if max_output_bytes > 0 {
            (max_output_bytes as u64).min(self.max_output)
        } else {
            self.max_output
        };
        let deadline = if timeout_ms > 0 {
            let child_dl = Instant::now()
                .checked_add(Duration::from_millis(timeout_ms as u64))
                .unwrap_or(self.deadline);
            child_dl.min(self.deadline)
        } else {
            self.deadline
        };
        Ok(Self {
            max_provider_faults: self.max_provider_faults,
            max_invalid_answers: self.max_invalid_answers,
            max_calls: calls,
            max_output: output,
            deadline,
            parent: Some(Arc::new(self.clone())),
            usage: Arc::new(Mutex::new((0, 0))),
        })
    }
    pub fn check(&self, cancellation: &Cancellation) -> NResult<()> {
        if cancellation.is_set() {
            return fail("E_CANCELLED", "Task cancelled");
        }
        if Instant::now() >= self.deadline {
            return fail("E_DEADLINE", "Task deadline exceeded");
        }
        if let Some(parent) = &self.parent {
            parent.check(cancellation)?;
        }
        Ok(())
    }
    pub fn usage(&self) -> (u64, u64) {
        *self.usage.lock().unwrap_or_else(|e| e.into_inner())
    }
    pub fn sync_from_committed(&self, calls: u64, bytes: u64) {
        let mut usage = self.usage.lock().unwrap_or_else(|e| e.into_inner());
        usage.0 = usage.0.max(calls);
        usage.1 = usage.1.max(bytes);
    }
    pub fn charge_call(&self, cancellation: &Cancellation) -> NResult<()> {
        self.check(cancellation)?;
        let mut usage = self.usage.lock().unwrap_or_else(|e| e.into_inner());
        if usage.0 >= self.max_calls {
            return fail("E_BUDGET", "Model-call budget exhausted");
        }
        if let Some(parent) = &self.parent {
            parent.charge_call(cancellation)?;
        }
        usage.0 += 1;
        Ok(())
    }
    pub fn charge_output(&self, count: usize, cancellation: &Cancellation) -> NResult<()> {
        self.check(cancellation)?;
        let mut usage = self.usage.lock().unwrap_or_else(|e| e.into_inner());
        let next = usage
            .1
            .checked_add(count as u64)
            .ok_or_else(|| Diagnostic::new("E_BUDGET", "Output budget exhausted"))?;
        if next > self.max_output {
            return fail("E_BUDGET", "Output budget exhausted");
        }
        if let Some(parent) = &self.parent {
            parent.charge_output(count, cancellation)?;
        }
        usage.1 = next;
        Ok(())
    }
}

/// Set by a detached call worker: the pid of the program it serves, handed to the provider as
/// `PRIMORDIAL_PROGRAM_PID` (reference: `callworker.py`).
static PROGRAM_PID: std::sync::OnceLock<u64> = std::sync::OnceLock::new();
pub fn set_program_pid(pid: u64) {
    let _ = PROGRAM_PID.set(pid);
}
pub fn subscription_environment() -> BTreeMap<String, String> {
    let mut env = allowlisted_environment();
    if let Some(pid) = PROGRAM_PID.get() {
        env.insert("PRIMORDIAL_PROGRAM_PID".into(), pid.to_string());
    }
    env
}
fn allowlisted_environment() -> BTreeMap<String, String> {
    [
        "HOME",
        "USER",
        "LOGNAME",
        "PATH",
        "SHELL",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "TMPDIR",
        "SYSTEMROOT",
    ]
    .iter()
    .filter_map(|k| std::env::var(k).ok().map(|v| (k.to_string(), v)))
    .collect()
}
pub fn resolve_executable(name: &str) -> NResult<PathBuf> {
    let candidate = if name.contains('/') {
        PathBuf::from(name)
    } else {
        std::env::split_paths(&std::env::var_os("PATH").unwrap_or_default())
            .map(|p| p.join(name))
            .find(|p| {
                p.is_file() && {
                    use std::os::unix::fs::PermissionsExt;
                    p.metadata()
                        .map(|m| m.permissions().mode() & 0o111 != 0)
                        .unwrap_or(false)
                }
            })
            .ok_or_else(|| Diagnostic::new("E_PROVIDER_CONFIG", "Executable unavailable"))?
    };
    candidate
        .canonicalize()
        .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Executable cannot be resolved").into())
}
pub fn file_hash(path: &Path) -> NResult<String> {
    let mut file = File::open(path)
        .map_err(|_| Diagnostic::new("E_FOREIGN_IDENTITY", "Registered file unavailable"))?;
    let mut hash = Sha256::new();
    let mut buffer = [0u8; 65536];
    loop {
        let n = file
            .read(&mut buffer)
            .map_err(|_| Diagnostic::new("E_FOREIGN_IDENTITY", "Registered file unreadable"))?;
        if n == 0 {
            break;
        }
        hash.update(&buffer[..n]);
    }
    Ok(format!("{:x}", hash.finalize()))
}

pub struct TemporaryDirectory(pub PathBuf);
impl TemporaryDirectory {
    pub fn new(prefix: &str) -> NResult<Self> {
        static SEQUENCE: AtomicU64 = AtomicU64::new(0);
        for _ in 0..100 {
            let id = SEQUENCE.fetch_add(1, Ordering::Relaxed);
            let timestamp = std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_nanos();
            let path = std::env::temp_dir()
                .join(format!("{prefix}-{}-{timestamp}-{id}", std::process::id()));
            match fs::DirBuilder::new().mode(0o700).create(&path) {
                Ok(()) => return Ok(Self(path)),
                Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
                Err(_) => return fail("E_HOST_IO", "Cannot create isolated provider directory"),
            }
        }
        fail("E_HOST_IO", "Cannot allocate isolated provider directory")
    }
}
impl Drop for TemporaryDirectory {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

/// All reads/writes are nonblocking; no pipe owner can stall the deadline loop.
pub struct BoundedProcess {
    child: Child,
    stdin: Option<ChildStdin>,
    stdout: Option<ChildStdout>,
    stderr: Option<ChildStderr>,
    output: Vec<u8>,
    consumed: usize,
    total: usize,
    stderr_total: usize,
    combined_limit: bool,
    limit: usize,
    deadline: Instant,
    cancellation: Cancellation,
    budget: Budget,
}
impl BoundedProcess {
    pub fn spawn(
        argv: &[String],
        cwd: &Path,
        timeout: f64,
        max_output: usize,
        cancellation: &Cancellation,
        budget: &Budget,
    ) -> NResult<Self> {
        if argv.is_empty()
            || argv.iter().any(|a| a.contains('\0'))
            || !timeout.is_finite()
            || timeout <= 0.0
            || max_output == 0
        {
            return fail(
                "E_PROVIDER_CONFIG",
                "Positive process bounds and valid argv required",
            );
        }
        let duration = Duration::try_from_secs_f64(timeout)
            .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Invalid timeout"))?;
        let deadline = Instant::now()
            .checked_add(duration)
            .ok_or_else(|| Diagnostic::new("E_PROVIDER_CONFIG", "Invalid timeout"))?;
        budget.check(cancellation)?;
        let mut command = Command::new(&argv[0]);
        command
            .args(&argv[1..])
            .current_dir(cwd)
            .env_clear()
            .envs(subscription_environment())
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        unsafe {
            command.pre_exec(|| {
                if libc::setsid() == -1 {
                    Err(std::io::Error::last_os_error())
                } else {
                    Ok(())
                }
            });
        }
        let mut child = command.spawn().map_err(|_| {
            Diagnostic::new("E_PROVIDER_CONFIG", "Provider process could not be started")
        })?;
        let stdin = child.stdin.take();
        let stdout = child.stdout.take();
        let stderr = child.stderr.take();
        let process = Self {
            child,
            stdin,
            stdout,
            stderr,
            output: Vec::new(),
            consumed: 0,
            total: 0,
            stderr_total: 0,
            combined_limit: true,
            limit: max_output,
            deadline,
            cancellation: cancellation.clone(),
            budget: budget.clone(),
        };
        for fd in [
            process.stdin.as_ref().unwrap().as_raw_fd(),
            process.stdout.as_ref().unwrap().as_raw_fd(),
            process.stderr.as_ref().unwrap().as_raw_fd(),
        ] {
            unsafe {
                let flags = libc::fcntl(fd, libc::F_GETFL);
                if flags < 0 || libc::fcntl(fd, libc::F_SETFL, flags | libc::O_NONBLOCK) < 0 {
                    return fail("E_HOST_IO", "Cannot configure bounded process pipes");
                }
            }
        }
        Ok(process)
    }
    fn check(&self) -> NResult<()> {
        self.budget.check(&self.cancellation)?;
        if Instant::now() >= self.deadline {
            return fail("E_PROVIDER_TIMEOUT", "Provider subprocess timed out");
        }
        Ok(())
    }
    fn drain(&mut self) -> NResult<()> {
        self.check()?;
        let mut buffer = [0u8; 16384];
        for is_stdout in [true, false] {
            loop {
                let read = if is_stdout {
                    match self.stdout.as_mut() {
                        Some(s) => s.read(&mut buffer),
                        None => break,
                    }
                } else {
                    match self.stderr.as_mut() {
                        Some(s) => s.read(&mut buffer),
                        None => break,
                    }
                };
                match read {
                    Ok(0) => {
                        if is_stdout {
                            self.stdout = None;
                        } else {
                            self.stderr = None;
                        }
                        break;
                    }
                    Ok(n) => {
                        self.total = self.total.checked_add(n).ok_or_else(|| {
                            Diagnostic::new("E_PROVIDER_OUTPUT", "Provider output limit exceeded")
                        })?;
                        if is_stdout {
                            self.output.extend_from_slice(&buffer[..n]);
                        } else {
                            self.stderr_total += n;
                        }
                        if (self.combined_limit && self.total > self.limit)
                            || (!self.combined_limit
                                && (self.output.len() > self.limit
                                    || self.stderr_total > self.limit))
                        {
                            return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
                        }
                        self.check()?;
                    }
                    Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => break,
                    Err(e) if e.kind() == std::io::ErrorKind::Interrupted => continue,
                    Err(_) => return fail("E_HOST_IO", "Provider pipe read failed"),
                }
            }
        }
        Ok(())
    }
    fn pause(&mut self) -> NResult<()> {
        self.check()?;
        let mut fds = Vec::new();
        if let Some(s) = &self.stdout {
            fds.push(libc::pollfd {
                fd: s.as_raw_fd(),
                events: libc::POLLIN,
                revents: 0,
            });
        }
        if let Some(s) = &self.stderr {
            fds.push(libc::pollfd {
                fd: s.as_raw_fd(),
                events: libc::POLLIN,
                revents: 0,
            });
        }
        unsafe {
            libc::poll(fds.as_mut_ptr(), fds.len() as libc::nfds_t, 10);
        }
        self.drain()
    }
    pub fn send(&mut self, payload: &[u8]) -> NResult<()> {
        if payload.len() > 1048576 {
            return fail("E_LIMIT", "Provider input exceeds 1 MiB");
        }
        let mut offset = 0;
        while offset < payload.len() {
            self.drain()?;
            let Some(stdin) = self.stdin.as_mut() else {
                return fail("E_PROVIDER_EXIT", "Provider closed input");
            };
            match stdin.write(&payload[offset..]) {
                Ok(0) => return fail("E_PROVIDER_EXIT", "Provider closed input"),
                Ok(n) => offset += n,
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock => self.pause()?,
                Err(e) if e.kind() == std::io::ErrorKind::Interrupted => {}
                Err(e) if e.kind() == std::io::ErrorKind::BrokenPipe => {
                    self.stdin = None;
                    return Ok(());
                }
                Err(_) => return fail("E_HOST_IO", "Provider pipe write failed"),
            }
        }
        Ok(())
    }
    pub fn close_input(&mut self) {
        self.stdin = None;
    }
    pub fn separate_stream_limits(&mut self) {
        self.combined_limit = false;
    }
    pub fn stderr_bytes(&self) -> usize {
        self.stderr_total
    }
    pub fn receive_line(&mut self) -> NResult<Vec<u8>> {
        loop {
            self.drain()?;
            if let Some(i) = self.output[self.consumed..]
                .iter()
                .position(|b| *b == b'\n')
            {
                let end = self.consumed + i;
                let result = self.output[self.consumed..end].to_vec();
                self.consumed = end + 1;
                return Ok(result);
            }
            if self.stdout.is_none() {
                return fail("E_FOREIGN_PROTOCOL", "MCP closed output before response");
            }
            self.pause()?;
        }
    }
    pub fn finish(mut self) -> NResult<Vec<u8>> {
        self.close_input();
        loop {
            self.drain()?;
            let status = self
                .child
                .try_wait()
                .map_err(|_| Diagnostic::new("E_HOST_IO", "Provider wait failed"))?;
            if let Some(status) = status {
                if self.stdout.is_none() && self.stderr.is_none() {
                    if !status.success() {
                        return fail(
                            "E_PROVIDER_EXIT",
                            format!("Provider exited with code {}", status.code().unwrap_or(-1)),
                        );
                    }
                    return Ok(std::mem::take(&mut self.output));
                }
            }
            self.pause()?;
        }
    }
}
impl Drop for BoundedProcess {
    fn drop(&mut self) {
        unsafe {
            libc::kill(-(self.child.id() as i32), libc::SIGKILL);
        }
        let _ = self.child.wait();
    }
}
pub fn run_bounded(
    argv: &[String],
    payload: &[u8],
    cwd: &Path,
    timeout: f64,
    max_output: usize,
    cancellation: &Cancellation,
    budget: &Budget,
) -> NResult<Vec<u8>> {
    let mut process = BoundedProcess::spawn(argv, cwd, timeout, max_output, cancellation, budget)?;
    process.send(payload)?;
    process.finish()
}
