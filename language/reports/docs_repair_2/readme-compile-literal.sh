export PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
$P compile notes.prm --output notes-native --json
./notes-native --inputs '{"title":"groceries","body":"milk"}'
