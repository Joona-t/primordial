// SPDX-License-Identifier: AGPL-3.0-or-later
//! Host-owned checked foreign ABI. Registry2 is an explicit semantic trust choice.
use crate::codec::{canonical, digest, parse_strict};
use crate::diagnostic::{fail, Diagnostic, NResult};
use crate::process::{
    file_hash, resolve_executable, run_bounded, Budget, Cancellation, TemporaryDirectory,
};
use crate::types::Type;
use serde_json::{json, Map, Value};
use std::collections::{BTreeMap, BTreeSet};
use std::path::{Path, PathBuf};

pub const ABI: &str = "primordial-foreign-1";
pub const REGISTRY: &str = "primordial-registry-2";
pub const BROKER_SEMANTICS: &str = "primordial-transport-1";
const EFFECTS: [&str; 16] = [
    "store.read",
    "store.write",
    "outbox.write",
    "model.call",
    "file.read",
    "state.read",
    "state.write",
    "task.spawn",
    "task.join",
    "task.cancel",
    "mailbox.send",
    "mailbox.receive",
    "mailbox.read",
    "foreign.call",
    "board.read",
    "board.write",
];

pub fn foreign_type(text: &str) -> NResult<Type> {
    fn go(text: &str, depth: usize) -> Option<Type> {
        if depth > 32 {
            return None;
        }
        if ["Text", "I64", "Bool", "Unit"].contains(&text) {
            return Some(Type::simple(text));
        }
        for name in ["List", "Outcome"] {
            if let Some(rest) = text
                .strip_prefix(&format!("{name}<"))
                .and_then(|x| x.strip_suffix('>'))
            {
                return Some(Type::new(name, vec![go(rest, depth + 1)?]));
            }
        }
        None
    }
    go(text,0).ok_or_else(||Diagnostic::new("E_FOREIGN_CONFIG","Foreign ABI accepts plain types only; opaque/nominal types require a separate host bridge").into())
}
pub fn validate_plain(value: &Value, ty: &Type) -> NResult<()> {
    fn go(value: &Value, ty: &Type, depth: usize) -> NResult<()> {
        if depth > 64 {
            return fail("E_FOREIGN_VALUE", "Foreign value nesting exceeds64");
        }
        let valid = match ty.name.as_str() {
            "Text" => value.as_str().is_some_and(|s| s.len() <= 1048576),
            "I64" => value.as_i64().is_some() && !value.as_number().unwrap().is_f64(),
            "Bool" => value.is_boolean(),
            "Unit" => value.is_null(),
            "List" => {
                if let Some(items) = value.as_array() {
                    if items.len() > 100000 {
                        false
                    } else {
                        for item in items {
                            go(item, &ty.args[0], depth + 1)?;
                        }
                        true
                    }
                } else {
                    false
                }
            }
            "Outcome" => {
                if let Some(object) = value.as_object() {
                    if object.len() != 3
                        || object.get("$type") != Some(&json!(ty.to_string()))
                        || !object.contains_key("tag")
                        || !object.contains_key("values")
                    {
                        false
                    } else if let (Some(tag), Some(items)) =
                        (object["tag"].as_str(), object["values"].as_array())
                    {
                        if !["Ok", "Err"].contains(&tag) || items.len() != 1 {
                            false
                        } else {
                            let text_type = Type::simple("Text");
                            go(
                                &items[0],
                                if tag == "Ok" { &ty.args[0] } else { &text_type },
                                depth + 1,
                            )?;
                            true
                        }
                    } else {
                        false
                    }
                } else {
                    false
                }
            }
            _ => false,
        };
        if valid {
            Ok(())
        } else {
            fail(
                "E_FOREIGN_VALUE",
                format!("Foreign observation does not match {ty}"),
            )
        }
    }
    go(value, ty, 0)
}
pub fn invalid_scalar_json(raw: &[u8]) -> bool {
    fn unit(bytes: &[u8], i: usize) -> Option<u16> {
        if bytes.get(i..i + 2) != Some(b"\\u") {
            return None;
        }
        let digits = bytes.get(i + 2..i + 6)?;
        let mut n = 0u16;
        for byte in digits {
            n = n.checked_mul(16)? + (*byte as char).to_digit(16)? as u16;
        }
        Some(n)
    }
    let mut repaired = raw.to_vec();
    let mut quoted = false;
    let mut i = 0;
    let mut invalid = false;
    while i < raw.len() {
        if !quoted {
            if raw[i] == b'"' {
                quoted = true;
            }
            i += 1;
            continue;
        }
        if raw[i] == b'"' {
            quoted = false;
            i += 1;
            continue;
        }
        if raw[i] != b'\\' {
            i += 1;
            continue;
        }
        if let Some(n) = unit(raw, i) {
            if (0xd800..=0xdbff).contains(&n)
                && unit(raw, i + 6).is_some_and(|m| (0xdc00..=0xdfff).contains(&m))
            {
                i += 12;
                continue;
            }
            if (0xd800..=0xdfff).contains(&n) {
                repaired[i..i + 6].copy_from_slice(b"\\ufffd");
                invalid = true;
            }
            i += 6;
        } else {
            i += 2;
        }
    }
    // Replacement is only a syntax probe; no repaired value enters execution.
    invalid && parse_strict(&repaired).is_ok()
}
pub fn strict_json(raw: &[u8]) -> NResult<Value> {
    parse_strict(raw).map_err(|_| {
        // Rust strings cannot represent the non-scalar strings Python's JSON loader
        // temporarily permits. Reject those at this combined decoding/value boundary
        // with the foreign Text category; do not call this raw parser equivalence.
        if invalid_scalar_json(raw) {
            Diagnostic::new(
                "E_FOREIGN_VALUE",
                "Foreign observation contains invalid Unicode scalar Text",
            )
            .into()
        } else {
            Diagnostic::new("E_FOREIGN_PROTOCOL", "Invalid bounded JSON response").into()
        }
    })
}
fn absolute(path: &str) -> NResult<PathBuf> {
    let p = PathBuf::from(path);
    if p.is_absolute() {
        Ok(p)
    } else {
        Ok(std::env::current_dir()
            .map_err(|_| Diagnostic::new("E_HOST_IO", "Working directory unavailable"))?
            .join(p))
    }
}
fn canonical_path(path: &Path) -> NResult<String> {
    path.canonicalize()
        .map(|p| p.to_string_lossy().into_owned())
        .map_err(|_| {
            Diagnostic::new("E_FOREIGN_CONFIG", "Dependency path cannot be resolved").into()
        })
}
fn direct_script_index(argv: &[String], interpreter: &str) -> Option<usize> {
    if interpreter.starts_with("python") || interpreter.starts_with("pypy") {
        let mut i = 1;
        while i < argv.len() {
            let arg = &argv[i];
            if arg == "--" {
                return (i + 1 < argv.len()).then_some(i + 1);
            }
            if arg.starts_with("-c") || arg.starts_with("-m") {
                return None;
            }
            if arg == "-W" || arg == "-X" {
                i += 2;
                continue;
            }
            if arg.starts_with('-') {
                i += 1;
                continue;
            }
            return Some(i);
        }
        return None;
    }
    if ["node", "ruby", "bash"]
        .iter()
        .any(|n| interpreter.starts_with(n))
        && argv.len() > 1
        && !argv[1].starts_with('-')
    {
        Some(1)
    } else {
        None
    }
}
pub fn validate_url(url: &str) -> NResult<()> {
    if url.chars().any(|c| c <= ' ' || c == '\x7f') {
        return fail(
            "E_FOREIGN_CONFIG",
            "URL must be a host string without whitespace/control characters",
        );
    }
    #[cfg(feature = "http")]
    {
        let parsed = reqwest::Url::parse(url)
            .map_err(|_| Diagnostic::new("E_FOREIGN_CONFIG", "Invalid URL"))?;
        // URL parsers normalize shorthand/hex IPv4. Reference admission compares the
        // supplied hostname, so do not accidentally widen the loopback spelling set.
        let authority = url
            .split_once("://")
            .map(|(_, tail)| tail.split(['/', '?', '#']).next().unwrap_or(""))
            .unwrap_or("");
        let supplied_host = if authority.starts_with('[') {
            authority
                .split(']')
                .next()
                .unwrap_or("")
                .trim_start_matches('[')
        } else {
            authority.split(':').next().unwrap_or("")
        };
        let host = supplied_host.to_lowercase();
        if !["http", "https"].contains(&parsed.scheme())
            || host.is_empty()
            || !parsed.username().is_empty()
            || parsed.password().is_some()
            || parsed.fragment().is_some_and(|s| !s.is_empty())
            || (parsed.scheme() == "http"
                && !["127.0.0.1", "::1", "localhost"].contains(&host.as_str()))
        {
            return fail(
                "E_FOREIGN_CONFIG",
                "Exact HTTPS or loopback HTTP URL required; no credentials/fragment",
            );
        }
        return Ok(());
    }
    #[cfg(not(feature = "http"))]
    {
        let (scheme, rest) = url
            .split_once("://")
            .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "Invalid URL"))?;
        let scheme_lower = scheme.to_ascii_lowercase();
        let authority = rest.split(['/', '?', '#']).next().unwrap_or("");
        let has_creds = authority.contains('@');
        let has_fragment = rest.split_once('#').is_some_and(|(_, f)| !f.is_empty());
        let supplied_host = if authority.starts_with('[') {
            let (h, tail) = authority[1..]
                .split_once(']')
                .ok_or_else(|| Diagnostic::new("E_FOREIGN_CONFIG", "Invalid URL"))?;
            if let Some(port) = tail.strip_prefix(':') {
                if !port.is_empty() && port.parse::<u16>().is_err() {
                    return fail("E_FOREIGN_CONFIG", "Invalid URL");
                }
            } else if !tail.is_empty() {
                return fail("E_FOREIGN_CONFIG", "Invalid URL");
            }
            h
        } else if let Some((h, port)) = authority.split_once(':') {
            if !port.is_empty() && port.parse::<u16>().is_err() {
                return fail("E_FOREIGN_CONFIG", "Invalid URL");
            }
            h
        } else {
            authority
        };
        let host = supplied_host.to_lowercase();
        if !["http", "https"].contains(&scheme_lower.as_str())
            || host.is_empty()
            || has_creds
            || has_fragment
            || (scheme_lower == "http"
                && !["127.0.0.1", "::1", "localhost"].contains(&host.as_str()))
        {
            return fail(
                "E_FOREIGN_CONFIG",
                "Exact HTTPS or loopback HTTP URL required; no credentials/fragment",
            );
        }
        Ok(())
    }
}

