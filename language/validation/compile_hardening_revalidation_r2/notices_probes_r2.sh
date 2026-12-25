#!/bin/zsh
# Notices default (owner decision): default bundle location for several output spellings, --no-notices on both
# interpreters, refusal of pre-existing bundle paths, an incomplete bundle reported (root B's CARGO_HOME copy with a
# crate's license files removed), and a concurrency probe (two compiles racing on the shared cache).
set -u
R=/private/tmp/compile_hardening_scrutiny_r1/revalidation_r2
PY=$HOME/.local/bin/python3.11
PY315=$HOME/Documents/primordial/.venv/bin/python
B=$R/deep/er/rootB
export PYTHONPATH=$HOME/Documents/primordial/language PRIMORDIAL_CARGO_TARGET_DIR=/private/tmp/primordial-native-readiness/target
W=$R/notices; rm -rf $W; mkdir -p $W/sub/dir; cd $W
printf 'module main;\ntask main()->I64 effects[]{return 41+1;}\n' > tiny.prm
printf 'module main;\ntask main()->I64 effects[]{return 7;}\n' > seven.prm
report() { $PY -c "
import json,sys
try: d=json.load(open('$2'))
except Exception as e: print('$1', 'NO JSON', e); sys.exit()
n=d.get('notices'); print('$1', 'status', d.get('status'), 'binary', (d.get('binary_sha256') or '')[:16], 'cleared', d.get('cleared_environment'), 'notices', None if n is None else (n.get('path'), n.get('status'), n.get('sha256','')[:16], n.get('packages'), n.get('unresolved')))
if d.get('diagnostic'): print('   diagnostic', json.dumps(d['diagnostic'])[:500])"; }
echo "== N0 baseline on the shared cache $(date -u +%T)"; $PY -m primordial compile tiny.prm --output n0 --json > n0.json; echo "exit=$?"; report N0 n0.json; ls -d n0*
echo "== N1 default location: relative output in a subdirectory, absolute output, dotted name, name ending in .notices"
$PY -m primordial compile tiny.prm --output sub/dir/prog --json > n1a.json; echo "exit=$?"; report N1a n1a.json; ls -d sub/dir/*
$PY -m primordial compile tiny.prm --output $W/abs.bin --json > n1b.json; echo "exit=$?"; report N1b n1b.json; ls -d $W/abs.bin*
$PY -m primordial compile tiny.prm --output ./dotted.name.ext --json > n1c.json; echo "exit=$?"; report N1c n1c.json; ls -d dotted*
$PY -m primordial compile tiny.prm --output weird.notices --json > n1d.json; echo "exit=$?"; report N1d n1d.json; ls -d weird*
echo "-- bundle hashes equal across spellings and equal to the two-root bundles (52f19d9e...)"; $PY -c "
import json
for f in ('n0','n1a','n1b','n1c','n1d'):
    d=json.load(open(f+'.json')); n=d.get('notices'); print(f, n and (n['sha256'][:16], n['packages'], n['unresolved'], n['status'], n['path']))"
echo "-- bundle json output field, staging, file count, path census"; $PY -c "import json; d=json.load(open('sub/dir/prog.notices/third-party-notices.json')); print('output field:', repr(d['output']), 'status', d['status'])"
echo ".staging present? $([ -e sub/dir/prog.notices/.staging ] && echo yes || echo no); files: $(find sub/dir/prog.notices -type f | wc -l | tr -d ' '); home mentions: $(grep -r -l -F $HOME sub/dir/prog.notices | wc -l | tr -d ' '); tmp mentions: $(grep -r -l -F /private/tmp sub/dir/prog.notices | wc -l | tr -d ' ')"
echo "-- independent recomputation of the recorded bundle hash (sorted relative paths + NUL + bytes)"; $PY -c "
import hashlib, json
from pathlib import Path
root=Path('sub/dir/prog.notices'); h=hashlib.sha256(b''.join(str(p.relative_to(root)).encode()+b'\0'+p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file())).hexdigest()
print('recomputed', h[:16], 'recorded', json.load(open('n1a.json'))['notices']['sha256'][:16], 'equal', h==json.load(open('n1a.json'))['notices']['sha256'])"
echo "== N2 --no-notices on both interpreters, human output, --help, flag before the file, misspelling"
$PY -m primordial compile tiny.prm --output nn311 --no-notices --json > nn311.json; echo "exit=$?"; report NN311 nn311.json; ls -d nn311*
$PY315 -m primordial compile tiny.prm --output nn315 --no-notices --json > nn315.json; echo "exit=$?"; report NN315 nn315.json; ls -d nn315*
echo "-- human output:"; $PY -m primordial compile tiny.prm --output nn-human --no-notices | grep -n -i notices; ls -d nn-human*
echo "-- human output with the default bundle:"; $PY -m primordial compile tiny.prm --output nn-human2 | grep -n -i -A7 '"notices"' | head -9
echo "-- --help:"; $PY -m primordial compile --help | grep -n -A1 no-notices
echo "-- flag before file:"; $PY -m primordial compile --no-notices tiny.prm --output nn-order --json | cut -c1-60; ls -d nn-order*
echo "-- misspelling --no-notice (argparse abbreviation):"; $PY -m primordial compile tiny.prm --output nn-abbr --no-notice --json | cut -c1-60; echo "exit=$?"; ls -d nn-abbr*
echo "-- --no-notices=0 (bad value form):"; $PY -m primordial compile tiny.prm --output nn-bad --no-notices=0 --json; echo "exit=$?"; ls -d nn-bad* 2>/dev/null || echo "(nothing written)"
echo "== N3 pre-existing bundle paths are refused before any build and left alone"
mkdir pre.notices; echo keep > pre.notices/keep.txt; $PY -m primordial compile tiny.prm --output pre --json; echo "exit=$?"; ls pre.notices; [ -e pre ] && echo "BINARY WRITTEN (bad)" || echo "no binary"
touch prefile.notices; $PY -m primordial compile tiny.prm --output prefile --json; echo "exit=$?"; ls -la prefile.notices | awk '{print $5, $9}'
ln -s /nonexistent dangling.notices; $PY -m primordial compile tiny.prm --output dangling --json; echo "exit=$?"; ls -la dangling.notices | awk '{print $9, $10, $11}'
$PY -m primordial compile tiny.prm --output eq --emit-ir eq.notices --json; echo "exit=$?"; ls -d eq* 2>/dev/null || echo "(nothing written)"
echo "-- with --no-notices a pre-existing <output>.notices directory is NOT claimed and not touched:"; mkdir free.notices; echo keep > free.notices/keep.txt; $PY -m primordial compile tiny.prm --output free --no-notices --json > free.json; echo "exit=$?"; report FREE free.json; ls free.notices; cat free.notices/keep.txt
echo "== N4 incomplete bundle reported, not hidden (root B's CARGO_HOME copy, license files of one crate removed; root B target) $(date -u +%T)"
B_ENV=(env CARGO_HOME=$B/cargo-home TMPDIR=$B/tmp PYTHONPATH=$B/language PRIMORDIAL_CARGO_TARGET_DIR=$B/target)
CRATE=$(ls -d $B/cargo-home/registry/src/*/ahash-0.8.* | head -1); echo "crate dir $CRATE"; ls $CRATE | grep -i -E 'licen|copying|notice'
mkdir -p $W/removed-license && cp $CRATE/LICENSE-* $W/removed-license/ && rm $CRATE/LICENSE-*
ls $CRATE | grep -i -E 'licen|copying|notice' || echo "(no license files left in crate)"
$B_ENV $PY -m primordial compile $B/work/tiny.prm --output $B/out/inc --json > inc.json; echo "exit=$?"; report INC inc.json
$PY -c "import json; d=json.load(open('inc.json')); print('result.notices =', json.dumps(d.get('notices')))"
$PY -c "import json; d=json.load(open('$B/out/inc.notices/third-party-notices.json')); print('bundle status', d['status'], 'unresolved', json.dumps(d['unresolved'])[:300])"
grep -n -i "unresolved\|Status:" $B/out/inc.notices/THIRD-PARTY-NOTICES.md | head -5
echo "-- human output of the same compile"; $B_ENV $PY -m primordial compile $B/work/tiny.prm --output $B/out/inch > inc-human.txt; echo "exit=$?"; grep -n -A7 '"notices"' inc-human.txt | head -9
echo "-- binary unchanged by the missing license files?"; $PY -c "
import json; a=json.load(open('$R/B-tiny.json')); b=json.load(open('inc.json')); print('same binary as root B tiny:', a['binary_sha256']==b['binary_sha256'], '| bundle hash differs from complete:', a['notices']['sha256']!=b['notices']['sha256'])"
echo "-- restore"; cp $W/removed-license/LICENSE-* $CRATE/ && ls $CRATE | grep -c LICENSE
echo "== N5 concurrency: two compiles of different programs racing on the shared cache with distinct outputs $(date -u +%T)"
$PY -m primordial compile tiny.prm --output race42 --json > race42.json 2> race42.err &
$PY -m primordial compile seven.prm --output race7 --json > race7.json 2> race7.err &
wait; echo "both finished"; report RACE42 race42.json; report RACE7 race7.json
env PATH=/nonexistent ./race42 --json; env PATH=/nonexistent ./race7 --json
$PY -c "
import json; a=json.load(open('race42.json')); b=json.load(open('race7.json')); print('race binaries distinct:', a['binary_sha256']!=b['binary_sha256'], '| race42 equals n0 (same program):', a['binary_sha256']==json.load(open('n0.json'))['binary_sha256'])"
diff -r race42.notices race7.notices && echo "race bundles identical"
echo "== N6 same output name racing (second must be refused, first intact)"
$PY -m primordial compile tiny.prm --output same --json > same1.json 2> same1.err &
$PY -m primordial compile seven.prm --output same --json > same2.json 2> same2.err &
wait; report SAME1 same1.json; report SAME2 same2.json; ls -d same*; env PATH=/nonexistent ./same --json
echo "done $(date -u +%T)"
