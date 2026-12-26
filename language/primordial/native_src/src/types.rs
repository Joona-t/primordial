// SPDX-License-Identifier: AGPL-3.0-or-later
use serde::{Deserialize, Serialize};
use std::{collections::HashMap, fmt};

#[derive(Clone, Debug, PartialEq, Eq, Hash, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Type {
    pub name: String,
    pub args: Vec<Type>,
}
impl Type {
    pub fn new(name: &str, args: Vec<Type>) -> Self {
        Self {
            name: name.into(),
            args,
        }
    }
    pub fn simple(name: &str) -> Self {
        Self::new(name, vec![])
    }
    pub fn substitute(&self, sub: &HashMap<String, Type>) -> Self {
        if self.args.is_empty() {
            sub.get(&self.name).cloned().unwrap_or_else(|| self.clone())
        } else {
            Self::new(
                &self.name,
                self.args.iter().map(|t| t.substitute(sub)).collect(),
            )
        }
    }
}
impl fmt::Display for Type {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.name)?;
        if !self.args.is_empty() {
            write!(
                f,
                "<{}>",
                self.args
                    .iter()
                    .map(ToString::to_string)
                    .collect::<Vec<_>>()
                    .join(",")
            )?;
        }
        Ok(())
    }
}
impl Type {
    pub fn parse(source: &str) -> Option<Self> {
        fn go(s: &[u8], i: &mut usize, depth: usize) -> Option<Type> {
            if depth > 128 {
                return None;
            }
            let start = *i;
            while *i < s.len() && (s[*i].is_ascii_alphanumeric() || b"_: .".contains(&s[*i])) {
                *i += 1;
            }
            if *i == start {
                return None;
            }
            let name = std::str::from_utf8(&s[start..*i]).ok()?;
            if name.contains(' ') {
                return None;
            }
            let mut args = vec![];
            if s.get(*i) == Some(&b'<') {
                *i += 1;
                loop {
                    args.push(go(s, i, depth + 1)?);
                    match s.get(*i) {
                        Some(b',') => *i += 1,
                        Some(b'>') => {
                            *i += 1;
                            break;
                        }
                        _ => return None,
                    }
                }
            }
            Some(Type::new(name, args))
        }
        let mut index = 0;
        let ty = go(source.as_bytes(), &mut index, 0)?;
        (index == source.len()).then_some(ty)
    }
}
