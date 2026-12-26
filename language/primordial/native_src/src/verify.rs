// SPDX-License-Identifier: AGPL-3.0-or-later
//! Independent nominal, lexical, effect and exhaustiveness checking for IR1.
use crate::{
    codec,
    diagnostic::{fail, fail_at, Diagnostic, NResult},
    ir::*,
    types::Type,
};
use serde::de::DeserializeOwned;
use serde_json::{json, Value};
use std::collections::{BTreeMap, BTreeSet, HashMap, HashSet};

#[derive(Clone, Debug)]
pub struct Constructor {
    pub union_type: String,
    pub payload: Vec<Type>,
    pub type_params: Vec<String>,
}
#[derive(Clone, Debug)]
pub struct VerifiedProgram {
    pub ir: Program,
    pub functions: BTreeMap<String, Declaration>,
    pub types: BTreeMap<String, Declaration>,
    pub constructors: BTreeMap<String, Constructor>,
    pub intrinsics: BTreeMap<String, Extern>,
}
fn ty(s: &str) -> Type {
    Type::parse(s).expect("static type")
}
const KEYWORDS: &[&str] = &[
    "module", "import", "record", "union", "fn", "task", "effects", "let", "return", "if", "else",
    "match", "spawn", "true", "false", "unit",
];
fn ident(s: &str) -> bool {
    if KEYWORDS.contains(&s) {
        return false;
    }
    let mut cs = s.bytes();
    matches!(cs.next(),Some(c) if c.is_ascii_alphabetic()||c==b'_')
        && cs.all(|c| c.is_ascii_alphanumeric() || c == b'_')
}
fn logical(s: &str) -> bool {
    !s.is_empty() && s.split('.').all(ident)
}
fn distinct(xs: &[String]) -> bool {
    xs.iter().collect::<BTreeSet<_>>().len() == xs.len()
}
fn bad(message: impl Into<String>) -> crate::diagnostic::Control {
    Diagnostic::new("E_IR_TYPE", message).into()
}
pub fn data<T: DeserializeOwned>(value: &Value) -> NResult<T> {
    serde_json::from_value(value.clone())
        .map_err(|e| Diagnostic::new("E_IR_SCHEMA", e.to_string()).into())
}
pub fn builtin_intrinsics() -> BTreeMap<String, Extern> {
    let specs = [
        (
            "remember",
            vec!["Text"],
            "Artifact<Text>",
            vec!["store.write"],
        ),
        (
            "artifact_text",
            vec!["Artifact<Text>"],
            "Text",
            vec!["store.read"],
        ),
        (
            "derive",
            vec!["Artifact<Text>"],
            "Artifact<Text>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_try",
            vec!["Artifact<Text>"],
            "Outcome<Artifact<Text>>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_on",
            vec!["Text", "Artifact<Text>"],
            "Artifact<Text>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_try_on",
            vec!["Text", "Artifact<Text>"],
            "Outcome<Artifact<Text>>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "compact",
            vec!["Artifact<Text>"],
            "Recovery<Text>",
            vec!["store.read"],
        ),
        (
            "compact_summary",
            vec!["Artifact<Text>", "I64"],
            "Artifact<Text>",
            vec!["store.read", "store.write"],
        ),
        (
            "recover",
            vec!["Recovery<Text>"],
            "Outcome<Artifact<Text>>",
            vec!["store.read"],
        ),
        (
            "recovery_state",
            vec!["Recovery<Text>"],
            "State",
            vec!["store.read"],
        ),
        (
            "publish",
            vec!["Artifact<Text>"],
            "Receipt",
            vec!["store.read", "outbox.write"],
        ),
        ("checkpoint", vec![], "Unit", vec![]),
        (
            "read_text",
            vec!["Text"],
            "Outcome<Text>",
            vec!["file.read"],
        ),
        (
            "state_get",
            vec!["Text"],
            "Outcome<Text>",
            vec!["state.read"],
        ),
        (
            "state_observe",
            vec!["Text"],
            "State",
            vec!["state.read"],
        ),
        ("state_version", vec!["Text"], "I64", vec!["state.read"]),
        (
            "state_put",
            vec!["Text", "Text", "I64"],
            "I64",
            vec!["state.write"],
        ),
        (
            "spawn_derive",
            vec!["Artifact<Text>"],
            "Child<Artifact<Text>>",
            vec!["store.read", "store.write", "model.call", "task.spawn"],
        ),
        (
            "await_derive",
            vec!["Child<Artifact<Text>>"],
            "Outcome<Artifact<Text>>",
            vec!["task.join"],
        ),
        (
            "cancel_child",
            vec!["Child<Artifact<Text>>"],
            "Unit",
            vec!["task.cancel"],
        ),
        ("mailbox_version", vec!["Text"], "I64", vec!["mailbox.read"]),
        (
            "mailbox_send",
            vec!["Text", "Text", "Artifact<Text>", "I64"],
            "I64",
            vec!["mailbox.send", "store.read"],
        ),
        (
            "mailbox_receive",
            vec!["Text", "I64"],
            "Outcome<Artifact<Text>>",
            vec!["mailbox.receive", "store.read"],
        ),
        ("board_seq", vec!["Text"], "I64", vec!["board.read"]),
        ("board_observe", vec!["Text"], "State", vec!["board.read"]),
        (
            "derive_i64",
            vec!["Artifact<Text>"],
            "Outcome<I64>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_bool",
            vec!["Artifact<Text>"],
            "Outcome<Bool>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_choice",
            vec!["Artifact<Text>", "List<Text>"],
            "Outcome<Text>",
            vec!["store.read", "store.write", "model.call"],
        ),
        ("text_len", vec!["Text"], "I64", vec![]),
        ("text_concat", vec!["Text", "Text"], "Text", vec![]),
        ("text_contains", vec!["Text", "Text"], "Bool", vec![]),
        ("text_split", vec!["Text", "Text"], "List<Text>", vec![]),
        ("text_join", vec!["List<Text>", "Text"], "Text", vec![]),
        ("i64_text", vec!["I64"], "Text", vec![]),
        ("parse_i64", vec!["Text"], "Outcome<I64>", vec![]),
        ("list_range", vec!["I64", "I64"], "List<I64>", vec![]),
        ("state_join", vec!["State", "State"], "State", vec![]),
        ("state_join_all", vec!["List<State>"], "State", vec![]),
        ("state_merge", vec!["State", "State"], "State", vec![]),
        ("state_merge_all", vec!["List<State>"], "State", vec![]),
        ("state_available", vec!["State"], "Bool", vec![]),
    ];
    let mut result = BTreeMap::new();
    for (name, params, ret, effects) in specs {
        result.insert(
            name.into(),
            Extern {
                name: name.into(),
                params: params.into_iter().map(ty).collect(),
                result: ty(ret),
                type_params: vec![],
                effects: effects.into_iter().map(String::from).collect(),
            },
        );
    }
    for (name, params, ret) in [
        ("list_len", vec!["List<T>"], "I64"),
        ("list_push", vec!["List<T>", "T"], "List<T>"),
        ("list_concat", vec!["List<T>", "List<T>"], "List<T>"),
        ("list_get", vec!["List<T>", "I64"], "Outcome<T>"),
    ] {
        result.insert(
            name.into(),
            Extern {
                name: name.into(),
                params: params.into_iter().map(ty).collect(),
                result: ty(ret),
                type_params: vec!["T".into()],
                effects: vec![],
            },
        );
    }
    for (name, params, ret, effects) in [
        (
            "derive_typed",
            vec!["Artifact<Text>"],
            "Outcome<T>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "derive_typed_on",
            vec!["Text", "Artifact<Text>"],
            "Outcome<T>",
            vec!["store.read", "store.write", "model.call"],
        ),
        (
            "board_post",
            vec!["Text", "Text", "Text", "T"],
            "I64",
            vec!["board.write"],
        ),
        (
            "board_read",
            vec!["Text", "I64", "I64"],
            "List<BoardEntry<T>>",
            vec!["board.read"],
        ),
        (
            "board_wait",
            vec!["Text", "I64", "I64"],
            "Outcome<List<BoardEntry<T>>>",
            vec!["board.read"],
        ),
        ("await_child", vec!["Child<T>"], "Outcome<T>", vec!["task.join"]),
        (
            "await_all",
            vec!["List<Child<T>>"],
            "List<Outcome<T>>",
            vec!["task.join"],
        ),
        (
            "await_any",
            vec!["List<Child<T>>"],
            "Outcome<ReadyChild<T>>",
            vec!["task.join"],
        ),
        ("cancel_task", vec!["Child<T>"], "Unit", vec!["task.cancel"]),
        (
            "cancel_all",
            vec!["List<Child<T>>"],
            "Unit",
            vec!["task.cancel"],
        ),
    ] {
        result.insert(
            name.into(),
            Extern {
                name: name.into(),
                params: params.into_iter().map(ty).collect(),
                result: ty(ret),
                type_params: vec!["T".into()],
                effects: effects.into_iter().map(String::from).collect(),
            },
        );
    }
    result
}
pub fn builtin_types() -> BTreeMap<String, Declaration> {
    let mut result = BTreeMap::new();
    for (name, tps, members) in [
        (
            "Outcome",
            vec!["T"],
            vec![("Ok", vec!["T"]), ("Err", vec!["Text"])],
        ),
        (
            "Knowledge",
            vec![],
            vec![("Known", vec![]), ("Unknown", vec![]), ("Invalid", vec![])],
        ),
        (
            "Storage",
            vec![],
            vec![
                ("Resident", vec![]),
                ("Recoverable", vec![]),
                ("Missing", vec![]),
            ],
        ),
        (
            "Access",
            vec![],
            vec![("Allowed", vec![]), ("Withheld", vec![])],
        ),
    ] {
        result.insert(
            name.into(),
            Declaration {
                module: String::new(),
                kind: "union".into(),
                name: name.into(),
                type_params: tps.into_iter().map(String::from).collect(),
                members: members
                    .into_iter()
                    .map(|(n, ps)| Member {
                        name: n.into(),
                        ty: None,
                        payload: Some(ps.into_iter().map(ty).collect()),
                    })
                    .collect(),
                result: None,
                effects: vec![],
                body: None,
                at: Span {
                    module: "builtin".into(),
                    line: 0,
                    column: 0,
                    offset: 0,
                },
            },
        );
    }
    for (name, tps, members) in [
        (
            "State",
            vec![],
            vec![
                ("knowledge", "Knowledge"),
                ("storage", "Storage"),
                ("access", "Access"),
            ],
        ),
        (
            "BoardEntry",
            vec!["T"],
            vec![
                ("seq", "I64"),
                ("author", "Text"),
                ("kind", "Text"),
                ("payload", "T"),
            ],
        ),
        (
            "ChildScope",
            vec![],
            vec![
                ("profile", "Text"),
                ("max_calls", "I64"),
                ("max_output_bytes", "I64"),
                ("timeout_ms", "I64"),
            ],
        ),
        (
            "ReadyChild",
            vec!["T"],
            vec![("index", "I64"), ("value", "Outcome<T>")],
        ),
    ] {
        result.insert(
            name.into(),
            Declaration {
                module: String::new(),
                kind: "record".into(),
                name: name.into(),
                type_params: tps.into_iter().map(String::from).collect(),
                members: members
                    .into_iter()
                    .map(|(n, t)| Member {
                        name: n.into(),
                        ty: Some(ty(t)),
                        payload: None,
                    })
                    .collect(),
                result: None,
                effects: vec![],
                body: None,
                at: Span {
                    module: "builtin".into(),
                    line: 0,
                    column: 0,
                    offset: 0,
                },
            },
        );
    }
    result
}
struct SourcePositions {
    len: usize,
    lines: Vec<usize>,
}
struct Checker {
    program: VerifiedProgram,
    reserved: BTreeSet<String>,
    effects: BTreeSet<String>,
    sources: BTreeMap<String, SourcePositions>,
    nodes: usize,
    current_q: String,
    no_opaque_params: BTreeMap<String, BTreeSet<String>>,
    no_child_params: BTreeMap<String, BTreeSet<String>>,
    call_insts: Vec<(String, String, Vec<Type>, Span)>,
}
impl Checker {
    fn span(&self, at: &Span, module: &str) -> NResult<()> {
        let source = self
            .sources
            .get(module)
            .ok_or_else(|| bad("Unknown source module"))?;
        if at.module != module || at.offset > source.len {
            return fail("E_IR_SPAN", "Invalid source module/offset");
        }
        let line = source.lines.partition_point(|offset| *offset <= at.offset);
        let col = at.offset - source.lines[line - 1] + 1;
        if at.line != line || at.column != col {
            return fail("E_IR_SPAN", "Source line/column differs from scalar offset");
        }
        Ok(())
    }
    fn binding(&self, name: &str, at: &Span) -> NResult<()> {
        if !ident(name) || self.reserved.contains(name) || KEYWORDS.contains(&name) {
            return fail_at("E_IR_SCOPE", "Invalid/reserved binder", at);
        }
        Ok(())
    }
    fn visible(&self, name: &str, module: &str) -> bool {
        if let Some((owner, _)) = name.split_once("::") {
            owner == module
                || self
                    .program
                    .ir
                    .modules
                    .iter()
                    .find(|m| m.name == module)
                    .is_some_and(|m| m.imports.iter().any(|x| x == owner))
        } else {
            true
        }
    }
    fn qname<T>(&self, name: &str, module: &str, table: &BTreeMap<String, T>) -> Option<String> {
        if table.contains_key(name) && self.visible(name, module) {
            Some(name.into())
        } else {
            let q = format!("{module}::{name}");
            table.contains_key(&q).then_some(q)
        }
    }
    fn type_(&self, t: &Type, module: &str, vars: &[String], depth: usize) -> NResult<Type> {
        if depth > 128 {
            return fail("E_IR_LIMIT", "Type nesting exceeds128");
        }
        if vars.contains(&t.name) {
            if !t.args.is_empty() {
                return Err(bad("Type parameter has arguments"));
            }
            return Ok(t.clone());
        }
        let primitive = match t.name.as_str() {
            "I64" | "Bool" | "Text" | "Unit" | "Receipt" => Some(0),
            "List" | "Artifact" | "Recovery" | "Child" => Some(1),
            _ => None,
        };
        let (name, arity) = if let Some(a) = primitive {
            (t.name.clone(), a)
        } else {
            let name = self
                .qname(&t.name, module, &self.program.types)
                .ok_or_else(|| bad(format!("Unknown type {t}")))?;
            let arity = self.program.types[&name].type_params.len();
            (name, arity)
        };
        if arity != t.args.len() {
            return Err(bad("Type arity mismatch"));
        }
        let args: Vec<Type> = t
            .args
            .iter()
            .map(|x| self.type_(x, module, vars, depth + 1))
            .collect::<NResult<_>>()?;
        if matches!(name.as_str(), "Artifact" | "Recovery")
            && (args.len() != 1 || args[0].name != "Text" || !args[0].args.is_empty())
        {
            return fail("E_IR_TYPE", format!("{name} type argument must be Text"));
        }
        Ok(Type::new(&name, args))
    }
    fn equal(&self, got: &Type, want: &Type, at: &Span) -> NResult<()> {
        if got != want {
            return fail_at("E_IR_TYPE", format!("Expected {want}, received {got}"), at);
        }
        Ok(())
    }
    fn contains_opaque(&self, t: &Type, visiting: &mut BTreeSet<String>) -> bool {
        self.contains_opaque_memo(t, visiting, &mut HashSet::new())
    }
    fn contains_opaque_memo(
        &self,
        t: &Type,
        visiting: &mut BTreeSet<String>,
        seen: &mut HashSet<String>,
    ) -> bool {
        if matches!(t.name.as_str(), "Artifact" | "Recovery" | "Receipt" | "Child") {
            return true;
        }
        if t.name == "List" {
            return t
                .args
                .first()
                .is_some_and(|a| self.contains_opaque_memo(a, visiting, seen));
        }
        if let Some(decl) = self.program.types.get(&t.name) {
            let key = t.name.clone();
            if !visiting.insert(key.clone()) {
                return t
                    .args
                    .iter()
                    .any(|a| self.contains_opaque_memo(a, visiting, seen));
            }
            let inst_key = t.to_string();
            if !seen.insert(inst_key) {
                visiting.remove(&key);
                return false;
            }
            let sub: HashMap<String, Type> = decl
                .type_params
                .iter()
                .cloned()
                .zip(t.args.iter().cloned())
                .collect();
            let hit = if decl.kind == "record" {
                decl.members.iter().any(|m| {
                    m.ty.as_ref().is_some_and(|ft| {
                        self.contains_opaque_memo(&ft.substitute(&sub), visiting, seen)
                    })
                })
            } else {
                decl.members.iter().any(|m| {
                    m.payload.as_ref().is_some_and(|ps| {
                        ps.iter().any(|pt| {
                            self.contains_opaque_memo(&pt.substitute(&sub), visiting, seen)
                        })
                    })
                })
            };
            visiting.remove(&key);
            return hit;
        }
        false
    }
    fn contains_child(&self, t: &Type, visiting: &mut BTreeSet<String>) -> bool {
        self.contains_child_memo(t, visiting, &mut HashSet::new())
    }
    fn contains_child_memo(
        &self,
        t: &Type,
        visiting: &mut BTreeSet<String>,
        seen: &mut HashSet<String>,
    ) -> bool {
        if t.name == "Child" {
            return true;
        }
        if matches!(t.name.as_str(), "List" | "Artifact" | "Recovery") {
            return t
                .args
                .iter()
                .any(|a| self.contains_child_memo(a, visiting, seen));
        }
        if let Some(decl) = self.program.types.get(&t.name) {
            let key = t.name.clone();
            if !visiting.insert(key.clone()) {
                return t
                    .args
                    .iter()
                    .any(|a| self.contains_child_memo(a, visiting, seen));
            }
            let inst_key = t.to_string();
            if !seen.insert(inst_key) {
                visiting.remove(&key);
                return false;
            }
            let sub: HashMap<String, Type> = decl
                .type_params
                .iter()
                .cloned()
                .zip(t.args.iter().cloned())
                .collect();
            let hit = if decl.kind == "record" {
                decl.members.iter().any(|m| {
                    m.ty.as_ref().is_some_and(|ft| {
                        self.contains_child_memo(&ft.substitute(&sub), visiting, seen)
                    })
                })
            } else {
                decl.members.iter().any(|m| {
                    m.payload.as_ref().is_some_and(|ps| {
                        ps.iter().any(|pt| {
                            self.contains_child_memo(&pt.substitute(&sub), visiting, seen)
                        })
                    })
                })
            };
            visiting.remove(&key);
            return hit;
        }
        false
    }
    fn type_vars_in(
        &self,
        t: &Type,
        vars: &[String],
        visiting: &mut BTreeSet<String>,
        out: &mut BTreeSet<String>,
    ) {
        self.type_vars_in_memo(t, vars, visiting, &mut HashSet::new(), out);
    }
    fn type_vars_in_memo(
        &self,
        t: &Type,
        vars: &[String],
        visiting: &mut BTreeSet<String>,
        seen: &mut HashSet<String>,
        out: &mut BTreeSet<String>,
    ) {
        if vars.contains(&t.name) {
            out.insert(t.name.clone());
            return;
        }
        if matches!(
            t.name.as_str(),
            "List" | "Artifact" | "Recovery" | "Receipt" | "Child"
        ) {
            for a in &t.args {
                self.type_vars_in_memo(a, vars, visiting, seen, out);
            }
            return;
        }
        if let Some(decl) = self.program.types.get(&t.name) {
            let key = t.name.clone();
            if !visiting.insert(key.clone()) {
                for a in &t.args {
                    self.type_vars_in_memo(a, vars, visiting, seen, out);
                }
                return;
            }
            let inst_key = t.to_string();
            if !seen.insert(inst_key) {
                visiting.remove(&key);
                return;
            }
            let sub: HashMap<String, Type> = decl
                .type_params
                .iter()
                .cloned()
                .zip(t.args.iter().cloned())
                .collect();
            if decl.kind == "record" {
                for m in &decl.members {
                    if let Some(ft) = m.ty.as_ref() {
                        self.type_vars_in_memo(&ft.substitute(&sub), vars, visiting, seen, out);
                    }
                }
            } else {
                for m in &decl.members {
                    if let Some(ps) = m.payload.as_ref() {
                        for pt in ps {
                            self.type_vars_in_memo(&pt.substitute(&sub), vars, visiting, seen, out);
                        }
                    }
                }
            }
            visiting.remove(&key);
        }
    }
    fn shape(&self, node: &Node, count: usize) -> NResult<()> {
        if node.children.len() != count {
            return fail_at("E_IR_SCHEMA", "Wrong node operand count", &node.at);
        }
        Ok(())
    }
    fn expr(
        &mut self,
        e: &Node,
        env: &HashMap<String, Type>,
        expected: Option<&Type>,
        d: &Declaration,
        depth: usize,
    ) -> NResult<Type> {
        self.nodes += 1;
        if self.nodes > 1_000_000 || depth > 512 {
            return fail("E_IR_LIMIT", "Expression resource bound exceeded");
        }
        self.span(&e.at, &d.module)?;
        let at = &e.at;
        let m = &d.module;
        let vars = &d.type_params;
        let infer =
            |this: &mut Self, child: &Node, env: &HashMap<String, Type>, want: Option<&Type>| {
                this.expr(child, env, want, d, depth + 1)
            };
        let result = match e.kind.as_str() {
            "literal" => {
                self.shape(e, 0)?;
                match &e.data {
                    Value::Null => ty("Unit"),
                    Value::Bool(_) => ty("Bool"),
                    Value::Number(n) if n.as_i64().is_some() => ty("I64"),
                    Value::String(s) if s.len() <= 1048576 => ty("Text"),
                    _ => return fail_at("E_IR_VALUE", "Invalid literal", at),
                }
            }
            "name" => {
                self.shape(e, 0)?;
                let n: String = data(&e.data)?;
                env.get(&n).cloned().ok_or_else(|| bad("Unbound name"))?
            }
            "block" => {
                let bindings: Vec<Binding> = data(&e.data)?;
                self.shape(e, bindings.len() + 1)?;
                let mut scope = env.clone();
                let mut seen = BTreeSet::new();
                for (b, x) in bindings.iter().zip(&e.children) {
                    self.span(&b.at, m)?;
                    self.binding(&b.name, &b.at)?;
                    if !seen.insert(b.name.clone()) {
                        return fail_at("E_IR_SCOPE", "Duplicate local binder", &b.at);
                    }
                    let ann = b
                        .annotation
                        .as_ref()
                        .map(|t| self.type_(t, m, vars, 0))
                        .transpose()?;
                    let actual = infer(self, x, &scope, ann.as_ref())?;
                    if let Some(t) = ann {
                        self.equal(&actual, &t, &b.at)?;
                    }
                    scope.insert(b.name.clone(), actual);
                }
                infer(self, e.children.last().unwrap(), &scope, expected)?
            }
            "list" => {
                if !e.data.is_null() {
                    return fail("E_IR_SCHEMA", "List data must be null");
                }
                let mut item = expected
                    .filter(|x| x.name == "List")
                    .map(|x| x.args[0].clone());
                for child in &e.children {
                    let actual = infer(self, child, env, item.as_ref())?;
                    if let Some(t) = &item {
                        self.equal(&actual, t, &child.at)?;
                    } else {
                        item = Some(actual);
                    }
                }
                Type::new(
                    "List",
                    vec![item.ok_or_else(|| bad("Empty list needs context"))?],
                )
            }
            "call" => {
                let c: Call = data(&e.data)?;
                let tas = c
                    .type_args
                    .iter()
                    .map(|x| self.type_(x, m, vars, 0))
                    .collect::<NResult<Vec<_>>>()?;
                let (kind, name, params, ret, tps, effects) =
                    if let Some(i) = self.program.intrinsics.get(&c.name) {
                        (
                            "intrinsic".to_string(),
                            c.name.clone(),
                            i.params.clone(),
                            i.result.clone(),
                            i.type_params.clone(),
                            i.effects.clone(),
                        )
                    } else if let Some(q) = self.qname(&c.name, m, &self.program.functions) {
                        let f = &self.program.functions[&q];
                        (
                            "function".into(),
                            q,
                            f.members.iter().map(|x| x.ty.clone().unwrap()).collect(),
                            f.result.clone().unwrap(),
                            f.type_params.clone(),
                            f.effects.clone(),
                        )
                    } else if let Some(q) = self.qname(&c.name, m, &self.program.constructors) {
                        let ctor = &self.program.constructors[&q];
                        (
                            "constructor".into(),
                            q,
                            ctor.payload.clone(),
                            Type::new(
                                &ctor.union_type,
                                ctor.type_params.iter().map(|x| Type::simple(x)).collect(),
                            ),
                            ctor.type_params.clone(),
                            vec![],
                        )
                    } else {
                        return fail_at("E_IR_CALL", "Unknown function or constructor", at);
                    };
                if c.resolved != (kind, name) {
                    return fail_at("E_IR_CALL", "Forged call resolution", at);
                }
                if tas.len() != tps.len() || e.children.len() != params.len() {
                    return fail_at("E_IR_CALL", "Call type/operand arity mismatch", at);
                }
                if c.resolved == ("intrinsic".into(), "derive_typed".into())
                    || c.resolved == ("intrinsic".into(), "derive_typed_on".into())
                {
                    if self.contains_opaque(&tas[0], &mut BTreeSet::new()) {
                        return fail_at("E_IR_TYPE", "Model result type cannot contain opaque handles", at);
                    }
                    let mut tvs = BTreeSet::new();
                    self.type_vars_in(&tas[0], vars, &mut BTreeSet::new(), &mut tvs);
                    self.no_opaque_params
                        .entry(self.current_q.clone())
                        .or_default()
                        .extend(tvs);
                }
                if c.resolved.0 == "intrinsic"
                    && matches!(
                        c.resolved.1.as_str(),
                        "board_post" | "board_read" | "board_wait" | "await_child" | "await_all" | "await_any" | "cancel_task" | "cancel_all"
                    )
                {
                    if self.contains_child(&tas[0], &mut BTreeSet::new()) {
                        return fail_at("E_IR_TYPE", "Child handles cannot cross board/child boundaries", at);
                    }
                    let mut tvs = BTreeSet::new();
                    self.type_vars_in(&tas[0], vars, &mut BTreeSet::new(), &mut tvs);
                    self.no_child_params
                        .entry(self.current_q.clone())
                        .or_default()
                        .extend(tvs);
                }
                if c.resolved.0 == "function" && !tas.is_empty() {
                    self.call_insts.push((
                        self.current_q.clone(),
                        c.resolved.1.clone(),
                        tas.clone(),
                        at.clone(),
                    ));
                }
                let sub = tps.into_iter().zip(tas).collect();
                for (child, want) in e.children.iter().zip(params) {
                    let want = want.substitute(&sub);
                    let actual = infer(self, child, env, Some(&want))?;
                    self.equal(&actual, &want, &child.at)?;
                }
                if effects.iter().any(|x| !d.effects.contains(x)) {
                    return fail_at("E_IR_EFFECT", "Call effects not declared", at);
                }
                ret.substitute(&sub)
            }
            "spawn" => {
                let sp: Spawn = data(&e.data)?;
                let tas = sp
                    .type_args
                    .iter()
                    .map(|x| self.type_(x, m, vars, 0))
                    .collect::<NResult<Vec<_>>>()?;
                let q = self
                    .qname(&sp.name, m, &self.program.functions)
                    .ok_or_else(|| Diagnostic::new("E_IR_CALL", "Unknown function or task for spawn").at(at))?;
                if sp.callee != q {
                    return fail_at("E_IR_CALL", "Forged spawn resolution", at);
                }
                let fun = self.program.functions[&q].clone();
                let arg_start = usize::from(sp.has_scope);
                if tas.len() != fun.type_params.len()
                    || e.children.len() != fun.members.len() + arg_start
                {
                    return fail_at("E_IR_CALL", "Spawn type/operand arity mismatch", at);
                }
                let tas_orig = tas.clone();
                let sub: HashMap<String, Type> = fun.type_params.into_iter().zip(tas).collect();
                let params: Vec<Type> = fun
                    .members
                    .iter()
                    .map(|x| x.ty.as_ref().unwrap().substitute(&sub))
                    .collect();
                let ret = fun.result.unwrap().substitute(&sub);
                if params.iter().any(|p| self.contains_child(p, &mut BTreeSet::new()))
                    || self.contains_child(&ret, &mut BTreeSet::new())
                {
                    return fail_at("E_IR_TYPE", "Child handles cannot cross task spawn boundaries", at);
                }
                let mut tvs = BTreeSet::new();
                for p in &params {
                    self.type_vars_in(p, vars, &mut BTreeSet::new(), &mut tvs);
                }
                self.type_vars_in(&ret, vars, &mut BTreeSet::new(), &mut tvs);
                self.no_child_params
                    .entry(self.current_q.clone())
                    .or_default()
                    .extend(tvs);
                if !tas_orig.is_empty() {
                    self.call_insts
                        .push((self.current_q.clone(), q.clone(), tas_orig, at.clone()));
                }
                if sp.has_scope {
                    let actual = infer(self, &e.children[0], env, Some(&ty("ChildScope")))?;
                    self.equal(&actual, &ty("ChildScope"), &e.children[0].at)?;
                }
                for (child, want) in e.children[arg_start..].iter().zip(&params) {
                    let actual = infer(self, child, env, Some(want))?;
                    self.equal(&actual, want, &child.at)?;
                }
                if !d.effects.iter().any(|e| e == "task.spawn")
                    || fun.effects.iter().any(|x| !d.effects.contains(x))
                {
                    return fail_at("E_IR_EFFECT", "Spawn effects not declared", at);
                }
                Type::new("Child", vec![ret])
            }
            "record" => {
                let r: Record = data(&e.data)?;
                let rt = self.type_(&Type::new(&r.name, r.type_args), m, vars, 0)?;
                let decl = self
                    .program
                    .types
                    .get(&rt.name)
                    .ok_or_else(|| bad("Unknown record"))?
                    .clone();
                if decl.kind != "record"
                    || !distinct(&r.fields)
                    || r.fields.len() != decl.members.len()
                    || r.fields.len() != e.children.len()
                {
                    return fail_at("E_IR_FIELDS", "Record fields differ", at);
                }
                let sub = decl
                    .type_params
                    .iter()
                    .cloned()
                    .zip(rt.args.iter().cloned())
                    .collect();
                for (field, child) in r.fields.iter().zip(&e.children) {
                    let member = decl
                        .members
                        .iter()
                        .find(|x| &x.name == field)
                        .ok_or_else(|| bad("Unknown field"))?;
                    let want = member.ty.as_ref().unwrap().substitute(&sub);
                    let actual = infer(self, child, env, Some(&want))?;
                    self.equal(&actual, &want, &child.at)?;
                }
                rt
            }
            "field" => {
                self.shape(e, 1)?;
                let field: String = data(&e.data)?;
                let base = infer(self, &e.children[0], env, None)?;
                let decl = self
                    .program
                    .types
                    .get(&base.name)
                    .ok_or_else(|| bad("Field requires record"))?;
                if decl.kind != "record" {
                    return Err(bad("Field requires record"));
                }
                let sub = decl.type_params.iter().cloned().zip(base.args).collect();
                decl.members
                    .iter()
                    .find(|x| x.name == field)
                    .and_then(|x| x.ty.as_ref())
                    .ok_or_else(|| bad("Unknown field"))?
                    .substitute(&sub)
            }
            "index" => {
                self.shape(e, 2)?;
                if !e.data.is_null() {
                    return fail("E_IR_SCHEMA", "Index data must be null");
                }
                let base = infer(self, &e.children[0], env, None)?;
                let index = infer(self, &e.children[1], env, None)?;
                self.equal(&index, &ty("I64"), at)?;
                if base.name != "List" {
                    return Err(bad("Index requires list"));
                }
                base.args[0].clone()
            }
            "unary" => {
                self.shape(e, 1)?;
                let op: String = data(&e.data)?;
                let want = match op.as_str() {
                    "!" => ty("Bool"),
                    "-" => ty("I64"),
                    _ => return fail("E_IR_OPCODE", "Unknown unary operator"),
                };
                let actual = infer(self, &e.children[0], env, None)?;
                self.equal(&actual, &want, at)?;
                want
            }
            "binary" => {
                self.shape(e, 2)?;
                let op: String = data(&e.data)?;
                let a = infer(self, &e.children[0], env, None)?;
                let b = infer(self, &e.children[1], env, None)?;
                self.equal(&a, &b, at)?;
                match op.as_str() {
                    "&&" | "||" => {
                        self.equal(&a, &ty("Bool"), at)?;
                        ty("Bool")
                    }
                    "+" | "-" | "*" | "/" | "%" => {
                        self.equal(&a, &ty("I64"), at)?;
                        ty("I64")
                    }
                    "==" | "!=" | "<" | "<=" | ">" | ">=" => {
                        if !["I64", "Bool", "Text"].contains(&a.name.as_str())
                            || (a.name == "Bool" && op != "==" && op != "!=")
                        {
                            return Err(bad("Invalid scalar comparison"));
                        }
                        ty("Bool")
                    }
                    _ => return fail("E_IR_OPCODE", "Unknown binary operator"),
                }
            }
            "if" => {
                self.shape(e, 3)?;
                if !e.data.is_null() {
                    return fail("E_IR_SCHEMA", "If data must be null");
                }
                let cond = infer(self, &e.children[0], env, None)?;
                self.equal(&cond, &ty("Bool"), at)?;
                let yes = infer(self, &e.children[1], env, expected)?;
                let no = infer(self, &e.children[2], env, Some(&yes))?;
                self.equal(&no, &yes, at)?;
                yes
            }
            "match" => {
                let patterns: Vec<Pattern> = data(&e.data)?;
                self.shape(e, patterns.len() + 1)?;
                let val = infer(self, &e.children[0], env, None)?;
                let (kind, cases) = if val.name == "List" {
                    (
                        "list",
                        BTreeMap::from([
                            ("nil".into(), vec![]),
                            ("cons".into(), vec![val.args[0].clone(), val.clone()]),
                        ]),
                    )
                } else if val.name == "Bool" {
                    (
                        "bool",
                        BTreeMap::from([("true".into(), vec![]), ("false".into(), vec![])]),
                    )
                } else {
                    let decl = self
                        .program
                        .types
                        .get(&val.name)
                        .ok_or_else(|| bad("Match requires union"))?;
                    if decl.kind != "union" {
                        return Err(bad("Match requires union"));
                    }
                    let sub = decl
                        .type_params
                        .iter()
                        .cloned()
                        .zip(val.args.clone())
                        .collect();
                    (
                        "constructor",
                        decl.members
                            .iter()
                            .map(|p| {
                                (
                                    p.name.clone(),
                                    p.payload
                                        .as_ref()
                                        .unwrap()
                                        .iter()
                                        .map(|x| x.substitute(&sub))
                                        .collect(),
                                )
                            })
                            .collect(),
                    )
                };
                let mut seen = BTreeSet::new();
                let mut result = None;
                for (pat, body) in patterns.iter().zip(e.children.iter().skip(1)) {
                    self.span(&pat.at, m)?;
                    let short = pat.name.rsplit("::").next().unwrap();
                    if let Some((owner, _)) = pat.name.split_once("::") {
                        if kind != "constructor"
                            || self.program.types.get(&val.name).map(|x| x.module.as_str())
                                != Some(owner)
                        {
                            return Err(bad("Pattern belongs to wrong module"));
                        }
                    }
                    if pat.kind != kind
                        || !seen.insert(short.to_string())
                        || !distinct(&pat.bindings)
                    {
                        return fail_at("E_IR_MATCH", "Invalid/duplicate pattern", &pat.at);
                    }
                    let params = cases.get(short).ok_or_else(|| bad("Unknown match case"))?;
                    if pat.bindings.len() != params.len() {
                        return Err(bad("Pattern payload arity"));
                    }
                    let mut scope = env.clone();
                    for (n, t) in pat.bindings.iter().zip(params) {
                        self.binding(n, &pat.at)?;
                        scope.insert(n.clone(), t.clone());
                    }
                    let actual = infer(self, body, &scope, result.as_ref().or(expected))?;
                    if let Some(want) = &result {
                        self.equal(&actual, want, &body.at)?;
                    } else {
                        result = Some(actual);
                    }
                }
                if seen != cases.keys().cloned().collect() {
                    return fail_at("E_IR_EXHAUSTIVE", "Match is not exhaustive", at);
                }
                result.ok_or_else(|| bad("No match cases"))?
            }
            _ => return fail_at("E_IR_OPCODE", "Unknown node kind", at),
        };
        let claim = self.type_(&e.ty, m, vars, 0)?;
        self.equal(&result, &claim, at)?;
        Ok(result)
    }
}
fn abi_type(t: &Type, depth: usize) -> bool {
    depth <= 64
        && match t.name.as_str() {
            "Text" | "I64" | "Bool" | "Unit" => t.args.is_empty(),
            "List" | "Outcome" => t.args.len() == 1 && abi_type(&t.args[0], depth + 1),
            _ => false,
        }
}
pub fn verify(ir: Program) -> NResult<VerifiedProgram> {
    if ir.format != FORMAT || ir.semantics != SEMANTICS {
        return fail(
            "E_IR_VERSION",
            "Unknown general executable representation version",
        );
    }
    if ir.modules.is_empty() || ir.modules.len() > 128 {
        return fail("E_IR_LIMIT", "Invalid module count");
    }
    let mut modules = BTreeMap::new();
    let mut sources = BTreeMap::new();
    let mut bytes = 0;
    for module in &ir.modules {
        bytes += module.source.len();
        if !logical(&module.name)
            || !distinct(&module.imports)
            || module.imports.iter().any(|n| !logical(n))
            || modules
                .insert(module.name.clone(), module.clone())
                .is_some()
        {
            return fail("E_IR_MODULE", "Invalid/duplicate module identity/imports");
        }
        if module.source.len() > 1048576 || bytes > 8 * 1048576 {
            return fail("E_IR_LIMIT", "Module closure size exceeded");
        }
        let mut lines = vec![0];
        let mut len = 0;
        for c in module.source.chars() {
            len += 1;
            if c == '\n' {
                lines.push(len);
            }
        }
        sources.insert(module.name.clone(), SourcePositions { len, lines });
    }
    fn visit(
        name: &str,
        modules: &BTreeMap<String, SourceModule>,
        seen: &mut BTreeSet<String>,
        active: &mut BTreeSet<String>,
    ) -> NResult<()> {
        if active.contains(name) {
            return fail("E_IR_MODULE", "Cyclic imports");
        }
        if seen.contains(name) {
            return Ok(());
        }
        let module = modules
            .get(name)
            .ok_or_else(|| bad("Missing imported module"))?;
        active.insert(name.into());
        for dep in &module.imports {
            visit(dep, modules, seen, active)?;
        }
        active.remove(name);
        seen.insert(name.into());
        Ok(())
    }
    let mut seen = BTreeSet::new();
    visit(&ir.entry_module, &modules, &mut seen, &mut BTreeSet::new())?;
    if seen.len() != modules.len() {
        return fail("E_IR_MODULE", "Unreachable bundled module");
    }
    let closure = json!(modules
        .iter()
        .map(|(name, module)| json!([name, module.source]))
        .collect::<Vec<_>>());
    if codec::digest(&closure) != ir.closure_hash {
        return fail("E_IR_HASH", "Module closure hash mismatch");
    }
    let types = builtin_types();
    let mut intrinsics = builtin_intrinsics();
    let allowed_effects: BTreeSet<String> = [
        "store.read",
        "store.write",
        "outbox.write",
        "model.call",
        "file.read",
        "state.read",
        "state.write",
        "task.spawn",
        "task.join",
        "task.cancel",
        "mailbox.send",
        "mailbox.receive",
        "mailbox.read",
        "foreign.call",
        "board.read",
        "board.write",
    ]
    .into_iter()
    .map(String::from)
    .collect();
    if ir.externs.len() > 256 {
        return fail("E_IR_LIMIT", "Too many foreign externs");
    }
    for ext in &ir.externs {
        if !ident(&ext.name)
            || !ext.name.starts_with("foreign_")
            || ext.name.len() <= 8
            || !ext.type_params.is_empty()
            || ext.params.len() > 64
            || !abi_type(&ext.result, 0)
            || ext.params.iter().any(|t| !abi_type(t, 0))
            || !distinct(&ext.effects)
            || !ext.effects.iter().any(|x| x == "foreign.call")
            || ext.effects.iter().any(|e| !allowed_effects.contains(e))
            || intrinsics.contains_key(&ext.name)
        {
            return fail("E_IR_EXTERN", "Invalid foreign signature requirement");
        }
        intrinsics.insert(ext.name.clone(), ext.clone());
    }
    let mut reserved: BTreeSet<String> = [
        "I64", "Bool", "Text", "Unit", "List", "Artifact", "Recovery", "Receipt", "Child",
    ]
    .into_iter()
    .map(String::from)
    .collect();
    reserved.extend(types.keys().cloned());
    reserved.extend(intrinsics.keys().cloned());
    for d in types.values().filter(|d| d.kind == "union") {
        reserved.extend(d.members.iter().map(|m| m.name.clone()));
    }
    let effects = intrinsics
        .values()
        .flat_map(|i| i.effects.iter().cloned())
        .collect();
    let mut checker = Checker {
        program: VerifiedProgram {
            ir,
            functions: BTreeMap::new(),
            types,
            constructors: BTreeMap::new(),
            intrinsics,
        },
        reserved,
        effects,
        sources,
        nodes: 0,
        current_q: String::new(),
        no_opaque_params: BTreeMap::new(),
        no_child_params: BTreeMap::new(),
        call_insts: Vec::new(),
    };
    let declarations = checker.program.ir.declarations.clone();
    let mut names = BTreeSet::new();
    for decl in &declarations {
        checker.span(&decl.at, &decl.module)?;
        checker.binding(&decl.name, &decl.at)?;
        let q = format!("{}::{}", decl.module, decl.name);
        if !names.insert(q.clone()) || !distinct(&decl.type_params) || !distinct(&decl.effects) {
            return fail("E_IR_SCOPE", "Duplicate declaration/parameter/effect");
        }
        for name in &decl.type_params {
            checker.binding(name, &decl.at)?;
        }
        let mut members = BTreeSet::new();
        for member in &decl.members {
            if !ident(&member.name) || !members.insert(member.name.clone()) {
                return fail("E_IR_SCOPE", "Invalid/duplicate member");
            }
            if decl.kind != "record" {
                checker.binding(&member.name, &decl.at)?;
            }
        }
        if decl.effects.iter().any(|e| !checker.effects.contains(e)) {
            return fail("E_IR_EFFECT", "Unknown effect");
        }
        match decl.kind.as_str() {
            "record" | "union" => {
                if !decl.name.as_bytes()[0].is_ascii_uppercase()
                    || decl.result.is_some()
                    || decl.body.is_some()
                    || !decl.effects.is_empty()
                {
                    return fail("E_IR_SCHEMA", "Invalid type declaration shape");
                }
                if decl.kind == "union" && decl.members.is_empty() {
                    return fail(
                        "E_IR_TYPE",
                        format!("Union {} must declare at least one variant", decl.name),
                    );
                }
                checker.program.types.insert(q, decl.clone());
            }
            "fn" | "task" => {
                if decl.result.is_none()
                    || decl.body.is_none()
                    || (decl.kind == "fn" && !decl.effects.is_empty())
                {
                    return fail("E_IR_SCHEMA", "Invalid function shape");
                }
                checker.program.functions.insert(q, decl.clone());
            }
            _ => return fail("E_IR_OPCODE", "Unknown declaration kind"),
        }
    }
    for decl in &declarations {
        let mut normalized = decl.clone();
        for member in &mut normalized.members {
            if decl.kind == "union" {
                if member.ty.is_some() || member.payload.is_none() {
                    return fail("E_IR_SCHEMA", "Union member shape");
                }
                member.payload = Some(
                    member
                        .payload
                        .as_ref()
                        .unwrap()
                        .iter()
                        .map(|t| checker.type_(t, &decl.module, &decl.type_params, 0))
                        .collect::<NResult<_>>()?,
                );
            } else {
                if member.ty.is_none() || member.payload.is_some() {
                    return fail("E_IR_SCHEMA", "Record/function member shape");
                }
                member.ty = Some(checker.type_(
                    member.ty.as_ref().unwrap(),
                    &decl.module,
                    &decl.type_params,
                    0,
                )?);
            }
        }
        normalized.result = decl
            .result
            .as_ref()
            .map(|t| checker.type_(t, &decl.module, &decl.type_params, 0))
            .transpose()?;
        let q = format!("{}::{}", decl.module, decl.name);
        if decl.kind == "record" || decl.kind == "union" {
            checker.program.types.insert(q, normalized);
        } else {
            checker.program.functions.insert(q, normalized);
        }
    }
    for (q, decl) in &checker.program.types {
        if decl.kind != "union" {
            continue;
        }
        for member in &decl.members {
            let name = if decl.module.is_empty() {
                member.name.clone()
            } else {
                format!("{}::{}", decl.module, member.name)
            };
            if checker.program.functions.contains_key(&name)
                || checker.program.types.contains_key(&name)
                || checker.program.constructors.contains_key(&name)
                || checker.program.intrinsics.contains_key(&member.name)
            {
                return fail("E_IR_SCOPE", "Constructor name conflict");
            }
            checker.program.constructors.insert(
                name,
                Constructor {
                    union_type: q.clone(),
                    payload: member.payload.clone().unwrap(),
                    type_params: decl.type_params.clone(),
                },
            );
        }
    }
    for (q, decl) in checker
        .program
        .functions
        .iter()
        .map(|(k, v)| (k.clone(), v.clone()))
        .collect::<Vec<_>>()
    {
        checker.current_q = q;
        let env = decl
            .members
            .iter()
            .map(|m| (m.name.clone(), m.ty.clone().unwrap()))
            .collect();
        let actual = checker.expr(
            decl.body.as_ref().unwrap(),
            &env,
            decl.result.as_ref(),
            &decl,
            0,
        )?;
        checker.equal(&actual, decl.result.as_ref().unwrap(), &decl.at)?;
    }
    let mut changed = true;
    while changed {
        changed = false;
        let insts = checker.call_insts.clone();
        for (caller_q, callee_q, tas, _at) in insts {
            let caller_vars = checker.program.functions[&caller_q].type_params.clone();
            let callee_tps = checker.program.functions[&callee_q].type_params.clone();
            let callee_no_op = checker
                .no_opaque_params
                .get(&callee_q)
                .cloned()
                .unwrap_or_default();
            let callee_no_ch = checker
                .no_child_params
                .get(&callee_q)
                .cloned()
                .unwrap_or_default();
            for (tp, ta) in callee_tps.iter().zip(tas.iter()) {
                if callee_no_op.contains(tp) {
                    let mut tvs = BTreeSet::new();
                    checker.type_vars_in(ta, &caller_vars, &mut BTreeSet::new(), &mut tvs);
                    let entry = checker.no_opaque_params.entry(caller_q.clone()).or_default();
                    for v in tvs {
                        if entry.insert(v) {
                            changed = true;
                        }
                    }
                }
                if callee_no_ch.contains(tp) {
                    let mut tvs = BTreeSet::new();
                    checker.type_vars_in(ta, &caller_vars, &mut BTreeSet::new(), &mut tvs);
                    let entry = checker.no_child_params.entry(caller_q.clone()).or_default();
                    for v in tvs {
                        if entry.insert(v) {
                            changed = true;
                        }
                    }
                }
            }
        }
    }
    for (_caller_q, callee_q, tas, at) in &checker.call_insts {
        let callee_tps = &checker.program.functions[callee_q].type_params;
        let callee_no_op = checker.no_opaque_params.get(callee_q);
        let callee_no_ch = checker.no_child_params.get(callee_q);
        for (tp, ta) in callee_tps.iter().zip(tas.iter()) {
            if callee_no_op.is_some_and(|s| s.contains(tp))
                && checker.contains_opaque(ta, &mut BTreeSet::new())
            {
                return fail_at("E_IR_TYPE", "Model result type cannot contain opaque handles", at);
            }
            if callee_no_ch.is_some_and(|s| s.contains(tp))
                && checker.contains_child(ta, &mut BTreeSet::new())
            {
                return fail_at("E_IR_TYPE", "Child handles cannot cross task/board boundaries", at);
            }
        }
    }
    Ok(checker.program)
}
