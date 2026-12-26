// SPDX-License-Identifier: AGPL-3.0-or-later
use primordial_native::{
    codec,
    diagnostic::{Control, Diagnostic, NResult},
    ir::{Program, MAX_IR},
    verify,
};
use serde_json::json;
use std::{
    env, fs,
    io::{self, Read},
};
fn check() -> NResult<serde_json::Value> {
    let args = env::args().skip(1).collect::<Vec<_>>();
    let mut raw = vec![];
    if let Some(path) = args.first() {
        fs::File::open(path)
            .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?
            .take(MAX_IR as u64 + 1)
            .read_to_end(&mut raw)
            .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
    } else {
        io::stdin()
            .take(MAX_IR as u64 + 1)
            .read_to_end(&mut raw)
            .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?;
    }
    if raw.len() > MAX_IR {
        return Err(Diagnostic::new("E_IR_LIMIT", "Executable representation exceeds64MiB").into());
    }
    let value = codec::parse_strict(&raw).map_err(|e| Diagnostic::new("E_IR_SCHEMA", e))?;
    if args.get(1).map(String::as_str) == Some("--canonical") {
        return Ok(json!({"canonical":codec::canonical(&value),"sha256":codec::digest(&value)}));
    }
    let ir: Program =
        serde_json::from_value(value).map_err(|e| Diagnostic::new("E_IR_SCHEMA", e.to_string()))?;
    let p = verify::verify(ir)?;
    Ok(
        json!({"status":"verified","format":p.ir.format,"semantics":p.ir.semantics,"closure_hash":p.ir.closure_hash,"functions":p.functions.keys().collect::<Vec<_>>()}),
    )
}
fn main() {
    let thread = std::thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(check)
        .expect("checker thread");
    match thread.join() {
        Ok(Ok(value)) => println!("{value}"),
        Ok(Err(Control::Error(d))) => {
            println!("{}", json!({"status":"error","diagnostic":d.json()}));
            std::process::exit(1)
        }
        other => {
            eprintln!("checker failed: {other:?}");
            std::process::exit(1)
        }
    }
}
