"""Scratch check: does moving the remap flags from --config build.rustflags to CARGO_ENCODED_RUSTFLAGS change the binary?
Monkeypatches the backend's cargo() to use the OLD channel and compiles the indexer; compares with the new channel's hash."""
import json, subprocess, sys, os, hashlib
from pathlib import Path
import primordial.native_backend as nb
from primordial.general import load
from primordial.general_runtime import runtime_intrinsics
out = Path('/private/tmp/compile_hardening_r1/d6/after/indexer-oldchannel')
if out.exists(): out.unlink()
original = nb.cargo
def old_channel(args, cwd=None, rustflags=None):
    if rustflags is not None:
        args = [*args, '--config', 'build.rustflags=' + json.dumps(rustflags)]
    return original(args, cwd=cwd, rustflags=None)   # cleared env, but flags via --config as before D6
nb.cargo = old_channel
program = load(Path('~/Documents/primordial/language/apps/indexer.prm'), intrinsics=runtime_intrinsics())
result = nb.compile_program(program, out, notices=False)
new = json.loads(Path('/private/tmp/compile_hardening_r1/d6/after/compile-clean.json').read_text())
print(json.dumps({'old_channel_binary_sha256': result['binary_sha256'], 'new_channel_binary_sha256': new['binary_sha256'],
                  'identical': result['binary_sha256'] == new['binary_sha256'],
                  'runtime_sources_sha256': [result['runtime_sources_sha256'], new['runtime_sources_sha256']]}, indent=2))
