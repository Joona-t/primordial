# T2 brief (given once, reused for all three arms)

Write release notes from thirty commit subjects (`fixture.json`, `subjects`, in order,
`chunk_size` 10). Summarise each chunk of ten with one model call (prompt starts with
`#item: chunk-N`, N = 1..3), then merge the three summaries with one model call
(`#item: notes`) and record one outbox row keyed `notes` holding the merged text. Model
invocation, the kill-and-restart rule and the `app.sqlite` contract are as in T1. At the
end there is exactly one `notes` row and no chunk was summarised twice.
