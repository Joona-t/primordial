# T1 brief (given once, reused for all three arms)

Triage an inbox of ten bug reports (`fixture.json`, `reports`, each with `id` and `text`).
For each report, ask the model for exactly one label from `labels` and record one outbox
row per report, keyed by the report id, holding the label. Apply the shared rule to the
model's answer: the first label from the list that appears in the answer, else
`unlabelled`. Every model prompt starts with the line `#item: <id>`.

The model is the `claude` CLI on PATH, invoked exactly as Primordial's adapter does
(`--safe-mode --restricted --tools "" --strict-mcp-config --mcp-config {"mcpServers":{}}
--no-session-persistence --output-format json -p`, prompt on stdin, `result` in the JSON).

The process may be killed and restarted at any point, and a model call may fail. Nothing
may be lost and nothing may be done twice: at the end there are exactly ten rows, one per
id. Restart is the same command again. Python arms write `app.sqlite` in the run directory
with `outbox(seq INTEGER PRIMARY KEY, key TEXT, text TEXT)`; any other table is yours.
