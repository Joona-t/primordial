#!/bin/bash
# Republish the benchmark last, from a quiet host, and clear the pending-republish declaration.
# `--publish` refuses unless the typed-call conformance corpus passes on both engines (run.py conformance_gate).
# Waits for four consecutive 30 s samples of the one-minute load under 1.5, logs the load before,
# during and after, and names what loads the host when no window is found (the Claude desktop
# app alone keeps a Mac mini above 1.5 while a session is open: run this when the mini is idle).
#   language/benchmarks/quiet_publish.sh reports/quiet_bench_r3 [max_minutes=720]
set -u
cd "$(dirname "$0")/.." || exit 1
R=${1:?evidence dir under language/, e.g. reports/quiet_bench_r3}; MAX=${2:-720}
TARGET=${PRIMORDIAL_CARGO_TARGET_DIR:-/private/tmp/primordial-native-readiness/target}
mkdir -p "$R"
load1() { sysctl -n vm.loadavg | awk '{print $2}'; }
echo "watch start $(date -u +%FT%TZ)" >> "$R/load-watch.txt"
n=0; tries=0
while [ $n -lt 4 ]; do
  l=$(load1); echo "$(date -u +%H:%M:%SZ) $l" >> "$R/load-watch.txt"
  if awk -v l="$l" 'BEGIN{exit !(l<1.5)}'; then n=$((n+1)); else n=0; fi
  tries=$((tries+1))
  if [ $tries -gt $((MAX*2)) ]; then
    echo "no quiet window in $MAX min; top CPU consumers: $(ps -Ao %cpu,comm -r | sed -n 2,4p | tr '\n' ';')" >> "$R/load-watch.txt"; exit 2
  fi
  [ $n -lt 4 ] && sleep 30
done
{ echo "run start $(date -u +%FT%TZ)"; uptime; } > "$R/load-before-after.txt"
( while true; do echo "$(date -u +%H:%M:%SZ) $(sysctl -n vm.loadavg)" >> "$R/load-during.txt"; sleep 30; done ) & SAMPLER=$!
PRIMORDIAL_CARGO_TARGET_DIR="$TARGET" PYTHONPATH=. python3.11 benchmarks/run.py --out "$R/protocol-run" \
  --scratch "/private/tmp/$(basename "$R")/protocol-scratch" --fresh-root-targets --publish benchmarks > "$R/run.log" 2>&1
rc=$?; echo "rc=$rc" >> "$R/run.log"
kill $SAMPLER 2>/dev/null
{ echo "run end $(date -u +%FT%TZ)"; uptime; } >> "$R/load-before-after.txt"
exit $rc
