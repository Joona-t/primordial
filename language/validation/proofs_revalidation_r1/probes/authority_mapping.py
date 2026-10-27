import os; HOME = os.path.expanduser('~')  # home path kept out of the repository
"""Exhaustively compare Capabilities.admit/delegate with an independent transcription of
Authority.lean's Granted/Admitted/DelegationAccepted over a small universe, and probe
the premise `effect ∈ declared` when callers pass declared=None."""
import itertools, json, sys
sys.path.insert(0, HOME + '/Documents/primordial/language')
from primordial.capabilities import Capabilities
from primordial.frontend import Diagnostic

# Lean transcription (Authority.lean)
def granted(grants, effect, resource): g = grants.get(effect, set()); return resource in g or '*' in g
def admitted(declared, grants, effect, resource): return effect in declared and granted(grants, effect, resource)
def delegation_accepted(parent, child, effects):
    return all('*' in parent.get(e, set()) or ('*' not in child.get(e, set()) and child.get(e, set()) <= parent.get(e, set())) for e in effects)

E = ['state.read', 'state.write']
RES = ['a', 'b', '*']
subsets = [frozenset(s) for n in range(0, 4) for s in itertools.combinations(RES, n)]
mismatches = []; cases = 0
for ga in subsets:
    for gb in subsets:
        grants = {E[0]: set(ga), E[1]: set(gb)}
        caps = Capabilities({k: v for k, v in grants.items() if v})  # empty sets are allowed but equivalent to absent
        for declared in [set(), {E[0]}, {E[0], E[1]}]:
            for effect in E:
                for resource in ['a', 'b', 'c']:
                    cases += 1
                    try: caps.admit(effect, resource, declared); py = True
                    except Diagnostic as d: py = d.code
                    model = admitted(declared, grants, effect, resource)
                    expect_code = True if model else ('E_EFFECT' if effect not in declared else 'E_PERMISSION')
                    if py != expect_code: mismatches.append(('admit', grants, declared, effect, resource, py, model))
        # delegation
        for ca in subsets:
            for cb in subsets:
                child = {E[0]: set(ca), E[1]: set(cb)}
                cases += 1
                try: d = caps.delegate({k: v for k, v in child.items()}); py = True
                except Diagnostic as x: py = x.code
                model = delegation_accepted(grants, child, E)
                if (py is True) != model: mismatches.append(('delegate', grants, child, py, model))
                if py is True:
                    # nonwidening: every admitted (child) is granted (parent)
                    for effect in E:
                        for resource in ['a', 'b', 'c']:
                            try: d.admit(effect, resource, {effect}); ok = True
                            except Diagnostic: ok = False
                            if ok and not granted(grants, effect, resource): mismatches.append(('widened', grants, child, effect, resource))
print('cases', cases, 'mismatches', len(mismatches))
for m in mismatches[:20]: print(m)

# declared=None: the Lean premise `effect ∈ declared` is skipped by the Python API
caps = Capabilities({'state.read': {'a'}})
try: caps.admit('state.read', 'a', None); none_ok = 'admitted'
except Diagnostic as d: none_ok = d.code
print('admit with declared=None (effect not checked against any declaration):', none_ok)

# frozen? object.__setattr__ still works from Python (host-side, not reachable from source programs)
import types
try:
    object.__setattr__(caps, 'grants', types.MappingProxyType({'state.read': frozenset({'*'})}))
    caps.admit('state.read', 'zzz', {'state.read'}); mut = 'host python can mutate grants (expected: host is trusted)'
except Exception as e: mut = type(e).__name__ + ': ' + str(e)
print('host-side mutation:', mut)

# unknown effect / empty names
for g in ({'bogus.effect': {'a'}}, {'state.read': {''}}, {'state.read': 'a'}):
    try: Capabilities(g); r = 'accepted'
    except Diagnostic as d: r = d.code
    print('Capabilities(%r) ->' % g, r)
json.dump({'cases': cases, 'mismatches': [str(m) for m in mismatches], 'declared_none': none_ok, 'host_mutation': mut},
          open(HOME + '/Documents/primordial/language/validation/proofs_revalidation_r1/authority-mapping.json', 'w'), indent=1)
