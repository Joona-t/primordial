# SPDX-License-Identifier: Apache-2.0
"""Bounded local CLI provider adapter: executable binding without running anything, and the symlink-loop hazard
of Path.resolve on Python 3.11/3.12 (fgates_repair_1 left this site open). No provider process is started here."""
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

LANGUAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LANGUAGE))
from primordial.frontend import Diagnostic
from primordial.providers import LocalCLIProvider

APPS = LANGUAGE / 'apps'
FIXTURES = APPS / 'fixtures'


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='primordial-providers-')
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_claude_adapter_binds_executable_bytes_without_running_it(self):
        fake = self.base / 'claude-fixture'
        fake.write_text('#!/bin/sh\nexit 3\n')
        fake.chmod(0o700)
        alias = self.base / 'alias'
        alias.symlink_to(fake.name)
        provider = LocalCLIProvider.claude(str(alias))
        self.assertEqual(str(fake.resolve()), provider.argv[0], 'the resolved executable, not the alias, is bound')
        digest = __import__('hashlib').sha256(fake.read_bytes()).hexdigest()
        self.assertEqual('claude-subscription-cli-v1:' + digest, provider.identity)
        self.assertIn('--tools', provider.argv)
        self.assertFalse(provider.supports_reconciliation)

    def test_symlink_loop_executable_is_oserror_on_every_python(self):
        loop = self.base / 'loop'
        loop.symlink_to('loop')
        with self.assertRaises(OSError) as caught:
            LocalCLIProvider.claude(str(loop))
        self.assertEqual(errno.ELOOP, caught.exception.errno)
        self.assertNotIsInstance(caught.exception, RuntimeError)
        with self.assertRaises(OSError) as missing:
            LocalCLIProvider.claude(str(self.base / 'absent'))
        self.assertEqual(errno.ENOENT, missing.exception.errno, 'a missing executable takes the same OSError path')

    def test_cli_claude_provider_with_unresolvable_executable_is_provider_config(self):
        """`run --provider claude` with only a self-referential `claude` on PATH: E_PROVIDER_CONFIG before any store
        or process exists. No real Claude CLI is looked up (PATH holds nothing else) and nothing is executed."""
        bindir = self.base / 'bin'
        bindir.mkdir()
        (bindir / 'claude').symlink_to('claude')
        env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}
        env.update(PYTHONPATH=str(LANGUAGE), PATH=str(bindir))
        base = [sys.executable, '-m', 'primordial']
        lock = subprocess.run(base + ['lock', str(APPS / 'inventory.prm'), '--root', str(APPS), '--output', str(self.base / 'inventory.lock'), '--json'],
                              env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(0, lock.returncode, lock.stdout + lock.stderr)
        store = self.base / 'never.sqlite'
        process = subprocess.run(base + ['run', str(APPS / 'inventory.prm'), '--lock', str(self.base / 'inventory.lock'), '--input-file',
                                         str(FIXTURES / 'inventory-add.json'), '--store', str(store), '--run-id', 'p-1', '--capabilities',
                                         str(FIXTURES / 'capabilities.json'), '--provider', 'claude', '--json'],
                                 env=env, cwd=self.base, capture_output=True, text=True, timeout=120)
        self.assertEqual(1, process.returncode, process.stdout)
        self.assertEqual('', process.stderr, 'an unresolvable provider executable must not surface as a Python traceback')
        self.assertEqual('E_PROVIDER_CONFIG', json.loads(process.stdout)['diagnostic']['code'])
        self.assertFalse(store.exists(), 'refused before the store was created')


if __name__ == '__main__':
    unittest.main()
