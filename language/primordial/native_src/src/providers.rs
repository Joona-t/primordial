// SPDX-License-Identifier: Apache-2.0
//! Production native providers. No API client or paid-API fallback.
use crate::diagnostic::{fail, Diagnostic, NResult};
use crate::process::{
    file_hash, resolve_executable, run_bounded, Budget, Cancellation, TemporaryDirectory,
};
use serde_json::{json, Value};

#[derive(Clone, Debug)]
pub struct ProviderResult {
    pub text: String,
    pub receipt: Value,
}
#[derive(Clone, Debug)]
pub enum Provider {
    Stub,
    Claude {
        argv: Vec<String>,
        identity: String,
        timeout: f64,
        max_output: usize,
    },
}
impl Provider {
    pub fn from_options(options: &Value) -> NResult<Self> {
        match options
            .get("kind")
            .and_then(Value::as_str)
            .unwrap_or("stub")
        {
            "stub" => Ok(Self::Stub),
            "claude" => Self::claude(
                options.get("executable").and_then(Value::as_str),
                options
                    .get("timeout")
                    .and_then(Value::as_f64)
                    .unwrap_or(60.0),
                options
                    .get("max_output")
                    .and_then(Value::as_u64)
                    .unwrap_or(1048576) as usize,
            ),
            _ => fail("E_PROVIDER_CONFIG", "Unknown provider"),
        }
    }
    pub fn claude(executable: Option<&str>, timeout: f64, max_output: usize) -> NResult<Self> {
        // Reference constructor pins configuration without invoking it. Bounds
        // are checked by run_bounded at use; a failed invocation after durable
        // intent remains uncertain rather than changing admission history.
        let path = resolve_executable(executable.unwrap_or("claude"))?;
        let identity = format!("claude-subscription-cli-v1:{}", file_hash(&path)?);
        let mut argv = vec![path.to_string_lossy().into_owned()];
        argv.extend(
            [
                "--safe-mode",
                "--restricted",
                "--tools",
                "",
                "--strict-mcp-config",
                "--mcp-config",
                "{\"mcpServers\":{}}",
                "--no-session-persistence",
                "--output-format",
                "json",
                "-p",
            ]
            .iter()
            .map(|x| x.to_string()),
        );
        Ok(Self::Claude {
            argv,
            identity,
            timeout,
            max_output,
        })
    }
    pub fn identity(&self) -> &str {
        match self {
            Self::Stub => "extractive-stub-v1",
            Self::Claude { identity, .. } => identity,
        }
    }
    pub fn supports_idempotency(&self) -> bool {
        false
    }
    pub fn supports_reconciliation(&self) -> bool {
        false
    }
    /// `schema`: a typed model call's JSON schema (B1, provider-side half); the CLI gets it as
    /// `--json-schema` per call, never as part of the pinned identity.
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
            Self::Claude {
                argv,
                timeout,
                max_output,
                ..
            } => {
                let cwd = TemporaryDirectory::new("primordial-provider")?;
                let with_schema: Vec<String>;
                let argv: &[String] = match schema {
                    None => argv,
                    Some(schema) => {
                        let mut v = argv[..argv.len() - 1].to_vec();
                        v.push("--json-schema".into());
                        v.push(crate::codec::canonical(schema));
                        v.push("-p".into());
                        with_schema = v;
                        &with_schema
                    }
                };
                let raw = run_bounded(
                    argv,
                    text.as_bytes(),
                    &cwd.0,
                    *timeout,
                    *max_output,
                    cancellation,
                    budget,
                )?;
                let body: Value = crate::codec::parse_inputs(&raw).map_err(|_| {
                    if crate::foreign::invalid_scalar_json(&raw) {
                        Diagnostic::new("E_ENCODING", "Provider Text must be valid UTF-8")
                    } else {
                        Diagnostic::new(
                            "E_PROVIDER_RESULT",
                            "Provider returned malformed or truncated JSON",
                        )
                    }
                })?;
                let Some(map) = body.as_object() else {
                    return fail(
                        "E_PROVIDER_RESULT",
                        "Provider did not return successful text",
                    );
                };
                let Some(result) = map.get("result").and_then(Value::as_str) else {
                    return fail(
                        "E_PROVIDER_RESULT",
                        "Provider did not return successful text",
                    );
                };
                if map
                    .get("is_error")
                    .is_some_and(|v| v != &Value::Bool(false))
                {
                    return fail(
                        "E_PROVIDER_RESULT",
                        "Provider did not return successful text",
                    );
                }
                if map.get("subtype").is_some_and(|v| v != &json!("success")) {
                    return fail("E_PROVIDER_RESULT", "Provider did not finish successfully");
                }
                let receipt: [&str; 4] = ["session_id", "usage", "modelUsage", "subtype"];
                let receipt = receipt
                    .iter()
                    .filter_map(|k| map.get(*k).map(|v| (k.to_string(), v.clone())))
                    .collect();
                Ok(ProviderResult {
                    text: result.into(),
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
