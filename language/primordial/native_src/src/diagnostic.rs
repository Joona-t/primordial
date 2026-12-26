// SPDX-License-Identifier: AGPL-3.0-or-later
use crate::ir::Span;
use serde_json::{json, Value};
#[derive(Clone, Debug)]
pub struct Diagnostic {
    pub code: String,
    pub message: String,
    pub line: usize,
    pub column: usize,
    pub offset: usize,
    pub module: Option<String>,
}
impl Diagnostic {
    pub fn new(code: &str, message: impl Into<String>) -> Self {
        Self {
            code: code.into(),
            message: message.into(),
            line: 0,
            column: 0,
            offset: 0,
            module: None,
        }
    }
    pub fn at(mut self, s: &Span) -> Self {
        self.line = s.line;
        self.column = s.column;
        self.offset = s.offset;
        self.module = Some(s.module.to_string());
        self
    }
    pub fn json_with_ir(&self, ir: &str) -> Value {
        let mut result = self.json();
        let module = match &self.module {
            Some(module) => module,
            None => return result,
        };
        let raw = match crate::codec::parse_strict(ir.as_bytes()) {
            Ok(raw) => raw,
            Err(_) => return result,
        };
        let program: crate::ir::Program = match serde_json::from_value(raw) {
            Ok(program) => program,
            Err(_) => return result,
        };
        let source = match program.modules.iter().find(|m| &m.name == module) {
            Some(m) => &m.source,
            None => return result,
        };
        let chars = source.chars().collect::<Vec<_>>();
        let start = self.offset.min(chars.len());
        let mut end = start;
        if let Some(first) = chars.get(start) {
            end += 1;
            if first.is_ascii_alphabetic() || *first == '_' {
                while end < chars.len() && (chars[end].is_ascii_alphanumeric() || chars[end] == '_')
                {
                    end += 1;
                }
            } else if first.is_ascii_digit() {
                while end < chars.len() && chars[end].is_ascii_digit() {
                    end += 1;
                }
            } else if *first == '"' {
                let mut escape = false;
                while end < chars.len() {
                    let c = chars[end];
                    end += 1;
                    if escape {
                        escape = false;
                    } else if c == '\\' {
                        escape = true;
                    } else if c == '"' {
                        break;
                    }
                }
            } else if end < chars.len()
                && ["->", "=>", "::", "..", "==", "!=", "<=", ">=", "&&", "||"]
                    .contains(&chars[start..end + 1].iter().collect::<String>().as_str())
            {
                end += 1;
            }
        }
        let position = |offset: usize| {
            let prefix = &chars[..offset];
            json!({"line":1+prefix.iter().filter(|c|**c=='\n').count(),"column":offset-prefix.iter().rposition(|c|*c=='\n').map(|i|i+1).unwrap_or(0)+1,"offset":offset})
        };
        result["source"] = json!(format!(
            "primordial-source://{}/{}.prm",
            program.closure_hash,
            module.replace('.', "/")
        ));
        result["span"] = json!({"start":position(start),"end":position(end)});
        result
    }
    pub fn json(&self) -> Value {
        json!({"schema":"primordial-diagnostic-1","code":self.code,"message":self.message,"severity":"error","line":self.line,"column":self.column,"module":self.module,"source":null,"span":null})
    }
}
/// Control flow out of generated code. The diagnostic is boxed so `NResult<Val>` is a
/// small value (the `Ok` case is what every expression returns; a `Diagnostic` is six words
/// of strings and positions that only the failing path ever builds).
#[derive(Clone, Debug)]
pub enum Control {
    Error(Box<Diagnostic>),
    Pause,
}
pub type NResult<T> = Result<T, Control>;
impl From<Diagnostic> for Control {
    fn from(d: Diagnostic) -> Self {
        Self::Error(Box::new(d))
    }
}
impl std::fmt::Display for Control {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Error(d) => write!(f, "{}: {}", d.code, d.message),
            Self::Pause => write!(f, "paused"),
        }
    }
}
impl std::error::Error for Control {}
pub fn fail<T>(code: &str, message: impl Into<String>) -> NResult<T> {
    Err(Diagnostic::new(code, message).into())
}
pub fn fail_at<T>(code: &str, message: impl Into<String>, span: &Span) -> NResult<T> {
    Err(Diagnostic::new(code, message).at(span).into())
}
