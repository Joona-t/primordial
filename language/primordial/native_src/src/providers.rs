// SPDX-License-Identifier: AGPL-3.0-or-later
//! Production native providers (`stub`, `generic_cli`, `codex`, `gemini`, `openai_http`).
//! No paid-API SDK or ambient credential lookup.
use crate::diagnostic::{fail, Diagnostic, NResult};
use crate::process::{
    file_hash, resolve_executable, run_bounded, Budget, Cancellation, TemporaryDirectory,
};
use serde_json::{json, Value};
use std::collections::BTreeMap;
use std::fs;
use std::io::{Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::time::{Duration, Instant};

pub const DEFAULT_OPENAI_HTTP_URL: &str = "http://127.0.0.1:11434/v1/chat/completions";
pub const DEFAULT_OPENAI_HTTP_MODEL: &str = "local";

#[derive(Clone, Debug)]
pub struct ProviderResult {
    pub text: String,
    pub receipt: Value,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum SchemaMode {
    Flag,
    CodexFile,
    Prompt,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum OutputMode {
    Envelope,
    Codex,
}

#[derive(Clone, Debug)]
pub enum Provider {
    Stub,
    Cli {
        argv: Vec<String>,
        identity: String,
        timeout: f64,
        max_output: usize,
        schema_mode: SchemaMode,
        output_mode: OutputMode,
    },
    OpenAiHttp {
        url: String,
        model: String,
        identity: String,
        timeout: f64,
        max_output: usize,
    },
}

#[derive(Clone, Debug)]
struct ParsedHttpUrl {
    https: bool,
    host: String,
    port: u16,
    path_and_query: String,
}

fn validate_model_tag(model: Option<&str>) -> NResult<Option<String>> {
    let Some(m) = model else { return Ok(None) };
    if m.trim().is_empty() || m.chars().any(|c| c.is_whitespace() || c == ':') {
        return fail("E_PROVIDER_CONFIG", "Invalid provider model identifier");
    }
    Ok(Some(m.to_string()))
}

fn parse_openai_url(url: &str) -> NResult<ParsedHttpUrl> {
    if url.is_empty()
        || url.len() > 2048
        || url.bytes().any(|b| b <= 0x20 || b == 0x7f)
        || url.contains('#')
    {
        return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
    }
    let (https, rest) = if let Some(r) = url.strip_prefix("http://") {
        (false, r)
    } else if let Some(r) = url.strip_prefix("https://") {
        (true, r)
    } else {
        return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
    };
    let (authority, tail) = match rest.find(['/', '?']) {
        Some(idx) => (&rest[..idx], &rest[idx..]),
        None => (rest, "/"),
    };
    if authority.is_empty() || authority.contains('@') {
        return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
    }
    let default_port = if https { 443 } else { 80 };
    let (host, port) = if let Some(bracketed) = authority.strip_prefix('[') {
        let Some(end) = bracketed.find(']') else {
            return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
        };
        let h = &bracketed[..end];
        let after = &bracketed[end + 1..];
        let p = if after.is_empty() {
            default_port
        } else if let Some(p_str) = after.strip_prefix(':') {
            let parsed = p_str
                .parse::<u16>()
                .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Invalid provider URL"))?;
            if parsed == 0 {
                return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
            }
            parsed
        } else {
            return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
        };
        (h.to_string(), p)
    } else if let Some((h, p_str)) = authority.rsplit_once(':') {
        if h.is_empty() || h.contains(':') {
            return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
        }
        let parsed = p_str
            .parse::<u16>()
            .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Invalid provider URL"))?;
        if parsed == 0 {
            return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
        }
        (h.to_string(), parsed)
    } else {
        (authority.to_string(), default_port)
    };
    if host.is_empty() {
        return fail("E_PROVIDER_CONFIG", "Invalid provider URL");
    }
    let path_and_query = if tail.starts_with('?') {
        format!("/{tail}")
    } else {
        tail.to_string()
    };
    Ok(ParsedHttpUrl {
        https,
        host,
        port,
        path_and_query,
    })
}

fn parse_envelope_object(body: &Value) -> NResult<ProviderResult> {
    let Some(map) = body.as_object() else {
        return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
    };
    if map
        .get("is_error")
        .is_some_and(|v| v != &Value::Bool(false))
    {
        return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
    }
    if map
        .get("error")
        .is_some_and(|v| !v.is_null() && v != &Value::Bool(false))
    {
        return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
    }
    if map.get("subtype").is_some_and(|v| v != &json!("success")) {
        return fail("E_PROVIDER_RESULT", "Provider did not finish successfully");
    }
    let text = if let Some(structured) = map.get("structured_output").filter(|v| !v.is_null()) {
        match map.get("result").and_then(Value::as_str) {
            Some(s) if !s.is_empty() => s.to_string(),
            _ => match structured.as_str() {
                Some(s) => s.to_string(),
                None => crate::codec::canonical(structured),
            },
        }
    } else if let Some(r) = map.get("result").and_then(Value::as_str) {
        r.to_string()
    } else if let Some(r) = map.get("response").and_then(Value::as_str) {
        r.to_string()
    } else {
        return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
    };
    let receipt_keys = [
        "session_id",
        "thread_id",
        "usage",
        "modelUsage",
        "stats",
        "model",
        "subtype",
    ];
    let receipt = receipt_keys
        .iter()
        .filter_map(|k| map.get(*k).map(|v| (k.to_string(), v.clone())))
        .collect();
    Ok(ProviderResult {
        text,
        receipt: Value::Object(receipt),
    })
}

fn parse_json_bytes(raw: &[u8]) -> NResult<Value> {
    crate::codec::parse_inputs(raw).map_err(|_| {
        if crate::foreign::invalid_scalar_json(raw) {
            Diagnostic::new("E_ENCODING", "Provider Text must be valid UTF-8").into()
        } else {
            Diagnostic::new(
                "E_PROVIDER_RESULT",
                "Provider returned malformed or truncated JSON",
            )
            .into()
        }
    })
}

fn parse_codex_bytes(raw: &[u8]) -> NResult<ProviderResult> {
    let Ok(decoded) = std::str::from_utf8(raw) else {
        return fail(
            "E_PROVIDER_RESULT",
            "Provider returned malformed or truncated JSON",
        );
    };
    let trimmed = decoded.trim();
    if trimmed.is_empty() {
        return fail(
            "E_PROVIDER_RESULT",
            "Provider returned malformed or truncated JSON",
        );
    }
    if !trimmed.contains('\n') {
        let single = parse_json_bytes(trimmed.as_bytes())?;
        if single.as_object().is_some_and(|m| {
            m.contains_key("result")
                || m.contains_key("response")
                || m.contains_key("structured_output")
        }) {
            return parse_envelope_object(&single);
        }
    }
    let mut last_text: Option<String> = None;
    let mut receipt = serde_json::Map::new();
    for line in trimmed.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let event = parse_json_bytes(line.as_bytes())?;
        let Some(map) = event.as_object() else {
            return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
        };
        let ev_type = map.get("type").and_then(Value::as_str).unwrap_or("");
        if matches!(ev_type, "error" | "turn.failed")
            || map
                .get("is_error")
                .is_some_and(|v| v != &Value::Bool(false))
        {
            return fail("E_PROVIDER_RESULT", "Provider did not finish successfully");
        }
        if ev_type == "thread.started" {
            if let Some(tid) = map.get("thread_id").and_then(Value::as_str) {
                receipt.insert("session_id".into(), json!(tid));
            }
        } else if ev_type == "turn.completed" {
            if let Some(usage) = map.get("usage").filter(|v| v.is_object()) {
                receipt.insert("usage".into(), usage.clone());
            }
        } else if ev_type == "item.completed" {
            if let Some(item) = map.get("item").and_then(Value::as_object) {
                let itype = item.get("type").and_then(Value::as_str).unwrap_or("");
                if matches!(itype, "agent_message" | "message") {
                    if let Some(t) = item.get("text").and_then(Value::as_str) {
                        last_text = Some(t.to_string());
                    }
                }
            }
        }
    }
    let Some(text) = last_text else {
        return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
    };
    Ok(ProviderResult {
        text,
        receipt: Value::Object(receipt),
    })
}

fn decode_chunked_body(mut src: &[u8], max_output: usize) -> NResult<Vec<u8>> {
    let mut out = Vec::new();
    loop {
        let Some(pos) = src.windows(2).position(|w| w == b"\r\n") else {
            return fail(
                "E_PROVIDER_RESULT",
                "Provider returned malformed HTTP chunked response",
            );
        };
        let header = std::str::from_utf8(&src[..pos]).map_err(|_| {
            Diagnostic::new(
                "E_PROVIDER_RESULT",
                "Provider returned malformed HTTP chunked response",
            )
        })?;
        let size_hex = header.split(';').next().unwrap_or("").trim();
        let size = usize::from_str_radix(size_hex, 16).map_err(|_| {
            Diagnostic::new(
                "E_PROVIDER_RESULT",
                "Provider returned malformed HTTP chunked response",
            )
        })?;
        src = &src[pos + 2..];
        if size == 0 {
            break;
        }
        if out.len().saturating_add(size) > max_output {
            return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
        }
        if src.len() < size + 2 || &src[size..size + 2] != b"\r\n" {
            return fail(
                "E_PROVIDER_RESULT",
                "Provider returned truncated HTTP chunked response",
            );
        }
        out.extend_from_slice(&src[..size]);
        src = &src[size + 2..];
    }
    Ok(out)
}

fn http_post_json(
    parsed: &ParsedHttpUrl,
    full_url: &str,
    body_bytes: &[u8],
    timeout: f64,
    max_output: usize,
    cancellation: &Cancellation,
    budget: &Budget,
) -> NResult<Vec<u8>> {
    if parsed.https {
        #[cfg(feature = "http")]
        {
            let duration = Duration::try_from_secs_f64(timeout)
                .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Positive process bounds required"))?;
            let client = reqwest::blocking::Client::builder()
                .timeout(duration)
                .redirect(reqwest::redirect::Policy::none())
                .no_proxy()
                .build()
                .map_err(|_| Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP client init failed"))?;
            let mut resp = client
                .post(full_url)
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .body(body_bytes.to_vec())
                .send()
                .map_err(|e| {
                    if e.is_timeout() {
                        Diagnostic::new("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out")
                    } else {
                        Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP connection failed")
                    }
                })?;
            let status = resp.status().as_u16();
            let mut out = Vec::new();
            let mut buf = [0u8; 16384];
            loop {
                if cancellation.is_set() {
                    return fail("E_CANCELLED", "Provider request cancelled");
                }
                budget.check(cancellation)?;
                let n = resp.read(&mut buf).map_err(|e| {
                    if e.kind() == std::io::ErrorKind::TimedOut
                        || e.kind() == std::io::ErrorKind::WouldBlock
                    {
                        Diagnostic::new("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out")
                    } else {
                        Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP read failed")
                    }
                })?;
                if n == 0 {
                    break;
                }
                out.extend_from_slice(&buf[..n]);
                if out.len() > max_output {
                    return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
                }
            }
            if !(200..300).contains(&status) {
                return fail("E_PROVIDER_EXIT", format!("Provider HTTP status {status}"));
            }
            return Ok(out);
        }
        #[cfg(not(feature = "http"))]
        {
            let _ = full_url;
            return fail(
                "E_PROVIDER_CONFIG",
                "HTTPS provider requires http feature; use local http:// endpoint",
            );
        }
    }

    let start = Instant::now();
    let total_dur = Duration::try_from_secs_f64(timeout)
        .map_err(|_| Diagnostic::new("E_PROVIDER_CONFIG", "Positive process bounds required"))?;
    let addrs = (parsed.host.as_str(), parsed.port)
        .to_socket_addrs()
        .map_err(|_| Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP address resolution failed"))?
        .collect::<Vec<_>>();
    let Some(first_addr) = addrs.first() else {
        return fail("E_PROVIDER_EXIT", "Provider HTTP address resolution failed");
    };
    let mut stream = TcpStream::connect_timeout(first_addr, total_dur).map_err(|e| {
        if e.kind() == std::io::ErrorKind::TimedOut || start.elapsed() >= total_dur {
            Diagnostic::new("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out")
        } else {
            Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP connection failed")
        }
    })?;
    let step_timeout = total_dur.min(Duration::from_millis(50)).max(Duration::from_millis(5));
    let _ = stream.set_write_timeout(Some(total_dur));
    let _ = stream.set_read_timeout(Some(step_timeout));
    let host_header = if parsed.port == 80 {
        parsed.host.clone()
    } else if parsed.host.contains(':') {
        format!("[{}]:{}", parsed.host, parsed.port)
    } else {
        format!("{}:{}", parsed.host, parsed.port)
    };
    let req_head = format!(
        "POST {} HTTP/1.1\r\nHost: {}\r\nContent-Type: application/json\r\nAccept: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        parsed.path_and_query,
        host_header,
        body_bytes.len()
    );
    stream.write_all(req_head.as_bytes()).and_then(|_| stream.write_all(body_bytes)).map_err(|e| {
        if e.kind() == std::io::ErrorKind::TimedOut || start.elapsed() >= total_dur {
            Diagnostic::new("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out")
        } else {
            Diagnostic::new("E_PROVIDER_EXIT", "Provider HTTP write failed")
        }
    })?;
    let max_wire = max_output.saturating_add(32768);
    let mut wire = Vec::new();
    let mut buf = [0u8; 16384];
    let mut header_end: Option<usize> = None;
    loop {
        if cancellation.is_set() {
            return fail("E_CANCELLED", "Provider request cancelled");
        }
        budget.check(cancellation)?;
        if start.elapsed() >= total_dur {
            return fail("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out");
        }
        match stream.read(&mut buf) {
            Ok(0) => break,
            Ok(n) => {
                wire.extend_from_slice(&buf[..n]);
                if header_end.is_none() {
                    if let Some(pos) = wire.windows(4).position(|w| w == b"\r\n\r\n") {
                        header_end = Some(pos + 4);
                    } else if wire.len() > 32768 {
                        return fail("E_PROVIDER_OUTPUT", "Provider HTTP headers exceeded limit");
                    }
                }
                if let Some(hend) = header_end {
                    if wire.len().saturating_sub(hend) > max_output.saturating_add(4096)
                        || wire.len() > max_wire
                    {
                        return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
                    }
                }
            }
            Err(e)
                if matches!(
                    e.kind(),
                    std::io::ErrorKind::WouldBlock
                        | std::io::ErrorKind::TimedOut
                        | std::io::ErrorKind::Interrupted
                ) =>
            {
                if start.elapsed() >= total_dur {
                    return fail("E_PROVIDER_TIMEOUT", "Provider HTTP request timed out");
                }
            }
            Err(_) => return fail("E_PROVIDER_EXIT", "Provider HTTP read failed"),
        }
    }
    let Some(hend) = header_end else {
        return fail("E_PROVIDER_EXIT", "Provider closed HTTP connection without response");
    };
    let head_str = std::str::from_utf8(&wire[..hend - 4])
        .map_err(|_| Diagnostic::new("E_PROVIDER_RESULT", "Provider HTTP headers invalid UTF-8"))?;
    let mut lines = head_str.split("\r\n");
    let status_line = lines.next().unwrap_or("");
    let status = status_line
        .split_whitespace()
        .nth(1)
        .and_then(|s| s.parse::<u16>().ok())
        .ok_or_else(|| Diagnostic::new("E_PROVIDER_RESULT", "Malformed HTTP status line"))?;
    let mut chunked = false;
    let mut content_length: Option<usize> = None;
    for hline in lines {
        if let Some((k, v)) = hline.split_once(':') {
            if k.eq_ignore_ascii_case("transfer-encoding")
                && v.to_ascii_lowercase().contains("chunked")
            {
                chunked = true;
            } else if k.eq_ignore_ascii_case("content-length") {
                content_length = v.trim().parse::<usize>().ok();
            }
        }
    }
    let raw_body = &wire[hend..];
    let decoded_body = if chunked {
        decode_chunked_body(raw_body, max_output)?
    } else {
        if raw_body.len() > max_output {
            return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
        }
        if let Some(cl) = content_length {
            if cl > max_output {
                return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
            }
            if raw_body.len() < cl {
                return fail("E_PROVIDER_RESULT", "Provider returned truncated HTTP response");
            }
            raw_body[..cl].to_vec()
        } else {
            raw_body.to_vec()
        }
    };
    if !(200..300).contains(&status) {
        return fail("E_PROVIDER_EXIT", format!("Provider HTTP status {status}"));
    }
    Ok(decoded_body)
}

impl Provider {
    pub fn from_options(options: &Value) -> NResult<Self> {
        let kind = options
            .get("kind")
            .and_then(Value::as_str)
            .unwrap_or("stub");
        let executable = options.get("executable").and_then(Value::as_str);
        let url = options.get("url").and_then(Value::as_str);
        let model = options.get("model").and_then(Value::as_str);
        let timeout = options
            .get("timeout")
            .and_then(Value::as_f64)
            .unwrap_or(60.0);
        let max_output = options
            .get("max_output")
            .and_then(Value::as_u64)
            .unwrap_or(1048576) as usize;
        match kind {
            "stub" => {
                if executable.is_some() || url.is_some() || model.is_some() {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "Stub provider accepts no executable, URL, or model options",
                    );
                }
                Ok(Self::Stub)
            }
            "generic_cli" => {
                if url.is_some() || model.is_some() {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "generic_cli does not accept --provider-url or --provider-model",
                    );
                }
                Self::generic_cli(executable, timeout, max_output)
            }
            "codex" => {
                if url.is_some() {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "codex provider does not accept --provider-url",
                    );
                }
                Self::codex(executable, model, timeout, max_output)
            }
            "gemini" => {
                if url.is_some() {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "gemini provider does not accept --provider-url",
                    );
                }
                Self::gemini(executable, model, timeout, max_output)
            }
            "openai_http" => {
                if executable.is_some() {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "openai_http provider does not accept --provider-executable",
                    );
                }
                Self::openai_http(
                    url.unwrap_or(DEFAULT_OPENAI_HTTP_URL),
                    model.unwrap_or(DEFAULT_OPENAI_HTTP_MODEL),
                    timeout,
                    max_output,
                )
            }
            _ => fail("E_PROVIDER_CONFIG", "Unknown provider"),
        }
    }

    pub fn generic_cli(
        executable: Option<&str>,
        timeout: f64,
        max_output: usize,
    ) -> NResult<Self> {
        let path = resolve_executable(executable.unwrap_or("primordial-provider"))?;
        let identity = format!("generic-cli-v1:{}", file_hash(&path)?);
        let argv = vec![
            path.to_string_lossy().into_owned(),
            "--output-format".into(),
            "json".into(),
            "-p".into(),
        ];
        Ok(Self::Cli {
            argv,
            identity,
            timeout,
            max_output,
            schema_mode: SchemaMode::Flag,
            output_mode: OutputMode::Envelope,
        })
    }

    pub fn codex(
        executable: Option<&str>,
        model: Option<&str>,
        timeout: f64,
        max_output: usize,
    ) -> NResult<Self> {
        let model = validate_model_tag(model)?;
        let path = resolve_executable(executable.unwrap_or("codex"))?;
        let suffix = model.as_deref().map(|m| format!(":{m}")).unwrap_or_default();
        let identity = format!("codex-cli-v1:{}{suffix}", file_hash(&path)?);
        let mut argv = vec![
            path.to_string_lossy().into_owned(),
            "exec".into(),
            "--skip-git-repo-check".into(),
            "--sandbox".into(),
            "read-only".into(),
            "--ephemeral".into(),
            "--json".into(),
        ];
        if let Some(m) = &model {
            argv.push("-m".into());
            argv.push(m.clone());
        }
        argv.push("-".into());
        Ok(Self::Cli {
            argv,
            identity,
            timeout,
            max_output,
            schema_mode: SchemaMode::CodexFile,
            output_mode: OutputMode::Codex,
        })
    }

    pub fn gemini(
        executable: Option<&str>,
        model: Option<&str>,
        timeout: f64,
        max_output: usize,
    ) -> NResult<Self> {
        let model = validate_model_tag(model)?;
        let path = resolve_executable(executable.unwrap_or("gemini"))?;
        let suffix = model.as_deref().map(|m| format!(":{m}")).unwrap_or_default();
        let identity = format!("gemini-cli-v1:{}{suffix}", file_hash(&path)?);
        let mut argv = vec![path.to_string_lossy().into_owned()];
        if let Some(m) = &model {
            argv.push("-m".into());
            argv.push(m.clone());
        }
        argv.extend(["--output-format".into(), "json".into(), "-p".into(), String::new()]);
        Ok(Self::Cli {
            argv,
            identity,
            timeout,
            max_output,
            schema_mode: SchemaMode::Prompt,
            output_mode: OutputMode::Envelope,
        })
    }

    pub fn openai_http(
        url: &str,
        model: &str,
        timeout: f64,
        max_output: usize,
    ) -> NResult<Self> {
        let _ = parse_openai_url(url)?;
        if model.trim().is_empty() || model.chars().any(char::is_whitespace) {
            return fail("E_PROVIDER_CONFIG", "Invalid provider model identifier");
        }
        let identity = format!("openai-http-v1:{url}:{model}");
        Ok(Self::OpenAiHttp {
            url: url.to_string(),
            model: model.to_string(),
            identity,
            timeout,
            max_output,
        })
    }

    pub fn identity(&self) -> &str {
        match self {
            Self::Stub => "extractive-stub-v1",
            Self::Cli { identity, .. } | Self::OpenAiHttp { identity, .. } => identity,
        }
    }

    pub fn timeout(&self) -> Option<f64> {
        match self {
            Self::Stub => None,
            Self::Cli { timeout, .. } | Self::OpenAiHttp { timeout, .. } => Some(*timeout),
        }
    }

    pub fn supports_idempotency(&self) -> bool {
        false
    }

    pub fn supports_reconciliation(&self) -> bool {
        false
    }

    pub fn derive(
        &self,
        text: &str,
        schema: Option<&Value>,
        cancellation: &Cancellation,
        budget: &Budget,
    ) -> NResult<ProviderResult> {
        match self {
            Self::Stub => {
                budget.check(cancellation)?;
                Ok(ProviderResult {
                    text: text.chars().take(240).collect(),
                    receipt: Value::Null,
                })
            }
            Self::Cli {
                argv,
                timeout,
                max_output,
                schema_mode,
                output_mode,
                ..
            } => {
                let cwd = TemporaryDirectory::new("primordial-provider")?;
                let mut owned_argv: Option<Vec<String>> = None;
                let mut owned_prompt: Option<String> = None;
                if let Some(schema) = schema {
                    let schema_str = crate::codec::canonical(schema);
                    match schema_mode {
                        SchemaMode::CodexFile => {
                            let schema_path = cwd.0.join("schema.json");
                            fs::write(&schema_path, schema_str.as_bytes()).map_err(|_| {
                                Diagnostic::new("E_HOST_IO", "Cannot write provider schema file")
                            })?;
                            let mut v = argv[..argv.len() - 1].to_vec();
                            v.push("--output-schema".into());
                            v.push(schema_path.to_string_lossy().into_owned());
                            v.push(argv[argv.len() - 1].clone());
                            owned_argv = Some(v);
                        }
                        SchemaMode::Prompt => {
                            owned_prompt = Some(format!(
                                "{text}\n\nRespond ONLY with valid JSON conforming to this JSON Schema:\n{schema_str}"
                            ));
                        }
                        SchemaMode::Flag => {
                            let mut v = argv[..argv.len() - 1].to_vec();
                            v.push("--json-schema".into());
                            v.push(schema_str);
                            v.push(argv[argv.len() - 1].clone());
                            owned_argv = Some(v);
                        }
                    }
                }
                let final_argv: &[String] = owned_argv.as_deref().unwrap_or(argv);
                let final_prompt = owned_prompt.as_deref().unwrap_or(text);
                let raw = run_bounded(
                    final_argv,
                    final_prompt.as_bytes(),
                    &cwd.0,
                    *timeout,
                    *max_output,
                    cancellation,
                    budget,
                )?;
                match output_mode {
                    OutputMode::Codex => parse_codex_bytes(&raw),
                    OutputMode::Envelope => {
                        let body = parse_json_bytes(&raw)?;
                        parse_envelope_object(&body)
                    }
                }
            }
            Self::OpenAiHttp {
                url,
                model,
                timeout,
                max_output,
                ..
            } => {
                if text.len() > 1024 * 1024 {
                    return fail("E_LIMIT", "Provider input exceeds 1 MiB");
                }
                if !timeout.is_finite() || *timeout <= 0.0 || *max_output < 1 {
                    return fail("E_PROVIDER_CONFIG", "Positive process bounds required");
                }
                if cancellation.is_set() {
                    return fail("E_CANCELLED", "Provider request cancelled");
                }
                budget.check(cancellation)?;
                let parsed_url = parse_openai_url(url)?;
                let mut req = json!({
                    "model": model,
                    "messages": [{"role": "user", "content": text}],
                    "temperature": 0,
                    "stream": false,
                });
                if let Some(schema) = schema {
                    req["response_format"] = json!({
                        "type": "json_schema",
                        "json_schema": {
                            "name": "primordial_typed",
                            "strict": true,
                            "schema": schema,
                        }
                    });
                }
                let req_bytes = crate::codec::canonical(&req);
                let raw = http_post_json(
                    &parsed_url,
                    url,
                    req_bytes.as_bytes(),
                    *timeout,
                    *max_output,
                    cancellation,
                    budget,
                )?;
                let body = parse_json_bytes(&raw)?;
                let Some(map) = body.as_object() else {
                    return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
                };
                if map
                    .get("error")
                    .is_some_and(|v| !v.is_null() && v != &Value::Bool(false))
                {
                    return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
                }
                let Some(msg) = map
                    .get("choices")
                    .and_then(Value::as_array)
                    .and_then(|arr| arr.first())
                    .and_then(Value::as_object)
                    .and_then(|c| c.get("message"))
                    .and_then(Value::as_object)
                else {
                    return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
                };
                let out_text = if let Some(s) = msg.get("content").and_then(Value::as_str) {
                    s.to_string()
                } else if let Some(p) = msg.get("parsed").filter(|v| !v.is_null()) {
                    match p.as_str() {
                        Some(s) => s.to_string(),
                        None => crate::codec::canonical(p),
                    }
                } else {
                    return fail("E_PROVIDER_RESULT", "Provider did not return successful text");
                };
                let receipt_keys = ["id", "model", "usage"];
                let receipt = receipt_keys
                    .iter()
                    .filter_map(|k| map.get(*k).map(|v| (k.to_string(), v.clone())))
                    .collect();
                Ok(ProviderResult {
                    text: out_text,
                    receipt: Value::Object(receipt),
                })
            }
        }
    }

    pub fn reconcile(&self) -> NResult<Value> {
        fail(
            "E_RECONCILE_UNSUPPORTED",
            "Provider has no authoritative receipt lookup; intent remains uncertain",
        )
    }
}

