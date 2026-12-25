import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Adversarial exercise of the real `primordial contract` CLI on an independent program.
Every scenario records the command, exit code, stdout/stderr, my expectation and a verdict.
No Lean is available on this host: every proof-bearing path is expected to fail closed."""
import json, os, re, shutil, stat, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

PY = HOME + '/.local/bin/python3.11'
LANG = Path(HOME + '/Documents/primordial/language')
OUT = LANG / 'validation/proofs_scrutiny_r1'
S = Path('/private/tmp/proofs_scrutiny_r1/cli')
if S.exists(): shutil.rmtree(S)
ROOT = S / 'root'; ROOT.mkdir(parents=True)
(S / 'specs').mkdir(); (S / 'cwd').mkdir()
ENV = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH'}}
ENV['PYTHONPATH'] = str(LANG)
records = []

def cli(label, *args, expect=None, env=None, cwd=S / 'cwd', retry_import=True):
    cmd = [PY, '-m', 'primordial', 'contract', *map(str, args), '--json']
    r = subprocess.run(cmd, capture_output=True, text=True, env=env or ENV, cwd=cwd, timeout=120)
    if retry_import and r.returncode and ('ImportError' in r.stderr or 'ModuleNotFoundError' in r.stderr):
        time.sleep(60); r = subprocess.run(cmd, capture_output=True, text=True, env=env or ENV, cwd=cwd, timeout=120)
    code = None
    try:
        payload = json.loads(r.stdout) if r.stdout.strip() else None
        if isinstance(payload, dict): code = (payload.get('diagnostic') or {}).get('code') or payload.get('code') or payload.get('status')
    except ValueError:
        payload = None
    if code is None:
        m = re.search(r'\b(E_[A-Z_]+)\b', r.stdout + r.stderr); code = m.group(1) if m else ('exit%d' % r.returncode)
    verdict = None if expect is None else (code == expect)
    rec = {'label': label, 'command': [c.replace(HOME, '~') for c in cmd], 'exit': r.returncode,
           'stdout': r.stdout[-3000:], 'stderr': r.stderr[-1500:], 'observed': code, 'expected': expect, 'as_expected': verdict}
    records.append(rec)
    print('%-58s exit=%d observed=%-24s expected=%-24s %s' % (label, r.returncode, code, expect, '' if verdict is None else ('OK' if verdict else 'MISMATCH')))
    return payload, r

def spec(name, obj):
    p = S / 'specs' / (name + '.json'); p.write_text(json.dumps(obj, indent=1)); return p

# ---------- my own program with a dependency ----------
(ROOT / 'helper.prm').write_text('module helper;\nfn apply(price: I64, pct: I64) -> I64 { return price * (100 - pct); }\n')
(ROOT / 'unrelated.prm').write_text('module unrelated;\nfn nothing(x: I64) -> I64 { return x; }\n')
SHOP = ROOT / 'shop.prm'
SHOP.write_text('''module shop;
import helper;
fn clamp_discount(price: I64, pct: I64) -> Outcome<I64> {
  return if pct < 0 || pct > 100 { return Err<I64>("percent out of range"); } else {
    return Ok<I64>(helper::apply(price, pct)); };
}
fn tricky(x: I64) -> I64 { return if x == 7 { return 0; } else { return x; }; }
fn greet(name: Text) -> Text { return text_concat("hi ", name); }
fn half(x: I64) -> I64 { return x / 2; }
fn count(n: I64) -> I64 { return if n <= 0 { return 0; } else { return count(n - 1) + 1; }; }
fn before(a: Text, b: Text) -> Bool { return a < b; }
task leak(name: Text) -> Outcome<Text> effects [file.read] { return read_text(name); }
''')
clamp_expected = {"if": {"op": "lt", "args": [{"input": "pct"}, 0]}, "then": {"err": "percent out of range"},
                  "else": {"if": {"op": "gt", "args": [{"input": "pct"}, 100]}, "then": {"err": "percent out of range"},
                           "else": {"ok": {"op": "mul", "args": [{"input": "price"}, {"op": "sub", "args": [100, {"input": "pct"}]}]}}}}
base = {"schema": "primordial-contract-1", "entry": "clamp_discount", "inputs": {"price": {"min": 0}, "pct": {}}, "output": {"ok": {"min": 0}}, "expected": clamp_expected}
SPEC = spec('clamp', base)
SPEC_PROOF = spec('clamp_proof', {**base, "proof": {"kind": "finite", "domains": {"price": [0, 1, 50, 1000], "pct": [-1, 0, 50, 100, 101]}}})
SPEC_WRONG = spec('clamp_wrong', {**base, "expected": {**clamp_expected, "else": {**clamp_expected["else"], "else": {"ok": {"input": "price"}}}}})
SPEC_TRICKY = spec('tricky_wrong', {"schema": "primordial-contract-1", "entry": "tricky", "inputs": {"x": {}}, "output": {}, "expected": {"input": "x"}})
SPEC_TRICKY_PROOF = spec('tricky_wrong_proof', {**json.loads(SPEC_TRICKY.read_text()), "proof": {"kind": "finite", "domains": {"x": [0, 1, 2, 3]}}})
AUTH = S / 'authority'; AUTH2 = S / 'authority2'

# A. authority creation
cli('init-authority', 'init-authority', '--authority-dir', AUTH, expect='authority_created')
st = (AUTH).stat(); key = AUTH / 'signing.key'
records.append({'label': 'authority-permissions', 'dir_mode': oct(st.st_mode & 0o777), 'key_mode': oct(key.stat().st_mode & 0o777), 'key_bytes': key.stat().st_size,
                'as_expected': (st.st_mode & 0o777) == 0o700 and (key.stat().st_mode & 0o777) == 0o600 and key.stat().st_size == 32})
print('authority dir/key modes', oct(st.st_mode & 0o777), oct(key.stat().st_mode & 0o777), key.stat().st_size)
SECRET = key.read_bytes()
cli('init-authority twice (must not replace key)', 'init-authority', '--authority-dir', AUTH, expect='E_HOST_IO')
records.append({'label': 'key unchanged after second init', 'as_expected': key.read_bytes() == SECRET})
cli('init-authority second', 'init-authority', '--authority-dir', AUTH2, expect='authority_created')
INROOT = ROOT / 'auth_in_root'; cli('init-authority inside implementation root', 'init-authority', '--authority-dir', INROOT, expect='authority_created')
cli('approve with authority inside root', 'approve', SHOP, '--root', ROOT, '--spec', SPEC, '--authority-dir', INROOT, '--approval-name', 'x', expect='E_CONTRACT_AUTHORITY')
cli('approve with authority = ancestor of root', 'approve', SHOP, '--root', ROOT, '--spec', SPEC, '--authority-dir', S, '--approval-name', 'x', expect='E_CONTRACT_AUTHORITY')

# D/E/F. approve + check happy path (runtime-only contract, no proof)
appr, _ = cli('approve clamp-v1 (no proof)', 'approve', SHOP, '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'clamp-v1', expect='approved')
APPROVAL = AUTH / 'clamp-v1.json'; env_text = APPROVAL.read_text()
records.append({'label': 'approval file holds only payload+signature, no key material', 'keys': sorted(json.loads(env_text)), 'signature_hex64': bool(re.fullmatch(r'[0-9a-f]{64}', json.loads(env_text)['signature'])), 'secret_hex_in_file': SECRET.hex() in env_text, 'as_expected': sorted(json.loads(env_text)) == ['payload', 'signature'] and SECRET.hex() not in env_text})
def chk(label, inputs, spec_path=SPEC, name='clamp-v1', expect=None, src=SHOP, auth=AUTH, extra=()):
    return cli(label, 'check', src, '--root', ROOT, '--spec', spec_path, '--authority-dir', auth, '--approval-name', name, '--inputs', inputs if isinstance(inputs, str) else json.dumps(inputs), *extra, expect=expect)
p, _ = chk('check 500/10 -> Ok 45000', {'price': 500, 'pct': 10}, expect='contract_checked')
records.append({'label': 'check value 500/10', 'value': p and p.get('value'), 'proof_applies_to_input': p and p.get('proof_applies_to_input'), 'as_expected': bool(p) and p['value'] == {'$type': 'Outcome<I64>', 'tag': 'Ok', 'values': [45000]} and p['proof_applies_to_input'] is False and p['proof_scope'] is None})
p, _ = chk('check 500/101 -> Err (output refinement does not apply to Err)', {'price': 500, 'pct': 101}, expect='contract_checked')
records.append({'label': 'check value 500/101', 'value': p and p.get('value'), 'as_expected': bool(p) and p['value']['tag'] == 'Err' and p['value']['values'] == ['percent out of range']})
chk('check 0/100 -> Ok 0 (boundary)', {'price': 0, 'pct': 100}, expect='contract_checked')
chk('check price -1 -> input refinement', {'price': -1, 'pct': 10}, expect='E_REFINEMENT')
chk('check pct 9223372036854775807 (program overflow at runtime)', {'price': 2, 'pct': 9223372036854775807}, expect='E_OVERFLOW')
chk('check price "5" (wrong type)', {'price': '5', 'pct': 10}, expect='E_INPUT')
chk('check price true (bool is not I64)', {'price': True, 'pct': 10}, expect='E_INPUT')
chk('check price 5.0 (float)', {'price': 5.0, 'pct': 10}, expect='E_INPUT')
chk('check price 2**63 (outside I64)', '{"price": 9223372036854775808, "pct": 10}', expect='E_INPUT')
chk('check missing input', {'price': 5}, expect='E_CONTRACT_SCHEMA')
chk('check extra input', {'price': 5, 'pct': 1, 'bonus': 1}, expect='E_CONTRACT_SCHEMA')
chk('check inputs is a list', '[]', expect='E_CONTRACT_SCHEMA')
chk('check inputs not JSON', 'nope', expect='E_INPUT')
chk('check inputs deeply nested JSON', '[' * 200000 + ']' * 200000, expect='E_INPUT')
chk('check inputs NaN', '{"price": NaN, "pct": 1}', expect='E_INPUT')

# H. wrong specification on my program
cli('approve WRONG spec clamp-wrong (no proof; approval of a wrong spec is possible)', 'approve', SHOP, '--root', ROOT, '--spec', SPEC_WRONG, '--authority-dir', AUTH, '--approval-name', 'clamp-wrong', expect='approved')
chk('check against wrong spec -> postcondition failure', {'price': 500, 'pct': 10}, spec_path=SPEC_WRONG, name='clamp-wrong', expect='E_CONTRACT_POST')
chk('check wrong spec where it happens to agree (pct 0)', {'price': 500, 'pct': 0}, spec_path=SPEC_WRONG, name='clamp-wrong', expect='contract_checked')
cli('approve tricky-v1 (spec wrong only at x=7)', 'approve', SHOP, '--root', ROOT, '--spec', SPEC_TRICKY, '--authority-dir', AUTH, '--approval-name', 'tricky-v1', expect='approved')
chk('tricky x=3 agrees', {'x': 3}, spec_path=SPEC_TRICKY, name='tricky-v1', expect='contract_checked')
chk('tricky x=7 -> E_CONTRACT_POST', {'x': 7}, spec_path=SPEC_TRICKY, name='tricky-v1', expect='E_CONTRACT_POST')

# I. dependency edits
helper = (ROOT / 'helper.prm').read_text()
(ROOT / 'helper.prm').write_text(helper.replace('100 - pct', '99 - pct'))
chk('edited dependency (semantic) -> approval invalid', {'price': 500, 'pct': 10}, expect='E_CONTRACT_APPROVAL')
(ROOT / 'helper.prm').write_text(helper + '\n// comment\n')
chk('edited dependency (comment only) -> approval invalid', {'price': 500, 'pct': 10}, expect='E_CONTRACT_APPROVAL')
(ROOT / 'helper.prm').write_text(helper)
(ROOT / 'unrelated.prm').write_text('module unrelated;\nfn nothing(x: I64) -> I64 { return x + 1; }\n')
chk('edited NON-imported sibling -> approval still valid (closure only)', {'price': 500, 'pct': 10}, expect='contract_checked')
src = SHOP.read_text(); SHOP.write_text(src.replace('"percent out of range"', '"percent  out of range"', 1))
chk('edited program text -> approval invalid', {'price': 500, 'pct': 10}, expect='E_CONTRACT_APPROVAL')
SHOP.write_text(src)
# J. spec edits
SPEC_WS = S / 'specs' / 'clamp_ws.json'; SPEC_WS.write_text(SPEC.read_text() + '\n')
chk('spec whitespace edit -> approval invalid', {'price': 500, 'pct': 10}, spec_path=SPEC_WS, expect='E_CONTRACT_APPROVAL')
chk('restored program/spec -> approval valid again', {'price': 500, 'pct': 10}, expect='contract_checked')

# K. forged / tampered approvals
env = json.loads(env_text)
def forged(name, envelope_text):
    (AUTH / (name + '.json')).write_text(envelope_text)
forged('forge-sig', json.dumps({'payload': env['payload'], 'signature': 'ab' * 32}))
chk('forged: random signature', {'price': 500, 'pct': 10}, name='forge-sig', expect='E_CONTRACT_APPROVAL')
forged('forge-upper', json.dumps({'payload': env['payload'], 'signature': env['signature'].upper()}))
chk('forged: uppercase hex of valid signature', {'price': 500, 'pct': 10}, name='forge-upper', expect='E_CONTRACT_APPROVAL')
tampered = json.loads(env_text); tampered['payload']['program_hash'] = '0' * 64
forged('forge-hash', json.dumps(tampered))
chk('forged: payload program_hash edited, signature kept', {'price': 500, 'pct': 10}, name='forge-hash', expect='E_CONTRACT_APPROVAL')
import hmac, hashlib
def canonical(v): return json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
attacker_key = os.urandom(32)
forged('forge-ownkey', json.dumps({'payload': env['payload'], 'signature': hmac.new(attacker_key, canonical(env['payload']), hashlib.sha256).hexdigest()}))
chk('forged: valid payload signed with attacker key', {'price': 500, 'pct': 10}, name='forge-ownkey', expect='E_CONTRACT_APPROVAL')
shutil.copy(APPROVAL, AUTH2 / 'clamp-v1.json')
chk('approval copied into another authority (different key)', {'price': 500, 'pct': 10}, auth=AUTH2, expect='E_CONTRACT_APPROVAL')
forged('forge-extra', json.dumps({**env, 'note': 'x'}))
chk('envelope with extra field', {'price': 500, 'pct': 10}, name='forge-extra', expect='E_CONTRACT_SCHEMA')
(AUTH / 'trunc.json').write_text(env_text[: len(env_text) // 2])
chk('truncated approval (interrupted write)', {'price': 500, 'pct': 10}, name='trunc', expect='E_CONTRACT_SCHEMA')
(AUTH / 'link.json').symlink_to(APPROVAL)
chk('approval is a symlink to a valid approval', {'price': 500, 'pct': 10}, name='link', expect='E_CONTRACT_AUTHORITY')
chk('approval name traversal ../clamp-v1', {'price': 500, 'pct': 10}, name='../clamp-v1', expect='E_CONTRACT_AUTHORITY')
chk('approval name 65 chars', {'price': 500, 'pct': 10}, name='a' * 65, expect='E_CONTRACT_AUTHORITY')
chk('approval name missing file', {'price': 500, 'pct': 10}, name='does-not-exist', expect='E_HOST_IO')
# payload mutation that keeps canonical form but semantics key swapped: proof=None vs {} on no-proof spec needs a valid signature -> only key holder; show it is rejected anyway when signed with the real key (host misuse)
mis = {**env['payload'], 'proof': {'proof_sha256': 'x', 'lean_sha256': 'y', 'cases': 1}}
forged('host-misuse-proof', json.dumps({'payload': mis, 'signature': hmac.new(SECRET, canonical(mis), hashlib.sha256).hexdigest()}))
chk('key-holder signs no-proof spec with proof metadata -> unexpected proof', {'price': 500, 'pct': 10}, name='host-misuse-proof', expect='E_CONTRACT_APPROVAL')

# authority permission tampering
os.chmod(AUTH, 0o750); chk('authority dir 0750', {'price': 500, 'pct': 10}, expect='E_CONTRACT_AUTHORITY'); os.chmod(AUTH, 0o700)
os.chmod(key, 0o640); chk('signing key 0640', {'price': 500, 'pct': 10}, expect='E_CONTRACT_AUTHORITY'); os.chmod(key, 0o600)
key.rename(AUTH / 'real.key'); key.symlink_to(AUTH / 'real.key')
chk('signing key is a symlink', {'price': 500, 'pct': 10}, expect='E_CONTRACT_AUTHORITY')
key.unlink(); (AUTH / 'real.key').rename(key)
key.write_bytes(SECRET + b'x'); chk('signing key 33 bytes', {'price': 500, 'pct': 10}, expect='E_CONTRACT_AUTHORITY'); key.write_bytes(SECRET)
chk('authority restored', {'price': 500, 'pct': 10}, expect='contract_checked')

# L. duplicate / concurrent approvals
cli('approve same name twice', 'approve', SHOP, '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'clamp-v1', expect='E_CONTRACT_AUTHORITY')
records.append({'label': 'approval bytes unchanged after duplicate approve', 'as_expected': APPROVAL.read_text() == env_text})
def one(i):
    r = subprocess.run([PY, '-m', 'primordial', 'contract', 'approve', str(SHOP), '--root', str(ROOT), '--spec', str(SPEC), '--authority-dir', str(AUTH), '--approval-name', 'race', '--json'], capture_output=True, text=True, env=ENV, cwd=S / 'cwd')
    return r.returncode, r.stdout[:200]
with ThreadPoolExecutor(8) as ex: results = list(ex.map(one, range(8)))
wins = sum(1 for rc, out in results if rc == 0 and '"approved"' in out)
records.append({'label': 'concurrent approve x8 same name', 'results': results, 'successes': wins, 'as_expected': wins == 1})
print('concurrent approve successes:', wins, [rc for rc, _ in results])

# M. proof-bearing paths without Lean: must fail closed, never approve/check/prove
cli('approve proof-bearing spec without --lean', 'approve', SHOP, '--root', ROOT, '--spec', SPEC_PROOF, '--authority-dir', AUTH, '--approval-name', 'clamp-proof', expect='E_PROOF_TOOL')
records.append({'label': 'no approval file created for refused proof approve', 'as_expected': not (AUTH / 'clamp-proof.json').exists()})
cli('prove without --lean', 'prove', SHOP, '--root', ROOT, '--spec', SPEC_PROOF, expect='E_PROOF_TOOL')
cli('prove with --lean /usr/bin/true (wrong tool)', 'prove', SHOP, '--root', ROOT, '--spec', SPEC_PROOF, '--lean', '/usr/bin/true', expect='E_PROOF_TOOL')
cli('prove with --lean nonexistent path', 'prove', SHOP, '--root', ROOT, '--spec', SPEC_PROOF, '--lean', '/nonexistent/lean', expect='E_HOST_IO')
cli('prove with pinned (absent) Lean path', 'prove', SHOP, '--root', ROOT, '--spec', SPEC_PROOF, '--lean', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean', expect='E_HOST_IO')
# check of a proof-bearing spec against the no-proof approval: payload.proof is None -> must not pass
chk('check proof-bearing spec against no-proof approval', {'price': 500, 'pct': 10}, spec_path=SPEC_PROOF, expect='E_CONTRACT_APPROVAL')
# translator negative cases are reached before Lean runs (pass /usr/bin/true so argument parsing succeeds)
for label, entry, inputs, out, exp in [
        ('recursive fn', 'count', {'n': {}}, {}, 'E_CONTRACT_RECURSION'),
        ('builtin call text_concat', 'greet', {'name': {}}, {}, 'E_CONTRACT_UNSUPPORTED'),
        ('integer division', 'half', {'x': {}}, {}, 'E_CONTRACT_UNSUPPORTED'),
        ('Text order comparison', 'before', {'a': {}, 'b': {}}, {}, 'E_CONTRACT_UNSUPPORTED'),
        ('task entry with file.read effect', 'leak', {'name': {}}, {}, 'E_CONTRACT_UNSUPPORTED')]:
    dom = {k: ([1] if k in {'n', 'x'} else ['a']) for k in inputs}
    sp = spec('neg_' + entry, {"schema": "primordial-contract-1", "entry": entry, "inputs": inputs, "output": out, "expected": {"input": list(inputs)[0]}, "proof": {"kind": "finite", "domains": dom}})
    cli('prove translator rejects: ' + label, 'prove', SHOP, '--root', ROOT, '--spec', sp, '--lean', '/usr/bin/true', expect=exp)
    if entry == 'leak':
        sp2 = spec('neg_leak_noproof', {"schema": "primordial-contract-1", "entry": entry, "inputs": inputs, "output": out, "expected": {"input": "name"}})
        cli('approve effectful task as contract entry (secret-reading attempt)', 'approve', SHOP, '--root', ROOT, '--spec', sp2, '--authority-dir', AUTH, '--approval-name', 'leak', expect='E_CONTRACT_UNSUPPORTED')
# proof-domain schema limits are checked in prepare(), before Lean
for label, proof, exp in [
        ('129 product points', {"kind": "finite", "domains": {"price": list(range(43)), "pct": [0, 1, 2]}}, 'E_CONTRACT_LIMIT'),
        ('duplicate domain value', {"kind": "finite", "domains": {"price": [1, 1], "pct": [0]}}, 'E_CONTRACT_SCHEMA'),
        ('domain violates input refinement', {"kind": "finite", "domains": {"price": [-5], "pct": [0]}}, 'E_REFINEMENT'),
        ('domain value outside I64', {"kind": "finite", "domains": {"price": [9223372036854775808], "pct": [0]}}, 'E_CONTRACT_SCHEMA'),
        ('unknown proof kind', {"kind": "induction", "domains": {"price": [1], "pct": [0]}}, 'E_CONTRACT_UNSUPPORTED'),
        ('empty domain', {"kind": "finite", "domains": {"price": [], "pct": [0]}}, 'E_CONTRACT_SCHEMA')]:
    sp = spec('dom_' + re.sub(r'\W', '_', label), {**base, "proof": proof})
    cli('prove rejects ' + label, 'prove', SHOP, '--root', ROOT, '--spec', sp, '--lean', '/usr/bin/true', expect=exp)

# P. malformed specs
(S / 'specs/dup.json').write_text('{"schema":"primordial-contract-1","entry":"tricky","entry":"tricky","inputs":{"x":{}},"output":{},"expected":{"input":"x"}}')
cli('spec duplicate JSON key', 'approve', SHOP, '--root', ROOT, '--spec', S / 'specs/dup.json', '--authority-dir', AUTH, '--approval-name', 'dup', expect='E_CONTRACT_SCHEMA')
(S / 'specs/nan.json').write_text('{"schema":"primordial-contract-1","entry":"tricky","inputs":{"x":{"min":NaN}},"output":{},"expected":{"input":"x"}}')
cli('spec NaN', 'approve', SHOP, '--root', ROOT, '--spec', S / 'specs/nan.json', '--authority-dir', AUTH, '--approval-name', 'nan', expect='E_CONTRACT_SCHEMA')
(S / 'specs/big.json').write_text(json.dumps({**json.loads(SPEC_TRICKY.read_text()), 'expected': {'input': 'x'}}) + ' ' * 300000)
cli('spec > 262144 bytes', 'approve', SHOP, '--root', ROOT, '--spec', S / 'specs/big.json', '--authority-dir', AUTH, '--approval-name', 'big', expect='E_CONTRACT_LIMIT')
deep = {'input': 'x'}
for _ in range(40): deep = {'if': {'op': 'eq', 'args': [{'input': 'x'}, 1]}, 'then': deep, 'else': {'input': 'x'}}
cli('spec expression depth 40', 'approve', SHOP, '--root', ROOT, '--spec', spec('deep', {**json.loads(SPEC_TRICKY.read_text()), 'expected': deep}), '--authority-dir', AUTH, '--approval-name', 'deep', expect='E_CONTRACT_LIMIT')
cli('spec unknown op', 'approve', SHOP, '--root', ROOT, '--spec', spec('badop', {**json.loads(SPEC_TRICKY.read_text()), 'expected': {'op': 'div', 'args': [{'input': 'x'}, 2]}}), '--authority-dir', AUTH, '--approval-name', 'badop', expect='E_CONTRACT_SCHEMA')
cli('spec eval-like key', 'approve', SHOP, '--root', ROOT, '--spec', spec('evalkey', {**json.loads(SPEC_TRICKY.read_text()), 'expected': {'eval': '__import__("os")'}}), '--authority-dir', AUTH, '--approval-name', 'evalkey', expect='E_CONTRACT_SCHEMA')
cli('spec unknown input reference', 'approve', SHOP, '--root', ROOT, '--spec', spec('badinput', {**json.loads(SPEC_TRICKY.read_text()), 'expected': {'input': 'secret'}}), '--authority-dir', AUTH, '--approval-name', 'badinput', expect='E_CONTRACT_SCHEMA')
cli('spec with unknown entry', 'approve', SHOP, '--root', ROOT, '--spec', spec('noentry', {**json.loads(SPEC_TRICKY.read_text()), 'entry': 'ghost'}), '--authority-dir', AUTH, '--approval-name', 'ghost', expect='E_CONTRACT_UNSUPPORTED')
cli('spec refinement on wrong type (Text bound on I64)', 'approve', SHOP, '--root', ROOT, '--spec', spec('badref', {**json.loads(SPEC_TRICKY.read_text()), 'inputs': {'x': {'max_length': 3}}}), '--authority-dir', AUTH, '--approval-name', 'badref', expect='E_CONTRACT_SCHEMA')
cli('spec empty refinement interval', 'approve', SHOP, '--root', ROOT, '--spec', spec('emptyref', {**json.loads(SPEC_TRICKY.read_text()), 'inputs': {'x': {'min': 5, 'max': 4}}}), '--authority-dir', AUTH, '--approval-name', 'emptyref', expect='E_CONTRACT_SCHEMA')
cli('program outside root', 'approve', S / 'specs' / 'clamp.json', '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'outside', expect='E_PARSE')
outside = S / 'outside.prm'; outside.write_text(SHOP.read_text())
cli('program file outside --root', 'approve', outside, '--root', ROOT, '--spec', SPEC, '--authority-dir', AUTH, '--approval-name', 'outside2', expect='E_CONTRACT_SCOPE')
# Text refinement with astral characters
GREET = spec('greet', {"schema": "primordial-contract-1", "entry": "greet", "inputs": {"name": {"max_length": 2}}, "output": {"min_length": 4}, "expected": {"if": {"op": "eq", "args": [{"input": "name"}, "🜂é"]}, "then": "hi 🜂é", "else": "unexpected"}})
cli('approve greet (Text, builtin call, runtime only)', 'approve', SHOP, '--root', ROOT, '--spec', GREET, '--authority-dir', AUTH, '--approval-name', 'greet', expect='approved')
chk('greet "🜂é" (2 code points, 6 bytes) within max_length 2', {'name': '🜂é'}, spec_path=GREET, name='greet', expect='contract_checked')
chk('greet "abc" exceeds max_length 2', {'name': 'abc'}, spec_path=GREET, name='greet', expect='E_REFINEMENT')
chk('greet lone surrogate escape', '{"name": "\\ud800"}', spec_path=GREET, name='greet', expect='E_INPUT')

# O. HMAC secret never appears in any output
leak = [r['label'] for r in records if 'stdout' in r and (SECRET.hex() in r['stdout'] + r['stderr'])]
records.append({'label': 'secret hex never printed by any CLI invocation', 'leaking_labels': leak, 'as_expected': not leak})
print('secret leaks:', leak)

# real roadmap application, runtime-only variant of the inventory spec (proof variant needs Lean)
inv_spec = json.loads((LANG / 'proofs/examples/inventory-reserve.json').read_text()); inv_noproof = dict(inv_spec); inv_noproof.pop('proof')
INV = spec('inventory_noproof', inv_noproof)
cli('approve inventory (runtime-only spec)', 'approve', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', INV, '--authority-dir', AUTH, '--approval-name', 'inventory-rt', expect='approved')
p, _ = cli('check inventory 5/2', 'check', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', INV, '--authority-dir', AUTH, '--approval-name', 'inventory-rt', '--inputs', '{"stock":5,"amount":2}', expect='contract_checked')
records.append({'label': 'inventory 5/2 value', 'value': p and p.get('value'), 'as_expected': bool(p) and p['value']['values'] == [3]})
cli('check inventory 4/6 insufficient', 'check', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', INV, '--authority-dir', AUTH, '--approval-name', 'inventory-rt', '--inputs', '{"stock":4,"amount":6}', expect='contract_checked')
cli('check inventory -1/2 refinement', 'check', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', INV, '--authority-dir', AUTH, '--approval-name', 'inventory-rt', '--inputs', '{"stock":-1,"amount":2}', expect='E_REFINEMENT')
cli('approve inventory proof spec without Lean (must refuse)', 'approve', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', LANG / 'proofs/examples/inventory-reserve.json', '--authority-dir', AUTH, '--approval-name', 'inventory-v1', expect='E_PROOF_TOOL')
cli('prove inventory with pinned (absent) Lean', 'prove', LANG / 'apps/inventory.prm', '--root', LANG / 'apps', '--spec', LANG / 'proofs/examples/inventory-reserve.json', '--lean', '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean', expect='E_HOST_IO')

summary = {'total_scenarios': sum(1 for r in records if 'as_expected' in r and r['as_expected'] is not None),
           'mismatches': [r['label'] for r in records if r.get('as_expected') is False]}
print(json.dumps(summary, indent=1))
json.dump({'summary': summary, 'records': records}, open(OUT / 'contract-cli.json', 'w'), indent=1)
