The probe scripts in the parent directory are byte-for-byte copies of the validator's own scripts from
`language/validation/native_continuation_r1/` with the single textual substitution
`native_continuation_r1 -> native_revalidation_r1` (output directory and scratch directory), so that every run
here writes only under `language/validation/native_revalidation_r1/` and `/private/tmp/native_revalidation_r1/`.
Every observation in report.md comes from running them again in this lane; nothing from the earlier lane's logs is cited as evidence.
Scripts named `adv_*.py` are new in this lane.
