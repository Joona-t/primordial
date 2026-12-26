// SPDX-License-Identifier: AGPL-3.0-or-later
//! Host CLI for generated direct native entry functions.
use crate::{
    capabilities::Capabilities,
    codec,
    diagnostic::{fail, Control, Diagnostic, NResult},
    durable::{self, DurableHost},
    execution::Context,
    foreign::Registry,
    ir::Program,
    providers::{Provider, ProviderPool},
    value::{self, Val},
    verify::{self, VerifiedProgram},
};
use serde_json::{json, Value};
use std::{
    collections::{BTreeMap, BTreeSet, HashSet},
    env, fs,
    io::Read,
    path::Path,
    sync::Arc,
    time::Instant,
};
pub type Dispatch = fn(&mut Context, &str, &[Val]) -> NResult<Val>;
/// Spawned child task dispatcher: runs any compiled `fn`/`task` under a `Frame::ChildRoot`
/// on a worker thread with durable opaque handle arguments allowed.
pub type ChildDispatch = for<'a> fn(
    Option<&'a VerifiedProgram>,
    &str,
    &[Value],
    &[Value],
    &crate::execution::Frame<'_>,
    &BTreeMap<String, String>,
    Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Value>;
/// Compile-time verified static metadata for one compiled entry function.
pub struct EntryMeta {
    pub name: &'static str,
    pub is_generic: bool,
    pub is_pure_fast: bool,
    pub returns_child: bool,
    pub params: &'static [&'static str],
    pub at: &'static crate::ir::Span,
}
/// Compile-time verified static program metadata emitted alongside the embedded IR.
/// Pure typed runs verify `--lock` and dispatch directly from this table without
/// re-parsing and re-verifying the IR JSON at every startup; durable, foreign-linked,
/// erased, or diagnostic paths parse `ir` lazily on demand.
pub struct ProgramMeta {
    pub ir: &'static str,
    pub semantics: &'static str,
    pub closure_hash: &'static str,
    pub entry_module: &'static str,
    pub has_externs: bool,
    pub modules: &'static [(&'static str, usize, &'static str)],
    pub entries: &'static [EntryMeta],
    pub child_dispatch: Option<ChildDispatch>,
}
/// Direct typed entry dispatch: decodes entry inputs directly into unboxed Rust values,
/// validates budgets (or constructs `Context` via `start_context`), runs the compiled entry
/// function, and returns the encoded JSON result.
pub type TypedDispatch = for<'a> fn(
    Option<&'a VerifiedProgram>,
    &str,
    &Value,
    &BTreeMap<String, String>,
    Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Value>;
