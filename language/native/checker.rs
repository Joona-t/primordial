// SPDX-License-Identifier: AGPL-3.0-or-later
//! Primordial IR v1 verifier. No crates, unsafe code, host execution, or inference.
//! This is an independent checker, not a formally proven kernel or native runtime.

use std::{env, fs::File, io::Read, process};

const MAX_BYTES: usize = 2 * 1024 * 1024;
const STATES: [&str; 8] = [
    "unknown",
    "not_generated",
    "not_invoked",
    "invalid",
    "withheld",
    "pruned_recoverable",
    "deleted",
    "unresolved",
];

struct Reader<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> Reader<'a> {
    fn take(&mut self, size: usize) -> Result<&'a [u8], &'static str> {
        let end = self.pos.checked_add(size).ok_or("size overflow")?;
        let out = self.bytes.get(self.pos..end).ok_or("truncated IR")?;
        self.pos = end;
        Ok(out)
    }
    fn byte(&mut self) -> Result<u8, &'static str> {
        Ok(self.take(1)?[0])
    }
    fn short(&mut self) -> Result<usize, &'static str> {
        let b = self.take(2)?;
        Ok(u16::from_le_bytes([b[0], b[1]]) as usize)
    }
    fn long(&mut self) -> Result<usize, &'static str> {
        let b = self.take(4)?;
        Ok(u32::from_le_bytes([b[0], b[1], b[2], b[3]]) as usize)
    }
}

enum Arg<'a> {
    Text(&'a str),
    Slot(usize),
}

fn verify(bytes: &[u8]) -> Result<usize, &'static str> {
    if bytes.len() > MAX_BYTES {
        return Err("IR exceeds size limit");
    }
    let mut r = Reader { bytes, pos: 0 };
    if r.take(4)? != b"PRM\x01" {
        return Err("unsupported IR magic/version");
    }
    let effects = r.byte()?;
    let count = r.short()?;
    if effects & !15 != 0 || count == 0 || count > 1000 {
        return Err("invalid effect mask or instruction count");
    }
    let mut types: Vec<u8> = Vec::with_capacity(count);
    let mut consumed = vec![false; count];
    for index in 0..count {
        let op = r.byte()?;
        let required = r.byte()?;
        let argc = r.byte()? as usize;
        if op > 7 || required > 1 {
            return Err("unknown instruction or flags");
        }
        let (expected, mut result, needed): (&[u8], u8, u8) = match op {
            0 => (&[0], 1, 2),
            1 => (&[1], 1, 7),
            2 => (&[1], 2, 1),
            3 => (&[2], 3, 1),
            4 => (&[1], 4, 9),
            5 => (&[0, 0], 5, 0),
            6 => (&[], 6, 0),
            7 => (&[255], 255, 0),
            _ => unreachable!(),
        };
        if argc != expected.len() || needed & !effects != 0 {
            return Err("instruction arity/effect mismatch");
        }
        if required != 0 && op != 3 {
            return Err("require applies only to recover");
        }
        let mut args = Vec::with_capacity(argc);
        let mut argtypes = Vec::with_capacity(argc);
        for _ in 0..argc {
            match r.byte()? {
                0 => {
                    let size = r.long()?;
                    if size > 1024 * 1024 {
                        return Err("text exceeds 1 MiB");
                    }
                    let text =
                        std::str::from_utf8(r.take(size)?).map_err(|_| "invalid UTF-8 literal")?;
                    args.push(Arg::Text(text));
                    argtypes.push(0);
                }
                1 => {
                    let slot = r.short()?;
                    if slot >= index || consumed[slot] || types[slot] == 6 {
                        return Err("unknown, consumed or unbound operand");
                    }
                    args.push(Arg::Slot(slot));
                    argtypes.push(types[slot]);
                }
                _ => return Err("unknown operand tag"),
            }
        }
        for (actual, wanted) in argtypes.iter().zip(expected.iter()) {
            if *wanted != 255 && actual != wanted {
                return Err("operand type mismatch");
            }
        }
        if (op == 7) != (index == count - 1) {
            return Err("exactly one final return required");
        }
        if op == 7 {
            if !matches!(args[0], Arg::Slot(_)) {
                return Err("return requires binding");
            }
            result = argtypes[0];
        }
        if op == 5 {
            match (&args[0], &args[1]) {
                (Arg::Text(state), Arg::Text(reason)) => {
                    // Python str.strip also treats U+001C..U+001F as whitespace.
                    let nonempty = reason
                        .chars()
                        .any(|c| !c.is_whitespace() && !('\u{001c}'..='\u{001f}').contains(&c));
                    if !STATES.contains(state) || !nonempty {
                        return Err("invalid absence literal");
                    }
                }
                _ => return Err("absence needs literal state and reason"),
            }
        }
        if op == 2 {
            match args[0] {
                Arg::Slot(slot) => consumed[slot] = true,
                _ => return Err("compact requires artifact binding"),
            }
        }
        types.push(if required != 0 { 1 } else { result });
    }
    if r.pos != bytes.len() {
        return Err("trailing IR bytes");
    }
    Ok(count)
}

fn run() -> Result<usize, &'static str> {
    let args: Vec<String> = env::args().collect();
    if args.len() != 2 {
        return Err("usage: primordial-check FILE.pir");
    }
    let file = File::open(&args[1]).map_err(|_| "cannot open IR file")?;
    let mut bytes = Vec::new();
    file.take((MAX_BYTES + 1) as u64)
        .read_to_end(&mut bytes)
        .map_err(|_| "cannot read IR file")?;
    verify(&bytes)
}

fn main() {
    match run() {
        Ok(steps) => println!("{{\"status\":\"verified\",\"ir_version\":1,\"steps\":{steps}}}"),
        // Error strings are static constants without quotes, so this is valid JSON.
        Err(message) => {
            println!("{{\"status\":\"error\",\"diagnostic\":{{\"code\":\"E_IR\",\"message\":\"{message}\",\"line\":0,\"column\":0}}}}");
            process::exit(1);
        }
    }
}
