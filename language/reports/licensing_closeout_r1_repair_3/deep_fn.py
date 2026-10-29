# SPDX-License-Identifier: Apache-2.0
"""Repair round 3 probe, function level: supplied_resource / collect_package / stdlib_notice on a deeply nested SOURCE.json.
Usage: PYTHONPATH=language <python> deep_fn.py <scratch-dir>"""
import json, shutil, sys, tempfile, traceback
from pathlib import Path
from primordial.frontend import Diagnostic
from primordial.notices import supplied_resource, collect_package, stdlib_notice, notice_resources_root

scratch = Path(sys.argv[1]); scratch.mkdir(parents=True, exist_ok=True)
print('python', sys.version.split()[0], 'recursionlimit', sys.getrecursionlimit())
shapes = [('array-1000', '[' * 1000 + ']' * 1000),
          ('object-value-1000', '{"schema": "primordial-notice-resource-1", "x": ' + '[' * 1000 + ']' * 1000 + '}'),
          ('array-100000', '[' * 100000 + ']' * 100000)]
toolchain = 'release: 1.99.1\ncommit-hash: 58cf8f9c35b355199727627d07ae34a4e2846d67\n'
i = 0
for kind, directory, name, version in (('crate', 'system-configuration-0.5.1', 'system-configuration', '0.5.1'), ('std', 'rust-std-1.99.1', 'rust-std', '1.99.1')):
    for label, text in shapes:
        resources = scratch / ('res-%d' % i); shutil.rmtree(resources, ignore_errors=True)
        shutil.copytree(notice_resources_root(), resources)
        (resources / directory / 'SOURCE.json').write_text(text)
        output = scratch / ('out-%d' % i)
        for entry in ('supplied_resource', 'consumer'):
            try:
                if entry == 'supplied_resource':
                    result = supplied_resource(name, version, resources=resources)
                elif kind == 'crate':
                    manifest = resources / 'registry' / 'Cargo.toml'; manifest.parent.mkdir(exist_ok=True)
                    manifest.write_text('[package]\nname = "system-configuration"\nversion = "0.5.1"\n')
                    result = collect_package({'name': name, 'version': version, 'license': 'MIT OR Apache-2.0', 'license_file': None,
                                              'source': 'registry+https://github.com/rust-lang/crates.io-index', 'manifest_path': str(manifest)}, output, resources=resources)
                else:
                    sysroot = resources / 'sysroot'; sysroot.mkdir(exist_ok=True)
                    result = stdlib_notice(output, toolchain, sysroot=str(sysroot), resources=resources)
                outcome = 'returned ' + (type(result).__name__ if result is not None else 'None') + (' status=' + str(result.get('status')) if isinstance(result, dict) and 'status' in result else '')
            except Diagnostic as exc:
                outcome = 'Diagnostic %s: %s' % (exc.code, exc.message)
            except BaseException as exc:
                outcome = 'TRACEBACK %s: %s' % (type(exc).__name__, str(exc)[:120])
            print('[%s %s %s] %s | output dir exists: %s' % (kind, label, entry, outcome, output.exists()))
        i += 1
