import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Adversarial exercise of the real `primordial contract` CLI with the PINNED REAL Lean 4.35.0
present. Independent program, independently computed expectations. Covers the earlier lane's
unrun evidence: proof-backed approve/check, kernel rejection of wrong code/spec, out-of-domain
reporting, Lean identity binding, forged proof metadata, concurrency and interruption under Lean."""
import hashlib, hmac, json, os, re, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

PY = HOME + '/.local/bin/python3.11'
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
LANG = Path(HOME + '/Documents/primordial/language')
OUT = LANG / 'validation/proofs_revalidation_r1'
S = Path('/private/tmp/proofs_revalidation_r1/cli')
if S.exists(): shutil.rmtree(S)
ROOT = S / 'root'; ROOT.mkdir(parents=True); (S / 'specs').mkdir(); (S / 'cwd').mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH'}}; ENV['PYTHONPATH'] = str(LANG)
records = []
def canonical(v): return json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()

def cli(label, *args, expect=None, env=None, cwd=S / 'cwd', retry_import=True, timeout=180):
    cmd = [PY, '-m', 'primordial', 'contract', *map(str, args), '--json']
    t0 = time.time(); r = subprocess.run(cmd, capture_output=True, text=True, env=env or ENV, cwd=cwd, timeout=timeout)
    if retry_import and r.returncode and ('ImportError' in r.stderr or 'ModuleNotFoundError' in r.stderr):
        print('   import error; retrying in 60 s'); time.sleep(60); r = subprocess.run(cmd, capture_output=True, text=True, env=env or ENV, cwd=cwd, timeout=timeout)
    code = None; payload = None
    try:
        payload = json.loads(r.stdout) if r.stdout.strip() else None
        if isinstance(payload, dict): code = (payload.get('diagnostic') or {}).get('code') or payload.get('code') or payload.get('status')
    except ValueError: payload = None
    if code is None:
        m = re.search(r'\b(E_[A-Z_]+)\b', r.stdout + r.stderr); code = m.group(1) if m else ('exit%d' % r.returncode)
    verdict = None if expect is None else (code == expect)
    msg = ((payload or {}).get('diagnostic') or {}).get('message', '') if isinstance(payload, dict) else ''
    rec = {'label': label, 'command': [c.replace(HOME, '~') for c in cmd], 'exit': r.returncode, 'seconds': round(time.time() - t0, 2),
           'stdout': r.stdout[-4000:].replace(HOME, '~'), 'stderr': r.stderr[-1500:].replace(HOME, '~'), 'observed': code, 'message': msg[:300], 'expected': expect, 'as_expected': verdict}
    records.append(rec)
    print('%-70s exit=%d %5.1fs observed=%-22s expected=%-22s %s' % (label[:70], r.returncode, rec['seconds'], code, expect, '' if verdict is None else ('OK' if verdict else 'MISMATCH')))
    if msg and verdict is False: print('      message:', msg[:200])
    return payload, r
def note(label, ok, **kw):
    records.append({'label': label, 'as_expected': bool(ok), **kw}); print('%-70s %s' % (label[:70], 'OK' if ok else 'MISMATCH'), {k: (str(v)[:120]) for k, v in kw.items()})
def spec(name, obj):
    p = S / 'specs' / (name + '.json'); p.write_text(json.dumps(obj, indent=1)); return p

# ---------------- independent program with a dependency ----------------
(ROOT / 'helper.prm').write_text('module helper;\nfn apply(price: I64, pct: I64) -> I64 { return price * (100 - pct); }\n')
SHOP = ROOT / 'shop.prm'
SHOP.write_text('''module shop;
import helper;
fn clamp_discount(price: I64, pct: I64) -> Outcome<I64> {
  return if pct < 0 || pct > 100 { return Err<I64>("percent out of range"); } else {
    return Ok<I64>(helper::apply(price, pct)); };
}
fn tricky(x: I64) -> I64 { return if x == 7 { return 0; } else { return x; }; }
fn shadow(x: I64) -> I64 { let x = x + 1; let y = x * 2; return y; }
fn arms(x: I64) -> I64 { return if x > 0 { let y = x * 2; return y; } else { return 0 - x; }; }
fn lazy(x: I64) -> Bool { return false && x + 1 == 0; }
fn eager(x: I64) -> Bool { return true && x + 1 == 0; }
fn same(name: Text) -> Bool { return name == "\U0001F702é"; }
fn echo(name: Text) -> Text { return name; }
fn neg(x: I64) -> I64 { return -x; }
fn dec(x: I64) -> I64 { return x - 1; }
fn unused(x: I64) -> I64 { let dead = x + 1; return x; }
fn k(a: I64, b: I64) -> I64 { return a; }
fn drop_second(x: I64) -> I64 { return k(x, x + 1); }
fn flag(b: Bool) -> Bool { return !b; }
fn count(n: I64) -> I64 { return if n <= 0 { return 0; } else { return count(n - 1) + 1; }; }
task leak(name: Text) -> Outcome<Text> effects [file.read] { return read_text(name); }
''')
clamp_expected = {"if": {"op": "lt", "args": [{"input": "pct"}, 0]}, "then": {"err": "percent out of range"},
                  "else": {"if": {"op": "gt", "args": [{"input": "pct"}, 100]}, "then": {"err": "percent out of range"},
                           "else": {"ok": {"op": "mul", "args": [{"input": "price"}, {"op": "sub", "args": [100, {"input": "pct"}]}]}}}}
base = {"schema": "primordial-contract-1", "entry": "clamp_discount", "inputs": {"price": {"min": 0}, "pct": {}}, "output": {"ok": {"min": 0}}, "expected": clamp_expected}
DOM = {"kind": "finite", "domains": {"price": [0, 1, 50, 1000], "pct": [-1, 0, 50, 100, 101]}}
SPEC_PROOF = spec('clamp_proof', {**base, "proof": DOM})
SPEC_WRONG_PROOF = spec('clamp_wrong_proof', {**base, "proof": DOM, "expected": {**clamp_expected, "else": {**clamp_expected["else"], "else": {"ok": {"input": "price"}}}}})
SPEC_BAD_OUTREF = spec('clamp_bad_outref', {**base, "proof": DOM, "output": {"ok": {"min": 1}}})
tricky_base = {"schema": "primordial-contract-1", "entry": "tricky", "inputs": {"x": {}}, "output": {}, "expected": {"input": "x"}}
SPEC_TRICKY_HIDDEN = spec('tricky_wrong_hidden', {**tricky_base, "proof": {"kind": "finite", "domains": {"x": [0, 1, 2, 3]}}})
SPEC_TRICKY_CAUGHT = spec('tricky_wrong_caught', {**tricky_base, "proof": {"kind": "finite", "domains": {"x": [0, 7]}}})
AUTH = S / 'authority'; AUTH2 = S / 'authority2'
cli('init-authority', 'init-authority', '--authority-dir', AUTH, expect='authority_created')
cli('init-authority 2', 'init-authority', '--authority-dir', AUTH2, expect='authority_created')
key = AUTH / 'signing.key'; SECRET = key.read_bytes()
note('authority modes 0700/0600, 32-byte key', (AUTH.stat().st_mode & 0o777) == 0o700 and (key.stat().st_mode & 0o777) == 0o600 and len(SECRET) == 32)

def chk(label, inputs, spec_path, name, expect=None, src=SHOP, root=ROOT, auth=AUTH, lean=LEAN):
    extra = ('--lean', lean) if lean else ()
    return cli(label, 'check', src, '--root', root, '--spec', spec_path, '--authority-dir', auth, '--approval-name', name, '--inputs', inputs if isinstance(inputs, str) else json.dumps(inputs), *extra, expect=expect)
def approve(label, spec_path, name, expect=None, src=SHOP, root=ROOT, auth=AUTH, lean=LEAN):
    extra = ('--lean', lean) if lean else ()
    return cli(label, 'approve', src, '--root', root, '--spec', spec_path, '--authority-dir', auth, '--approval-name', name, *extra, expect=expect)
def prove(label, spec_path, expect=None, src=SHOP, root=ROOT, lean=LEAN, output=None):
    extra = ('--output', output) if output else ()
    return cli(label, 'prove', src, '--root', root, '--spec', spec_path, '--lean', lean, *extra, expect=expect)

# ---------------- 1. proof-backed happy path on my program ----------------
p, _ = prove('prove clamp (20 points, real Lean)', SPEC_PROOF, expect='proved')
note('prove result: 20 cases, scope label, 20 axiom lines all propext/none', bool(p) and p.get('cases') == 20 and p.get('scope') == 'exact finite input product only'
     and len(re.findall(r"'PrimordialContract\.obligation_\d+' (?:depends on axioms: \[propext\]|does not depend on any axioms)", p.get('axiom_output', ''))) == 20
     and 'sorryAx' not in p.get('axiom_output', '') and p.get('lean_sha256') == hashlib.sha256(Path(LEAN).read_bytes()).hexdigest(), cases=p and p.get('cases'), lean_sha=p and p.get('lean_sha256'))
p, _ = approve('approve clamp-proof (real Lean)', SPEC_PROOF, 'clamp-proof', expect='approved')
PROOF_APPROVAL = AUTH / 'clamp-proof.json'; proof_env = json.loads(PROOF_APPROVAL.read_text())
note('approval binds proof_sha256/lean_sha256/cases and verifier_hash', isinstance(proof_env['payload'].get('proof'), dict) and proof_env['payload']['proof']['cases'] == 20 and set(proof_env['payload']['proof']) >= {'proof_sha256', 'lean_sha256', 'cases'}, proof=proof_env['payload']['proof'] if 'proof' in proof_env['payload'] else None, verifier_hash=proof_env['payload'].get('verifier_hash'))
note('approval file contains no key material and no secret hex', SECRET.hex() not in PROOF_APPROVAL.read_text() and sorted(proof_env) == ['payload', 'signature'])
p, _ = chk('check in-domain 50/50 -> Ok 2500, proof_applies_to_input true', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='contract_checked')
note('value Ok 2500 and proof_applies_to_input true', bool(p) and p.get('value') == {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [2500]} and p.get('proof_applies_to_input') is True and p.get('proof_scope') == 'exact finite input product only', got=p)
p, _ = chk('check in-domain 1000/101 -> Err, proof_applies true', {'price': 1000, 'pct': 101}, SPEC_PROOF, 'clamp-proof', expect='contract_checked')
note('Err value and proof_applies_to_input true', bool(p) and p['value']['tag'] == 'Err' and p['proof_applies_to_input'] is True, got=p)
p, _ = chk('check OUT-of-domain 7/10 -> Ok 630, proof_applies_to_input false', {'price': 7, 'pct': 10}, SPEC_PROOF, 'clamp-proof', expect='contract_checked')
note('out-of-domain reported explicitly (false) while runtime check passes', bool(p) and p['value']['values'] == [630] and p['proof_applies_to_input'] is False, got=p)
p, _ = chk('check partial-domain 50/10 (price in, pct out) -> false', {'price': 50, 'pct': 10}, SPEC_PROOF, 'clamp-proof', expect='contract_checked')
note('partial domain membership counts as not covered', bool(p) and p['proof_applies_to_input'] is False)
chk('check price -1 -> input refinement', {'price': -1, 'pct': 10}, SPEC_PROOF, 'clamp-proof', expect='E_REFINEMENT')
chk('check proof-bearing without --lean -> E_PROOF_TOOL', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='E_PROOF_TOOL', lean=None)
chk('check runtime overflow pct=MAX -> E_OVERFLOW (outside domain, inside refinement)', {'price': 2, 'pct': 9223372036854775807}, SPEC_PROOF, 'clamp-proof', expect='E_OVERFLOW')

# ---------------- 2. kernel rejection of wrong spec / wrong code / wrong output refinement ----------------
p, _ = prove('prove WRONG spec (expected ok price) -> kernel rejects', SPEC_WRONG_PROOF, expect='E_CONTRACT_PROOF')
note('rejection message carries Lean output naming a failing obligation', bool(p) and 'obligation_' in (p.get('diagnostic') or {}).get('message', '') and 'decide' in (p.get('diagnostic') or {}).get('message', ''), msg=(p or {}).get('diagnostic', {}).get('message', '')[:200])
approve('approve WRONG spec with proof -> refused, no approval file', SPEC_WRONG_PROOF, 'clamp-wrong-proof', expect='E_CONTRACT_PROOF')
note('no approval file after refused proof approve', not (AUTH / 'clamp-wrong-proof.json').exists())
prove('prove output refinement ok.min 1 violated at pct 100 (Ok 0) -> kernel rejects', SPEC_BAD_OUTREF, expect='E_CONTRACT_PROOF')
# wrong code: edit the dependency so the implementation disagrees with a correct spec
helper = (ROOT / 'helper.prm').read_text(); (ROOT / 'helper.prm').write_text(helper.replace('100 - pct', '99 - pct'))
prove('prove with WRONG CODE (helper 99-pct) against correct spec -> kernel rejects', SPEC_PROOF, expect='E_CONTRACT_PROOF')
chk('check after dependency edit: approval invalid BEFORE Lean (program_hash)', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='E_CONTRACT_APPROVAL')
(ROOT / 'helper.prm').write_text(helper)
chk('restored dependency -> check valid again', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='contract_checked')
# finite points hide a defect outside the domain
p, _ = approve('approve tricky with WRONG spec, domain [0..3] avoids x=7 -> PROVED (finite points only)', SPEC_TRICKY_HIDDEN, 'tricky-hidden', expect='approved')
chk('tricky-hidden x=2 (in domain) ok', {'x': 2}, SPEC_TRICKY_HIDDEN, 'tricky-hidden', expect='contract_checked')
p, _ = chk('tricky-hidden x=7 -> runtime E_CONTRACT_POST despite kernel proof', {'x': 7}, SPEC_TRICKY_HIDDEN, 'tricky-hidden', expect='E_CONTRACT_POST')
prove('tricky with domain [0,7] -> kernel rejects obligation_2', SPEC_TRICKY_CAUGHT, expect='E_CONTRACT_PROOF')

# ---------------- 3. roadmap application: inventory.reserve_stock ----------------
INV_SPEC = LANG / 'proofs/examples/inventory-reserve.json'; INV = LANG / 'apps/inventory.prm'; APPS = LANG / 'apps'
outp = S / 'inventory-proof.lean'
p, _ = prove('prove inventory (35 points) with --output', INV_SPEC, expect='proved', src=INV, root=APPS, output=outp)
receipt_sha = '42964955d4645fd9c8155ffc06aa45b2633798a894735f040cd0d696e2a2e55e'
note('inventory: 35 cases; proof_sha256 equals receipt and equals saved --output file hash', bool(p) and p.get('cases') == 35 and p.get('proof_sha256') == receipt_sha and outp.exists() and hashlib.sha256(outp.read_bytes()).hexdigest() == receipt_sha
     and len(re.findall(r"obligation_\d+' (?:depends on axioms: \[propext\]|does not depend on any axioms)", p.get('axiom_output', ''))) == 35, proof_sha256=p and p.get('proof_sha256'))
if outp.exists(): shutil.copy(outp, OUT / 'inventory-obligation-lean-checked.lean')
prove('prove inventory --output existing path -> refuses to overwrite', INV_SPEC, expect='E_HOST_IO', src=INV, root=APPS, output=outp)
note('--output file unchanged after refused overwrite', hashlib.sha256(outp.read_bytes()).hexdigest() == receipt_sha)
approve('approve inventory-v1 (proof-backed)', INV_SPEC, 'inventory-v1', expect='approved', src=INV, root=APPS)
p, _ = chk('inventory 5/2 -> Ok 3, proof_applies true', '{"stock":5,"amount":2}', INV_SPEC, 'inventory-v1', expect='contract_checked', src=INV, root=APPS)
note('inventory 5/2 value Ok 3 covered', bool(p) and p['value']['values'] == [3] and p['proof_applies_to_input'] is True, got=p)
p, _ = chk('inventory 4/2 -> Ok 2, proof_applies false (stock 4 not in domain)', '{"stock":4,"amount":2}', INV_SPEC, 'inventory-v1', expect='contract_checked', src=INV, root=APPS)
note('inventory 4/2 value Ok 2 not covered', bool(p) and p['value']['values'] == [2] and p['proof_applies_to_input'] is False, got=p)
p, _ = chk('inventory MAX/MAX -> Ok 0 covered (boundary)', '{"stock":9223372036854775807,"amount":9223372036854775807}', INV_SPEC, 'inventory-v1', expect='contract_checked', src=INV, root=APPS)
note('inventory boundary Ok 0', bool(p) and p['value']['values'] == [0] and p['proof_applies_to_input'] is True, got=p)
chk('inventory 0/MIN -> Err quantity must be positive', '{"stock":0,"amount":-9223372036854775808}', INV_SPEC, 'inventory-v1', expect='contract_checked', src=INV, root=APPS)
chk('inventory -1/2 -> E_REFINEMENT', '{"stock":-1,"amount":2}', INV_SPEC, 'inventory-v1', expect='E_REFINEMENT', src=INV, root=APPS)
# edited spec cannot self-approve: a spec copy with one changed domain value under the same approval name
inv = json.loads(INV_SPEC.read_text()); inv['proof']['domains']['stock'] = [0, 1, 2, 4, 9223372036854775807]
INV_EDIT = spec('inventory_edited', inv)
chk('edited inventory spec against inventory-v1 -> E_CONTRACT_APPROVAL (spec_hash)', '{"stock":4,"amount":2}', INV_EDIT, 'inventory-v1', expect='E_CONTRACT_APPROVAL', src=INV, root=APPS)
approve('edited spec under the SAME approval name -> cannot replace (O_EXCL)', INV_EDIT, 'inventory-v1', expect='E_HOST_IO', src=INV, root=APPS)
note('inventory-v1 approval bytes unchanged', json.loads((AUTH / 'inventory-v1.json').read_text())['payload']['spec_hash'] == hashlib.sha256(INV_SPEC.read_bytes()).hexdigest())

# ---------------- 4. Lean identity binding and forged proof metadata ----------------
WRAP = S / 'wrap'; WRAP.mkdir(); wrapper = WRAP / 'lean'
wrapper.write_text('#!/bin/sh\nexec "%s" "$@"\n' % LEAN); wrapper.chmod(0o755)
p, _ = chk('check with a pass-through WRAPPER of the genuine Lean (same output, other bytes) -> lean_sha256 mismatch', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='E_CONTRACT_APPROVAL', lean=str(wrapper))
note('mismatch names approved proof identity', bool(p) and 'proof identity' in (p.get('diagnostic') or {}).get('message', ''), msg=(p or {}).get('diagnostic', {}).get('message'))
link = WRAP / 'lean-link'; link.symlink_to(LEAN)
chk('check with a SYMLINK to the genuine Lean (resolves to same bytes) -> accepted', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='contract_checked', lean=str(link))
# forged proof metadata
def forged(name, env_obj): (AUTH / (name + '.json')).write_text(json.dumps(env_obj))
t = json.loads(json.dumps(proof_env)); t['payload']['proof']['cases'] = 21; forged('forge-cases', t)
chk('forged: proof.cases edited, signature kept -> signature mismatch', {'price': 50, 'pct': 50}, SPEC_PROOF, 'forge-cases', expect='E_CONTRACT_APPROVAL')
t = json.loads(json.dumps(proof_env)); t['payload']['proof']['proof_sha256'] = '0' * 64; t['signature'] = hmac.new(SECRET, canonical(t['payload']), hashlib.sha256).hexdigest(); forged('keyholder-wrong-proofsha', t)
p, _ = chk('key-holder misuse: valid signature over wrong proof_sha256 -> proof identity mismatch', {'price': 50, 'pct': 50}, SPEC_PROOF, 'keyholder-wrong-proofsha', expect='E_CONTRACT_APPROVAL')
t = json.loads(json.dumps(proof_env)); t['payload']['proof'] = None; t['signature'] = hmac.new(SECRET, canonical(t['payload']), hashlib.sha256).hexdigest(); forged('keyholder-noproof', t)
chk('key-holder misuse: proof-bearing spec approved with proof=null -> missing proof metadata', {'price': 50, 'pct': 50}, SPEC_PROOF, 'keyholder-noproof', expect='E_CONTRACT_APPROVAL')
t = json.loads(json.dumps(proof_env)); t['payload']['proof']['lean_sha256'] = hashlib.sha256(wrapper.read_bytes()).hexdigest(); t['signature'] = hmac.new(SECRET, canonical(t['payload']), hashlib.sha256).hexdigest(); forged('keyholder-wrapper-lean', t)
chk('key-holder binds the wrapper sha: check with wrapper passes (host chooses its Lean; TCB)', {'price': 50, 'pct': 50}, SPEC_PROOF, 'keyholder-wrapper-lean', expect='contract_checked', lean=str(wrapper))
shutil.copy(PROOF_APPROVAL, AUTH2 / 'clamp-proof.json')
chk('proof approval copied into another authority -> signature mismatch', {'price': 50, 'pct': 50}, SPEC_PROOF, 'clamp-proof', expect='E_CONTRACT_APPROVAL', auth=AUTH2)
t = json.loads(json.dumps(proof_env)); t['payload']['verifier_hash'] = '1' * 64; t['signature'] = hmac.new(SECRET, canonical(t['payload']), hashlib.sha256).hexdigest(); forged('keyholder-other-verifier', t)
chk('approval signed for another verifier identity -> E_CONTRACT_APPROVAL (verifier_hash)', {'price': 50, 'pct': 50}, SPEC_PROOF, 'keyholder-other-verifier', expect='E_CONTRACT_APPROVAL')
# receipt-era approval cannot be valid in this working tree: verifier identity drifted (checker/evaluator edited by another lane)
t = json.loads(json.dumps(proof_env)); t['payload']['verifier_hash'] = 'facdf8a8b025b9ea503fce4f4961f58d29103bb193b63470bc8db17c32dd7e9f'; t['signature'] = hmac.new(SECRET, canonical(t['payload']), hashlib.sha256).hexdigest(); forged('receipt-era-verifier', t)
p, _ = chk('approval with the receipt-era verifier_hash (HEAD files) -> invalid in this working tree', {'price': 50, 'pct': 50}, SPEC_PROOF, 'receipt-era-verifier', expect='E_CONTRACT_APPROVAL')
note('message names verifier_hash', bool(p) and 'verifier_hash' in (p.get('diagnostic') or {}).get('message', ''), msg=(p or {}).get('diagnostic', {}).get('message'))
# hard links (earlier lane's untested limit)
hl = AUTH / 'hardlink.json'; os.link(PROOF_APPROVAL, hl)
chk('approval reached through a HARD LINK (same inode, not a symlink) -> accepted (indistinguishable)', {'price': 50, 'pct': 50}, SPEC_PROOF, 'hardlink', expect='contract_checked')
hk = S / 'key-hardlink'; os.link(key, hk)
note('signing key hard link outside authority dir keeps 0600 and same bytes (host-level, not language-level exposure)', hk.read_bytes() == SECRET and (hk.stat().st_mode & 0o777) == 0o600)
hk.unlink()

# ---------------- 5. model-vs-evaluator agreement under Lean (fresh points) ----------------
def pair(label, entry, inputs_ref, out_ref, expected, domains, probe_inputs, want_prove='proved', want_check='contract_checked', want_value=None):
    sp = spec('pair_' + entry, {"schema": "primordial-contract-1", "entry": entry, "inputs": inputs_ref, "output": out_ref, "expected": expected, "proof": {"kind": "finite", "domains": domains}})
    prove('[%s] prove %s' % (label, entry), sp, expect=want_prove)
    if want_prove == 'proved':
        approve('[%s] approve %s' % (label, entry), sp, 'pair-' + entry, expect='approved')
        p, _ = chk('[%s] check %s %s' % (label, entry, json.dumps(probe_inputs)), probe_inputs, sp, 'pair-' + entry, expect=want_check)
        if want_value is not None: note('[%s] value %r' % (label, want_value), bool(p) and p.get('value') == want_value, got=p and p.get('value'))
pair('shadowed lets', 'shadow', {'x': {}}, {}, {"op": "mul", "args": [{"op": "add", "args": [{"input": "x"}, 1]}, 2]}, {'x': [3, -1, 0]}, {'x': 3}, want_value=8)
pair('if-arm block let', 'arms', {'x': {}}, {}, {"if": {"op": "gt", "args": [{"input": "x"}, 0]}, "then": {"op": "mul", "args": [{"input": "x"}, 2]}, "else": {"op": "sub", "args": [0, {"input": "x"}]}}, {'x': [-3, 0, 5]}, {'x': -3}, want_value=3)
pair('lazy &&', 'lazy', {'x': {}}, {}, False, {'x': [9223372036854775807, 0]}, {'x': 9223372036854775807}, want_value=False)
pair('eager && faults at MAX', 'eager', {'x': {}}, {}, False, {'x': [9223372036854775807]}, {'x': 9223372036854775807}, want_prove='E_CONTRACT_PROOF')
pair('Text equality astral', 'same', {'name': {}}, {}, {"op": "eq", "args": [{"input": "name"}, "\U0001F702é"]}, {'name': ["\U0001F702é", "abc", "", "é\U0001F702"]}, {'name': "\U0001F702é"}, want_value=True)
pair('Text length refinement astral', 'echo', {'name': {'max_length': 2}}, {'max_length': 2}, {"input": "name"}, {'name': ["\U0001F702é", "ab", "\u0000"]}, {'name': "\U0001F702é"}, want_value="\U0001F702é")
pair('negate MIN faults', 'neg', {'x': {}}, {}, {"op": "sub", "args": [0, {"input": "x"}]}, {'x': [-9223372036854775808]}, {'x': -9223372036854775808}, want_prove='E_CONTRACT_PROOF')
pair('negate ok', 'neg', {'x': {}}, {}, {"op": "sub", "args": [0, {"input": "x"}]}, {'x': [-9223372036854775807, 5]}, {'x': -9223372036854775808}, want_check='E_OVERFLOW')
pair('dec MIN faults', 'dec', {'x': {}}, {}, {"op": "sub", "args": [{"input": "x"}, 1]}, {'x': [-9223372036854775808]}, {'x': 0}, want_prove='E_CONTRACT_PROOF')
pair('unused faulting let is strict', 'unused', {'x': {}}, {}, {"input": "x"}, {'x': [9223372036854775807]}, {'x': 1}, want_prove='E_CONTRACT_PROOF')
pair('unused faulting argument is strict', 'drop_second', {'x': {}}, {}, {"input": "x"}, {'x': [9223372036854775807]}, {'x': 1}, want_prove='E_CONTRACT_PROOF')
pair('Bool not', 'flag', {'b': {}}, {}, {"if": {"input": "b"}, "then": False, "else": True}, {'b': [True, False]}, {'b': True}, want_value=False)
# spec-side overflow in expected: Lean side faults, Python side E_CONTRACT_PREDICATE
sp = spec('spec_overflow', {"schema": "primordial-contract-1", "entry": "tricky", "inputs": {"x": {}}, "output": {}, "expected": {"op": "add", "args": [{"input": "x"}, 1]}, "proof": {"kind": "finite", "domains": {"x": [9223372036854775806]}}})
prove('expected-term overflow at MAX-1+1? (no: MAX-1+1 = MAX, fine but != tricky) -> rejected', sp, expect='E_CONTRACT_PROOF')
sp = spec('spec_overflow2', {"schema": "primordial-contract-1", "entry": "tricky", "inputs": {"x": {}}, "output": {}, "expected": {"op": "add", "args": [{"input": "x"}, 1]}})
approve('approve runtime-only spec whose expected overflows at MAX', sp, 'spec-overflow', expect='approved')
chk('check x=MAX: expected term overflow -> E_CONTRACT_PREDICATE', {'x': 9223372036854775807}, sp, 'spec-overflow', expect='E_CONTRACT_PREDICATE', lean=None)

# ---------------- 6. translator refusals now reached WITH the real Lean path ----------------
for label, entry, inputs, exp in [('recursive fn', 'count', {'n': {}}, 'E_CONTRACT_RECURSION'), ('task entry with file.read effect', 'leak', {'name': {}}, 'E_CONTRACT_UNSUPPORTED')]:
    sp = spec('neg_' + entry, {"schema": "primordial-contract-1", "entry": entry, "inputs": inputs, "output": {}, "expected": {"input": list(inputs)[0]}, "proof": {"kind": "finite", "domains": {k: [1] if k == 'n' else ['a'] for k in inputs}}})
    prove('prove refuses: ' + label, sp, expect=exp)
sp = spec('neg_leak_noproof', {"schema": "primordial-contract-1", "entry": "leak", "inputs": {"name": {}}, "output": {}, "expected": {"input": "name"}})
approve('approve effectful task as entry (secret-reading attempt) -> refused', sp, 'leak', expect='E_CONTRACT_UNSUPPORTED', lean=None)
sp = spec('limit129', {**base, "proof": {"kind": "finite", "domains": {"price": list(range(43)), "pct": [0, 1, 2]}}})
prove('129 points -> E_CONTRACT_LIMIT before Lean', sp, expect='E_CONTRACT_LIMIT')
sp = spec('limit128', {**base, "proof": {"kind": "finite", "domains": {"price": list(range(32)), "pct": [0, 1, 2, 3]}}})
p, _ = prove('128 points -> proved (timing recorded)', sp, expect='proved')
sp = spec('surrogate', {**tricky_base, "expected": {"if": {"op": "eq", "args": [{"input": "x"}, "\ud800"]}, "then": 1, "else": {"input": "x"}}, "proof": {"kind": "finite", "domains": {"x": [1]}}})
(S / 'specs/surrogate.json').write_text('{"schema":"primordial-contract-1","entry":"tricky","inputs":{"x":{}},"output":{},"expected":{"if":{"op":"eq","args":[{"input":"x"},"\\ud800"]},"then":1,"else":{"input":"x"}},"proof":{"kind":"finite","domains":{"x":[1]}}}')
prove('lone surrogate in spec text -> schema refusal before Lean', S / 'specs/surrogate.json', expect='E_CONTRACT_SCHEMA')

# ---------------- 7. concurrency and interruption under real Lean ----------------
def one(i):
    r = subprocess.run([PY, '-m', 'primordial', 'contract', 'approve', str(SHOP), '--root', str(ROOT), '--spec', str(SPEC_PROOF), '--authority-dir', str(AUTH), '--approval-name', 'race-proof', '--lean', LEAN, '--json'], capture_output=True, text=True, env=ENV, cwd=S / 'cwd')
    try: d = json.loads(r.stdout); return r.returncode, (d.get('diagnostic') or {}).get('code') or d.get('status')
    except Exception: return r.returncode, r.stderr[-100:]
with ThreadPoolExecutor(8) as ex: results = list(ex.map(one, range(8)))
wins = sum(1 for rc, c in results if rc == 0 and c == 'approved')
note('8 concurrent proof-backed approves, one name -> exactly one approved, rest E_HOST_IO', wins == 1 and all(c in {'approved', 'E_HOST_IO'} for _, c in results), results=results)
chk('race-proof winner verifies', {'price': 50, 'pct': 50}, SPEC_PROOF, 'race-proof', expect='contract_checked')
# interruption while Lean runs: SIGINT then SIGKILL variants
before = set(p.name for p in Path('/tmp').glob('primordial-proof-*')) | set(p.name for p in Path(os.environ.get('TMPDIR', '/tmp')).glob('primordial-proof-*'))
for sig, label in ((signal.SIGINT, 'SIGINT'), (signal.SIGKILL, 'SIGKILL')):
    name = 'interrupted-' + label.lower()
    proc = subprocess.Popen([PY, '-m', 'primordial', 'contract', 'approve', str(SHOP), '--root', str(ROOT), '--spec', str(SPEC_PROOF), '--authority-dir', str(AUTH), '--approval-name', name, '--lean', LEAN, '--json'], env=ENV, cwd=S / 'cwd', stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(1.2); proc.send_signal(sig); out, err = proc.communicate(timeout=60)
    after = set(p.name for p in Path(os.environ.get('TMPDIR', '/tmp')).glob('primordial-proof-*'))
    note('%s during Lean: no approval file written; exit %d' % (label, proc.returncode), not (AUTH / (name + '.json')).exists(), exit=proc.returncode, stderr_tail=err[-200:], new_tmpdirs=sorted(after - before))
    approve('after %s the same name can still be approved (nothing half-written)' % label, SPEC_PROOF, name, expect='approved')
# truncated approval file for a proof-backed approval (simulated half write)
(AUTH / 'trunc-proof.json').write_text(PROOF_APPROVAL.read_text()[:len(PROOF_APPROVAL.read_text()) // 2])
chk('truncated proof approval -> E_CONTRACT_SCHEMA', {'price': 50, 'pct': 50}, SPEC_PROOF, 'trunc-proof', expect='E_CONTRACT_SCHEMA')

# ---------------- 8. secret never appears in any output ----------------
leak_labels = [r['label'] for r in records if 'stdout' in r and (SECRET.hex() in r['stdout'] + r['stderr'])]
note('HMAC secret hex never appears in any CLI stdout/stderr (%d invocations)' % sum(1 for r in records if 'stdout' in r), not leak_labels, leaking=leak_labels)
all_files = list(AUTH.glob('*.json')) + list(AUTH2.glob('*.json')) + [outp]
note('secret hex absent from every approval/proof file written', not any(SECRET.hex() in f.read_text(errors='replace') for f in all_files if f.exists()))

summary = {'total_scenarios': sum(1 for r in records if r.get('as_expected') is not None), 'mismatches': [r['label'] for r in records if r.get('as_expected') is False],
           'lean_sha256': hashlib.sha256(Path(LEAN).read_bytes()).hexdigest()}
print(json.dumps(summary, indent=1))
json.dump({'summary': summary, 'records': records}, open(OUT / 'contract-cli-lean.json', 'w'), indent=1)
