# VAL-B-APP-SERVICE: stateful service

Surface: Primordial CLI application.
Needs: VAL-B-FUNCTIONS, VAL-B-DATA, VAL-B-GENERICS, VAL-B-MODULES, VAL-E-REPLAY.
Behavior: Processes versioned requests against durable state with restart, conflict and invalid-request outcomes; business logic is Primordial source, not host-language glue.
Evidence: Independent variable-input and failure/restart cases with exact expected data/actions; public source and runnable CLI instructions.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
