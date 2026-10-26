# Retained editor iterations

- Initial 10 editor tests passed. Full baseline regression including those tests:
  102 methods passed (language-suite.log), 122 legacy passed (legacy-suite.log).
- Added dependency-buffer and permission tests. Dependency diagnostics initially
  appeared on the entry buffer: canonical /private/var and client /var URI strings
  differed on macOS. Fixed matching by resolved filesystem identity, retaining the
  client's URI; the independent assertion now passes. The new permission fixture
  initially expected E_CAPABILITY; existing runtime contract uses E_PERMISSION,
  confirmed from the runtime. Corrected the new fixture expectation without changing
  runtime code or a preexisting assertion.
- Expanded concurrent checkout suite reached127 methods. Four HTTP endpoint startup
  errors (language-suite-final.log) reproduced in a one-line loopback bind probe as
  PermissionError: Operation not permitted. No editor tests failed. Requested normal
  sandbox escalation for the local regression suite; this is not a test skip or a
  fabricated HTTP result. Successful authorized results are recorded separately.
- Boundary corpus: 96 variations insert a Unicode comment at every token boundary
  of a generic/record/if program. Twice formatting is identical; evaluation remains2.
