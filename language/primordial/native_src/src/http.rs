// SPDX-License-Identifier: AGPL-3.0-or-later
//! Native HTTP transport. The worker is this same native executable, never Python.
//! Gated behind the `http` Cargo feature (enabled by default and whenever a compiled
//! program declares foreign externs); programs without externs omit TLS/HTTP frameworks
//! from their link set while retaining identical runtime semantics.
#[cfg(feature = "http")]
mod imp {
    use crate::codec::canonical;
    use crate::diagnostic::{fail, Diagnostic, NResult};
    use crate::foreign::{strict_json, validate_url, ABI};
    use crate::process::{run_bounded, Budget, Cancellation, TemporaryDirectory};
    use hyper::body::HttpBody;
    use hyper::{Body, Client, Request, Uri};
    use hyper_tls::HttpsConnector;
    use serde_json::{json, Value};
    use std::io::{Read, Write};
    use std::time::Duration;

    pub fn invoke(
        config: &Value,
        args: &[Value],
        cancel: &Cancellation,
        budget: &Budget,
    ) -> NResult<Value> {
        let executable = std::env::current_exe()
            .map_err(|_| Diagnostic::new("E_HOST_IO", "Native executable path unavailable"))?;
        let argv = vec![
            executable.to_string_lossy().into_owned(),
            "--primordial-http-worker".into(),
        ];
        let cwd = TemporaryDirectory::new("primordial-http")?;
        let payload = canonical(&json!({"config":config,"arguments":args}));
        let raw = run_bounded(
            &argv,
            payload.as_bytes(),
            &cwd.0,
            config["timeout"].as_f64().unwrap(),
            config["max_output"].as_u64().unwrap() as usize,
            cancel,
            budget,
        )?;
        strict_json(&raw)
    }

    fn worker(config: &Value, args: &[Value]) -> NResult<Value> {
        let url = config
            .get("url")
            .and_then(Value::as_str)
            .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "HTTP URL required"))?;
        validate_url(url)?;
        if config.get("transport") != Some(&json!("http"))
            || config.get("abi") != Some(&json!(ABI))
            || config.get("method") != Some(&json!("POST"))
        {
            return fail("E_FOREIGN_CONFIG", "Invalid HTTP worker protocol");
        }
        let timeout = config
            .get("timeout")
            .and_then(Value::as_f64)
            .filter(|n| n.is_finite() && *n > 0.0)
            .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "Positive HTTP timeout required"))?;
        let limit = config
            .get("max_output")
            .and_then(Value::as_u64)
            .filter(|n| (1..=1048576).contains(n))
            .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "Bounded HTTP output required"))?
            as usize;
        let duration = Duration::try_from_secs_f64(timeout)
            .map_err(|_| Diagnostic::new("E_FOREIGN_CONFIG", "Invalid HTTP timeout"))?;
        // Raw URI preserves dot segments and percent escapes. reqwest::Url would
        // normalize /a/../b into /b, changing the explicitly pinned request target.
        let uri: Uri = url
            .split('#')
            .next()
            .unwrap_or(url)
            .parse()
            .map_err(|_| Diagnostic::new("E_FOREIGN_PROTOCOL", "Invalid HTTP request target"))?;
        let request = Request::post(uri)
            .header("Content-Type", "application/json")
            .header("Accept", "application/json")
            .body(Body::from(canonical(&json!({"abi":ABI,"arguments":args}))))
            .map_err(|_| Diagnostic::new("E_FOREIGN_PROTOCOL", "Invalid HTTP request"))?;
        let runtime = tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .build()
            .map_err(|_| Diagnostic::new("E_FOREIGN_PROTOCOL", "HTTP runtime initialization failed"))?;
        runtime.block_on(async {
            let operation = async {
                // Hyper has no ambient proxy or redirect middleware. TLS certificate
                // verification uses the platform trust store through native-tls.
                let client = Client::builder()
                    .retry_canceled_requests(false)
                    .pool_max_idle_per_host(0)
                    .build::<_, Body>(HttpsConnector::new());
                let mut response = client
                    .request(request)
                    .await
                    .map_err(|_| Diagnostic::new("E_FOREIGN_PROTOCOL", "HTTP transport failure"))?;
                let mime = response
                    .headers()
                    .get("content-type")
                    .and_then(|v| v.to_str().ok())
                    .and_then(|v| v.split(';').next())
                    .map(str::trim);
                if response.status().as_u16() != 200
                    || !mime.is_some_and(|m| m.eq_ignore_ascii_case("application/json"))
                {
                    return fail("E_FOREIGN_PROTOCOL", "HTTP protocol");
                }
                let mut bytes = Vec::new();
                while let Some(chunk) = response.body_mut().data().await {
                    let chunk = chunk.map_err(|_| {
                        Diagnostic::new("E_FOREIGN_PROTOCOL", "HTTP response read failure")
                    })?;
                    if bytes.len() + chunk.len() > limit {
                        return fail("E_PROVIDER_OUTPUT", "HTTP output bound");
                    }
                    bytes.extend_from_slice(&chunk);
                }
                let envelope = strict_json(&bytes)?;
                if canonical(&envelope).len() > limit {
                    return fail("E_PROVIDER_OUTPUT", "HTTP output bound");
                }
                Ok(envelope)
            };
            tokio::time::timeout(duration, operation)
                .await
                .map_err(|_| Diagnostic::new("E_PROVIDER_TIMEOUT", "HTTP timeout"))?
        })
    }

    pub fn dispatch_worker() -> Option<i32> {
        let args = std::env::args().collect::<Vec<_>>();
        if args.get(1).map(String::as_str) != Some("--primordial-http-worker") {
            return None;
        }
        let result = (|| -> NResult<Value> {
            if args.len() != 2 {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "HTTP worker accepts only stdin configuration",
                );
            }
            let mut raw = Vec::new();
            std::io::stdin()
                .take(1048577)
                .read_to_end(&mut raw)
                .map_err(|_| Diagnostic::new("E_HOST_IO", "HTTP worker input failed"))?;
            if raw.len() > 1048576 {
                return fail("E_LIMIT", "HTTP worker input exceeds1MiB");
            }
            let request = strict_json(&raw)?;
            let Some(object) = request.as_object() else {
                return fail("E_FOREIGN_CONFIG", "HTTP worker request required");
            };
            if object.len() != 2 || !object.contains_key("config") || !object.contains_key("arguments")
            {
                return fail("E_FOREIGN_CONFIG", "HTTP worker request required");
            }
            let args = object["arguments"]
                .as_array()
                .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "HTTP arguments required"))?;
            worker(&object["config"], args)
        })();
        match result {
            Ok(value) => {
                let bytes = canonical(&value);
                if std::io::stdout().write_all(bytes.as_bytes()).is_ok() {
                    Some(0)
                } else {
                    Some(1)
                }
            }
            Err(_) => {
                eprintln!("foreign broker protocol failure");
                Some(1)
            }
        }
    }
}

#[cfg(not(feature = "http"))]
mod imp {
    use crate::diagnostic::{fail, NResult};
    use crate::process::{Budget, Cancellation};
    use serde_json::Value;

    pub fn invoke(
        _config: &Value,
        _args: &[Value],
        _cancel: &Cancellation,
        _budget: &Budget,
    ) -> NResult<Value> {
        fail("E_FOREIGN_CONFIG", "HTTP transport unavailable for program without externs")
    }

    pub fn dispatch_worker() -> Option<i32> {
        None
    }
}

pub use imp::{dispatch_worker, invoke};
