// SPDX-License-Identifier: AGPL-3.0-or-later
//! Harmless local native transport fixture and probe. Not a production CLI.
use primordial_native::diagnostic::{Diagnostic, NResult};
use primordial_native::{
    children::TaskGroup,
    foreign::Registry,
    http,
    process::{run_bounded, Budget, Cancellation},
    providers::Provider,
};
use serde_json::{json, Value};
use std::io::{self, BufRead, Read, Write};
use std::path::Path;

fn line(input: &mut impl BufRead) -> Value {
    let mut s = String::new();
    input.read_line(&mut s).unwrap();
    serde_json::from_str(&s).unwrap()
}
fn emit(value: Value) {
    println!("{}", value);
    io::stdout().flush().unwrap();
}
fn main() {
    if let Some(code) = http::dispatch_worker() {
        std::process::exit(code);
    }
    let mode = std::env::args().nth(1).unwrap_or_default();
    if mode == "endpoint-mcp" {
        let mut input = io::stdin().lock();
        let init = line(&mut input);
        assert_eq!(init["method"], "initialize");
        assert_eq!(init["params"]["protocolVersion"], "2025-03-26");
        emit(
            json!({"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-03-26","capabilities":{"tools":{}},"serverInfo":{"name":"native-test-fixture","version":"1"}}}),
        );
        let ready = line(&mut input);
        assert_eq!(ready["method"], "notifications/initialized");
        let call = line(&mut input);
        assert_eq!(call["method"], "tools/call");
        assert_eq!(call["params"]["name"], "echo");
        let text = json!({"value":call["params"]["arguments"]["value"]}).to_string();
        emit(json!({"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":text}]}}));
        return;
    }
    let mut raw = String::new();
    io::stdin().read_to_string(&mut raw).unwrap();
    if mode == "--output-format" && raw == "synthetic-deep" {
        let mut nested = json!("deep");
        for _ in 0..160 {
            nested = json!([nested]);
        }
        emit(json!({"result":raw,"subtype":"success","usage":{"nested":nested}}));
        return;
    }
    if mode == "--output-format" {
        emit(
            json!({"result":raw,"subtype":"success","session_id":"native-local-fixture","usage":{"fixture":true,
            "unlisted_environment_present":std::env::var_os("PRIMORDIAL_TEST_SECRET").is_some()}}),
        );
        return;
    }
    let body: Value = serde_json::from_str(&raw).unwrap();
    if mode == "endpoint-json" {
        assert_eq!(body["abi"], "primordial-foreign-1");
        emit(json!({"value":body["arguments"][0]}));
        return;
    }
    let result = (|| -> NResult<Value> {
        let budget = Budget::new(
            body.get("calls").and_then(Value::as_i64).unwrap_or(100),
            1048576,
            body.get("deadline").and_then(Value::as_f64).unwrap_or(10.0),
        )?;
        let cancel = Cancellation::new();
        if let Some(ms) = body.get("cancel_ms").and_then(Value::as_u64) {
            let token = cancel.clone();
            std::thread::spawn(move || {
                std::thread::sleep(std::time::Duration::from_millis(ms));
                token.cancel();
            });
        }
        match mode.as_str() {
            "registry" => {
                let r = Registry::from_config(&body)?;
                Ok(json!({"identity":r.identity,"descriptors":r.descriptors()}))
            }
            "invoke" => {
                let r = Registry::from_config(&body["registry"])?;
                let endpoint = r.endpoints.get(body["name"].as_str().unwrap()).unwrap();
                endpoint.invoke(body["args"].as_array().unwrap(), &cancel, &budget)
            }
            "after-load" => {
                let r = Registry::from_config(&body["registry"])?;
                let alias = body["alias"].as_str().unwrap();
                std::fs::remove_file(alias).unwrap();
                std::os::unix::fs::symlink(body["target"].as_str().unwrap(), alias).unwrap();
                let endpoint = r.endpoints.get(body["name"].as_str().unwrap()).unwrap();
                endpoint.invoke(body["args"].as_array().unwrap(), &cancel, &budget)
            }
            "process" => {
                let argv = body["argv"]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|s| s.as_str().unwrap().to_string())
                    .collect::<Vec<_>>();
                let bytes = run_bounded(
                    &argv,
                    body.get("payload")
                        .and_then(Value::as_str)
                        .unwrap_or("")
                        .as_bytes(),
                    Path::new("/private/tmp"),
                    body.get("timeout").and_then(Value::as_f64).unwrap_or(2.0),
                    body.get("max_output")
                        .and_then(Value::as_u64)
                        .unwrap_or(65536) as usize,
                    &cancel,
                    &budget,
                )?;
                Ok(json!(String::from_utf8(bytes).unwrap()))
            }
            "provider" => {
                let provider = Provider::from_options(&body["provider"])?;
                let result = provider.derive(body["text"].as_str().unwrap(), None, &cancel, &budget)?;
                Ok(
                    json!({"identity":provider.identity(),"text":result.text,"receipt":result.receipt}),
                )
            }
            "children" => {
                let mut group = TaskGroup::new(budget.clone(), cancel.clone(), 2)?;
                let operation = body["operation"].as_str().unwrap_or("join");
                if operation == "join" {
                    group.spawn("one".into(), move |_| Ok(json!(7)))?;
                    let result = group.await_child("one")?;
                    let consumed = group.await_child("one").is_err();
                    group.close()?;
                    Ok(json!({"value":result,"consumed_rejected":consumed}))
                } else if operation == "shared-budget" {
                    let barrier = std::sync::Arc::new(std::sync::Barrier::new(2));
                    for id in ["one", "two"] {
                        let b = budget.clone();
                        let barrier = barrier.clone();
                        group.spawn(id.into(), move |token| {
                            barrier.wait();
                            b.charge_call(&token)?;
                            Ok(json!(1))
                        })?;
                    }
                    let mut successful = 0;
                    let mut exhausted = 0;
                    for id in ["one", "two"] {
                        match group.await_child(id) {
                            Ok(_) => successful += 1,
                            Err(primordial_native::diagnostic::Control::Error(d))
                                if d.code == "E_BUDGET" =>
                            {
                                exhausted += 1
                            }
                            Err(e) => return Err(e),
                        }
                    }
                    group.close()?;
                    Ok(
                        json!({"successful":successful,"exhausted":exhausted,"usage":budget.usage()}),
                    )
                } else {
                    let start = std::time::Instant::now();
                    group.spawn("one".into(), move |token| {
                        while !token.is_set() {
                            std::thread::sleep(std::time::Duration::from_millis(5));
                        }
                        Err(Diagnostic::new("E_CANCELLED", "cancelled").into())
                    })?;
                    group.close()?;
                    Ok(json!({"closed":true,"milliseconds":start.elapsed().as_millis()}))
                }
            }
            _ => Err(Diagnostic::new("E_TEST_MODE", "Unknown test mode").into()),
        }
    })();
    match result {
        Ok(value) => emit(json!({"ok":value})),
        Err(primordial_native::diagnostic::Control::Error(d)) => {
            emit(json!({"error":d.json()}));
            std::process::exit(1);
        }
        Err(_) => std::process::exit(2),
    }
}
