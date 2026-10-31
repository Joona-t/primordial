import json, sys, unittest
sys.path.insert(0, 'language/tests')
import test_lock_corpus as T
rows = []
original = T.LockCorpus.both
def recording(self, name, data):
    reference, native, lock = original(self, name, data)
    rows.append({'test': self._testMethodName, 'document': name, 'reference': list(T.diagnostic_of(reference[1])) + [reference[0], 'Traceback' in reference[2]],
                 'native': list(T.diagnostic_of(native[1])) + [native[0]]})
    return reference, native, lock
T.LockCorpus.both = recording
for name in ('test_finding_f1_unhashable_entry_is_check_11_on_both_engines', 'test_finding_f2_both_parsers_accept_the_same_documents', 'test_finding_f3_set_statement_spells_a_quoted_name_alike'):
    delattr(getattr(T.LockCorpus, name), '__unittest_expecting_failure__')
suite = unittest.defaultTestLoader.loadTestsFromTestCase(T.LockCorpus)
result = unittest.TextTestRunner(verbosity=1, stream=sys.stdout).run(suite)
json.dump(rows, open('/private/tmp/lock_corpus/corpus_table.json', 'w'), indent=1)
print('rows', len(rows), 'failures', len(result.failures), 'errors', len(result.errors))
for test, trace in result.failures:
    print('----', test.id().split('.')[-1], '\n', trace.strip().splitlines()[-1][:400])
