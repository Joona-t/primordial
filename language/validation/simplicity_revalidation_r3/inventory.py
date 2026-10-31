# Surface inventory for the VAL-X-SIMPLICITY revalidation round 3 (2026-10-31): measured from the tree, not copied (same script as simplicity_revalidation_r2/inventory.py, unchanged except this comment; OUT is this directory).
# Writes logs/inventory.json, logs/flags.json, logs/codes.json, logs/dead_functions.json, logs/env_reads.json.
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from problib import *

L = OUT / "logs"
PKG = REPO / "language/primordial"
inv = {}

# ---- CLI: subcommands, leaf commands, option names from the captured --help files
top = (OUT / "help/top.txt").read_text()
subs = re.search(r"\{([a-z,-]+)\}", top).group(1).split(",")
contract_actions = re.search(r"\{([a-z,-]+)\}", (OUT / "help/contract.txt").read_text()).group(1).split(",")
leaf = [s for s in subs if s != "contract"] + ["contract " + a for a in contract_actions]
per_command = {}
for name in leaf:
    f = OUT / "help" / (name.replace(" ", "-") + ".txt")
    text = f.read_text()
    opts = sorted(set(re.findall(r"(?m)^\s+(--[a-z][a-z-]*)", text)) - {"--help"})
    per_command[name] = opts
distinct = sorted({o for v in per_command.values() for o in v})
occ = sum(len(v) for v in per_command.values())
src = "\n".join(p.read_text() for p in PKG.glob("*.py"))
adds = re.findall(r"add_argument\((.*)", src)
no_help = [a for a in adds if "help=" not in a]
flags = {"subcommands": subs, "subcommand_count": len(subs), "contract_actions": contract_actions, "leaf_commands": len(leaf),
         "per_command": per_command, "distinct_option_names": len(distinct), "distinct": distinct, "option_occurrences": occ,
         "add_argument_calls": len(adds), "add_argument_without_help": no_help,
         "json_commands": [c for c, v in per_command.items() if "--json" in v], "root_commands": [c for c, v in per_command.items() if "--root" in v]}
(L / "flags.json").write_text(json.dumps(flags, indent=1))
inv["cli"] = {k: flags[k] for k in ("subcommand_count", "leaf_commands", "distinct_option_names", "option_occurrences", "add_argument_calls")}
inv["cli"]["without_help"] = len(no_help)
cli_rs = (PKG / "native_src/src/cli.rs").read_text()
inv["native_binary_option_names"] = sorted(set(re.findall(r'"(--[a-z-]+)"', cli_rs)))
inv["native_binary_subcommands"] = re.search(r'\[("run".*?)\]\.contains', cli_rs).group(1).replace('"', "").split(", ")

# ---- diagnostic codes
regdoc = json.loads((REPO / "language/design/editor/diagnostic-codes.json").read_text())
reg = regdoc["codes"]
reg_codes = set(reg)
py_codes, rs_codes = {}, {}
for p in PKG.rglob("*.py"):
    for c in re.findall(r"\bE_[A-Z0-9_]+\b", p.read_text()):
        py_codes.setdefault(c, set()).add(str(p.relative_to(REPO)))
for p in list((PKG / "native_src/src").rglob("*.rs")) + [REPO / "language/native/checker.rs"]:
    if p.exists():
        for c in re.findall(r"\bE_[A-Z0-9_]+\b", p.read_text()):
            rs_codes.setdefault(c, set()).add(str(p.relative_to(REPO)))
all_src = "\n".join(p.read_text() for p in list(PKG.rglob("*.py")) + list((PKG / "native_src/src").rglob("*.rs")))
never_emitted = sorted(c for c in reg_codes if c not in py_codes and c not in rs_codes)
kinds = {}
for c, v in reg.items():
    k = v if isinstance(v, str) else (v.get("kind") or v.get("category") or "?")
    kinds[k] = kinds.get(k, 0) + 1
