// SPDX-License-Identifier: AGPL-3.0-or-later
//! Bounded JSON-line MCP2025-03-26 subset, executed directly in Rust.
use crate::codec::canonical;
use crate::diagnostic::{fail, NResult};
use crate::foreign::strict_json;
use crate::process::{BoundedProcess, Budget, Cancellation, TemporaryDirectory};
use serde_json::{json, Map, Value};

fn send(process: &mut BoundedProcess, value: &Value) -> NResult<()> {
    let mut bytes = canonical(value).into_bytes();
    bytes.push(b'\n');
    process.send(&bytes)
}
fn receive(process: &mut BoundedProcess, id: i64) -> NResult<Value> {
    let body = strict_json(&process.receive_line()?)?;
    let Some(object) = body.as_object() else {
        return fail("E_FOREIGN_PROTOCOL", "MCP response must be an object");
    };
    if object.len() != 3
        || object.get("jsonrpc") != Some(&json!("2.0"))
        || object.get("id").and_then(Value::as_i64) != Some(id)
        || object["id"].as_number().is_some_and(|n| n.is_f64())
        || !object.contains_key("result")
    {
        return fail(
            "E_FOREIGN_PROTOCOL",
            "MCP response/error/unsupported server request",
        );
    }
    Ok(object["result"].clone())
}
pub fn invoke(
    config: &Value,
    args: &[Value],
    cancel: &Cancellation,
    budget: &Budget,
) -> NResult<Value> {
    let argv = config["argv"]
        .as_array()
        .unwrap()
        .iter()
        .map(|x| x.as_str().unwrap().to_string())
        .collect::<Vec<_>>();
    let limit = config["max_output"].as_u64().unwrap() as usize;
    let cwd = TemporaryDirectory::new("primordial-mcp")?;
    let mut process = BoundedProcess::spawn(
        &argv,
        &cwd.0,
        config["timeout"].as_f64().unwrap(),
        limit,
        cancel,
        budget,
    )?;
    // Reference broker bounds total MCP stdout separately from its stderr plus
    // returned envelope. Preserve that accounting, not a narrower joint wire cap.
    process.separate_stream_limits();
    send(
        &mut process,
        &json!({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":config["protocol_version"],"capabilities":{},"clientInfo":{"name":"primordial","version":"1"}}}),
    )?;
    let initial = receive(&mut process, 1)?;
    if !initial.is_object()
        || initial.get("protocolVersion") != config.get("protocol_version")
        || !initial
            .get("capabilities")
            .and_then(|x| x.get("tools"))
            .is_some_and(Value::is_object)
        || !initial.get("serverInfo").is_some_and(Value::is_object)
        || !initial["serverInfo"]
            .get("name")
            .is_some_and(Value::is_string)
        || !initial["serverInfo"]
            .get("version")
            .is_some_and(Value::is_string)
    {
        return fail("E_FOREIGN_PROTOCOL", "MCP initialize");
    }
    send(
        &mut process,
        &json!({"jsonrpc":"2.0","method":"notifications/initialized"}),
    )?;
    let arguments = config["parameter_names"]
        .as_array()
        .unwrap()
        .iter()
        .zip(args)
        .map(|(n, v)| (n.as_str().unwrap().to_string(), v.clone()))
        .collect::<Map<_, _>>();
    send(
        &mut process,
        &json!({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":config["tool"],"arguments":arguments}}),
    )?;
    let result = receive(&mut process, 2)?;
    let Some(object) = result.as_object() else {
        return fail("E_FOREIGN_PROTOCOL", "MCP tool result");
    };
    if object
        .keys()
        .any(|k| !["content", "isError", "_meta"].contains(&k.as_str()))
        || object
            .get("isError")
            .is_some_and(|v| v != &Value::Bool(false))
    {
        return fail("E_FOREIGN_PROTOCOL", "MCP tool result");
    }
    let Some(content) = object.get("content").and_then(Value::as_array) else {
        return fail("E_FOREIGN_PROTOCOL", "MCP tool result");
    };
    if content.len() != 1 {
        return fail("E_FOREIGN_PROTOCOL", "MCP requires one JSON text content");
    }
    let Some(item) = content[0].as_object() else {
        return fail("E_FOREIGN_PROTOCOL", "MCP requires one JSON text content");
    };
    if item.len() != 2
        || item.get("type") != Some(&json!("text"))
        || !item.get("text").is_some_and(Value::is_string)
    {
        return fail("E_FOREIGN_PROTOCOL", "MCP requires one JSON text content");
    }
    let envelope = strict_json(item["text"].as_str().unwrap().as_bytes())?;
    if canonical(&envelope).len() + process.stderr_bytes() > limit {
        return fail("E_PROVIDER_OUTPUT", "Provider output limit exceeded");
    }
    // Drop always terminates/reaps remaining process-group members.
    Ok(envelope)
}