#[derive(Clone)]
pub struct Endpoint {
    pub name: String,
    pub params: Vec<Type>,
    pub result: Type,
    pub effects: BTreeSet<String>,
    pub descriptor: Value,
}
impl Endpoint {
    pub fn validate_args(&self, args: &[Value]) -> NResult<()> {
        if args.len() != self.params.len() {
            return fail("E_FOREIGN_VALUE", "Foreign argument arity mismatch");
        }
        for (value, ty) in args.iter().zip(&self.params) {
            validate_plain(value, ty)?;
        }
        if canonical(&json!(args)).len() > 1048576 {
            return fail("E_LIMIT", "Foreign arguments exceed1MiB");
        }
        Ok(())
    }
    pub fn scopes(&self) -> &Map<String, Value> {
        self.descriptor["scopes"]
            .as_object()
            .expect("validated endpoint scopes")
    }
    pub fn verify_files(&self) -> NResult<()> {
        if let Some(bindings) = self
            .descriptor
            .get("path_bindings")
            .and_then(Value::as_object)
        {
            for (alias, target) in bindings {
                let actual = Path::new(alias).canonicalize().map_err(|_| {
                    Diagnostic::new(
                        "E_FOREIGN_IDENTITY",
                        "Registered file is missing or no longer resolves",
                    )
                })?;
                if Some(actual.to_string_lossy().as_ref()) != target.as_str() {
                    return fail(
                        "E_FOREIGN_IDENTITY",
                        "Registered dependency path changed target",
                    );
                }
            }
        }
        for (path, expected) in self.descriptor["files"]
            .as_object()
            .expect("validated files")
        {
            let actual = Path::new(path).canonicalize().map_err(|_| {
                Diagnostic::new(
                    "E_FOREIGN_IDENTITY",
                    "Registered file is missing or no longer resolves",
                )
            })?;
            if actual != Path::new(path) || Some(file_hash(&actual)?.as_str()) != expected.as_str()
            {
                return fail(
                    "E_FOREIGN_IDENTITY",
                    "Registered executable/dependency changed",
                );
            }
        }
        Ok(())
    }
    pub fn invoke(
        &self,
        args: &[Value],
        cancellation: &Cancellation,
        budget: &Budget,
    ) -> NResult<Value> {
        self.verify_files()?;
        self.validate_args(args)?;
        let config = &self.descriptor;
        let envelope = match config["transport"].as_str().unwrap() {
            "python" | "rust" => {
                let argv = config["argv"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|v| v.as_str().unwrap().to_string())
                    .collect::<Vec<_>>();
                let payload = canonical(&json!({"abi":ABI,"arguments":args}));
                let cwd = TemporaryDirectory::new("primordial-foreign")?;
                strict_json(&run_bounded(
                    &argv,
                    payload.as_bytes(),
                    &cwd.0,
                    config["timeout"].as_f64().unwrap(),
                    config["max_output"].as_u64().unwrap() as usize,
                    cancellation,
                    budget,
                )?)?
            }
            "mcp" => crate::mcp::invoke(config, args, cancellation, budget)?,
            "http" => crate::http::invoke(config, args, cancellation, budget)?,
            _ => return fail("E_FOREIGN_CONFIG", "Unknown foreign transport"),
        };
        let Some(object) = envelope.as_object() else {
            return fail(
                "E_FOREIGN_PROTOCOL",
                "Foreign response must be exactly {value: ...}",
            );
        };
        if object.len() != 1 || !object.contains_key("value") {
            return fail(
                "E_FOREIGN_PROTOCOL",
                "Foreign response must be exactly {value: ...}",
            );
        }
        validate_plain(&object["value"], &self.result)?;
        Ok(object["value"].clone())
    }
}

