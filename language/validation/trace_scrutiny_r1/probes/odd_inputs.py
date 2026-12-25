"""Odd CLI inputs for `primordial trace`: unicode / 5000-char / absent run id, relative store path, a --source that
needs a foreign registry, a directory as --source, a --root that makes the source escape, both show flags at once.
Usage: python odd_inputs.py <stores-dir> <results-dir>"""
import json, os, subprocess, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[4]  # repository root; LANG = REPO / 'language'; PY = os.path.expanduser('~/.local/bin/python3.11')
S = Path(sys.argv[1]); OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if k not in {'PYTHONPATH', 'PYTHONHOME'}}; env['PYTHONPATH'] = str(LANG)
src = OUT / 'foreign_src.prm'; src.write_text('module main; task main(input: Text) -> Text effects [foreign.call] { return foreign_echo(input); }\n')
cases = {
 'unicode-run': (['--store', S / 'apps.sqlite', '--run-id', 'ρυν🜂', '--json'], None),
 'long-run-5000': (['--store', S / 'apps.sqlite', '--run-id', 'a' * 5000, '--json'], None),
 'no-run-flag': (['--store', S / 'apps.sqlite', '--json'], None),
 'relative-store': (['--store', 'stores/apps.sqlite', '--run-id', 'add-1', '--json'], S.parent),
 'source-needs-foreign-registry': (['--store', S / 'foreign.sqlite', '--run-id', 'f-ok', '--source', src, '--json'], None),
 'source-is-directory': (['--store', S / 'apps.sqlite', '--run-id', 'add-1', '--source', LANG / 'apps', '--json'], None),
 'source-root-escape': (['--store', S / 'apps.sqlite', '--run-id', 'worker-1', '--source', LANG / 'apps/worker.prm', '--root', '/private/tmp', '--json'], None),
 'show-bodies-and-receipts': (['--store', S / 'uncertain.sqlite', '--run-id', 'ok', '--show-bodies', '--show-receipts', '--json'], None),
}
for name, (args, cwd) in cases.items():
    p = subprocess.run([PY, '-m', 'primordial', 'trace', *map(str, args)], cwd=str(cwd or REPO), env=env, capture_output=True, text=True, timeout=120)
    shown = ' '.join(a if len(a) < 60 else a[:20] + f'…({len(a)} chars)' for a in map(str, args)).replace(str(Path.home()), '~')
    (OUT / f'{name}.out.txt').write_text(f"$ primordial trace {shown}\nexit={p.returncode}\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}".replace(str(Path.home()), '~'))
    try: d = json.loads(p.stdout); head = d.get('status') + ' ' + (d['diagnostic']['code'] + ': ' + d['diagnostic']['message'][:80] if 'diagnostic' in d else str(d.get('source', {}).get('status')))
    except ValueError: head = (p.stdout or p.stderr)[:160].replace('\n', ' ')
    print(f"{name:32} exit={p.returncode} traceback={'Traceback' in p.stderr} :: {head}")
    if name == 'show-bodies-and-receipts':
        print('   both flags: ARGV-SECRET present =', 'ARGV-SECRET-7731' in p.stdout, '; input text present =', 'OK-INPUT-TEXT' in p.stdout)
print('files created beside stores:', sorted(os.listdir(S)))
