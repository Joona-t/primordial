// SPDX-License-Identifier: AGPL-3.0-or-later
use crate::types::Type;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::borrow::Cow;

pub const FORMAT: &str = "primordial-ir-1";
pub const SEMANTICS: &str = "primordial-general-1";
pub const MAX_IR: usize = 64 * 1024 * 1024;
/// A source position. `module` is a `Cow` so generated code can place its span table in a
/// plain `static` (a `String` cannot be built in a constant); IR decoding owns the text as
/// before. Equality, hashing and JSON are those of the string.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Span {
    pub module: Cow<'static, str>,
    pub line: usize,
    pub column: usize,
    pub offset: usize,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Node {
    pub kind: String,
    pub at: Span,
    #[serde(rename = "type")]
    pub ty: Type,
    pub data: Value,
    pub children: Vec<Node>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Member {
    pub name: String,
    #[serde(rename = "type")]
    #[serde(deserialize_with = "required_option")]
    pub ty: Option<Type>,
    #[serde(deserialize_with = "required_option")]
    pub payload: Option<Vec<Type>>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Declaration {
    pub module: String,
    pub kind: String,
    pub name: String,
    pub type_params: Vec<String>,
    pub members: Vec<Member>,
    #[serde(deserialize_with = "required_option")]
    pub result: Option<Type>,
    pub effects: Vec<String>,
    #[serde(deserialize_with = "required_option")]
    pub body: Option<Node>,
    pub at: Span,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct SourceModule {
    pub name: String,
    pub imports: Vec<String>,
    pub source: String,
}
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(deny_unknown_fields)]
pub struct Extern {
    pub name: String,
    pub params: Vec<Type>,
    pub result: Type,
    pub type_params: Vec<String>,
    pub effects: Vec<String>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Program {
    pub format: String,
    pub semantics: String,
    pub entry_module: String,
    pub closure_hash: String,
    pub modules: Vec<SourceModule>,
    pub declarations: Vec<Declaration>,
    pub externs: Vec<Extern>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Binding {
    pub name: String,
    #[serde(deserialize_with = "required_option")]
    pub annotation: Option<Type>,
    pub at: Span,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Call {
    pub name: String,
    pub type_args: Vec<Type>,
    pub resolved: (String, String),
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Spawn {
    pub name: String,
    pub callee: String,
    pub type_args: Vec<Type>,
    pub has_scope: bool,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Record {
    pub name: String,
    pub type_args: Vec<Type>,
    pub fields: Vec<String>,
}
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Pattern {
    pub kind: String,
    pub name: String,
    pub bindings: Vec<String>,
    pub at: Span,
}

fn required_option<'de, D, T>(deserializer: D) -> Result<Option<T>, D::Error>
where
    D: serde::Deserializer<'de>,
    T: Deserialize<'de>,
{
    Option::<T>::deserialize(deserializer)
}
