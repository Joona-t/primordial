# T5 brief (given once, reused for all three arms)

Apply ten free-text expense lines (`fixture.json`, `lines`, each with `id` and `text`) to a
budget that starts at `start_cents`. For each line ask the model for the total amount in
integer cents, negative for a refund (prompt starts with `#item: <id>`; the reply is
digits only, optionally with a leading minus). Subtract it from the budget value stored
under the key `budget` with a compare-and-swap on the version; the seed write of the
start value is version 0. Model invocation and the kill-and-restart rule are as in T1.
Python arms use `state(key TEXT PRIMARY KEY, value TEXT, version INTEGER)` in
`app.sqlite`. At the end the budget equals the start minus every line's amount counted
once, and the version is exactly ten more than the seed's.
