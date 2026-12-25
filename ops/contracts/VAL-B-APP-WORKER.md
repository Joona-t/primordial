# VAL-B-APP-WORKER: task worker

Surface: Primordial CLI application.
Needs: VAL-B-FUNCTIONS, VAL-B-DATA, VAL-B-GENERICS, VAL-B-MODULES, VAL-E-REPLAY.
Behavior: Consumes work, records effects/evidence, exposes explicit success/failure and resumes without repeating committed actions; business logic is Primordial source, not host-language glue.
Evidence: Independent variable-input and failure/restart cases with exact expected data/actions; public source and runnable CLI instructions.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
