import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Three mutants in lean_mutants.py were rejected by Lean's unusedVariables linter (promoted to an
error by -DwarningAsError=true) before the kernel saw the proof. Re-run them with the linter
disabled so the verdict is the elaborator/kernel's, not the linter's."""
import json, subprocess
from pathlib import Path
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
LANG = Path(HOME + '/Documents/primordial/language'); OUT = LANG / 'validation/proofs_revalidation_r1'
S = Path('/private/tmp/proofs_revalidation_r1/mutants_linter_off'); S.mkdir(parents=True, exist_ok=True)
core = (LANG / 'proofs/Core.lean').read_text(); auth = (LANG / 'proofs/Authority.lean').read_text()
OFF = 'set_option linter.unusedVariables false\n'
cases = {
 'core_call_in_caller_env': ('Core', core.replace('import Init\n', 'import Init\n' + OFF).replace('eval fuel p [v] fn.body', 'eval fuel p env fn.body')),
 'auth_monitor_always_some': ('Authority', auth.replace('import Init\n', 'import Init\n' + OFF).replace('if Admitted declared grants effect resource then some (effect, resource) else none', 'some (effect, resource)')),
 'auth_admitted_without_declaration': ('Authority', auth.replace('import Init\n', 'import Init\n' + OFF).replace('effect ∈ declared ∧ Granted grants effect resource', 'True ∧ Granted grants effect resource')),
 'core_var_stuck_as_value_linter_off': ('Core', core.replace('import Init\n', 'import Init\n' + OFF).replace('| some v => .value v | none => .stuck', '| some v => .value v | none => .value .unit')),
 'pristine_core_linter_off': ('Core', core.replace('import Init\n', 'import Init\n' + OFF)),
}
res = {}
for k, (name, text) in cases.items():
    d = S / k; d.mkdir(exist_ok=True); f = d / (name + '.lean'); f.write_text(text)
    env = {kk: v for kk, v in os.environ.items() if kk not in {'LEAN_PATH', 'LEAN_SRC_PATH'}}
    r = subprocess.run([LEAN, '-DwarningAsError=true', str(f)], cwd=d, env=env, capture_output=True, text=True, timeout=120)
    out = r.stdout + r.stderr
    first_err = next((l for l in out.splitlines() if 'error' in l), '')
    res[k] = {'exit': r.returncode, 'first_error': first_err[:300], 'output': out[-3000:]}
    print('%-40s exit=%d  %s' % (k, r.returncode, first_err[:200]))
json.dump(res, open(OUT / 'lean-mutants-linter-off.json', 'w'), indent=1)
