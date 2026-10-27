import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""The first 'auth_admitted_without_declaration' mutant replaced BOTH the definition and the theorem
statement (str.replace replaces every occurrence), producing a weaker but true theorem. Here only
the definition of Admitted is weakened; the theorem statement keeps `effect ∈ declared`."""
import json, os, subprocess
from pathlib import Path
LEAN = '/private/tmp/primordial-proof-tools/lean-4.35.0-darwin_aarch64/bin/lean'
LANG = Path(HOME + '/Documents/primordial/language'); OUT = LANG / 'validation/proofs_revalidation_r1'
auth = (LANG / 'proofs/Authority.lean').read_text()
needle = 'effect ∈ declared ∧ Granted grants effect resource'
assert auth.count(needle) == 2, auth.count(needle)
mut = auth.replace('import Init\n', 'import Init\nset_option linter.unusedVariables false\n').replace(needle, 'True ∧ Granted grants effect resource', 1)
d = Path('/private/tmp/proofs_revalidation_r1/mutants_linter_off/auth_admitted_without_declaration_precise'); d.mkdir(parents=True, exist_ok=True)
(d / 'Authority.lean').write_text(mut)
env = {k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}}
r = subprocess.run([LEAN, '-DwarningAsError=true', 'Authority.lean'], cwd=d, env=env, capture_output=True, text=True, timeout=120)
out = r.stdout + r.stderr
print('exit', r.returncode); print(out[:1500])
json.dump({'exit': r.returncode, 'output': out[-3000:], 'definition_only_weakened': True}, open(OUT / 'auth-mutant-precise.json', 'w'), indent=1)