teaching = "\n".join((REPO / "language" / p).read_text() for p in ("README.md", "SPEC-v1.md", "apps/README.md"))
codes = {"registry_schema": regdoc["schema"], "registry_sorted": list(reg) == sorted(reg), "registry_count": len(reg_codes), "by_kind": kinds, "python_distinct": len(py_codes), "rust_distinct": len(rs_codes),
         "python_unregistered": sorted(set(py_codes) - reg_codes), "rust_unregistered": sorted(set(rs_codes) - reg_codes),
         "never_emitted": never_emitted, "rust_only": sorted(set(rs_codes) - set(py_codes)), "python_only_count": len(set(py_codes) - set(rs_codes)),
         "named_in_teaching_surface": len([c for c in reg_codes if c in teaching]), "lock_rs_codes": sorted(rs_codes_c for rs_codes_c, files in rs_codes.items() if any("lock.rs" in f for f in files))}
(L / "codes.json").write_text(json.dumps(codes, indent=1))
inv["codes"] = {k: codes[k] for k in ("registry_count", "python_distinct", "rust_distinct", "python_unregistered", "rust_unregistered", "never_emitted", "named_in_teaching_surface")}

# ---- grammar: parser productions, keywords, operators
parser = (PKG / "general/parser.py").read_text()
methods = re.findall(r"^    def ([a-z_]+)\(", parser, re.M)
plumbing = {"__init__", "peek", "t", "is_", "accept", "take", "ident"}
prods = [m for m in methods if m not in plumbing]
kw = re.search(r"KEYWORDS=\{([^}]*)\}", parser).group(1)
ops = re.search(r"\[('->'.*?)\]", parser).group(1)
inv["grammar"] = {"parser_methods": methods, "productions": prods, "production_count": len(prods), "keywords": len(re.findall(r"'[a-z]+'", kw)),
                  "multichar_operators": len(ops.split(",")), "spec_v1_lines": len((REPO / "language/SPEC-v1.md").read_text().splitlines()),
                  "spec_v01_lines": len((REPO / "language/SPEC.md").read_text().splitlines()), "layout_roles": sorted(set(re.findall(r"'(generic|decl|record|match)'", parser)))}

# ---- intrinsics and effects across engines
chk = (PKG / "general/checker.py").read_text()
grt = (PKG / "general_runtime.py").read_text()
ver = (PKG / "native_src/src/verify.rs").read_text()
exe = (PKG / "native_src/src/execution.rs").read_text()
dur = (PKG / "native_src/src/durable.rs").read_text()
spec = (REPO / "language/SPEC-v1.md").read_text()
spec_table = spec[spec.index("## Builtin functions and host operations"):spec.index("## Orthogonal absence")]
spec_names = re.findall(r"^\| ([a-z_0-9]+) \|", spec_table, re.M)
py_all = "\n".join(p.read_text() for p in PKG.glob("*.py")) + chk
effects_py = sorted(set(re.findall(r"\b(store\.(?:read|write)|model\.call|outbox\.write|file\.read|state\.(?:read|write)|task\.(?:spawn|join|cancel)|mailbox\.(?:read|send|receive)|foreign\.call)\b", py_all)))
effects_rs = sorted(set(re.findall(r"\b(store\.(?:read|write)|model\.call|outbox\.write|file\.read|state\.(?:read|write)|task\.(?:spawn|join|cancel)|mailbox\.(?:read|send|receive)|foreign\.call)\b", dur + ver + exe + (PKG / "native_src/src/capabilities.rs").read_text())))
sig_names = sorted(set(re.findall(r'^\s*"([a-z_0-9]+)"\s*:', grt[grt.index("SIGNATURES"):grt.index("SIGNATURES") + 6000], re.M)))
inv["intrinsics"] = {"spec_table_names": spec_names, "spec_table_count": len(spec_names), "general_runtime_SIGNATURES": sig_names,
                     "effects_python": effects_py, "effects_rust": effects_rs, "effects_agree": effects_py == effects_rs,
                     "spec_names_in_checker_defaults": [n for n in spec_names if f'"{n}"' in chk or f"'{n}'" in chk],
                     "spec_names_in_verify_rs": [n for n in spec_names if f'"{n}"' in ver], "spec_names_in_durable_rs": [n for n in spec_names if f'"{n}"' in dur],
                     "spec_names_in_execution_rs": [n for n in spec_names if f'"{n}"' in exe]}

