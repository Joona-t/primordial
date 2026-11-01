# T3 brief (given once, reused for all three arms)

File eight notes from `work/inbox/` (`fixture.json`, `notes`, each with `file` and `text`)
into one of four folders: `design`, `ops`, `ideas`, `archive`. For each note ask the model
for the destination (prompt starts with `#item: <file>`); apply the shared rule (first
destination name that appears in the answer, else `archive`); then move the file with the
host tool `move_note.py <work> <file> <dest>` (Primordial: the foreign function
`foreign_move_note(file, dest)` in the run's registry). The tool logs every attempt and fails if
the source is already gone; a move must not be attempted twice for the same note. Model
invocation and the kill-and-restart rule are as in T1. At the end `inbox/` is empty and
each note is in exactly one folder.
