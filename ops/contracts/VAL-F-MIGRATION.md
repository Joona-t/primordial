# VAL-F-MIGRATION: Versioned storage migration

Surface: CLI/data.
Needs: VAL-E-COMPAT.
Behavior: Supported legacy/new stores retain identity/evidence; unknown schemas/semantics reject without mutation; supported upgrades are explicit, transactional and documented.
Evidence: Prechange fixture at 5e709ec; backup/hash comparison, interrupted migration, successful resume and unknown-version rejection.
Fail: Missing required evidence or undisclosed scope reduction is not a pass.