# ---- modules and lines
def count(paths):
    paths = list(paths)
    return {"files": len(paths), "lines": sum(len(p.read_text(errors="replace").splitlines()) for p in paths)}
inv["lines"] = {"python_package": count(PKG.rglob("*.py")), "general_core": count((PKG / "general").glob("*.py")),
                "cli_registration": count([PKG / "__main__.py", *PKG.glob("*_cli.py")]), "formatter": count([PKG / "formatter.py"]),
                "rust_native": count((PKG / "native_src/src").rglob("*.rs")), "lock_rs": count([PKG / "native_src/src/lock.rs"]),
                "legacy_rust_checker": count([REPO / "language/native/checker.rs"]) if (REPO / "language/native/checker.rs").exists() else None,
                "stray_files": [str(p.relative_to(REPO)) for p in PKG.glob("*.orig")] + [str(p.relative_to(REPO)) for p in PKG.glob("*.rej")]}

# ---- dead code: every `def` in the package, referenced anywhere else under language/ (product, tests,
# benchmarks, apps, examples, docs, design; reports and validation evidence excluded as claims)?
tree = {}
for p in (REPO / "language").rglob("*"):
    if p.suffix in (".py", ".rs", ".md", ".prm", ".json", ".toml", ".sh") and p.is_file() and not any(
            part in ("validation", "reports", "__pycache__", ".venv", "target", "out", "live-trials") for part in p.parts):
        tree[str(p.relative_to(REPO))] = p.read_text(errors="replace")
blob = "\n".join(tree.values())
dead = []
total_defs = 0
for p in PKG.rglob("*.py"):
    text = p.read_text()
    rel = str(p.relative_to(REPO))
    for m in re.finditer(r"^\s*def ([a-zA-Z_][a-zA-Z0-9_]*)\(", text, re.M):
        name = m.group(1)
        total_defs += 1
        if name.startswith("__") and name.endswith("__"):
            continue
        own = len(re.findall(rf"\b{name}\b", text))
        total = len(re.findall(rf"\b{name}\b", blob))
        if own <= 1 and total - own == 0:
            dead.append({"name": name, "file": rel, "line": text[:m.start()].count("\n") + 1})
(L / "dead_functions.json").write_text(json.dumps({"defs_scanned": total_defs, "files_searched": len(tree), "unreferenced": dead}, indent=1))
inv["dead_code"] = {"defs_scanned": total_defs, "files_searched": len(tree), "unreferenced": dead}

# ---- ambient authority: environment and home reads in product code
env_reads = []
for p in list(PKG.rglob("*.py")) + list((PKG / "native_src/src").rglob("*.rs")):
    text = p.read_text()
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r"os\.environ|getenv|Path\.home\(|expanduser|env::var|env::vars|home_dir|std::env", line):
            env_reads.append({"file": str(p.relative_to(REPO)), "line": i, "text": tilde(line.strip())[:160]})
(L / "env_reads.json").write_text(json.dumps(env_reads, indent=1))
inv["env_reads"] = {"count": len(env_reads), "files": sorted({e["file"] for e in env_reads}), "names": sorted(set(re.findall(r"['\"]([A-Z][A-Z0-9_]{2,})['\"]", json.dumps(env_reads))))}

# ---- test hooks on the public CLI
hooks = []
for name, text in per_command.items():
    pass
for p in PKG.glob("*_cli.py"):
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if re.search(r"--fault|native-root|\(testing\)|Test-only|test-only", line) and "add_argument" in line:
            hooks.append({"file": str(p.relative_to(REPO)), "line": i, "text": line.strip()[:200]})
inv["test_hooks_on_cli"] = hooks

# ---- surface catalog comparison
cat = (REPO / "ops/surface-catalog.md").read_text()
inv["catalog"] = {"commands_named_in_catalog": sorted(c for c in subs if c in cat),
                  "commands_not_named_in_catalog": sorted(c for c in subs if c not in cat)}

(L / "inventory.json").write_text(json.dumps(inv, indent=1, default=str))
print(json.dumps(inv, indent=1, default=str))
