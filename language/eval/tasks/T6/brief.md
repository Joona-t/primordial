# T6 brief (given once, reused for all three arms)

Summarise six design notes in parallel, then merge. For each note (`fixture.json`, `docs`, each
with `id` and `text`) ask the model for a one-sentence summary; the six calls run concurrently
(prompt starts with `#item: <id>`). Record one outbox row per note keyed by its id holding the
summary. When all six are done, ask the model once to merge the six sentences into one short
paragraph (`#item: merged`) and record one row keyed `merged`. Model invocation, the
kill-and-restart rule and the `app.sqlite` contract are as in T1. At the end there are exactly
seven rows and no note was summarised twice.
