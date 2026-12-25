mkdir -p out
$P lock notes.prm
$P run notes.prm --entry persist \
  --inputs '{"title":"groceries","body":"milk"}' \
  --store out/notes.sqlite --run-id notes-1 \
  --allow store.read,store.write,outbox.write \
  --lock primordial.lock --json