pub const PROVIDER_POOL_SCHEMA: &str = "primordial-providers-1";

pub fn validate_role_name(role: &str, code: &str) -> NResult<()> {
    let bytes = role.as_bytes();
    let valid = !bytes.is_empty()
        && bytes.len() <= 64
        && bytes[0].is_ascii_alphanumeric()
        && bytes
            .iter()
            .all(|&b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'.' | b'-'));
    if !valid {
        return fail(code, "Invalid provider role name");
    }
    Ok(())
}

#[derive(Clone, Debug, Default)]
pub struct RoleBudget {
    pub max_calls: Option<u64>,
    pub max_output_bytes: Option<u64>,
    pub max_call_output_bytes: Option<usize>,
}

#[derive(Clone, Debug)]
pub struct ProviderPool {
    roles: BTreeMap<String, Provider>,
    role_options: BTreeMap<String, Value>,
    role_budgets: BTreeMap<String, RoleBudget>,
    default_role: Option<String>,
    is_pool: bool,
    identity: String,
}

impl ProviderPool {
    pub fn from_single(provider: Provider, options: Value) -> Self {
        let identity = provider.identity().to_string();
        let mut roles = BTreeMap::new();
        roles.insert("default".into(), provider);
        let mut role_options = BTreeMap::new();
        role_options.insert("default".into(), options);
        let mut role_budgets = BTreeMap::new();
        role_budgets.insert("default".into(), RoleBudget::default());
        Self {
            roles,
            role_options,
            role_budgets,
            default_role: Some("default".into()),
            is_pool: false,
            identity,
        }
    }

