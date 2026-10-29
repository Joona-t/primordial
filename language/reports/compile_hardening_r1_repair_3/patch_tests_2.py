"""Second pass on the new tests: two of my assertions were wrong about the world, not the product.
1. At 255+ unannotated brackets the parser's source bound (256) fires before the checker runs; the type bound owns 129..254.
2. Cargo creates `<target>/release/incremental/` in every layout; an incremental build is what leaves entries inside it."""
from pathlib import Path
PATH = Path.home() / 'Documents/primordial/language/tests/test_compile_hardening.py'
text = PATH.read_text()
pairs = [
("""        for name, source in (('list literal', literal(MAX_TYPE_NESTING + 1)), ('deep list literal', literal(2 * MAX_TYPE_NESTING)),
                             ('wrapped parameter', wrapped(1)), ('generic result', generic(MAX_TYPE_NESTING))):
            with self.subTest(name):
                code, message, line, column = self.outcome(source)
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
                self.assertTrue(line > 0 and column > 0)
""",
 """        for name, source in (('list literal', literal(MAX_TYPE_NESTING + 1)), ('deep list literal', literal(2 * MAX_TYPE_NESTING - 2)),
                             ('wrapped parameter', wrapped(1)), ('generic result', generic(MAX_TYPE_NESTING))):
            with self.subTest(name):
                code, message, line, column = self.outcome(source)
                self.assertEqual(('E_LIMIT', EXPLICIT_TYPE), (code, message))
                self.assertTrue(line > 0 and column > 0)
        # Parsing precedes checking: from 255 unannotated brackets on, the parser's own source bound (256, counted with the
        # enclosing block) fires first, so the type bound owns 129..254 and the source bound everything deeper. Measured, not assumed.
        self.assertEqual(('E_LIMIT', EXPLICIT), self.outcome(literal(2 * MAX_TYPE_NESTING))[:2])
"""),
("""        self.assertFalse((above / 'target' / 'release' / 'incremental').exists(), '[build] incremental = true above the build is pinned off: no incremental artifacts')
""",
 """        # Cargo creates `<target>/release/incremental/` in every layout; an incremental build is what leaves entries inside it
        # (the validator's probe found `primordial_program-…` there). Pinned off, the directory stays empty after a cold build.
        self.assertEqual([], sorted(p.name for p in (above / 'target' / 'release' / 'incremental').iterdir()),
                         '[build] incremental = true above the build is pinned off: no incremental artifacts')
"""),
]
for old, new in pairs:
    assert text.count(old) == 1, (old[:80], text.count(old))
    text = text.replace(old, new)
PATH.write_text(text)
print('patched', PATH)
