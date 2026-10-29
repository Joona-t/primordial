# Shared helpers for the VAL-X-SIMPLICITY revalidation probes (lane simplicity_r1, round 2,
# 2026-10-27; copied from simplicity_revalidation_r1/problib.py with the scratch path changed). Read-only against the product: programs are written under
# /private/tmp/simplicity_r1/reval_r2/ and exercised through the public CLI and compiled binaries.
# Expectations are computed by the validator from SPEC-v1.md / README.md, not copied from tests.
import json, os, subprocess, time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PY = os.environ.get("PRIMORDIAL_PY", str(Path.home() / ".local/bin/python3.11"))
SCRATCH = Path("/private/tmp/simplicity_r1/reval_r2")
OUT = Path(__file__).resolve().parent
ENV = dict(os.environ, PYTHONPATH=str(REPO / "language"),
           PRIMORDIAL_CARGO_TARGET_DIR="/private/tmp/primordial-native-readiness/target")
ENV.pop("PRIMORDIAL_LIVE_TRIAL", None)
HOME = str(Path.home())


def tilde(s):
    return s.replace(HOME, "~") if isinstance(s, str) else s


def run(argv, cwd=REPO, timeout=900, env=None, stdin=None):
    t0 = time.time()
    p = subprocess.run([str(a) for a in argv], cwd=str(cwd), env=env or ENV, capture_output=True,
                       text=True, timeout=timeout, input=stdin)
    body = None
    try:
        body = json.loads(p.stdout)
    except ValueError:
        pass
    code = message = status = None
    if isinstance(body, dict):
        diag = body.get("diagnostic") if isinstance(body.get("diagnostic"), dict) else body
        code = diag.get("code")
        message = diag.get("message")
        status = body.get("status")
    return {"argv": [tilde(str(a)) for a in argv], "exit": p.returncode, "stdout": tilde(p.stdout[-4000:]),
            "stderr": tilde(p.stderr[-2000:]), "stdout_full": p.stdout, "json": body if isinstance(body, (dict, list)) else None,
            "code": code, "message": tilde(message), "status": status, "seconds": round(time.time() - t0, 3)}


def cli(*args, cwd=REPO, **kw):
    return run([PY, "-m", "primordial", *args], cwd=cwd, **kw)


def summary(r):
    if r["code"]:
        return r["code"]
    if r["status"]:
        return r["status"]
    if isinstance(r["json"], dict) and r["exit"] == 0:
        return "json"
    return f"exit={r['exit']}"


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class Results:
    def __init__(self, name):
        self.rows = []
        self.path = OUT / name

    def record(self, section, name, expected, observed, verdict, **extra):
        row = {"section": section, "name": name, "expected": expected, "observed": observed, "verdict": verdict}
        row.update(extra)
        if isinstance(row.get("result"), dict):
            row["result"] = {k: v for k, v in row["result"].items() if k != "stdout_full"}
        self.rows.append(row)
        print(f"[{verdict}] {section}/{name}: expected={expected} observed={observed}", flush=True)
        self.save()
        return verdict == "PASS"

    def expect(self, section, name, expected, r, **extra):
        obs = summary(r)
        if isinstance(expected, (set, frozenset, list, tuple)):
            ok = obs in expected
            exp = "|".join(sorted(expected))
        else:
            ok = obs == expected
            exp = expected
        return self.record(section, name, exp, obs, "PASS" if ok else "FAIL", result=r, **extra)

    def save(self):
        self.path.write_text(json.dumps(self.rows, indent=1, default=str), encoding="utf-8")

    def counts(self):
        c = {}
        for row in self.rows:
            c[row["verdict"]] = c.get(row["verdict"], 0) + 1
        return c
