// SPDX-License-Identifier: AGPL-3.0-or-later
// A real native executable fixture for the JSON ABI, not a Python launcher.
use std::{io::{Read,Write},fs::OpenOptions};
use serde_json::{json,Value};
fn main() {
    let mut input=String::new(); std::io::stdin().read_to_string(&mut input).unwrap();
    let request:Value=serde_json::from_str(&input).unwrap();
    assert_eq!(request["abi"],"primordial-foreign-1");
    let marker=std::env::args().nth(1).unwrap();
    writeln!(OpenOptions::new().create(true).append(true).open(marker).unwrap(),"rust-call").unwrap();
    let value=&request["arguments"][0];
    match value.as_str() {
        Some("protocol")=>{println!("not-json");return;},
        Some("exit")=>std::process::exit(7),
        Some("timeout")=>std::thread::sleep(std::time::Duration::from_secs(10)),
        Some("oversize")=>{println!("{}","x".repeat(200000));return;},
        _=>{}
    }
    let result=match value.as_str() {
        Some("malformed")=>json!(3),
        Some("forged")=>json!({"$opaque":"Artifact<Text>","id":format!("sha256:{}","0".repeat(64)),"verified":true}),
        Some(s)=>json!(format!("observed:{}",s)),
        None=>value.clone()
    };
    println!("{}",json!({"value":result}));
}
