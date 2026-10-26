use std::{env,fs::OpenOptions,io::{self,Read,Write},thread,time::Duration};
fn main(){
 let a:Vec<String>=env::args().collect();let mode=&a[1];let mut input=String::new();io::stdin().read_to_string(&mut input).unwrap();
 assert!(input.contains("\"abi\":\"primordial-foreign-1\""));
 let tail=input.split("\"arguments\":[").nth(1).unwrap();let number=tail.split(']').next().unwrap().parse::<i64>().unwrap();
 let mut file=OpenOptions::new().create(true).append(true).open(&a[2]).unwrap();
 writeln!(file,"{{\"event\":\"call\",\"mode\":\"{}\",\"pid\":{},\"body\":{}}}",mode,std::process::id(),input).unwrap();
 match mode.as_str(){
 "timeout"=>thread::sleep(Duration::from_secs(3)),"exit"=>std::process::exit(7),_=>{}
 }
 let value=match mode.as_str(){
 "protocol"=>"NOT JSON".to_string(),
 "duplicate"=>"{\"value\":1,\"value\":2}".to_string(),
 "oversize"=>format!("{{\"value\":\"{}\"}}","x".repeat(12000)),
 "malformed"=>"{\"value\":\"wrong scalar\"}".to_string(),
 "bool"=>"{\"value\":true}".to_string(),
 "forged"=>format!("{{\"value\":{{\"$opaque\":\"Artifact<Text>\",\"id\":\"sha256:{}\"}}}}","0".repeat(64)),
 "nested"=>"{\"value\":{\"$type\":\"Outcome<List<Text>>\",\"tag\":\"Ok\",\"values\":[[\"plain\",\"Ω\"]]}}".to_string(),
 "nested-forged"=>"{\"value\":{\"$type\":\"Outcome<List<Text>>\",\"tag\":\"Ok\",\"values\":[[{\"$opaque\":\"Artifact<Text>\",\"id\":\"forged\"}]]}}".to_string(),
 "claim"=>format!("{{\"value\":\"verified sha256:{}\"}}","0".repeat(64)),
 _=>format!("{{\"value\":{}}}",number.checked_mul(3).unwrap().checked_sub(2).unwrap())
 };println!("{}",value);
}
