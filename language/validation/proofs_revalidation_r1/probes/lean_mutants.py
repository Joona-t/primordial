import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Kernel rejection probes: scratch COPIES of the proof files with deliberately false or
weakened statements, run through the pinned Lean directly and through a scratch mirror of
check.py. Nothing under language/ is modified."""
import json, re, shutil, subprocess, sys
from pathlib import Path
LEAN = Path('/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean')
LANG = Path(HOME + '/Documents/primordial/language')
OUT = LANG / 'validation/proofs_revalidation_r1'
S = Path('/private/tmp/proofs_revalidation_r1/mutants'); shutil.rmtree(S, ignore_errors=True); S.mkdir(parents=True)
PY = HOME + '/.local/bin/python3.11'
core = (LANG / 'proofs/Core.lean').read_text(); auth = (LANG / 'proofs/Authority.lean').read_text()
examples = (LANG / 'proofs/CoreExamples.lean').read_text(); model = (LANG / 'primordial/proof_resources/ContractModel.lean').read_text()

def must(text, old):
    assert old in text, 'mutation anchor missing: ' + old[:60]
    return text
MUTANTS = {
 'core_false_arith': ('Core', core.replace('#print axioms result_preservation', 'theorem false_claim : (1 : Nat) = 2 := by decide\n#print axioms false_claim\n#print axioms result_preservation'), 'kernel/decide rejects 1 = 2'),
 'core_sorry': ('Core', must(core, 'theorem no_stuck').replace('  intro h\n  have hs := typed_evaluation_safety fuel hp he ht\n  rw [h] at hs\n  cases hs', '  sorry'), 'sorry -> warning-as-error exit and sorryAx'),
 'core_call_in_caller_env': ('Core', must(core, 'eval fuel p [v] fn.body').replace('eval fuel p [v] fn.body', 'eval fuel p env fn.body'), 'callee evaluated in caller env: safety proof no longer typechecks'),
 'core_branch_any_condition': ('Core', must(core, 'branch : Typed p ctx condition .bool').replace('branch : Typed p ctx condition .bool', 'branch : Typed p ctx condition cty'), 'non-Bool condition admitted by Typed: contradiction steps fail'),
 'core_no_exhaustion_claim': ('Core', must(core, 'eval fuel p env e ≠ .stuck').replace('eval fuel p env e ≠ .stuck', 'eval fuel p env e ≠ .exhausted'), 'false stronger statement (termination) rejected'),
 'core_custom_axiom': ('Core', must(core, 'theorem no_stuck').replace('theorem no_stuck', 'axiom cheat : ∀ (P : Prop), P\ntheorem no_stuck_cheat (fuel : Nat) : eval fuel p env e ≠ .exhausted := cheat _\n#print axioms no_stuck_cheat\ntheorem no_stuck'), 'custom axiom accepted by kernel but must be refused by check.py axiom filter'),
 'core_var_stuck_as_value': ('Core', must(core, '| some v => .value v | none => .stuck').replace('| some v => .value v | none => .stuck', '| some v => .value v | none => .value .unit'), 'unbound variable yields unit: safety proof breaks (type of unit vs ty)'),
 'auth_child_wildcard_allowed': ('Authority', must(auth, '("*" ∉ child effect ∧ ∀ resource').replace('("*" ∉ child effect ∧ ∀ resource', '(True ∧ ∀ resource'), 'child wildcard no longer excluded: delegation_nonwidening fails'),
 'auth_monitor_always_some': ('Authority', must(auth, 'if Admitted declared grants effect resource then some (effect, resource) else none').replace('if Admitted declared grants effect resource then some (effect, resource) else none', 'some (effect, resource)'), 'monitor ignores admission: execution_requires_grant fails'),
 'auth_admitted_without_declaration': ('Authority', must(auth, 'effect ∈ declared ∧ Granted grants effect resource').replace('effect ∈ declared ∧ Granted grants effect resource', 'True ∧ Granted grants effect resource'), 'declaration premise dropped: execution_requires_grant conclusion unprovable'),
 'examples_wrong_value': ('CoreExamples', must(examples, '(.call 4 (.lit (.bool true))) = .value (.text "yes")').replace('(.call 4 (.lit (.bool true))) = .value (.text "yes")', '(.call 4 (.lit (.bool true))) = .value (.text "no")'), 'wrong kernel-reduced value rejected by decide'),
 'examples_loop_terminates': ('CoreExamples', must(examples, '(.call 2 (.lit (.int 0))) = .exhausted').replace('(.call 2 (.lit (.int 0))) = .exhausted', '(.call 2 (.lit (.int 0))) = .value (.int 0)'), 'recursion claimed to terminate: rejected'),
 'model_bound_off_by_one': ('ContractModel', must(model, 'n ≤ 9223372036854775807').replace('n ≤ 9223372036854775807', 'n ≤ 9223372036854775808'), 'ContractModel has no theorems: a wrong bound COMPILES; only verifier_hash binding catches it'),
}
results = {}
def run_lean(name, text, workdir):
    f = workdir / (name + '.lean'); f.write_text(text)
    env = {k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}}; env['LEAN_PATH'] = str(workdir)
    if name == 'CoreExamples':
        subprocess.run([str(LEAN), '-DwarningAsError=true', '-o', str(workdir / 'Core.olean'), str(workdir / 'Core.lean')], cwd=workdir, env=env, capture_output=True, text=True, timeout=60)
    r = subprocess.run([str(LEAN), '-DwarningAsError=true', str(f)], cwd=workdir, env=env, capture_output=True, text=True, timeout=120)
    return r
# baseline: pristine copies compile in scratch (so failures below are the mutation, not the setup)
base = S / 'baseline'; base.mkdir()
for n, t in (('Core', core), ('Authority', auth), ('ContractModel', model), ('CoreExamples', examples)):
    if n == 'CoreExamples': (base / 'Core.lean').write_text(core)
    r = run_lean(n, t, base); results['baseline_' + n] = {'exit': r.returncode, 'output': (r.stdout + r.stderr)[-1500:]}
    print('baseline', n, 'exit', r.returncode)
for key, (name, text, why) in MUTANTS.items():
    d = S / key; d.mkdir()
    if name == 'CoreExamples': (d / 'Core.lean').write_text(core)
    r = run_lean(name, text, d); out = r.stdout + r.stderr
    axioms = re.findall(r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)", out)
    results[key] = {'file': name, 'why': why, 'exit': r.returncode, 'axioms': axioms, 'output': out[-2500:],
                    'kernel_rejected': r.returncode != 0}
    print('%-34s exit=%d  %s' % (key, r.returncode, why)); print('   ', out.strip().splitlines()[0][:160] if out.strip() else '(no output)')
# scratch mirror of check.py on the custom-axiom and off-by-one mutants: does the runner refuse?
for key in ('core_custom_axiom', 'model_bound_off_by_one', 'core_sorry'):
    m = S / ('mirror_' + key); (m / 'proofs').mkdir(parents=True); (m / 'primordial/proof_resources').mkdir(parents=True)
    for n, t in (('Core', core), ('Authority', auth), ('CoreExamples', examples)): (m / 'proofs' / (n + '.lean')).write_text(t)
    (m / 'primordial/proof_resources/ContractModel.lean').write_text(model)
    shutil.copy(LANG / 'proofs/check.py', m / 'proofs/check.py')
    name, text, why = MUTANTS[key]
    target = (m / 'primordial/proof_resources/ContractModel.lean') if name == 'ContractModel' else (m / 'proofs' / (name + '.lean'))
    target.write_text(text)
    r = subprocess.run([PY, str(m / 'proofs/check.py'), '--lean', str(LEAN)], capture_output=True, text=True, timeout=300)
    try: status = json.loads(r.stdout)['status']
    except Exception: status = 'unparsable:' + r.stdout[:200] + r.stderr[:300]
    results['checkpy_mirror_' + key] = {'exit': r.returncode, 'status': status, 'tail': r.stdout[-1200:]}
    print('check.py mirror', key, '-> exit', r.returncode, 'status', status)
# check.py mirror with the pristine files: sanity that the mirror itself passes
m = S / 'mirror_pristine'; (m / 'proofs').mkdir(parents=True); (m / 'primordial/proof_resources').mkdir(parents=True)
for n, t in (('Core', core), ('Authority', auth), ('CoreExamples', examples)): (m / 'proofs' / (n + '.lean')).write_text(t)
(m / 'primordial/proof_resources/ContractModel.lean').write_text(model); shutil.copy(LANG / 'proofs/check.py', m / 'proofs/check.py')
r = subprocess.run([PY, str(m / 'proofs/check.py'), '--lean', str(LEAN)], capture_output=True, text=True, timeout=300)
results['checkpy_mirror_pristine'] = {'exit': r.returncode, 'status': json.loads(r.stdout)['status'] if r.returncode == 0 else r.stdout[:300]}
print('check.py mirror pristine -> exit', r.returncode)
# check.py with a wrong tool and with an extra unexpected theorem
m2 = S / 'mirror_extra_theorem'; shutil.copytree(m, m2)
(m2 / 'proofs/Core.lean').write_text(core.replace('#print axioms result_preservation', '#print axioms result_preservation\ntheorem extra : True := trivial\n#print axioms extra'))
r = subprocess.run([PY, str(m2 / 'proofs/check.py'), '--lean', str(LEAN)], capture_output=True, text=True, timeout=300)
results['checkpy_mirror_extra_theorem'] = {'exit': r.returncode, 'status': json.loads(r.stdout)['status']}
print('check.py mirror extra theorem -> exit', r.returncode, json.loads(r.stdout)['status'])
r = subprocess.run([PY, str(LANG / 'proofs/check.py'), '--lean', '/usr/bin/true'], capture_output=True, text=True, timeout=60)
results['checkpy_wrong_tool'] = {'exit': r.returncode, 'stderr': r.stderr.strip()[-300:]}
print('check.py --lean /usr/bin/true -> exit', r.returncode, r.stderr.strip()[-100:])
json.dump(results, open(OUT / 'lean-mutants.json', 'w'), indent=1)
rejected = [k for k, v in results.items() if k in MUTANTS and v['kernel_rejected']]
accepted = [k for k, v in results.items() if k in MUTANTS and not v['kernel_rejected']]
print('kernel rejected:', len(rejected), rejected); print('kernel accepted (expected only custom axiom + model bound):', accepted)
