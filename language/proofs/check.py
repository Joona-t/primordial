#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Execute the pinned real Lean checker in an isolated output directory."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    'Core': ['Primordial.' + name for name in ('substitution_environment', 'parameter_substitution', 'typed_evaluation_safety', 'no_stuck', 'result_preservation')],
    'Authority': ['PrimordialAuthority.' + name for name in (
        'execution_requires_grant',
        'ungranted_cannot_execute',
        'delegation_nonwidening',
        'repeated_delegation_nonwidening',
        'descendant_execution_requires_root_grant',
        'role_delegation_nonwidening',
        'board_withheld_no_oracle',
    )],
    'Durability': ['PrimordialDurability.' + name for name in (
        'foreign_at_most_once',
        'replay_determinism_no_reexecution',
        'live_holder_no_duplicate_model_call',
        'call_budget_soundness',
        'detached_call_zero_loss',
        'outbox_exact_once_publication',
        'typed_boundary_soundness',
        'foreign_never_model_retried',
        'events_append_only_monotonic',
    )],
    'Swarm': ['PrimordialSwarm.' + name for name in (
        'child_address_prefix_disjoint',
        'parallel_foreign_at_most_once',
        'swarm_budget_conservation',
        'board_append_only_monotonic',
        'dual_bilattice_laws',
        'taskgroup_zero_orphan',
    )],
    'ContractModel': [],
    'CoreExamples': ['Primordial.' + name for name in ('exampleProgram_typed', 'example_yes', 'example_no', 'example_recursion_exhausts')],
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    raw_lean = Path(os.path.abspath(args.lean))
    lean = args.lean.resolve(strict=True)
    if lean.name in {'elan', 'elan-init'}:
        elan_cmd = shutil.which('elan') or str(raw_lean.with_name('elan'))
        which = subprocess.run([elan_cmd, 'which', 'lean'], capture_output=True, text=True, timeout=10)
        if which.returncode == 0 and which.stdout.strip():
            lean = Path(which.stdout.strip()).resolve(strict=True)
        else:
            lean = raw_lean
    version = subprocess.run([str(lean), '--version'], capture_output=True, text=True, timeout=10)
    if version.returncode or not re.search(r'\bversion 4\.(3[5-9]|[4-9]\d)\.\d+\b', version.stdout):
        raise SystemExit('Pinned Lean 4.35.0+ required')
    records = []
    with tempfile.TemporaryDirectory(prefix='primordial-theorems-') as scratch:
        env = {k: v for k, v in os.environ.items() if k not in {'LEAN_PATH', 'LEAN_SRC_PATH'}}
        env['LEAN_PATH'] = scratch
        for name in ('Core', 'Authority', 'Durability', 'Swarm', 'ContractModel', 'CoreExamples'):
            source = (ROOT.parent / 'primordial/proof_resources' if name == 'ContractModel' else ROOT) / (name + '.lean')
            command = [str(lean), '-DwarningAsError=true', '-o', str(Path(scratch) / (name + '.olean')), str(source)]
            result = subprocess.run(command, cwd=source.parent, env=env, capture_output=True, text=True, timeout=60)
            output = result.stdout + result.stderr
            records.append({'file': name + '.lean', 'exit_code': result.returncode, 'output': output})
            dependencies = re.findall(r'depends on axioms: \[([^\]]*)\]', output)
            bad_axiom = any(x.strip() not in {'propext', 'Quot.sound', 'Classical.choice'} for deps in dependencies for x in deps.split(',') if x.strip())
            printed = re.findall(r"'([^']+)' (?:depends on axioms:|does not depend on any axioms)", output)
            if result.returncode or bad_axiom or sorted(printed) != sorted(EXPECTED[name]):
                print(json.dumps({'status': 'failed', 'checks': records}, indent=2))
                return 1
    print(json.dumps({'status': 'checked', 'toolchain': version.stdout.strip(), 'checks': records}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
