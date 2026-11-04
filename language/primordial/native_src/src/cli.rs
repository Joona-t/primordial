// SPDX-License-Identifier: Apache-2.0
//! Host CLI for generated direct native entry functions.
use crate::{
    capabilities::Capabilities,
    codec,
    diagnostic::{fail, Control, Diagnostic, NResult},
    durable::{self, DurableHost},
    execution::Context,
    foreign::Registry,
    ir::Program,
    providers::Provider,
    value::{self, Val},
    verify::{self, VerifiedProgram},
};
use serde_json::{json, Value};
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
    io::Read,
    path::Path,
    time::Instant,
};
pub type Dispatch = fn(&mut Context, &str, &[Val]) -> NResult<Val>;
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
/// the text value limit (owner decision 2026-10-27, ops/decisions/native-input-boundaries.md).
/// Host configuration files (capabilities, registry, grants, faults, receipts) keep 1 MiB.
const HOST_INPUT_FILE_LIMIT: u64 = 16 * 1048576;
const HOST_CONFIG_FILE_LIMIT: u64 = 1048576;
fn read_limited(path: &str, limit: u64, over: &str) -> NResult<Vec<u8>> {
    let mut bytes = Vec::new();
    fs::File::open(path)
        .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?
        .take(limit + 1)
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
fn evaluate<'a>(
    program: &'a VerifiedProgram,
    dispatch: Dispatch,
    name: &str,
    inputs: &Value,
    options: &BTreeMap<String, String>,
    host: Option<&'a mut dyn crate::execution::Host>,
) -> NResult<Value> {
    let decl = &program.functions[name];
    let timing = options.contains_key("--timing").then(Timing::start);
    let values = admit_inputs(program, name, inputs)?;
    let (fuel, depth) = budgets(options)?;
    let mut ctx = Context::new(program, fuel as u64, depth as usize, host)?;
    let result = dispatch(&mut ctx, name, &values)?;
    value::validate(&result, decl.result.as_ref().unwrap(), program, &decl.at, 0)?;
    let encoded = value::to_json(&result);
    if let Some(timing) = timing {
        timing.report();
    }
    Ok(encoded)
}
pub fn execute(ir: &str, entry_path: Option<&str>, dispatch: Dispatch, args: &[String]) -> NResult<Value> {
    let command = args
        .first()
        .filter(|s| ["run", "runtime-inspect", "inspect", "reconcile"].contains(&s.as_str()))
        .map(String::as_str)
        .unwrap_or("run");
    let mut options = BTreeMap::new();
    let mut i = usize::from(args.first().is_some_and(|s| s == command));
    while i < args.len() {
        let flag = &args[i];
        if ["--json", "--attest", "--timing", "--detached-calls"].contains(&flag.as_str()) {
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
            "--provider",
            "--provider-executable",
            "--max-calls",
            "--max-provider-faults",
            "--max-invalid-answers",
            "--max-output-bytes",
            "--timeout",
            "--foreign-registry",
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
    if ["inspect", "runtime-inspect"].contains(&command) {
        return durable::inspect_general(Path::new(required("--store")?), required("--run-id")?);
    }
    if command == "reconcile" {
        if !options.contains_key("--attest") {
            return fail(
                "E_RECEIPT_UNVERIFIED",
                "Provider lookup unsupported; explicit host attestation required",
            );
        }
        return durable::reconcile_operator(
            Path::new(required("--store")?),
            required("--run-id")?,
            required("--address")?,
            &config(required("--receipt")?, "E_CONFIG")?,
        );
    }
    if options.contains_key("--inputs") && options.contains_key("--input-file") {
        return fail("E_ARGUMENT", "Use only one input option");
    }
    let raw = codec::parse_strict(ir.as_bytes()).map_err(|e| Diagnostic::new("E_IR_SCHEMA", e))?;
    let program: Program =
        serde_json::from_value(raw).map_err(|e| Diagnostic::new("E_IR_SCHEMA", e.to_string()))?;
    let program = verify::verify(program)?;
    // `--lock` is verified first, as the reference verifies it before loading: the lock must
    // be intact and must name exactly the closure this binary embeds (lock.rs).
    if let Some(lock) = options.get("--lock") {
        crate::lock::verify_lock(lock, &program, entry_path)?;
    }
    let registry_raw = options
        .get("--foreign-registry")
        .map(|path| config(path, "E_FOREIGN_CONFIG"))
        .transpose()?;
    let registry = registry_raw
        .as_ref()
        .map(Registry::from_config)
        .transpose()?;
    link_registry(&program, registry.as_ref())?;
    let entry = options.get("--entry").map(String::as_str).unwrap_or("main");
    let name = if entry.contains("::") {
        entry.to_string()
    } else {
        format!("{}::{entry}", program.ir.entry_module)
    };
    let input = if let Some(path) = options.get("--input-file") {
        let bytes = read_limited(
            path,
            HOST_INPUT_FILE_LIMIT,
            "Host input file exceeds 16 MiB",
        )?;
        // Same code and message as the reference's `read_input_file`: encoding is judged
        // before JSON syntax, so both engines answer a non-UTF-8 file identically.
        if std::str::from_utf8(&bytes).is_err() {
            return fail("E_ENCODING", "Input file must be valid UTF-8");
        }
        bytes
    } else {
        options
            .get("--inputs")
            .map(|s| s.as_bytes().to_vec())
            .unwrap_or_else(|| b"{}".to_vec())
    };
    let inputs = codec::parse_inputs(&input)
        .map_err(|_| Diagnostic::new("E_INPUT", "Inputs must be valid JSON"))?;
    if options.contains_key("--store") != options.contains_key("--run-id") {
        return fail(
            "E_ARGUMENT",
            "Provide both --store and --run-id for durable execution",
        );
    }
    let decl = program
        .functions
        .get(&name)
        .ok_or_else(|| Diagnostic::new("E_ENTRY", "Unknown general entry"))?;
    if let Some(store) = options.get("--store") {
        let caps = capabilities(&options)?;
        let admitted = Capabilities::from_config(&caps)?;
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
        let mut provider = json!({"kind":options.get("--provider").map(String::as_str).unwrap_or("stub"),"timeout":timeout,"max_output":output});
        if let Some(executable) = options.get("--provider-executable") {
            provider["executable"] = json!(executable);
        }
        let selected = Provider::from_options(&provider)?;
        let mut identity = json!({"semantics":program.ir.semantics,"closure_hash":program.ir.closure_hash,"inputs":inputs,"entry":entry,"adapter":selected.identity()});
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
        let mut host_options = json!({"store":store,"run_id":options["--run-id"],"capabilities":caps,"provider":provider,"budget":{"calls":calls,"output_bytes":output,"seconds":timeout,"provider_faults":provider_faults,"invalid_answers":invalid_answers}});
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
        let mut host = DurableHost::open(&identity, &host_options)?;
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
pub fn main_entry(ir: &'static str, entry_path: Option<&'static str>, dispatch: Dispatch) -> i32 {
    if let Some(code) = crate::callworker::dispatch_worker() {
        return code;
    }
    if let Some(code) = crate::http::dispatch_worker() {
        return code;
    }
    let args = env::args().skip(1).collect::<Vec<_>>();
    let result = std::thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(move || execute(ir, entry_path, dispatch, &args))
        .expect("native execution thread")
        .join();
    match result {
        Ok(Ok(value)) => {
            println!("{value}");
            0
        }
        Ok(Err(Control::Error(d))) => {
            println!(
                "{}",
                json!({"status":"error","diagnostic":d.json_with_ir(ir)})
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
