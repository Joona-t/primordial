"""Exact-match edits to tests/test_compile_hardening.py for D11 and D12. No existing assertion is weakened."""
from pathlib import Path
PATH = Path.home() / 'Documents/primordial/language/tests/test_compile_hardening.py'
text = PATH.read_text()
pairs = [
("""Repair round 2 (validation/compile_hardening_revalidation_r1): the artifact is the one Cargo reports for this
build, never an assumed path, and `CARGO_BUILD_TARGET` is cleared and recorded (D10).
""",
 """Repair round 2 (validation/compile_hardening_revalidation_r1): the artifact is the one Cargo reports for this
build, never an assumed path, and `CARGO_BUILD_TARGET` is cleared and recorded (D10).
Repair round 3 (validation/compile_hardening_revalidation_r2): `CARGO_INCREMENTAL` / `CARGO_BUILD_INCREMENTAL` are
cleared and recorded and `build.incremental=false` is pinned through --config (D11); the type nesting bound applies to
inferred types as well as annotations, so check, run and the native checker agree (D12).
"""),
# D12 test, after the annotation-bound test.
("""            self.assertEqual(0, verdict.returncode, verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])

    def test_same_program_is_rejected_identically_by_every_interpreter(self):
""",
 """            self.assertEqual(0, verdict.returncode, verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])

    def test_inferred_type_nesting_is_bounded_like_annotations(self):
        \"\"\"D12: a type the checker infers, with no annotation anywhere near it, obeys the same 128 bound as an annotation.

        Before the repair `[[[…]]]` 129 deep passed `check` and ran on both interpreters while `compile` was refused by the
        native checker (`E_IR_LIMIT "Type nesting exceeds128"`). Three inferred shapes: a bare list literal, an at-bound
        annotated parameter wrapped one more level by a literal, and a generic call whose result type is one level deeper
        than its explicit type argument. At the bound the IR passes the native checker; one past it `check` and `run` refuse
        on every interpreter with the annotation's own code and message, a span, and an empty stderr.
        \"\"\"
        def literal(n):
            return 'module main;\\ntask main()->I64 effects[]{let v = ' + '[' * n + '1' + ']' * n + ';return 1;}\\n'

        def wrapped(n):
            deep = 'List<' * MAX_TYPE_NESTING + 'I64' + '>' * MAX_TYPE_NESTING
            return 'module main;\\ntask main(xs:' + deep + ')->I64 effects[]{let v = ' + '[' * n + 'xs' + ']' * n + ';return 1;}\\n'

        def generic(n):
            arg = 'List<' * n + 'I64' + '>' * n
            return ('module main;\\nfn w<T>(x:T)->List<T>{return [x];}\\n'
                    'task main(xs:' + arg + ')->I64 effects[]{let v = w<' + arg + '>(xs);return 1;}\\n')
        self.assertEqual('ok', self.outcome(literal(MAX_TYPE_NESTING)))
        self.assertEqual('ok', self.outcome(wrapped(0)))
        self.assertEqual('ok', self.outcome(generic(MAX_TYPE_NESTING - 1)), 'type argument 127 deep, result 128 deep')
        for name, source in (('list literal', literal(MAX_TYPE_NESTING + 1)), ('deep list literal', literal(2 * MAX_TYPE_NESTING)),
                             ('wrapped parameter', wrapped(1)), ('generic result', generic(MAX_TYPE_NESTING))):
            with self.subTest(name):
                code, message, line, column = self.outcome(source)
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
                self.assertTrue(line > 0 and column > 0)
        pythons = interpreters()
        self.assertIn(os.path.realpath(sys.executable), [os.path.realpath(p) for p in pythons])
        for python in pythons:
            for command in ('check', 'run'):
                result = self.check_cli(python, literal(MAX_TYPE_NESTING + 1), command=command)
                self.assertEqual('error', result['status'], (python, command, result))
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (result['diagnostic']['code'], result['diagnostic']['message']), (python, command, result))
                self.assertIsNotNone(result['diagnostic']['span'], result)
            self.assertEqual(1, self.check_cli(python, literal(MAX_TYPE_NESTING), command='run')['value'], 'at the bound the program runs')
        with tempfile.TemporaryDirectory(prefix='primordial-inferred-type-') as td:
            path = Path(td) / 'ir.json'
            path.write_bytes(encode(check_source(literal(MAX_TYPE_NESTING))))
            verdict = subprocess.run([sys.executable, '-m', 'primordial', 'verify', str(path), '--json'],
                                     env=cli_env(), capture_output=True, text=True, timeout=120)
            self.assertEqual(0, verdict.returncode, 'the native checker accepts the inferred type at the bound: ' + verdict.stdout + verdict.stderr)
            self.assertEqual('primordial-ir-1', json.loads(verdict.stdout)['format'])

    def test_same_program_is_rejected_identically_by_every_interpreter(self):
"""),
# D11 unit test, after the profile unit test.
("""        self.assertEqual(['[profile.release]'] + [k + '=' + native_backend.toml_value(v) for k, v in RELEASE_PROFILE.items()],
                         native_backend.release_manifest_profile().splitlines(), 'the manifest and the --config pins come from one table')

""",
 """        self.assertEqual(['[profile.release]'] + [k + '=' + native_backend.toml_value(v) for k, v in RELEASE_PROFILE.items()],
                         native_backend.release_manifest_profile().splitlines(), 'the manifest and the --config pins come from one table')

    def test_cargo_environment_clears_incremental_spellings_and_pins_build_incremental(self):
        \"\"\"D11: CARGO_INCREMENTAL and CARGO_BUILD_INCREMENTAL outrank `profile.release.incremental`; both are cleared and
        named, and `build.incremental=false` is pinned through --config, which outranks a config file's `[build]` table.\"\"\"
        operator = {'PATH': '/usr/bin', 'CARGO_INCREMENTAL': '1', 'CARGO_BUILD_INCREMENTAL': 'true', 'CARGO_INCREMENTAL_EXTRA': 'kept',
                    'CARGO_BUILD_JOBS': '2', 'CARGO_HOME': '/home/x/.cargo'}
        env, cleared = cargo_environment(environ=operator)
        self.assertEqual(['CARGO_BUILD_INCREMENTAL', 'CARGO_INCREMENTAL'], cleared)
        self.assertEqual({'PATH', 'CARGO_INCREMENTAL_EXTRA', 'CARGO_BUILD_JOBS', 'CARGO_HOME'}, set(env), 'only the two spellings are cleared')
        self.assertTrue(all(CLEARED_VARIABLES.match(name) for name in cleared))
        self.assertEqual({'incremental': False}, native_backend.BUILD_CONFIG)
        self.assertEqual(['--config', 'build.incremental=false'], native_backend.build_config())
        self.assertFalse(RELEASE_PROFILE['incremental'], 'the build key and the profile key pin the same answer')

"""),
# D11 integration: the profile override test gains the incremental channels.
("""        Three channels: `CARGO_PROFILE_RELEASE_*` in the environment (cleared and recorded), a `.cargo/config.toml` in the
        operator's cwd (no longer on Cargo's search path, which starts at the staged manifest), and a `.cargo/config.toml`
        above the target root (on the search path: only the `--config` pins stop it). The last needs its own target
        directory, so it is a cold build.
        \"\"\"
        clean = compile_program(self.program, self.root / 'tiny-profile-clean', notices=False)
        self.assertEqual(RELEASE_PROFILE, clean['release_profile'])
        override = '[profile.release]\\nopt-level = 1\\ndebug = 2\\nlto = true\\ncodegen-units = 1\\npanic = "abort"\\nstrip = "none"\\nsplit-debuginfo = "packed"\\n[build]\\nrustflags = ["-Cdebuginfo=2"]\\n'
        work = self.root / 'profile-work'
        (work / '.cargo').mkdir(parents=True)
        (work / 'tiny.prm').write_text(TINY)
        (work / '.cargo' / 'config.toml').write_text(override)
        variables = {'CARGO_PROFILE_RELEASE_OPT_LEVEL': '1', 'CARGO_PROFILE_RELEASE_DEBUG': '2', 'CARGO_PROFILE_RELEASE_LTO': 'fat'}
""",
 """        Three channels: `CARGO_PROFILE_RELEASE_*` in the environment (cleared and recorded), a `.cargo/config.toml` in the
        operator's cwd (no longer on Cargo's search path, which starts at the staged manifest), and a `.cargo/config.toml`
        above the target root (on the search path: only the `--config` pins stop it). The last needs its own target
        directory, so it is a cold build. D11 adds the incremental channels to each: `CARGO_INCREMENTAL` and
        `CARGO_BUILD_INCREMENTAL` in the environment (cleared and recorded) and `[build] incremental = true` in both config
        files (pinned off by `--config build.incremental=false`); before the repair each of them changed the binary.
        \"\"\"
        clean = compile_program(self.program, self.root / 'tiny-profile-clean', notices=False)
        self.assertEqual(RELEASE_PROFILE, clean['release_profile'])
        override = '[profile.release]\\nopt-level = 1\\ndebug = 2\\nlto = true\\ncodegen-units = 1\\npanic = "abort"\\nstrip = "none"\\nsplit-debuginfo = "packed"\\n[build]\\nrustflags = ["-Cdebuginfo=2"]\\nincremental = true\\n'
        work = self.root / 'profile-work'
        (work / '.cargo').mkdir(parents=True)
        (work / 'tiny.prm').write_text(TINY)
        (work / '.cargo' / 'config.toml').write_text(override)
        variables = {'CARGO_PROFILE_RELEASE_OPT_LEVEL': '1', 'CARGO_PROFILE_RELEASE_DEBUG': '2', 'CARGO_PROFILE_RELEASE_LTO': 'fat',
                     'CARGO_INCREMENTAL': '1', 'CARGO_BUILD_INCREMENTAL': 'true'}
"""),
("""        self.assertEqual(clean['binary_sha256'], result['binary_sha256'], 'a [profile.release] table above the build is overridden by the pins')
        self.assertEqual(sorted(k for k in os.environ if CLEARED_VARIABLES.match(k)), result['cleared_environment'])
""",
 """        self.assertEqual(clean['binary_sha256'], result['binary_sha256'], 'a [profile.release] table above the build is overridden by the pins')
        self.assertEqual(sorted(k for k in os.environ if CLEARED_VARIABLES.match(k)), result['cleared_environment'])
        self.assertFalse((above / 'target' / 'release' / 'incremental').exists(), '[build] incremental = true above the build is pinned off: no incremental artifacts')
"""),
]
for old, new in pairs:
    assert text.count(old) == 1, (old[:80], text.count(old))
    text = text.replace(old, new)
PATH.write_text(text)
print('patched', PATH)
