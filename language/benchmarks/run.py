# SPDX-License-Identifier: AGPL-3.0-or-later
"""VAL-C-BENCH harness: build, verify correctness, then time (standard library only).

One canonical way to run the frozen protocol (ops/evaluation-protocol.md, revision 1):

    PRIMORDIAL_CARGO_TARGET_DIR=... python3 benchmarks/run.py --out <evidence dir> [--publish benchmarks]

Steps, in order: generate deterministic inputs and independent goldens; build the
Rust baselines (`cargo build --release --offline --locked -v`); compile every
Primordial workload natively from the checkout and from two clean copies of
`language/` and compare binary hashes; run every case once per candidate and
compare with its golden (durable stores are inspected directly); then, for valid
timed cases only, run 3 warm-up pairs and 20 measured pairs in alternating order
with a fresh process per run and a 60 s watchdog, recording CPU, wall and peak RSS
from `wait4`. Both candidates run with `--timing`, so every process also reports
its own measured kernel CPU and wall (CLOCK_PROCESS_CPUTIME_ID and a monotonic
clock around typed input decoding, evaluation and result encoding) on stderr; the
harness records that per run. Golden comparison is type-strict (`true` is not `1`,
`42.0` is not `42`). Failed cases are reported, never timed or aggregated. The
report writer (`report.py`) produces report.json (every sample) and report.md.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
LANGUAGE = BENCH.parent
sys.path.insert(0, str(BENCH))
import goldens  # noqa: E402
import report as report_module  # noqa: E402

CANDIDATE, BASELINE, REFERENCE = "primordial", "rust", "reference"
WORKLOADS = BENCH / "workloads"
CAPABILITIES = WORKLOADS / "capabilities.json"
BASELINE_CRATE = BENCH / "baseline"
RUST_BINARIES = {"ints": "bench-ints", "lists": "bench-lists", "text": "bench-text", "durable": "bench-durable"}
DEFAULT_FUEL = "1000000000000"
RSS_BUDGET = 512 * 1024 * 1024
RUN_ID = "bench"
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "target", "*.sqlite", "*.sqlite-journal", "out",
                                     "validation", "reports", "live-trials", ".venv", "dist", "build")
STATIC_LIMITATIONS = [
    "Cache policy: warm OS cache (the same input files are read repeatedly); a fresh writable SQLite store per "
    "durable run; no cold-cache control is claimed.",
    "The 512 MiB memory budget is not enforced by the operating system in this harness (macOS does not honour "
    "RLIMIT_AS reliably); peak RSS is recorded for every run and runs above the budget are flagged.",
    "The 60 s timeout is enforced by a harness watchdog (SIGKILL) and reported as a failed run.",
    "Kernel CPU and wall are measured in-process: both candidates run with `--timing` and report "
    "CLOCK_PROCESS_CPUTIME_ID and monotonic-clock deltas around the kernel (typed input decoding, evaluation, result "
    "validation and encoding; for durable runs after the store is open and before the run result is finalized) on "
    "stderr. Process start-up, IR verification, host JSON parsing and output printing are outside the kernel. The "
    "derived figure (full-process CPU minus the candidate's startup-case p50) is kept beside it as a cross-check and "
    "labelled derived.",
    "Both Primordial engines bound a host input file (--input-file) at 16 MiB (owner decision 2026-10-27; "
    "E_LIMIT above it); every protocol input is under that bound. A case refused at the host boundary would fail "
    "correctness and be reported as failed, not worked around.",
    "Primordial threads iteration through range recursion (the language has no loops) and journals every durable "
    "operation with a model-call intent whose identity embeds the full run inputs; the Rust baselines loop and store "
    "an input hash in the intent row. Hashing, admission, closure validation, transaction shape, `synchronous=FULL` "
    "and receipts are the same. This structural difference is disclosed, not corrected.",
    "No model or network wait is measured anywhere: the derive adapter is the in-process offline extractive stub.",
]
SHARED_CACHE_LIMITATION = (
    "The clean build roots share the Cargo target cache named by PRIMORDIAL_CARGO_TARGET_DIR (the staged runtime "
    "crate is identical for every root); they do not use separate fresh target directories.")
FRESH_TARGETS_LIMITATION = (
    "Each clean build root compiled its workloads into its own fresh Cargo target directory under the scratch "
    "directory (--fresh-root-targets); only the checkout used the shared cache named by PRIMORDIAL_CARGO_TARGET_DIR.")


def log(out, message):
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    line = "[%s] %s" % (stamp, message)
    print(line, flush=True)
    with open(out / "harness.log", "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tilde(text):
    return text.replace(str(Path.home()), "~")


def load_average():
    """1/5/15-minute load averages, recorded so the report says how busy the host was."""
    try:
        return list(os.getloadavg())
    except (OSError, AttributeError):
        return None


def command_output(cmd, cwd=None, env=None):
    try:
        done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=120)
        return (done.stdout + done.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        return "unavailable: %s" % error


# ------------------------------------------------------------------ measurement

def measure(cmd, cwd, env, stdout_path, stderr_path, timeout):
    """Run one fresh process; return CPU (user+sys), wall, peak RSS and exit status.

    Resource usage comes from os.wait4 for exactly this child. On macOS ru_maxrss
    is bytes; on Linux it is KiB and is converted.
    """
    state = {"finished": False, "timed_out": False}
    lock = threading.Lock()
    with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
        start = time.perf_counter_ns()
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err)

        def kill():
            with lock:
                if not state["finished"]:
                    state["timed_out"] = True
                    try:
                        proc.kill()
                    except OSError:
                        pass

        timer = threading.Timer(timeout, kill)
        timer.start()
        _, status, usage = os.wait4(proc.pid, 0)
        wall = (time.perf_counter_ns() - start) / 1e9
        with lock:
            state["finished"] = True
        timer.cancel()
    exit_code = os.waitstatus_to_exitcode(status)
    proc.returncode = exit_code
    rss = usage.ru_maxrss * (1024 if sys.platform.startswith("linux") else 1)
    return {"cpu_user": usage.ru_utime, "cpu_sys": usage.ru_stime, "cpu": usage.ru_utime + usage.ru_stime,
            "wall": wall, "rss": rss, "exit": exit_code, "timed_out": state["timed_out"]}


# ------------------------------------------------------------------ normalization

def plain(value):
    """Strip engine envelopes so Primordial, Rust and golden values compare equal."""
    if isinstance(value, dict):
        if "$opaque" in value and "id" in value:
            return value["id"]
        if "$type" in value and "fields" in value:
            return {k: plain(v) for k, v in value["fields"].items()}
        if "tag" in value and "values" in value and set(value) <= {"$type", "tag", "values"}:
            inner = value["values"]
            if value["tag"] == "Ok":
                return plain(inner[0]) if inner else None
            return {"Err": plain(inner[0]) if inner else None}
        return {k: plain(v) for k, v in value.items() if k != "$type"}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def normalize(raw_stdout):
    """Parse a candidate's JSON line into {"status":"complete","value":…} or {"status":"error","code":…}."""
    text = raw_stdout.decode("utf-8", errors="replace").strip()
    if not text:
        return {"status": "error", "code": "E_NO_OUTPUT"}
    try:
        output = json.loads(text.splitlines()[-1])
    except ValueError:
        return {"status": "error", "code": "E_UNPARSEABLE_OUTPUT", "raw": text[:200]}
    if output.get("status") != "complete":
        return {"status": "error", "code": (output.get("diagnostic") or {}).get("code", "E_UNKNOWN")}
    value = output["result"] if "result" in output else output.get("value")
    return {"status": "complete", "value": plain(value)}