/// Opt-in in-process phase timing (`--timing`). After the kernel — typed input
/// decoding, evaluation, result validation and encoding — has finished, one JSON
/// line goes to stderr; stdout and every diagnostic are unchanged. Process CPU is
/// `CLOCK_PROCESS_CPUTIME_ID` (so `startup_cpu_seconds` is the CPU spent before
/// the kernel began: IR verification, host JSON parsing, store opening); wall is a
/// monotonic `Instant`. The running program cannot observe or request this.
struct Timing {
    cpu_start: f64,
    wall_start: Instant,
}
fn process_cpu_seconds() -> f64 {
    // SAFETY: `ts` is a valid, writable timespec for the duration of the call and
    // clock_gettime writes nothing else.
    let mut ts: libc::timespec = unsafe { std::mem::zeroed() };
    if unsafe { libc::clock_gettime(libc::CLOCK_PROCESS_CPUTIME_ID, &mut ts) } != 0 {
        return f64::NAN;
    }
    ts.tv_sec as f64 + ts.tv_nsec as f64 / 1e9
}
impl Timing {
    fn start() -> Self {
        Timing {
            cpu_start: process_cpu_seconds(),
            wall_start: Instant::now(),
        }
    }
    fn report(&self) {
        let cpu_end = process_cpu_seconds();
        eprintln!(
            "{}",
            json!({"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":self.cpu_start,"kernel_cpu_seconds":cpu_end-self.cpu_start,"kernel_wall_seconds":self.wall_start.elapsed().as_secs_f64()}})
        );
    }
}
/// Host input files (`--input-file`) are bounded to 16 MiB in both engines, matching
/// the text value limit.
/// Host configuration files (capabilities, registry, grants, faults, receipts) keep 1 MiB.
const HOST_INPUT_FILE_LIMIT: u64 = 16 * 1048576;
const HOST_CONFIG_FILE_LIMIT: u64 = 1048576;
fn read_limited(path: &str, limit: u64, over: &str) -> NResult<Vec<u8>> {
    let file = fs::File::open(path).map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
    let cap = file
        .metadata()
        .map(|m| (m.len() as usize).min((limit + 1) as usize))
        .unwrap_or(0);
    let mut bytes = Vec::with_capacity(cap);
    file.take(limit + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
    if bytes.len() as u64 > limit {
        return fail("E_LIMIT", over);
    }
    Ok(bytes)
}
fn read(path: &str) -> NResult<Vec<u8>> {
    read_limited(path, HOST_CONFIG_FILE_LIMIT, "Host file exceeds 1 MiB")
}
fn config(path: &str, code: &str) -> NResult<Value> {
    codec::parse_strict(&read(path)?)
        .map_err(|_| Diagnostic::new(code, "Invalid host JSON configuration").into())
}
fn integer(options: &BTreeMap<String, String>, key: &str, default: i64) -> NResult<i64> {
    options
        .get(key)
        .map(|s| s.parse::<i64>())
        .unwrap_or(Ok(default))
        .map_err(|_| Diagnostic::new("E_BUDGET", "Integer budget required").into())
}
fn counter(options: &BTreeMap<String, String>, key: &str, default: u64) -> NResult<u64> {
    let raw = match options.get(key) {
        Some(raw) => raw.trim(),
        None => return Ok(default),
    };
    let raw = raw.strip_prefix('+').unwrap_or(raw);
    if raw.is_empty() || !raw.bytes().all(|b| b.is_ascii_digit()) {
        return fail("E_BUDGET", "Nonnegative integer budgets required");
    }
    Ok(raw.bytes().fold(0u64, |n, digit| {
        n.saturating_mul(10).saturating_add((digit - b'0') as u64)
    }))
}
fn capabilities(options: &BTreeMap<String, String>) -> NResult<Value> {
    if let Some(path) = options.get("--capabilities") {
        if options.get("--allow").is_some_and(|s| !s.is_empty()) {
            return fail(
                "E_CONFIG",
                "Use either scoped capabilities or --allow, not both",
            );
        }
        let mut body = config(path, "E_CONFIG")?;
        if let Some(root) = body.get("root").and_then(Value::as_str) {
            if !Path::new(root).is_absolute() {
                let base = fs::canonicalize(path)
                    .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
                body["root"] = json!(base.parent().unwrap().join(root).to_string_lossy());
            }
        }
        return Ok(body);
    }
    let mut grants = serde_json::Map::new();
    for effect in options
        .get("--allow")
        .map(String::as_str)
        .unwrap_or("")
        .split(',')
        .map(str::trim)
        .filter(|s| !s.is_empty())
    {
        grants.insert(effect.into(), json!(["*"]));
    }
    Ok(json!({"grants":grants}))
}
fn link_registry(program: &VerifiedProgram, registry: Option<&Registry>) -> NResult<()> {
    if registry.map(|r| r.endpoints.len()).unwrap_or(0) != program.ir.externs.len() {
        return fail(
            "E_FOREIGN_SIGNATURE",
            "Checked program and runtime registry signatures differ",
        );
    }
    for signature in &program.ir.externs {
        let endpoint = registry
            .and_then(|r| r.endpoints.get(&signature.name))
            .ok_or_else(|| {
                Diagnostic::new(
                    "E_FOREIGN_SIGNATURE",
                    format!("Missing host endpoint {}", signature.name),
                )
            })?;
        if endpoint.params != signature.params
            || endpoint.result != signature.result
            || endpoint.effects != signature.effects.iter().cloned().collect::<BTreeSet<_>>()
        {
            return fail(
                "E_FOREIGN_SIGNATURE",
                format!("Host endpoint signature differs: {}", signature.name),
            );
        }
    }
    Ok(())
}
/// Admit the entry and its typed inputs: the one predicate `evaluate` applies, also run by
/// the durable path before any store is opened so a rejected input mints no identity
/// (durable_policy_scrutiny_r1 N3). Same codes and messages as the reference.
fn type_contains_child(
    t: &crate::types::Type,
    program: &VerifiedProgram,
    visiting: &mut BTreeSet<String>,
) -> bool {
    type_contains_child_memo(t, program, visiting, &mut HashSet::new())
}

fn type_contains_child_memo(
    t: &crate::types::Type,
    program: &VerifiedProgram,
    visiting: &mut BTreeSet<String>,
    seen: &mut HashSet<String>,
) -> bool {
    if t.name == "Child" {
        return true;
    }
    if matches!(t.name.as_str(), "List" | "Artifact" | "Recovery") {
        return t
            .args
            .iter()
            .any(|a| type_contains_child_memo(a, program, visiting, seen));
    }
    if let Some(decl) = program.types.get(&t.name) {
        let key = t.name.clone();
        if !visiting.insert(key.clone()) {
            return t
                .args
                .iter()
                .any(|a| type_contains_child_memo(a, program, visiting, seen));
        }
        let inst_key = t.to_string();
        if !seen.insert(inst_key) {
            visiting.remove(&key);
            return false;
        }
        let sub: std::collections::HashMap<String, crate::types::Type> = decl
            .type_params
            .iter()
            .cloned()
            .zip(t.args.iter().cloned())
            .collect();
        let hit = if decl.kind == "record" {
            decl.members.iter().any(|m| {
                m.ty.as_ref().is_some_and(|ft| {
                    type_contains_child_memo(&ft.substitute(&sub), program, visiting, seen)
                })
            })
        } else {
            decl.members.iter().any(|m| {
                m.payload.as_ref().is_some_and(|ps| {
                    ps.iter().any(|pt| {
                        type_contains_child_memo(&pt.substitute(&sub), program, visiting, seen)
                    })
                })
            })
        };
        visiting.remove(&key);
        return hit;
    }
    false
}

fn admit_inputs(program: &VerifiedProgram, name: &str, inputs: &Value) -> NResult<Vec<Val>> {
    let decl = &program.functions[name];
    let empty = json!({});
    let inputs = if inputs.is_null() { &empty } else { inputs };
    if !decl.type_params.is_empty() {
        return Err(
            Diagnostic::new("E_ENTRY", "Entry function cannot be generic")
                .at(&decl.at)
                .into(),
        );
    }
    if let Some(ref res) = decl.result {
        if type_contains_child(res, program, &mut BTreeSet::new()) {
            return Err(Diagnostic::new(
                "E_ENTRY",
                "Entry function result cannot contain Child handles",
            )
            .at(&decl.at)
            .into());
        }
    }
    if !inputs.as_object().is_some_and(|o| {
        o.len() == decl.members.len() && decl.members.iter().all(|m| o.contains_key(&m.name))
    }) {
        return Err(Diagnostic::new(
            "E_INPUT",
            "Input object must match entry parameter names exactly",
        )
        .at(&decl.at)
        .into());
    }
    decl.members
        .iter()
        .map(|m| {
            value::from_json(
                &inputs[&m.name],
                m.ty.as_ref().unwrap(),
                program,
                &decl.at,
                0,
                false,
            )
        })
        .collect()
}
/// Host budgets: validated before the store opens (native_revalidation_r1 O1) and again
/// by `evaluate` when it starts. Same predicate and message as the reference.
fn budgets(options: &BTreeMap<String, String>) -> NResult<(u64, i64)> {
    let fuel = counter(options, "--fuel", 100000)?;
    let depth = integer(options, "--depth-limit", 256)?;
    if fuel == 0 || !(1..=256).contains(&depth) {
        return fail("E_BUDGET", "Positive fuel and depth1..256 required");
    }
    Ok((fuel, depth))
}
/// Validate and return `(fuel, max_depth)` directly for pure-fast typed entries without
/// constructing a full `Context` or `VerifiedProgram`.
pub fn start_fast_budgets(options: &BTreeMap<String, String>) -> NResult<(u64, usize)> {
    let (fuel, depth) = budgets(options)?;
    Ok((fuel, depth as usize))
}
/// Construct an execution `Context` from parsed CLI options (after input admission).
pub fn start_context<'a>(
    program: &'a VerifiedProgram,
    options: &BTreeMap<String, String>,
    host: Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Context<'a>> {
    let (fuel, depth) = budgets(options)?;
    Context::new(program, fuel as u64, depth as usize, host)
}
fn verify_embedded(ir: &str) -> NResult<VerifiedProgram> {
    let mut de = serde_json::Deserializer::from_str(ir);
    de.disable_recursion_limit();
    let program: Program = serde::Deserialize::deserialize(&mut de)
        .map_err(|e| Diagnostic::new("E_IR_SCHEMA", e.to_string()))?;
    verify::verify(program)
}
/// Fallback erased-ABI evaluator for entry functions that remain on the `Val` ABI.
pub fn evaluate_erased<'a>(
    program: &'a VerifiedProgram,
    dispatch: Dispatch,
    name: &str,
    inputs: &Value,
    options: &BTreeMap<String, String>,
    host: Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Value> {
    let decl = &program.functions[name];
    let values = admit_inputs(program, name, inputs)?;
    let mut ctx = start_context(program, options, host)?;
    let result = dispatch(&mut ctx, name, &values)?;
    value::validate(&result, decl.result.as_ref().unwrap(), program, &decl.at, 0)?;
    Ok(value::to_json(&result))
}
fn evaluate<'a>(
    program: &'a VerifiedProgram,
    dispatch: TypedDispatch,
    name: &str,
    inputs: &Value,
    options: &BTreeMap<String, String>,
    host: Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Value> {
    let decl = &program.functions[name];
    let timing = options.contains_key("--timing").then(Timing::start);
    let empty = json!({});
    let inputs = if inputs.is_null() { &empty } else { inputs };
    if !decl.type_params.is_empty() {
        return Err(
            Diagnostic::new("E_ENTRY", "Entry function cannot be generic")
                .at(&decl.at)
                .into(),
        );
    }
    if let Some(ref res) = decl.result {
        if type_contains_child(res, program, &mut BTreeSet::new()) {
            return Err(Diagnostic::new(
                "E_ENTRY",
                "Entry function result cannot contain Child handles",
            )
            .at(&decl.at)
            .into());
        }
    }
    if !inputs.as_object().is_some_and(|o| {
        o.len() == decl.members.len() && decl.members.iter().all(|m| o.contains_key(&m.name))
    }) {
        return Err(Diagnostic::new(
            "E_INPUT",
            "Input object must match entry parameter names exactly",
        )
        .at(&decl.at)
        .into());
    }
    let encoded = dispatch(Some(program), name, inputs, options, host)?;
    if let Some(timing) = timing {
        timing.report();
    }
    Ok(encoded)
}
fn evaluate_fast(
    entry_meta: &EntryMeta,
    dispatch: TypedDispatch,
    name: &str,
    inputs: &Value,
    options: &BTreeMap<String, String>,
) -> NResult<Value> {
    let timing = options.contains_key("--timing").then(Timing::start);
    let empty = json!({});
    let inputs = if inputs.is_null() { &empty } else { inputs };
    if entry_meta.is_generic {
        return Err(
            Diagnostic::new("E_ENTRY", "Entry function cannot be generic")
                .at(entry_meta.at)
                .into(),
        );
    }
    if entry_meta.returns_child {
        return Err(Diagnostic::new(
            "E_ENTRY",
            "Entry function result cannot contain Child handles",
        )
        .at(entry_meta.at)
        .into());
    }
    if !inputs.as_object().is_some_and(|o| {
        o.len() == entry_meta.params.len() && entry_meta.params.iter().all(|p| o.contains_key(*p))
    }) {
        return Err(Diagnostic::new(
            "E_INPUT",
            "Input object must match entry parameter names exactly",
        )
        .at(entry_meta.at)
        .into());
    }
    let encoded = dispatch(None, name, inputs, options, None)?;
    if let Some(timing) = timing {
        timing.report();
    }
    Ok(encoded)
}
pub fn execute(
    meta: &'static ProgramMeta,
    entry_path: Option<&str>,
    dispatch: TypedDispatch,
    args: &[String],
) -> NResult<Value> {
    let command = args
        .first()
        .filter(|s| ["run", "runtime-inspect", "inspect", "reconcile"].contains(&s.as_str()))
        .map(String::as_str)
        .unwrap_or("run");
    let mut options = BTreeMap::new();
    let mut i = usize::from(args.first().is_some_and(|s| s == command));
    while i < args.len() {
        let flag = &args[i];
        if [
            "--json",
            "--attest",
            "--timing",
            "--detached-calls",
            "--clear-uncommitted",
        ]
        .contains(&flag.as_str())
        {
            if options.insert(flag.clone(), "true".into()).is_some() {
                return fail("E_ARGUMENT", "Duplicate option");
            }
            i += 1;
            continue;
        }
        if ![
            "--inputs",
            "--input-file",
            "--entry",
            "--fuel",
            "--depth-limit",
            "--lock",
            "--store",
            "--run-id",
            "--allow",
            "--capabilities",
            "--providers-config",
            "--provider",
            "--provider-executable",
            "--provider-url",
            "--provider-model",
            "--max-calls",
            "--max-provider-faults",
            "--max-invalid-answers",
            "--max-output-bytes",
            "--max-concurrency",
            "--timeout",
            "--foreign-registry",
            "--foreign-adapter",
            "--child-grants",
            "--fault-config",
            "--address",
            "--receipt",
        ]
        .contains(&flag.as_str())
            || i + 1 >= args.len()
        {
            return fail("E_ARGUMENT", format!("Unknown or incomplete option {flag}"));
        }
        if options.insert(flag.clone(), args[i + 1].clone()).is_some() {
            return fail("E_ARGUMENT", "Duplicate option");
        }
        i += 2;
    }
    let required = |key: &str| {
        options
            .get(key)
            .ok_or_else(|| Diagnostic::new("E_ARGUMENT", format!("Required {key}")))
    };
    if command != "run" && options.contains_key("--lock") {
        return fail("E_ARGUMENT", "Unknown or incomplete option --lock");
    }
    if command != "reconcile" && options.contains_key("--foreign-adapter") {
        return fail(
            "E_ARGUMENT",
            "Unknown or incomplete option --foreign-adapter",
        );
    }
    if command != "reconcile" && options.contains_key("--clear-uncommitted") {
        return fail(
            "E_ARGUMENT",
            "Unknown or incomplete option --clear-uncommitted",
        );
    }
    if ["inspect", "runtime-inspect"].contains(&command) {
        return durable::inspect_general(Path::new(required("--store")?), required("--run-id")?);
    }
    if command == "reconcile" {
        let store = Path::new(required("--store")?);
        let run_id = required("--run-id")?;
        let address = required("--address")?;
        if let Some(adapter) = options.get("--foreign-adapter") {
            if options.contains_key("--attest") || options.contains_key("--receipt") {
                return fail(
                    "E_ARGUMENT",
                    "Use either --foreign-adapter or --attest/--receipt, not both",
                );
            }
            let reg_path = options.get("--foreign-registry").ok_or_else(|| {
                Diagnostic::new("E_ARGUMENT", "--foreign-adapter requires --foreign-registry")
            })?;
            let reg_raw = config(reg_path, "E_FOREIGN_CONFIG")?;
            let registry = Registry::from_config(&reg_raw)?;
            return durable::reconcile_foreign(
                store,
                run_id,
                address,
                adapter,
                &registry,
                options.contains_key("--clear-uncommitted"),
            );
        }
        if options.contains_key("--clear-uncommitted") {
            return fail(
                "E_ARGUMENT",
                "--clear-uncommitted on reconcile requires --foreign-adapter",
            );
        }
        if options.contains_key("--foreign-registry") {
            return fail(
                "E_ARGUMENT",
                "--foreign-registry on reconcile requires --foreign-adapter",
            );
        }
        if !options.contains_key("--attest") {
            return fail(
                "E_RECEIPT_UNVERIFIED",
                "Provider lookup unsupported; explicit host attestation required",
            );
        }
        return durable::reconcile_operator(
            store,
            run_id,
            address,
            &config(required("--receipt")?, "E_CONFIG")?,
        );
    }
    if options.contains_key("--inputs") && options.contains_key("--input-file") {
        return fail("E_ARGUMENT", "Use only one input option");
    }
    // `--lock` is verified first, as the reference verifies it before loading: the lock must
    // be intact and must name exactly the closure this binary embeds (lock.rs).
    if let Some(lock) = options.get("--lock") {
        crate::lock::verify_lock_parts(
            lock,
            meta.semantics,
            meta.entry_module,
            meta.closure_hash,
            meta.modules,
            entry_path,
        )?;
    }
    let needs_foreign = meta.has_externs || options.contains_key("--foreign-registry");
    let mut verified_program: Option<VerifiedProgram> = None;
    let mut registry_raw: Option<Value> = None;
    let mut registry: Option<Registry> = None;
    if needs_foreign {
        let program = verify_embedded(meta.ir)?;
        registry_raw = options
            .get("--foreign-registry")
            .map(|path| config(path, "E_FOREIGN_CONFIG"))
            .transpose()?;
        registry = registry_raw
            .as_ref()
            .map(Registry::from_config)
            .transpose()?;
        link_registry(&program, registry.as_ref())?;
        verified_program = Some(program);
    }
    let entry = options.get("--entry").map(String::as_str).unwrap_or("main");
    let name = if entry.contains("::") {
        entry.to_string()
    } else {
        format!("{}::{entry}", meta.entry_module)
    };
    let (input, from_file) = if let Some(path) = options.get("--input-file") {
        let bytes = read_limited(
            path,
            HOST_INPUT_FILE_LIMIT,
            "Host input file exceeds 16 MiB",
        )?;
        (bytes, true)
    } else {
        (
            options
                .get("--inputs")
                .map(|s| s.as_bytes().to_vec())
                .unwrap_or_else(|| b"{}".to_vec()),
            false,
        )
    };
    // Parse JSON in a single pass; on failure for `--input-file`, check UTF-8 first so
    // `E_ENCODING` is judged before JSON syntax (`E_INPUT`), matching the reference exactly.
    let inputs = match codec::parse_inputs(&input) {
        Ok(v) => v,
        Err(_) => {
            if from_file && std::str::from_utf8(&input).is_err() {
                return fail("E_ENCODING", "Input file must be valid UTF-8");
            }
            return fail("E_INPUT", "Inputs must be valid JSON");
        }
    };
    if options.contains_key("--store") != options.contains_key("--run-id") {
        return fail(
            "E_ARGUMENT",
            "Provide both --store and --run-id for durable execution",
        );
    }
    let entry_meta = meta
        .entries
        .iter()
        .find(|e| e.name == name)
        .ok_or_else(|| Diagnostic::new("E_ENTRY", "Unknown general entry"))?;
    if !options.contains_key("--store") && entry_meta.is_pure_fast && !needs_foreign {
        let result = evaluate_fast(entry_meta, dispatch, &name, &inputs, &options)?;
        return Ok(
            json!({"status":"complete","value":result,"semantics":meta.semantics,"closure_hash":meta.closure_hash}),
        );
    }
    let program = match verified_program {
        Some(p) => p,
        None => verify_embedded(meta.ir)?,
    };
    let decl = program
        .functions
        .get(&name)
        .ok_or_else(|| Diagnostic::new("E_ENTRY", "Unknown general entry"))?;
    if let Some(store) = options.get("--store") {
        let caps = capabilities(&options)?;
        let admitted = Capabilities::from_config(&caps)?;
        admitted.validate_profiles()?;
        let timeout = options
            .get("--timeout")
            .map(|s| s.parse::<f64>())
            .unwrap_or(Ok(60.0))
            .map_err(|_| Diagnostic::new("E_BUDGET", "Positive deadline required"))?;
        if !timeout.is_finite() || timeout <= 0.0 {
            // The reference's Budget (and process::Budget::new) say the same words (durable_policy_revalidation_r2).
            return fail("E_BUDGET", "Positive deadline required");
        }
        let output = counter(&options, "--max-output-bytes", 1048576)?;
        // --max-calls is judged here with the other host budgets, before grants and the lock
        // policy, so a doubly faulty invocation names the budget on both engines (N4).
        let calls = counter(&options, "--max-calls", 100)?;
        let provider_faults = counter(&options, "--max-provider-faults", 2)?;
        let invalid_answers = counter(&options, "--max-invalid-answers", 2)?;
        let max_concurrency = integer(&options, "--max-concurrency", 8)?;
        if !(1..=64).contains(&max_concurrency) {
            return fail("E_BUDGET", "Child concurrency must be 1..64");
        }
        let (pool_identity, provider_field, providers_config_raw) =
            if let Some(pool_path) = options.get("--providers-config") {
                if ["--provider", "--provider-executable", "--provider-url", "--provider-model"]
                    .iter()
                    .any(|k| options.contains_key(*k))
                {
                    return fail(
                        "E_CONFIG",
                        "Use either --providers-config or single --provider options, not both",
                    );
                }
                let raw = config(pool_path, "E_CONFIG")?;
                let pool = ProviderPool::from_config(&raw, timeout, output as usize)?;
                (pool.identity().to_string(), json!({"kind": "stub"}), Some(raw))
            } else {
                let mut provider = json!({"kind":options.get("--provider").map(String::as_str).unwrap_or("stub"),"timeout":timeout,"max_output":output});
                if let Some(executable) = options.get("--provider-executable") {
                    provider["executable"] = json!(executable);
                }
                if let Some(url) = options.get("--provider-url") {
                    provider["url"] = json!(url);
                }
                if let Some(model) = options.get("--provider-model") {
                    provider["model"] = json!(model);
                }
                let selected = Provider::from_options(&provider)?;
                (selected.identity().to_string(), provider, None)
            };
        let mut identity = json!({"semantics":program.ir.semantics,"closure_hash":program.ir.closure_hash,"inputs":inputs,"entry":entry,"adapter":pool_identity});
        if let Some(registry) = registry {
            identity["foreign_registry"] = json!(registry.identity);
        }
        let missing = decl
            .effects
            .iter()
            .filter(|e| !admitted.grants.contains_key(*e))
            .cloned()
            .collect::<BTreeSet<_>>();
        if !missing.is_empty() {
            return fail(
                "E_PERMISSION",
                format!(
                    "Host has not granted: {}",
                    missing.into_iter().collect::<Vec<_>>().join(", ")
                ),
            );
        }
        // Typed inputs and host budgets are admitted before the store is opened, as in the
        // reference, so a rejected run leaves no file and no identity row (O1, N3).
        admit_inputs(&program, &name, &inputs)?;
        budgets(&options)?;
        let run_id = options["--run-id"].as_str();
        durable::validate_run_id(run_id)?;
        // Owner decision 2026-10-27: minting a new durable run identity requires --lock with a
        // verified lockfile, on this engine as on the reference; judged after grants, inputs
        // and budgets and before the store is opened or created. Resuming an existing identity
        // needs no lock. A lock that reached this point was verified above.
        if !options.contains_key("--lock") && !durable::run_exists(Path::new(store), run_id)? {
            return fail(
                "E_LOCK_REQUIRED",
                format!("A new durable run identity requires --lock with a verified lockfile; run {run_id} does not exist in this store and nothing was created"),
            );
        }
        let enable_boards = program
            .functions
            .values()
            .any(|d| d.effects.iter().any(|e| e.starts_with("board.")))
            || !admitted.boards.is_empty()
            || admitted.grants.contains_key("board.read")
            || admitted.grants.contains_key("board.write");
        let mut host_options = json!({
            "store": store,
            "run_id": options["--run-id"],
            "capabilities": caps,
            "provider": provider_field,
            "max_concurrency": max_concurrency,
            "enable_boards": enable_boards,
            "budget": {"calls": calls, "output_bytes": output, "seconds": timeout, "provider_faults": provider_faults, "invalid_answers": invalid_answers}
        });
        if let Some(raw_pool) = providers_config_raw {
            host_options["providers_config"] = raw_pool;
        }
        if let Some(raw) = registry_raw {
            host_options["foreign_registry"] = raw;
        }
        if options.contains_key("--detached-calls") {
            host_options["detached_calls"] = json!(true);
        }
        for (flag, key) in [
            ("--child-grants", "child_grants"),
            ("--fault-config", "fault"),
        ] {
            if let Some(path) = options.get(flag) {
                host_options[key] = config(path, "E_CONFIG")?;
            }
        }
        let program = Arc::new(program);
        let mut host = DurableHost::open(&identity, &host_options)?;
        host.set_child_runtime(Arc::clone(&program), meta.child_dispatch, options.clone());
        let result=match evaluate(&program,dispatch,&name,&inputs,&options,Some(&mut host)){Ok(value)=>host.finish(&value).map(|_|json!({"status":"complete","run_id":options["--run-id"],"result":value,"semantics":program.ir.semantics})),Err(Control::Pause)=>Ok(host.paused()),Err(error)=>Err(error)};
        let closed = host.close();
        match result {
            Ok(result) => {
                closed?;
                Ok(result)
            }
            Err(error) => Err(error),
        }
    } else {
        let result = evaluate(&program, dispatch, &name, &inputs, &options, None)?;
        Ok(
            json!({"status":"complete","value":result,"semantics":program.ir.semantics,"closure_hash":program.ir.closure_hash}),
        )
    }
}
/// `entry_path`: the entry source path relative to the package root that `compile` resolved,
/// embedded by the emitter for the lock check only (lock.rs); `None` when the program was built
/// through the library without a source path.
/// Runs directly on the main thread (8 MiB stack) for normal programs.
pub fn main_entry(
    meta: &'static ProgramMeta,
    entry_path: Option<&'static str>,
    dispatch: TypedDispatch,
) -> i32 {
    run_entry(meta, entry_path, false, dispatch)
}
/// Variant of `main_entry` for deeply-nested programs that require a 64 MiB worker stack.
pub fn main_entry_deep(
    meta: &'static ProgramMeta,
    entry_path: Option<&'static str>,
    dispatch: TypedDispatch,
) -> i32 {
    run_entry(meta, entry_path, true, dispatch)
}
fn run_entry(
    meta: &'static ProgramMeta,
    entry_path: Option<&'static str>,
    large_stack: bool,
    dispatch: TypedDispatch,
) -> i32 {
    if let Some(code) = crate::callworker::dispatch_worker() {
        return code;
    }
    if let Some(code) = crate::http::dispatch_worker() {
        return code;
    }
    let args = env::args().skip(1).collect::<Vec<_>>();
    let result = if large_stack {
        std::thread::Builder::new()
            .stack_size(64 * 1024 * 1024)
            .spawn(move || execute(meta, entry_path, dispatch, &args))
            .expect("native execution thread")
            .join()
    } else {
        std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            execute(meta, entry_path, dispatch, &args)
        }))
    };
    match result {
        Ok(Ok(value)) => {
            println!("{value}");
            0
        }
        Ok(Err(Control::Error(d))) => {
            println!(
                "{}",
                json!({"status":"error","diagnostic":d.json_with_ir(meta.ir)})
            );
            1
        }
        Ok(Err(Control::Pause)) => {
            println!("{}", json!({"status":"paused"}));
            0
        }
        Err(_) => {
            println!(
                "{}",
                json!({"status":"error","diagnostic":Diagnostic::new("E_NATIVE_PANIC","Native runtime panicked").json()})
            );
            1
        }
    }
}