    pub fn from_config(
        body: &Value,
        default_timeout: f64,
        default_max_output: usize,
    ) -> NResult<Self> {
        let obj = body.as_object().ok_or_else(|| {
            Diagnostic::new("E_PROVIDER_CONFIG", "Providers config must be a JSON object")
        })?;
        if obj
            .keys()
            .any(|k| !["schema", "roles", "default", "default_role"].contains(&k.as_str()))
        {
            return fail("E_PROVIDER_CONFIG", "Unknown providers config fields");
        }
        if obj.get("schema").and_then(Value::as_str) != Some(PROVIDER_POOL_SCHEMA) {
            return fail(
                "E_PROVIDER_CONFIG",
                format!("Providers config schema must be {PROVIDER_POOL_SCHEMA}"),
            );
        }
        if obj.contains_key("default") && obj.contains_key("default_role") {
            return fail(
                "E_PROVIDER_CONFIG",
                "Specify either default or default_role, not both",
            );
        }
        let raw_roles = obj
            .get("roles")
            .and_then(Value::as_object)
            .filter(|m| !m.is_empty())
            .ok_or_else(|| {
                Diagnostic::new(
                    "E_PROVIDER_CONFIG",
                    "Providers config roles must be a non-empty JSON object",
                )
            })?;
        const ALLOWED: &[&str] = &[
            "kind",
            "executable",
            "url",
            "model",
            "timeout",
            "max_output",
            "max_output_bytes",
            "max_calls",
            "max_role_output_bytes",
        ];
        let mut roles = BTreeMap::new();
        let mut role_options = BTreeMap::new();
        let mut role_budgets = BTreeMap::new();
        for (rname, spec) in raw_roles {
            validate_role_name(rname, "E_PROVIDER_CONFIG")?;
            let map = spec.as_object().ok_or_else(|| {
                Diagnostic::new(
                    "E_PROVIDER_CONFIG",
                    format!("Role {rname} config must be a JSON object"),
                )
            })?;
            if map.keys().any(|k| !ALLOWED.contains(&k.as_str())) {
                return fail(
                    "E_PROVIDER_CONFIG",
                    format!("Unknown fields in provider role {rname}"),
                );
            }
            if map.contains_key("max_output") && map.contains_key("max_output_bytes") {
                return fail(
                    "E_PROVIDER_CONFIG",
                    format!("Role {rname} specifies both max_output and max_output_bytes"),
                );
            }
            let kind = map.get("kind").and_then(Value::as_str).ok_or_else(|| {
                Diagnostic::new(
                    "E_PROVIDER_CONFIG",
                    format!("Unsupported provider kind for role {rname}"),
                )
            })?;
            if !matches!(
                kind,
                "stub" | "generic_cli" | "codex" | "gemini" | "openai_http"
            ) {
                return fail(
                    "E_PROVIDER_CONFIG",
                    format!("Unsupported provider kind for role {rname}"),
                );
            }
            let timeout = match map.get("timeout") {
                None => default_timeout,
                Some(v) => v
                    .as_f64()
                    .filter(|t| t.is_finite() && *t > 0.0)
                    .ok_or_else(|| {
                        Diagnostic::new(
                            "E_PROVIDER_CONFIG",
                            format!("Positive timeout required for role {rname}"),
                        )
                    })?,
            };
            let explicit_mo = map.get("max_output_bytes").or_else(|| map.get("max_output"));
            let max_output = match explicit_mo {
                None => default_max_output,
                Some(v) => v
                    .as_u64()
                    .filter(|n| *n >= 1)
                    .ok_or_else(|| {
                        Diagnostic::new(
                            "E_PROVIDER_CONFIG",
                            format!("Positive max_output_bytes required for role {rname}"),
                        )
                    })? as usize,
            };
            let max_calls = match map.get("max_calls") {
                None | Some(Value::Null) => None,
                Some(v) => Some(v.as_u64().ok_or_else(|| {
                    Diagnostic::new(
                        "E_PROVIDER_CONFIG",
                        format!("Nonnegative integer max_calls required for role {rname}"),
                    )
                })?),
            };
            let max_role_out = match map.get("max_role_output_bytes") {
                None | Some(Value::Null) => None,
                Some(v) => Some(v.as_u64().ok_or_else(|| {
                    Diagnostic::new(
                        "E_PROVIDER_CONFIG",
                        format!("Nonnegative integer max_role_output_bytes required for role {rname}"),
                    )
                })?),
            };
            let mut opts = json!({"kind": kind, "timeout": timeout, "max_output": max_output});
            for k in ["executable", "url", "model"] {
                if let Some(v) = map.get(k).filter(|v| !v.is_null()) {
                    opts[k] = v.clone();
                }
            }
            let provider = Provider::from_options(&opts)?;
            roles.insert(rname.clone(), provider);
            role_options.insert(rname.clone(), opts);
            role_budgets.insert(
                rname.clone(),
                RoleBudget {
                    max_calls,
                    max_output_bytes: max_role_out,
                    max_call_output_bytes: explicit_mo.map(|_| max_output),
                },
            );
        }
        let default_role = match obj.get("default").or_else(|| obj.get("default_role")) {
            Some(Value::Null) | None => roles.contains_key("default").then(|| "default".into()),
            Some(v) => {
                let name = v.as_str().ok_or_else(|| {
                    Diagnostic::new(
                        "E_PROVIDER_CONFIG",
                        "Default provider role must name a configured role",
                    )
                })?;
                if !roles.contains_key(name) {
                    return fail(
                        "E_PROVIDER_CONFIG",
                        "Default provider role must name a configured role",
                    );
                }
                Some(name.to_string())
            }
        };
        let mut id_map = serde_json::Map::new();
        for (name, provider) in &roles {
            id_map.insert(name.clone(), json!(provider.identity()));
        }
        if let Some(def) = &default_role {
            id_map.insert("$default".into(), json!(def));
        }
        let identity = format!(
            "provider-pool-v1:{}",
            crate::codec::digest(&Value::Object(id_map))
        );
        Ok(Self {
            roles,
            role_options,
            role_budgets,
            default_role,
            is_pool: true,
            identity,
        })
    }

    pub fn identity(&self) -> &str {
        &self.identity
    }

    pub fn is_pool(&self) -> bool {
        self.is_pool
    }

    pub fn default_role(&self) -> Option<&str> {
        self.default_role.as_deref()
    }

    pub fn default_role_name(&self) -> &str {
        self.default_role.as_deref().unwrap_or("default")
    }

    pub fn resolve_role(&self, role: &str) -> NResult<&str> {
        if let Some((k, _)) = self.roles.get_key_value(role) {
            return Ok(k.as_str());
        }
        fail("E_PROVIDER_ROLE", format!("Unknown provider role: {role}"))
    }

    pub fn get(&self, role: &str) -> NResult<(&str, &Provider, &RoleBudget, &Value)> {
        let eff = self.resolve_role(role)?;
        Ok((
            eff,
            &self.roles[eff],
            &self.role_budgets[eff],
            &self.role_options[eff],
        ))
    }

    pub fn has_live_provider(&self) -> bool {
        self.roles.values().any(|p| !matches!(p, Provider::Stub))
    }
}