#[derive(Clone)]
pub struct Registry {
    pub endpoints: BTreeMap<String, Endpoint>,
    pub identity: String,
}
impl Registry {
    pub fn from_config(body: &Value) -> NResult<Self> {
        let Some(object) = body.as_object() else {
            return fail("E_FOREIGN_CONFIG", "Registry must be a host object");
        };
        if object.get("abi") != Some(&json!(ABI)) {
            return fail(
                "E_FOREIGN_CONFIG",
                "Registry requires primordial-foreign-1 abi and entries",
            );
        }
        if object.get("registry") != Some(&json!(REGISTRY)) {
            return fail("E_FOREIGN_VERSION","Native transport requires explicit primordial-registry-2 host configuration. Keep v1 journals on the reference engine; v2 changes identity and cannot resume or silently migrate old uncertain operations.");
        }
        if object.len() != 3 || !object.contains_key("entries") {
            return fail(
                "E_FOREIGN_CONFIG",
                "Registry requires exactly abi, registry and entries",
            );
        }
        let Some(entries) = object["entries"].as_array() else {
            return fail("E_FOREIGN_CONFIG", "Registry requires entries array");
        };
        if entries.len() > 256 {
            return fail("E_FOREIGN_CONFIG", "Registry requires at most256 entries");
        }
        let mut endpoints = BTreeMap::new();
        for entry in entries {
            let Some(original) = entry.as_object() else {
                return fail("E_FOREIGN_CONFIG", "Registry entry must be an object");
            };
            let allowed = [
                "name",
                "params",
                "result",
                "revision",
                "transport",
                "argv",
                "dependencies",
                "url",
                "tool",
                "parameter_names",
                "scopes",
                "timeout",
                "max_output",
            ];
            if original.keys().any(|k| !allowed.contains(&k.as_str())) {
                return fail("E_FOREIGN_CONFIG", "Unknown registry fields");
            }
            let mut c = original.clone();
            let name = c
                .get("name")
                .and_then(Value::as_str)
                .unwrap_or("")
                .to_string();
            if !name.starts_with("foreign_")
                || name.len() <= 8
                || !name[8..]
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'_')
                || endpoints.contains_key(&name)
            {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "Foreign names must be unique foreign_ identifiers",
                );
            }
            if !c
                .get("revision")
                .and_then(Value::as_str)
                .is_some_and(|s| !s.trim().is_empty())
            {
                return fail("E_FOREIGN_CONFIG", "Host semantic revision required");
            }
            let Some(param_values) = c.get("params").and_then(Value::as_array) else {
                return fail("E_FOREIGN_CONFIG", "Explicit parameter types required");
            };
            if param_values.len() > 64 {
                return fail("E_FOREIGN_CONFIG", "Explicit parameter types required");
            }
            let params = param_values
                .iter()
                .map(|v| {
                    v.as_str()
                        .ok_or_else(|| {
                            Diagnostic::new("E_FOREIGN_CONFIG", "Invalid foreign type").into()
                        })
                        .and_then(foreign_type)
                })
                .collect::<NResult<Vec<_>>>()?;
            let result = foreign_type(c.get("result").and_then(Value::as_str).unwrap_or(""))?;
            c.entry("scopes").or_insert(json!({}));
            let Some(scopes) = c.get_mut("scopes").and_then(Value::as_object_mut) else {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "Explicit effect/resource scopes required",
                );
            };
            if scopes.iter().any(|(e, r)| {
                !EFFECTS.contains(&e.as_str()) || !r.as_str().is_some_and(|s| !s.is_empty())
            }) {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "Explicit effect/resource scopes required",
                );
            }
            if scopes
                .get("foreign.call")
                .is_some_and(|v| v != &json!(name))
            {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "foreign.call scope must equal registration name",
                );
            }
            scopes.insert("foreign.call".into(), json!(name));
            let effects = scopes.keys().cloned().collect();
            c.entry("timeout").or_insert(json!(10));
            c.entry("max_output").or_insert(json!(65536));
            if !c["timeout"]
                .as_f64()
                .is_some_and(|n| n.is_finite() && n > 0.0)
                || !c["max_output"]
                    .as_u64()
                    .is_some_and(|n| (1..=1048576).contains(&n))
            {
                return fail(
                    "E_FOREIGN_CONFIG",
                    "Positive timeout and output bound up to1MiB required",
                );
            }
            let transport = c
                .get("transport")
                .and_then(Value::as_str)
                .unwrap_or("")
                .to_string();
            if !["python", "rust", "mcp", "http"].contains(&transport.as_str()) {
                return fail("E_FOREIGN_CONFIG", "Unknown foreign transport");
            }
            let dependency_value = c.remove("dependencies").unwrap_or(json!([]));
            let Some(dependencies) = dependency_value.as_array() else {
                return fail("E_FOREIGN_CONFIG", "Dependencies must be host paths");
            };
            let mut dependency_paths = BTreeMap::new();
            let mut files = BTreeSet::new();
            let mut bindings = Map::new();
            for path in dependencies {
                let Some(path) = path.as_str() else {
                    return fail("E_FOREIGN_CONFIG", "Dependencies must be host paths");
                };
                let alias = absolute(path)?.to_string_lossy().into_owned();
                let target = canonical_path(Path::new(path))?;
                files.insert(target.clone());
                if alias != target {
                    bindings.insert(alias.clone(), json!(target));
                }
                dependency_paths.insert(alias, target);
            }
            if !bindings.is_empty() {
                c.insert("path_bindings".into(), Value::Object(bindings));
            }
            if transport != "http" {
                let Some(args) = c.get("argv").and_then(Value::as_array) else {
                    return fail("E_FOREIGN_CONFIG", "Host argv required");
                };
                let mut argv = args
                    .iter()
                    .map(|v| {
                        v.as_str().map(str::to_string).ok_or_else(|| {
                            Diagnostic::new("E_FOREIGN_CONFIG", "Host argv required").into()
                        })
                    })
                    .collect::<NResult<Vec<_>>>()?;
                if argv.is_empty() {
                    return fail("E_FOREIGN_CONFIG", "Host argv required");
                }
                argv[0] = resolve_executable(&argv[0])
                    .map_err(|_| Diagnostic::new("E_FOREIGN_CONFIG", "Executable unavailable"))?
                    .to_string_lossy()
                    .into_owned();
                files.insert(argv[0].clone());
                let interpreter = Path::new(&argv[0])
                    .file_name()
                    .unwrap()
                    .to_string_lossy()
                    .to_lowercase();
                let script_index = direct_script_index(&argv, &interpreter);
                for (index, arg) in argv.iter_mut().enumerate().skip(1) {
                    let declared =
                        dependency_paths.get(&absolute(arg)?.to_string_lossy().into_owned());
                    let recognized = Path::new(arg)
                        .extension()
                        .and_then(|s| s.to_str())
                        .is_some_and(|s| ["py", "js", "mjs", "sh", "rb"].contains(&s))
                        && Path::new(arg).is_file();
                    if declared.is_some() || Some(index) == script_index || recognized {
                        let target = if let Some(target) = declared {
                            target.clone()
                        } else {
                            canonical_path(Path::new(arg))?
                        };
                        *arg = target.clone();
                        files.insert(target);
                    }
                }
                c.insert("argv".into(), json!(argv));
                if c.contains_key("url") {
                    return fail("E_FOREIGN_CONFIG", "URL belongs only to HTTP transport");
                }
            } else {
                if c.contains_key("argv") {
                    return fail("E_FOREIGN_CONFIG", "HTTP does not accept argv");
                }
                validate_url(c.get("url").and_then(Value::as_str).unwrap_or(""))?;
                c.insert("method".into(), json!("POST"));
            }
            if transport == "mcp" {
                let names = c.get("parameter_names").and_then(Value::as_array);
                if !c
                    .get("tool")
                    .and_then(Value::as_str)
                    .is_some_and(|s| !s.is_empty())
                    || names.is_none()
                {
                    return fail(
                        "E_FOREIGN_CONFIG",
                        "MCP requires fixed tool and unique parameter names",
                    );
                }
                let names = names.unwrap();
                let unique = names
                    .iter()
                    .filter_map(Value::as_str)
                    .collect::<BTreeSet<_>>();
                if names.len() != params.len()
                    || unique.len() != names.len()
                    || unique.iter().any(|s| s.is_empty())
                {
                    return fail(
                        "E_FOREIGN_CONFIG",
                        "MCP requires fixed tool and unique parameter names",
                    );
                }
                c.insert("protocol_version".into(), json!("2025-03-26"));
            } else if c.contains_key("tool") || c.contains_key("parameter_names") {
                return fail("E_FOREIGN_CONFIG", "Tool configuration belongs only to MCP");
            }
            let mut hashes = Map::new();
            for path in files {
                hashes.insert(path.clone(), json!(file_hash(Path::new(&path))?));
            }
            c.insert("files".into(), Value::Object(hashes));
            c.insert("abi".into(), json!(ABI));
            c.insert("registry".into(), json!(REGISTRY));
            c.insert("broker_semantics".into(), json!(BROKER_SEMANTICS));
            endpoints.insert(
                name.clone(),
                Endpoint {
                    name,
                    params,
                    result,
                    effects,
                    descriptor: Value::Object(c),
                },
            );
        }
        let descriptors = endpoints
            .iter()
            .map(|(name, ep)| (name.clone(), ep.descriptor.clone()))
            .collect::<Map<_, _>>();
        Ok(Self {
            identity: digest(&Value::Object(descriptors)),
            endpoints,
        })
    }
    pub fn descriptors(&self) -> Value {
        Value::Object(
            self.endpoints
                .iter()
                .map(|(n, e)| (n.clone(), e.descriptor.clone()))
                .collect(),
        )
    }
}
