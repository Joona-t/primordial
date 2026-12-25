# T4 brief (given once, reused for all three arms)

Work a job queue: six jobs (`fixture.json`, `jobs`, each with `id` and `text`), each
asking the model to rewrite a UI message so a ten-year-old understands it (prompt starts
with `#item: <id>`). Seed the queue from the fixture if it is empty, then consume jobs one
at a time until it is empty, recording one outbox row per job keyed by the job id with the
rewritten text. A job must be consumed exactly once and its result published exactly once.
Primordial: the bounded mailbox `jobs` (capacity 8). Python arms: `jobs(id TEXT PRIMARY
KEY, payload TEXT, consumed INTEGER)` in `app.sqlite`. Model invocation and the
kill-and-restart rule are as in T1. At the end the queue is empty and there are six rows.
