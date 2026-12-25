# Local mission orchestration

This directory records how the full-language roadmap is executed. Product sources
remain in `language/`. The runtime stores its private task state under ignored
`.zenith-data/`; it is not a package dependency and must never ship with a release.

`zenith_bridge.py` connects the installed Zenith MCP server to native session agents.
The installed ACP launcher currently hardcodes disabled permission controls, so this
bridge deliberately never calls it. Zenith still owns task scheduling, assertions,
validation gates, attention decisions and closure. A real worker invokes MCP
`end_node`; a file existing without a valid runtime handoff is not completion.

Dependencies: the installed Zenith virtual environment, not the language runtime.
Use its Python explicitly. `call TOOL ARGS.json` calls the orchestration MCP API.
`handoff REQUEST.json ARGS.json` calls the worker/validator MCP API. A dispatched
request waits for the assigned native agent. Do not forge a worker report to unblock
that wait. Stop or repair orchestration through its lifecycle tools.

`guides/` describes worker/validator conduct. Mission contracts and task artifacts
will be exported here after review so the next agent can reconstruct obligations
without private chat history. Pending contracts must remain pending in public status.