def typed(value):
    """Type-tagged form for strict golden comparison.

    Python's == treats True as 1 and 42.0 as 42. The goldens are exact integers,
    texts, lists and records, so a candidate printing a bool or a float where an
    integer is expected must not pass.
    """
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, int):
        return ("int", value)
    if isinstance(value, float):
        return ("float", value)
    if isinstance(value, str):
        return ("str", value)
    if value is None:
        return ("null",)
    if isinstance(value, list):
        return ("list", tuple(typed(v) for v in value))
    if isinstance(value, dict):
        return ("dict", tuple(sorted((str(k), typed(v)) for k, v in value.items())))
    return ("other", repr(value))


def strict_equal(observed, expected):
    return typed(observed) == typed(expected)


TIMING_SCHEMA = "primordial-timing-1"


def parse_timing(raw_stderr):
    """Split a run's stderr into its in-process timing line and everything else.

    Both candidates print, with `--timing`, one line
    {"timing":{"schema":"primordial-timing-1","startup_cpu_seconds":…,
    "kernel_cpu_seconds":…,"kernel_wall_seconds":…}} on stderr. Returns
    ({"kernel_cpu":…, "kernel_wall":…, "startup_cpu":…} or None, remaining text).
    A field that is not a finite, non-negative number is None (the engine prints
    null when its clock failed; a negative, NaN or infinite value cannot come from
    the monotonic deltas either engine prints and is treated as unmeasured, never
    summarized).
    """
    text = raw_stderr.decode("utf-8", errors="replace")
    timing, rest = None, []
    for line in text.splitlines():
        candidate = None
        if line.startswith('{"timing"'):
            try:
                candidate = json.loads(line).get("timing")
            except (ValueError, AttributeError):
                candidate = None
        if isinstance(candidate, dict) and candidate.get("schema") == TIMING_SCHEMA:
            timing = candidate
        else:
            rest.append(line)
    if timing is None:
        return None, "\n".join(rest)

    def number(key):
        value = timing.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        if math.isnan(value) or math.isinf(value) or value < 0:
            return None
        return value
    return ({"kernel_cpu": number("kernel_cpu_seconds"), "kernel_wall": number("kernel_wall_seconds"),
             "startup_cpu": number("startup_cpu_seconds")}, "\n".join(rest))


