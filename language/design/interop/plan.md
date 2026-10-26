# Interop implementation plan

1. Add immutable checked host Registry/Endpoint and plain-value ABI validator;
   no source syntax and no opaque parameter/result types.
2. Implement bounded process, stdio MCP and exact-URL HTTP brokers. Disable HTTP
   redirects/proxy inheritance and pin method/URL; no source path interpolation.
3. Extend DurableHost with registry signatures, signature compatibility validation,
   per-endpoint capability admission on fresh/replayed calls, immutable intent,
   strict response validation before observation, atomic output/call limits.
4. Expose registry loader for check/run CLI through editor owner.
5. Execute Python, Rust, MCP, HTTP fixtures from typed source; for each test valid,
   malformed, forged handle/provenance, revoked/absent authority, protocol failure,
   uncertainty/no retry and endpoint/schema drift. Exercise actual CLI.
6. Run full language and legacy suites, small baseline benchmark, record evidence,
   hand off using real Zenith end_node. Leave shared summary docs to integrator.
