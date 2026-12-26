// SPDX-License-Identifier: AGPL-3.0-or-later
//! Test-only process driver for the native Host API. This is not a language backend.
use primordial_native::{
    diagnostic::{Control, Diagnostic},
    durable::{inspect_general, reconcile, reconcile_operator, DurableHost, ReceiptAuthority},
    execution::Host,
};
use serde_json::{json, Value};
use std::io::Read;
fn substitute(value: &Value, results: &[Value]) -> Value {
    if value
        .as_object()
        .is_some_and(|o| o.len() == 1 && o.contains_key("event"))
    {
        return results[value["event"].as_u64().unwrap() as usize].clone();
    }
    match value {
        Value::Array(xs) => Value::Array(xs.iter().map(|v| substitute(v, results)).collect()),
        Value::Object(xs) => Value::Object(
            xs.iter()
                .map(|(k, v)| (k.clone(), substitute(v, results)))
                .collect(),
        ),
        other => other.clone(),
    }
}
fn main() {
    let mut raw = String::new();
    std::io::stdin().read_to_string(&mut raw).unwrap();
    let request: Value = primordial_native::codec::parse_strict(raw.as_bytes()).unwrap();
    let result = (|| {
        if request["action"] == "inspect" {
            return inspect_general(
                std::path::Path::new(request["store"].as_str().unwrap()),
                request["run_id"].as_str().unwrap(),
            );
        }
        if request["action"] == "reconcile" {
            return reconcile_operator(
                std::path::Path::new(request["store"].as_str().unwrap()),
                request["run_id"].as_str().unwrap(),
                request["address"].as_str().unwrap(),
                &request["receipt"],
            );
        }
        if request["action"] == "reconcile-fixture"
            || request["action"] == "reconcile-without-verifier"
        {
            let verifier = |receipt: &Value| {
                if receipt["evidence"]
                    != json!({"fixture":"synthetic-provider-lookup","receipt":"test-record"})
                {
                    return Err(Diagnostic::new(
                        "E_RECEIPT_UNVERIFIED",
                        "Synthetic fixture verifier rejected evidence",
                    )
                    .into());
                }
                Ok(ReceiptAuthority {
                    kind: "provider-receipt".into(),
                    authority: "synthetic-test-provider".into(),
                })
            };
            return reconcile(
                std::path::Path::new(request["store"].as_str().unwrap()),
                request["run_id"].as_str().unwrap(),
                request["address"].as_str().unwrap(),
                &request["receipt"],
                if request["action"] == "reconcile-fixture" {
                    Some(&verifier)
                } else {
                    None
                },
            );
        }
        let mut host = DurableHost::open(&request["identity"], &request["options"])?;
        let mut results = Vec::new();
        for event in request["events"].as_array().unwrap() {
            let args = substitute(&event["args"], &results);
            let effects = event["declared"]
                .as_array()
                .unwrap()
                .iter()
                .map(|v| v.as_str().unwrap().into())
                .collect::<Vec<_>>();
            match host.invoke(
                event["op"].as_str().unwrap(),
                args.as_array().unwrap(),
                event["address"].as_str().unwrap(),
                &effects,
            ) {
                Ok(value) => results.push(value),
                Err(Control::Pause) => {
                    host.close()?;
                    return Ok(host.paused());
                }
                Err(error) => {
                    host.close()?;
                    return Err(error);
                }
            }
        }
        let value = if let Some(value) = request.get("return") {
            substitute(value, &results)
        } else {
            results.last().cloned().unwrap_or(Value::Null)
        };
        if request.get("finish") != Some(&Value::Bool(false)) {
            host.finish(&value)?;
        }
        host.close()?;
        Ok(json!({"status":"complete","result":value,"events":results}))
    })();
    match result {
        Ok(value) => println!("{value}"),
        Err(Control::Error(error)) => {
            println!(
                "{}",
                json!({"status":"error","code":error.code,"message":error.message})
            );
            std::process::exit(1);
        }
        Err(Control::Pause) => {
            println!("{}", json!({"status":"error","code":"E_TEST_PAUSE"}));
            std::process::exit(1);
        }
    }
}