def golden_comparable(case):
    golden = case["golden"]
    if golden["status"] != "complete":
        return {"status": "error", "code": golden["code"]}
    return {"status": "complete", "value": golden["value"]}


def check_store(path, expected):
    """Direct SQLite inspection of a durable run's store against the golden store facts."""
    try:
        db = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    except sqlite3.Error as error:
        return False, "store unreadable: %s" % error
    try:
        observed = {
            "artifacts": db.execute("SELECT count(*) FROM artifacts").fetchone()[0],
            "events": db.execute("SELECT count(*) FROM g_events").fetchone()[0],
            "intents": db.execute("SELECT count(*) FROM g_intents").fetchone()[0],
            "outbox_texts": [row[0] for row in db.execute("SELECT text FROM g_outbox ORDER BY rowid")],
        }
    except sqlite3.Error as error:
        return False, "store query failed: %s" % error
    finally:
        db.close()
    if observed != expected:
        summary = {k: (v if k != "outbox_texts" else len(v)) for k, v in observed.items()}
        wanted = {k: (v if k != "outbox_texts" else len(v)) for k, v in expected.items()}
        return False, "store facts differ: observed %s expected %s" % (summary, wanted)
    return True, "store facts match"


# ------------------------------------------------------------------ harness

class Harness:
    def __init__(self, args):
        self.args = args
        self.out = Path(args.out).resolve()
        self.out.mkdir(parents=True, exist_ok=True)
        self.scratch = Path(args.scratch).resolve()
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.python = args.python
        self.target_dir = os.environ.get("PRIMORDIAL_CARGO_TARGET_DIR")
        if not self.target_dir:
            raise SystemExit("PRIMORDIAL_CARGO_TARGET_DIR must be set (shared native build cache)")
        self.env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
        self.env["PYTHONHASHSEED"] = "0"
        self.families = [f for f in goldens.FAMILIES if f in args.families.split(",")]
        self.cases = [c for c in goldens.catalog(args.sizes) if c["family"] in self.families]
        self.rust_bins = {}
        self.prim_bins = {}
        self.candidates = {CANDIDATE: {"workloads": {}}, BASELINE: {}}
        self.limitations = list(STATIC_LIMITATIONS)
        self.limitations.append(FRESH_TARGETS_LIMITATION if args.fresh_root_targets else SHARED_CACHE_LIMITATION)
        self.samples_path = self.out / "samples.jsonl"
        (self.out / "inputs").mkdir(exist_ok=True)
        (self.out / "runs").mkdir(exist_ok=True)
        self.stores = self.scratch / "stores"
        self.stores.mkdir(exist_ok=True)

    # -------------------------------------------------------------- inputs

    def write_inputs(self):
        for case in self.cases:
            path = self.out / "inputs" / ("%s.json" % case["id"])
            path.write_bytes(case["input_bytes"])
            case["input_file"] = str(path)
            case["input_path"] = "inputs/%s.json" % case["id"]
            del case["input_bytes"]
            case["correctness"] = {}
            case["valid"] = True
            case["failure_reasons"] = []
        with open(self.out / "goldens.json", "w", encoding="utf-8") as handle:
            json.dump([{k: v for k, v in c.items() if k in ("id", "family", "name", "size", "timed", "startup",
                                                            "input_sha256", "golden")} for c in self.cases],
                      handle, indent=1, ensure_ascii=False)
        log(self.out, "wrote %d cases (%d timed) to %s" % (len(self.cases), sum(c["timed"] for c in self.cases), tilde(str(self.out))))

    # -------------------------------------------------------------- lockfiles

    def conformance_gate(self):
        """A publish is refused unless the typed-call conformance corpus (tests/test_typed_conformance.py:
        both engines against one oracle, with and without detached calls) passes on the tree being
        published. Policy step of the preprint's §8 (2026-11-05): the corpus is a publish gate, not only
        a test. Runs after the timed phase, so it costs the measurement nothing."""
        env = dict(self.env)
        env["PYTHONPATH"] = str(LANGUAGE) + os.pathsep + str(LANGUAGE / "tests") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        cmd = [sys.executable, "-m", "unittest", "test_typed_conformance"]
        done = subprocess.run(cmd, cwd=LANGUAGE, env=env, capture_output=True, text=True, timeout=1800)
        tail = done.stderr.strip().splitlines()[-1] if done.stderr.strip() else "no output"
        log(self.out, "conformance gate (%s): %s" % (" ".join(cmd[1:]), tail))
        if done.returncode:
            raise SystemExit("publish refused: the conformance corpus failed on this tree (%s); see %s" % (tail, tilde(str(self.out / "harness.log"))))

    def lock_workloads(self):
        """One lockfile per workload for the reference interpreter's supplemental runs.

        Owner decision 2026-10-27: both Primordial engines mint a new durable run identity
        only with `--lock` (E_LOCK_REQUIRED otherwise; the compiled binary verifies the lock
        against its embedded closure). The harness therefore writes `primordial lock` output
        for every workload into the evidence directory and passes it to every reference run
        and every compiled-candidate run; the Rust baselines are not Primordial programs.
        """
        self.locks, self.lock_receipts = {}, {}
        locks = self.out / "locks"
        locks.mkdir(exist_ok=True)
        for family in self.families:
            output = locks / ("%s.lock" % family)
            if output.exists():
                output.unlink()
            cmd = [self.python, "-m", "primordial", "lock", "benchmarks/workloads/%s.prm" % family, "--json", "--output", str(output)]
            done = subprocess.run(cmd, cwd=LANGUAGE, env=self.env, capture_output=True, text=True, timeout=300)
            try:
                receipt = json.loads(done.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                receipt = {"status": "error", "stdout": done.stdout[-500:], "stderr": done.stderr[-500:]}
            if receipt.get("status") not in ("created", "unchanged", "updated") or not output.exists():
                raise SystemExit("could not lock %s: %s" % (family, json.dumps(receipt)[:500]))
            self.locks[family] = output
            self.lock_receipts[family] = {"path": "locks/%s.lock" % family, "lock_hash": receipt.get("lock_hash"),
                                          "closure_hash": receipt.get("closure_hash"), "sha256": sha256_file(output)}
        log(self.out, "lockfiles written for the reference interpreter: %s" % ", ".join(sorted(self.locks)))

    # -------------------------------------------------------------- host

    def describe_host(self):
        host = {"description": platform.platform(), "python": sys.version.split()[0] + " (%s)" % tilde(self.python),
                "cores": os.cpu_count(), "kernel": " ".join(platform.uname()[:3]), "sqlite": sqlite3.sqlite_version,
                "rustc": command_output(["rustc", "-vV"]).replace("\n", "; "), "cargo": command_output(["cargo", "--version"]),
                "notes": ["Other agents were running concurrently on this host during the whole run (stated limitation).",
                          "Measured with a fresh process per run; CPU and peak RSS from wait4; wall from perf_counter_ns."],
                "load_average_start": load_average()}
        if sys.platform == "darwin":
            host["cpu"] = command_output(["sysctl", "-n", "machdep.cpu.brand_string"])
            try:
                host["memory_bytes"] = int(command_output(["sysctl", "-n", "hw.memsize"]))
            except ValueError:
                pass
            host["os"] = command_output(["sw_vers"]).replace("\n", "; ").replace("\t", " ")
        self.host = host

    # -------------------------------------------------------------- rust baselines

    def build_rust(self):
        target = self.scratch / "baseline-target"
        env = dict(self.env, CARGO_TARGET_DIR=str(target))
        # Rebuild the baseline crate itself every time so `-v` shows the exact rustc
        # invocations (an up-to-date build prints none); cached dependencies stay.
        clean = ["cargo", "clean", "--release", "--offline", "-p", "primordial-bench-baseline"]
        subprocess.run(clean, cwd=BASELINE_CRATE, env=env, capture_output=True, text=True, timeout=600)
        cmd = ["cargo", "build", "--release", "--offline", "--locked", "-v"]
        log(self.out, "building Rust baselines: %s (after %s)" % (" ".join(cmd), " ".join(clean)))
        done = subprocess.run(cmd, cwd=BASELINE_CRATE, env=env, capture_output=True, text=True, timeout=1800)
        (self.out / "baseline-build.log").write_text(tilde(done.stdout + done.stderr), encoding="utf-8")
        if done.returncode:
            raise SystemExit("Rust baseline build failed (see baseline-build.log)")
        flags = {}
        for line in (done.stdout + done.stderr).splitlines():
            if "--crate-name bench_" in line:
                name = line.split("--crate-name ")[1].split()[0].replace("_", "-")
                flags[name] = tilde(line.strip().lstrip("Running ").strip("`"))
        binaries = {}
        for family, name in RUST_BINARIES.items():
            path = target / "release" / name
            if not path.exists():
                raise SystemExit("missing baseline binary %s" % path)
            self.rust_bins[family] = path
            binaries[name] = {"sha256": sha256_file(path), "rustc_flags": flags.get(name, "not captured"), "size": path.stat().st_size}
        lock_text = (BASELINE_CRATE / "Cargo.lock").read_text(encoding="utf-8")
        deps, current = [], None
        for line in lock_text.splitlines():
            if line.startswith("name = "):
                current = line.split('"')[1]
            elif line.startswith("version = ") and current:
                deps.append("%s %s" % (current, line.split('"')[1]))
                current = None
        toml = (BASELINE_CRATE / "Cargo.toml").read_text(encoding="utf-8")
        edition = next((l.split('"')[1] for l in toml.splitlines() if l.startswith("edition")), "?")
        self.candidates[BASELINE] = {
            "rustc": command_output(["rustc", "-vV"]).replace("\n", "; "), "edition": edition,
            "profile": "release (opt-level=3, debug=0, incremental=false; see Cargo.toml) built --release --offline --locked",
            "build_command": " ".join(cmd), "cargo_lock_sha256": sha256_file(BASELINE_CRATE / "Cargo.lock"),
            "cargo_toml_sha256": sha256_file(BASELINE_CRATE / "Cargo.toml"),
            "source_sha256": {str(p.relative_to(BASELINE_CRATE)): sha256_file(p) for p in sorted(BASELINE_CRATE.glob("src/**/*.rs"))},
            "dependencies": deps, "binaries": binaries, "run_flags": ["--json", "--input-file", "<file>", "--timing"],
            "durable_run_flags": ["--store", "<fresh sqlite>", "--run-id", RUN_ID, "--capabilities", "workloads/capabilities.json",
                                  "--max-calls", "<events+1>"],
        }
        log(self.out, "Rust baselines built: %s" % ", ".join("%s=%s" % (k, v["sha256"][:12]) for k, v in binaries.items()))

    # -------------------------------------------------------------- primordial candidates

    def compile_primordial(self):
        roots = {"checkout": LANGUAGE}
        for index in range(self.args.roots):
            name = "root-%s" % "abcdefgh"[index]
            root = self.scratch / "roots" / name / "language"
            if root.exists():
                shutil.rmtree(root)
            shutil.copytree(LANGUAGE, root, ignore=COPY_IGNORE)
            roots[name] = root
        bins = self.scratch / "bin"
        if bins.exists():
            shutil.rmtree(bins)
        receipts = {}
        prim = self.candidates[CANDIDATE]
        prim.update({"backend": None, "toolchain": None, "roots": {k: tilde(str(v)) for k, v in roots.items()},
                     "run_flags": ["--json", "--input-file", "<file>", "--fuel", self.args.fuel, "--lock", "locks/<family>.lock", "--timing"],
                     "durable_run_flags": ["--store", "<fresh sqlite>", "--run-id", RUN_ID, "--capabilities",
                                           "workloads/capabilities.json", "--max-calls", "<events+1>"],
                     "compile_command": "python -m primordial compile benchmarks/workloads/<family>.prm --json --output <bin>",
                     "cargo_target_dir": tilde(self.target_dir), "workloads": {},
                     # Content identity of the emitter and build-settings module, beside the runtime crate hash the
                     # compile receipt reports; tests/test_benchmark_identity.py compares both against the tree.
                     "native_backend_sha256": sha256_file(LANGUAGE / "primordial" / "native_backend.py")})
        timed_root = "root-a" if self.args.roots else "checkout"
        # With --fresh-root-targets every clean root builds into its own empty Cargo
        # target directory; the checkout keeps the shared cache. Otherwise all roots
        # share PRIMORDIAL_CARGO_TARGET_DIR (disclosed in the limitations).
        targets = {}
        for root_name in roots:
            if self.args.fresh_root_targets and root_name != "checkout":
                target = self.scratch / "root-targets" / root_name
                if target.exists():
                    shutil.rmtree(target)
                target.mkdir(parents=True)
                targets[root_name] = str(target)
            else:
                targets[root_name] = self.target_dir
        prim["cargo_target_dir_by_root"] = {k: tilde(v) for k, v in targets.items()}
        prim["fresh_root_targets"] = bool(self.args.fresh_root_targets)
        agrees = True
        prim["reference_run_flags"] = ["--json", "--input-file", "<file>", "--fuel", self.args.fuel, "--lock", "locks/<family>.lock"]
        for family in self.families:
            entry = {"source": "benchmarks/workloads/%s.prm" % family, "source_sha256": sha256_file(WORKLOADS / ("%s.prm" % family)),
                     "binary_sha256_by_root": {}, "receipts": {}, "reference_lock": self.lock_receipts.get(family)}
            for root_name, root in roots.items():
                output = bins / root_name / family
                output.parent.mkdir(parents=True, exist_ok=True)
                cmd = [self.python, "-m", "primordial", "compile", "benchmarks/workloads/%s.prm" % family, "--json", "--output", str(output)]
                log(self.out, "compiling %s from %s (target %s)" % (family, root_name, tilde(targets[root_name])))
                env = dict(self.env, PRIMORDIAL_CARGO_TARGET_DIR=targets[root_name])
                done = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=1800)
                try:
                    receipt = json.loads(done.stdout.strip().splitlines()[-1])
                except (ValueError, IndexError):
                    receipt = {"status": "error", "stdout": done.stdout[-2000:], "stderr": done.stderr[-2000:]}
                receipt = json.loads(tilde(json.dumps(receipt)))
                entry["receipts"][root_name] = receipt
                if receipt.get("status") == "compiled":
                    entry["binary_sha256_by_root"][root_name] = receipt["binary_sha256"]
                    if output.exists() and sha256_file(output) != receipt["binary_sha256"]:
                        entry["binary_sha256_by_root"][root_name] = "receipt/file mismatch"
                    if root_name == timed_root:
                        self.prim_bins[family] = output
                        entry.update({"closure_hash": receipt["closure_hash"], "binary_sha256": receipt["binary_sha256"],
                                      "ir_sha256": receipt.get("ir_sha256"), "generated_source_sha256": receipt.get("generated_source_sha256"),
                                      "entry_path": receipt.get("entry_path"), "timed_root": root_name})
                        prim["backend"] = receipt.get("backend")
                        prim["toolchain"] = receipt.get("toolchain")
                        prim["runtime_sources_sha256"] = receipt.get("runtime_sources_sha256")
                        prim["path_remap"] = receipt.get("path_remap")
                else:
                    entry["binary_sha256_by_root"][root_name] = "compile failed"
            hashes = set(entry["binary_sha256_by_root"].values())
            entry["identity_agrees"] = len(hashes) == 1 and "compile failed" not in hashes and "receipt/file mismatch" not in hashes
            agrees = agrees and entry["identity_agrees"]
            if family not in self.prim_bins:
                for case in self.cases:
                    if case["family"] == family:
                        self.fail(case, "primordial compile failed from %s: %s" % (
                            timed_root, entry["receipts"].get(timed_root, {}).get("diagnostic", {}).get("code", "unknown")))
            prim["workloads"][family] = entry
            receipts[family] = entry["receipts"]
        prim["identity_agrees"] = agrees
        prim["identity_note"] = "binary SHA-256 compared across %s (%s); timed binaries from %s" % (
            ", ".join(roots), "fresh Cargo target per clean root" if self.args.fresh_root_targets else "shared Cargo target cache", timed_root)
        with open(self.out / "compile-receipts.json", "w", encoding="utf-8") as handle:
            json.dump(receipts, handle, indent=1, sort_keys=True)
        log(self.out, "Primordial identity across roots: %s" % ("agree" if agrees else "DISAGREE"))

    # -------------------------------------------------------------- running

    def fail(self, case, reason):
        case["valid"] = False
        if reason not in case["failure_reasons"]:
            case["failure_reasons"].append(reason)

    def command(self, case, who, store):
        family = case["family"]
        if who == BASELINE:
            cmd, cwd = [str(self.rust_bins[family]), "--json", "--input-file", case["input_file"], "--timing"], self.out
        elif who == CANDIDATE:
            cmd, cwd = [str(self.prim_bins[family]), "--json", "--input-file", case["input_file"], "--fuel", self.args.fuel,
                        "--lock", str(self.locks[family]), "--timing"], self.out
        else:
            cmd = [self.python, "-m", "primordial", "run", "benchmarks/workloads/%s.prm" % family, "--json",
                   "--input-file", case["input_file"], "--fuel", self.args.fuel, "--lock", str(self.locks[family])]
            cwd = LANGUAGE
        if family == "durable":
            cmd += ["--store", str(store), "--run-id", RUN_ID, "--capabilities", str(CAPABILITIES), "--max-calls", str(case["size"] + 1)]
        return cmd, cwd

    def run_once(self, case, who, tag):
        store = self.stores / ("%s-%s-%s.sqlite" % (case["id"], who, tag))
        if store.exists():
            store.unlink()
        cmd, cwd = self.command(case, who, store)
        stdout = self.out / "runs" / ("%s-%s-%s.out" % (case["id"], who, tag))
        stderr = self.out / "runs" / ("%s-%s-%s.err" % (case["id"], who, tag))
        sample = measure(cmd, cwd, self.env, stdout, stderr, self.args.timeout)
        raw = stdout.read_bytes()
        timing, other_stderr = parse_timing(stderr.read_bytes())
        sample.update({"kernel_cpu": timing["kernel_cpu"] if timing else None,
                       "kernel_wall": timing["kernel_wall"] if timing else None,
                       "startup_cpu_inproc": timing["startup_cpu"] if timing else None,
                       "timing_measured": timing is not None})
        observed = normalize(raw)
        expected = golden_comparable(case)
        ok, reason = strict_equal(observed, expected), "matches golden"
        if sample["timed_out"]:
            ok, reason = False, "timeout after %d s (killed)" % self.args.timeout
        elif not ok:
            reason = "output differs: observed %s" % json.dumps(observed, ensure_ascii=False)[:300]
        if ok and case["family"] == "durable":
            ok, reason = check_store(store, case["golden"]["store"])
        if ok and sample["exit"] != (0 if expected["status"] == "complete" else 1):
            ok, reason = False, "unexpected exit status %d" % sample["exit"]
        if ok:
            stdout.unlink()
            if not other_stderr.strip():
                stderr.unlink()
            if store.exists():
                store.unlink()
        elif store.exists():
            if tag == "verify":
                sample["kept_store"] = tilde(str(store))
            else:
                store.unlink()
                sample["kept_store"] = "deleted (only verification-run stores are kept, to protect disk space)"
        sample.update({"ok": ok, "reason": reason, "over_rss_budget": sample["rss"] > RSS_BUDGET})
        with open(self.samples_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"case": case["id"], "who": who, "tag": tag, **sample}) + "\n")
        return sample

    def verify_correctness(self):
        smallest = {}
        for case in self.cases:
            if case["timed"] and not case["startup"]:
                smallest.setdefault(case["family"], case["id"])
        for case in self.cases:
            if case["family"] not in self.prim_bins:
                continue
            for who in (CANDIDATE, BASELINE):
                sample = self.run_once(case, who, "verify")
                case["correctness"][who] = {"ok": sample["ok"], "reason": sample["reason"], "exit": sample["exit"], "cpu": sample["cpu"]}
                if not sample["ok"]:
                    self.fail(case, "%s: %s" % (who, sample["reason"]))
            if not self.args.no_reference and (not case["timed"] or case["startup"] or smallest.get(case["family"]) == case["id"]):
                sample = self.run_once(case, REFERENCE, "verify")
                case["correctness"][REFERENCE] = {"ok": sample["ok"], "reason": sample["reason"], "exit": sample["exit"], "cpu": sample["cpu"],
                                                  "role": "supplemental agreement, never timed"}
                if not sample["ok"]:
                    self.fail(case, "reference interpreter: %s" % sample["reason"])
            log(self.out, "verified %-22s valid=%s %s" % (case["id"], case["valid"], "; ".join(case["failure_reasons"])))

    def time_cases(self):
        for case in self.cases:
            if not (case["timed"] and case["valid"]):
                continue
            timing = {CANDIDATE: {"samples": [], "warmup_samples": []}, BASELINE: {"samples": [], "warmup_samples": []}}
            case["timing"] = timing
            total = self.args.warmups + self.args.pairs
            for pair in range(total):
                order = (CANDIDATE, BASELINE) if pair % 2 == 0 else (BASELINE, CANDIDATE)
                measured = pair >= self.args.warmups
                for position, who in enumerate(order):
                    tag = ("m%02d" if measured else "w%02d") % pair
                    sample = self.run_once(case, who, tag)
                    sample.update({"pair": pair, "order": position, "measured": measured})
                    (timing[who]["samples"] if measured else timing[who]["warmup_samples"]).append(sample)
                    if not sample["ok"]:
                        self.fail(case, "%s run %s: %s" % (who, tag, sample["reason"]))
                if not case["valid"]:
                    timing["aborted"] = "timing stopped at pair %d after a failed run; partial samples retained" % pair
                    break
            cpu_c = [s["cpu"] for s in timing[CANDIDATE]["samples"]]
            cpu_b = [s["cpu"] for s in timing[BASELINE]["samples"]]
            log(self.out, "timed %-22s pairs=%d primordial cpu p50=%.4f rust cpu p50=%.4f valid=%s" % (
                case["id"], len(cpu_c), sorted(cpu_c)[len(cpu_c) // 2] if cpu_c else -1,
                sorted(cpu_b)[len(cpu_b) // 2] if cpu_b else -1, case["valid"]))
            if any(s.get("over_rss_budget") for who in (CANDIDATE, BASELINE) for s in timing[who]["samples"]):
                self.limitations.append("Case %s had runs above the 512 MiB RSS budget (flagged in samples)." % case["id"])
            unmeasured = {who: sum(1 for s in timing[who]["samples"] if not s.get("timing_measured")) for who in (CANDIDATE, BASELINE)}
            if any(unmeasured.values()):
                self.limitations.append("Case %s: measured runs without an in-process timing line: %s; kernel figures for it "
                                        "rest on the remaining runs." % (case["id"], json.dumps(unmeasured)))

    # -------------------------------------------------------------- report

    def record(self):
        self.host["load_average_end"] = load_average()
        loads = [x for seq in (self.host.get("load_average_start") or [], self.host.get("load_average_end") or [])
                 for x in seq if isinstance(x, (int, float))]
        limitations = list(self.limitations)
        if loads and max(loads) > 1.5:
            limitations.insert(
                0,
                "Host load average exceeded 1.5 during measurement (start=%s, end=%s); concurrent background load "
                "was present. Timings are reported as taken and none were deleted."
                % (self.host.get("load_average_start"), self.host.get("load_average_end")),
            )
        else:
            limitations.insert(
                0,
                "Host load average remained <= 1.5 during measurement (start=%s, end=%s). "
                "Timings are reported as taken and none were deleted."
                % (self.host.get("load_average_start"), self.host.get("load_average_end")),
            )
        return {
            "mode": self.args.sizes, "seed": goldens.SEED, "protocol": "ops/evaluation-protocol.md revision 1",
            "started": self.started, "finished": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "configuration": {"pairs": self.args.pairs, "warmups": self.args.warmups, "timeout_seconds": self.args.timeout,
                              "fuel": self.args.fuel, "rss_budget_bytes": RSS_BUDGET, "roots": self.args.roots,
                              "families": self.families, "reference_checked": not self.args.no_reference,
                              "fresh_root_targets": bool(self.args.fresh_root_targets),
                              "evidence_dir": tilde(str(self.out)), "scratch_dir": tilde(str(self.scratch)),
                              "cache_policy": "warm OS cache; fresh writable SQLite per durable run; no cold-cache control"},
            "host": self.host, "candidates": self.candidates, "limitations": limitations,
            "cases": [{k: v for k, v in case.items() if k not in ("input_file", "inputs")} for case in self.cases],
        }

    def run(self):
        self.started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        self.write_inputs()
        self.describe_host()
        self.lock_workloads()
        self.build_rust()
        self.compile_primordial()
        self.verify_correctness()
        self.time_cases()
        report = report_module.write(self.record(), self.out / "report.json", self.out / "report.md")
        log(self.out, "report written: %s" % tilde(str(self.out / "report.md")))
        if self.args.publish:
            self.conformance_gate()
            publish = Path(self.args.publish).resolve()
            shutil.copyfile(self.out / "report.json", publish / "report.json")
            shutil.copyfile(self.out / "report.md", publish / "report.md")
            pending = publish / "PENDING_REPUBLISH.json"
            if pending.exists():
                pending.unlink()
                log(self.out, "pending-republish declaration cleared: %s" % tilde(str(pending)))
            log(self.out, "published to %s" % tilde(str(publish)))
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="evidence directory (inputs, logs, samples, report)")
    parser.add_argument("--scratch", default="/private/tmp/benchmarks_r1/scratch", help="binaries, roots, stores, per-root targets")
    parser.add_argument("--sizes", choices=("protocol", "tiny"), default="protocol")
    parser.add_argument("--pairs", type=int, default=20)
    parser.add_argument("--warmups", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--roots", type=int, default=2, help="clean copies of language/ to compile from (identity check)")
    parser.add_argument("--fresh-root-targets", action="store_true",
                        help="give every clean root its own empty Cargo target directory under --scratch (the checkout keeps "
                             "the shared cache); stronger identity evidence at the cost of one runtime build per root")
    parser.add_argument("--families", default=",".join(goldens.FAMILIES))
    parser.add_argument("--fuel", default=DEFAULT_FUEL)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--no-reference", action="store_true", help="skip the supplemental reference-interpreter checks")
    parser.add_argument("--publish", help="directory that receives copies of report.md and report.json")
    args = parser.parse_args(argv)
    Harness(args).run()


if __name__ == "__main__":
    main()
