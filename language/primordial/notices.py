# SPDX-License-Identifier: AGPL-3.0-or-later
"""Third-party notice bundle for compiled Primordial applications.

A compiled Primordial program links the Primordial native runtime and the Rust
crates that Cargo resolves for it. The wheel does not redistribute those crates,
so their license and notice obligations attach to the compiled binary. This module
assembles that bundle from the actual resolved dependency graph and the local
Cargo registry sources: nothing is guessed, and a crate without a discoverable
notice file is reported as unresolved rather than silently passed.

Some published crates omit the license files their manifests and source headers
refer to (the files live at the repository root, outside the crate directory).
For those, this package carries the upstream texts as data under
``notice_resources/<name>-<version>/`` together with a ``SOURCE.json`` recording
the URL, repository reference and SHA-256 of each file. Such texts are used only
when the crate ships none, are verified against the recorded hash, and are labelled
"supplied from upstream repository ... at ..." rather than attributed to the crate.
The same mechanism supplies the Rust project's COPYRIGHT and license texts for the
installed ``rustc`` release when the sysroot ships no inventory; that entry is
labelled toolchain-version matched and states what it is not.
"""
import hashlib
import importlib.metadata
from importlib.resources import files
import json
from pathlib import Path
import re
import shutil
import subprocess

from .frontend import Diagnostic

DISTRIBUTION = 'primordial-language'
NOTICE_NAMES = re.compile(r'^(licen[cs]e|copying|copyright|notice|authors|patents)', re.IGNORECASE)
PREFERRED = ['Apache-2.0', 'MIT', 'BSD-3-Clause', 'BSD-2-Clause', 'ISC', 'Unicode-3.0', 'Zlib', 'BSL-1.0', 'Unlicense']
MAX_NOTICE_BYTES = 1024 * 1024
RESOURCE_SCHEMA = 'primordial-notice-resource-1'
CRATE_SOURCE = 'crate source'
HASH_MISMATCH = 'supplied notice text does not match its recorded hash'


def native_root():
    return Path(str(files('primordial').joinpath('native_src')))


def notice_resources_root():
    return Path(str(files('primordial').joinpath('notice_resources')))


def own_license_texts():
    """Primordial's own LICENSE/NOTICE: from installed metadata, else the checkout."""
    found = {}
    try:
        distribution = importlib.metadata.distribution(DISTRIBUTION)
        for name in ('LICENSE', 'NOTICE'):
            text = distribution.read_text('licenses/' + name)
            if text is not None:
                found[name] = text
    except importlib.metadata.PackageNotFoundError:
        pass
    if len(found) < 2:
        root = Path(__file__).resolve().parents[1]
        for name in ('LICENSE', 'NOTICE'):
            candidate = root / name
            if name not in found and candidate.is_file():
                found[name] = candidate.read_text(encoding='utf-8')
    return found


def host_target():
    if not shutil.which('rustc'):
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'Cargo and a Rust toolchain are required')
    output = subprocess.run(['rustc', '-vV'], capture_output=True, text=True, timeout=30)
    if output.returncode:
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'rustc -vV failed: ' + output.stderr.strip())
    match = re.search(r'^host: (\S+)$', output.stdout, re.MULTILINE)
    if not match:
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'rustc did not report its host target')
    return match.group(1), output.stdout.strip()


def toolchain_field(toolchain, name):
    match = re.search(r'^' + re.escape(name) + r': (\S+)$', toolchain, re.MULTILINE)
    return match.group(1) if match else None


def resolved_graph(root, target):
    if not shutil.which('cargo'):
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'Cargo and a Rust toolchain are required')
    command = ['cargo', 'metadata', '--offline', '--locked', '--format-version', '1',
               '--filter-platform', target, '--manifest-path', str(root / 'Cargo.toml')]
    output = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if output.returncode:
        raise Diagnostic('E_NATIVE_TOOLCHAIN', 'cargo metadata failed: ' + output.stderr.strip()[-2000:])
    metadata = json.loads(output.stdout)
    ids = {node['id'] for node in metadata['resolve']['nodes']}
    packages = [p for p in metadata['packages'] if p['id'] in ids]
    own = [p for p in packages if p['source'] is None]
    third_party = [p for p in packages if p['source'] is not None]
    return own, sorted(third_party, key=lambda p: (p['name'], p['version']))


def parse_license_expression(expression):
    """Tiny SPDX reader: returns a tree of ('or'|'and', [...]) or ('id', text)."""
    text = expression.replace('/', ' OR ')
    tokens = re.findall(r'\(|\)|\bAND\b|\bOR\b|[^\s()]+(?:\s+WITH\s+[^\s()]+)?', text)
    position = [0]

    def peek():
        return tokens[position[0]] if position[0] < len(tokens) else None

    def take():
        if position[0] >= len(tokens):
            raise ValueError(expression)
        position[0] += 1
        return tokens[position[0] - 1]

    def atom():
        token = take()
        if token == '(':
            node = disjunction()
            if take() != ')':
                raise ValueError(expression)
            return node
        if token in {'AND', 'OR', ')', None}:
            raise ValueError(expression)
        return ('id', token)

    def conjunction():
        parts = [atom()]
        while peek() == 'AND':
            take()
            parts.append(atom())
        return parts[0] if len(parts) == 1 else ('and', parts)

    def disjunction():
        parts = [conjunction()]
        while peek() == 'OR':
            take()
            parts.append(conjunction())
        return parts[0] if len(parts) == 1 else ('or', parts)

    tree = disjunction()
    if peek() is not None:
        raise ValueError(expression)
    return tree


def select_terms(tree):
    """Choose one branch of each OR (preferring Apache-2.0, then MIT); keep every AND component."""
    kind, body = tree
    if kind == 'id':
        return [body]
    if kind == 'and':
        return [term for part in body for term in select_terms(part)]
    options = [select_terms(part) for part in body]
    for preferred in PREFERRED:
        for option in options:
            if preferred in option:
                return option
    return options[0]


def notice_files(package_dir):
    found = []
    for path in sorted(package_dir.rglob('*')):
        if not path.is_file() or path.is_symlink():
            continue
        if any(part in {'target', 'tests', 'benches', 'examples', '.git'} for part in path.relative_to(package_dir).parts[:-1]):
            continue
        if NOTICE_NAMES.match(path.name) and path.stat().st_size <= MAX_NOTICE_BYTES:
            found.append(path)
    return found


def supplied_resource(name, version, resources=None):
    """The packaged upstream texts for name-version, or None. Never guesses across versions."""
    root = Path(resources) if resources is not None else notice_resources_root()
    directory = root / (name + '-' + version)
    record = directory / 'SOURCE.json'
    if not record.is_file():
        return None
    label = directory.name + '/SOURCE.json'
    try:
        data = json.loads(record.read_text(encoding='utf-8'))
    except (ValueError, UnicodeDecodeError, RecursionError) as exc:
        # RecursionError: a recursive decoder (CPython <= 3.11 here) gives up on deep nesting; the
        # record is unreadable package input either way, as for host inputs and lockfiles.
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record is not valid JSON: ' + label) from exc
    if not isinstance(data, dict):
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record is not a JSON object: ' + label)
    if data.get('schema') != RESOURCE_SCHEMA or data.get('package') != name or data.get('version') != version:
        return None
    validate_resource_record(data, label)
    data['directory'] = directory
    return data


def validate_resource_record(data, label):
    """Refuse a SOURCE.json whose shape the copier cannot use, as bad package input rather than a traceback.

    `repository` and `ref.{kind,name,commit}` are strings (they form the provenance label);
    `files` is a list of objects whose `path`, `sha256` and `url` are strings, and a path
    carries no NUL byte, which no file system accepts and `Path.resolve` rejects. The fields
    the bundle writer reads after the copy are checked here too: `limits` and `notes`, when
    present, are lists of strings (each limit becomes a caveat line), and
    `ref.matches_cargo_vcs_info`, when present, is a boolean (it decides a caveat), and
    `ref.tag_object`, when present, is a string. `ref` carries no other key: it is copied into
    `third-party-notices.json` as supplied, so an unvalidated key there would be a channel for
    arbitrary bytes into the summary (licensing_closeout_revalidation_r3 defect C: a 100000-deep
    value under `ref.x` wrote about 2·D² bytes until the disk was full).
    """
    def malformed(what):
        return Diagnostic('E_PACKAGE_INPUT', 'Notice resource record is malformed (' + what + '): ' + label)
    if not isinstance(data.get('repository'), str):
        raise malformed('repository is not a string')
    ref = data.get('ref')
    if not isinstance(ref, dict) or not all(isinstance(ref.get(key), str) for key in ('kind', 'name', 'commit')):
        raise malformed('ref lacks string kind, name and commit')
    files = data.get('files')
    if not isinstance(files, list):
        raise malformed('files is not a list')
    for index, item in enumerate(files):
        where = 'files[' + str(index) + ']'
        if not isinstance(item, dict):
            raise malformed(where + ' is not an object')
        for key in ('path', 'sha256', 'url'):
            if not isinstance(item.get(key), str):
                raise malformed(where + '.' + key + ' is not a string')
        if '\x00' in item['path']:
            raise malformed(where + '.path contains a NUL byte')
    for key in ('limits', 'notes'):
        if key not in data:
            continue
        if not isinstance(data[key], list):
            raise malformed(key + ' is not a list')
        for index, text in enumerate(data[key]):
            if not isinstance(text, str):
                raise malformed(key + '[' + str(index) + '] is not a string')
    if 'matches_cargo_vcs_info' in ref and not isinstance(ref['matches_cargo_vcs_info'], bool):
        raise malformed('ref.matches_cargo_vcs_info is not a boolean')
    if 'tag_object' in ref and not isinstance(ref['tag_object'], str):
        raise malformed('ref.tag_object is not a string')
    unexpected = sorted(set(ref) - {'kind', 'name', 'commit', 'matches_cargo_vcs_info', 'tag_object'})
    if unexpected:
        raise malformed('ref carries unexpected keys: ' + ', '.join(str(key) for key in unexpected))


def resource_label(resource):
    ref = resource['ref']
    return 'supplied from upstream repository ' + resource['repository'] + ' at ' + ref['kind'] + ' ' + ref['name'] + ' (commit ' + ref['commit'] + ')'


def confined_path(base, relative, label):
    """base / relative, refused unless it is a relative path that stays inside base once resolved.

    A SOURCE.json record is package data, so a path in it that is absolute, empty, contains
    `..` or resolves (through a symlink) outside the resource or bundle directory is a bad
    package input: the run is refused before any byte of that entry is read or written.
    """
    try:
        candidate = Path(relative)
    except (TypeError, ValueError) as exc:
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record path is not a path string: ' + label) from exc
    if candidate.is_absolute() or not candidate.parts or '..' in candidate.parts:
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record path escapes its directory: ' + label)
    joined = Path(base) / candidate
    try:
        inside = joined.resolve().is_relative_to(Path(base).resolve())
    except (OSError, RuntimeError, ValueError) as exc:
        # NUL bytes, symlink loops and unreadable components: the host cannot resolve the path, so the record is bad input.
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record path cannot be resolved: ' + label) from exc
    if not inside:
        raise Diagnostic('E_PACKAGE_INPUT', 'Notice resource record path escapes its directory: ' + label)
    return joined


def copy_supplied(resource, destination):
    """Copy a resource's files, verifying each against SOURCE.json. Returns (file entries, mismatches)."""
    entries, mismatches = [], []
    # Every path of the record is confined before any file is read or written, so a tampered
    # record leaves no partial crate directory behind.
    planned = []
    for item in resource['files']:
        label = resource['directory'].name + '/' + str(item['path'])
        planned.append((item, confined_path(resource['directory'], item['path'], label),
                        confined_path(destination, item['path'], label)))
    for item, path, copied in planned:
        data = path.read_bytes() if path.is_file() else None
        digest = hashlib.sha256(data).hexdigest() if data is not None else None
        if digest != item['sha256']:
            mismatches.append(item['path'])
            continue
        copied.parent.mkdir(parents=True, exist_ok=True)
        copied.write_bytes(data)
        entries.append({'path': item['path'], 'sha256': digest, 'url': item['url']})
    return entries, mismatches


def collect_package(package, output, resources=None):
    """One crate: its notice files (from the crate, else supplied), terms, and unresolved reasons."""
    label = package['name'] + '@' + package['version']
    source_dir = Path(package['manifest_path']).parent
    declared = package.get('license')
    entry = {'name': package['name'], 'version': package['version'], 'declared_license': declared,
             'license_file_field': package.get('license_file'), 'source': package['source'],
             'notice_source': None, 'files': []}
    unresolved = []
    if declared:
        try:
            entry['selected_terms'] = select_terms(parse_license_expression(declared))
        except ValueError:
            entry['selected_terms'] = None
            unresolved.append({'package': label, 'reason': 'unparsed license expression: ' + declared})
    else:
        entry['selected_terms'] = None
        unresolved.append({'package': label, 'reason': 'manifest declares no license'})
    destination = Path(output) / (package['name'] + '-' + package['version'])
    found = notice_files(source_dir) if source_dir.is_dir() else []
    if not source_dir.is_dir():
        unresolved.append({'package': label, 'reason': 'crate source not present in the local registry'})
    elif found:
        entry['notice_source'] = CRATE_SOURCE
        for path in found:
            relative = path.relative_to(source_dir)
            copied = destination / relative
            copied.parent.mkdir(parents=True, exist_ok=True)
            data = path.read_bytes()
            copied.write_bytes(data)
            entry['files'].append({'path': str(relative), 'sha256': hashlib.sha256(data).hexdigest()})
    else:
        resource = supplied_resource(package['name'], package['version'], resources)
        if resource is None:
            unresolved.append({'package': label, 'reason': 'no license/notice file found in crate source'})
        else:
            entry['files'], mismatches = copy_supplied(resource, destination)
            entry['notice_source'] = resource_label(resource)
            entry['supplied'] = {'repository': resource['repository'], 'ref': resource['ref'], 'notes': resource.get('notes', [])}
            if mismatches:
                unresolved.append({'package': label, 'reason': HASH_MISMATCH + ': ' + ', '.join(mismatches)})
            if not entry['files']:
                unresolved.append({'package': label, 'reason': 'no license/notice file found in crate source'})
    return entry, unresolved


def stdlib_notice(output, toolchain, sysroot=None, resources=None):
    """Standard-library notices: the sysroot inventory when present, else version-matched supplied texts."""
    if sysroot is None:
        probe = subprocess.run(['rustc', '--print', 'sysroot'], capture_output=True, text=True, timeout=30)
        if probe.returncode:
            return {'status': 'unresolved', 'reason': 'rustc --print sysroot failed'}
        sysroot = probe.stdout.strip()
    docs = Path(sysroot) / 'share' / 'doc' / 'rust'
    candidates = sorted(p for p in docs.glob('COPYRIGHT*') if p.is_file()) if docs.is_dir() else []
    if candidates:
        return {'status': 'found', 'sysroot': sysroot,
                'files': [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in candidates]}
    release = toolchain_field(toolchain, 'release')
    resource = supplied_resource('rust-std', release, resources) if release else None
    if resource is None:
        return {'status': 'unresolved', 'sysroot': sysroot,
                'reason': 'no COPYRIGHT inventory found under share/doc/rust and no supplied rust-std-' + str(release)
                          + ' texts; obtain them from the rust-lang/rust tag matching rustc --version'}
    directory = 'rust-std-' + release
    entries, mismatches = copy_supplied(resource, Path(output) / directory)
    if mismatches or not entries:
        return {'status': 'unresolved', 'sysroot': sysroot, 'reason': HASH_MISMATCH + ' (rust-std-' + release + ': ' + ', '.join(mismatches) + ')'}
    commit = toolchain_field(toolchain, 'commit-hash')
    return {'status': 'supplied', 'sysroot': sysroot, 'basis': 'toolchain-version matched', 'release': release,
            'label': resource_label(resource), 'repository': resource['repository'], 'ref': resource['ref'],
            'rustc_commit_hash': commit, 'commit_matches_tag': commit == resource['ref']['commit'],
            'directory': directory, 'files': entries, 'limits': resource.get('limits', []), 'notes': resource.get('notes', [])}


def build_bundle(output, *, target=None, root=None):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise Diagnostic('E_HOST_IO', 'Notice bundle output already exists')
    root = Path(root) if root is not None else native_root()
    if not (root / 'Cargo.lock').is_file():
        raise Diagnostic('E_HOST_IO', 'Native runtime sources are missing Cargo.lock')
    host, toolchain = host_target()
    target = target or host
    own, third_party = resolved_graph(root, target)
    entries = []
    unresolved = []
    caveats = []
    # The check above refuses cheaply before Cargo runs; creating the directory is the
    # claim itself, so a rival run that won the race between the two is refused with the
    # same diagnostic instead of the host's raw mkdir error.
    try:
        output.mkdir(parents=True)
    except FileExistsError as exc:
        raise Diagnostic('E_HOST_IO', 'Notice bundle output already exists') from exc
    for package in third_party:
        entry, problems = collect_package(package, output)
        entries.append(entry)
        unresolved.extend(problems)
    own_texts = own_license_texts()
    for name, text in own_texts.items():
        (output / name).write_text(text, encoding='utf-8')
    stdlib = stdlib_notice(output, toolchain)
    if stdlib['status'] == 'unresolved':
        unresolved.append({'package': 'rust-std', 'reason': stdlib['reason']})
    elif stdlib['status'] == 'supplied':
        for limit in stdlib['limits']:
            caveats.append({'package': 'rust-std', 'caveat': limit})
        if not stdlib['commit_matches_tag']:
            caveats.append({'package': 'rust-std', 'caveat': 'rustc commit-hash ' + str(stdlib['rustc_commit_hash'])
                            + ' differs from the recorded tag commit ' + stdlib['ref']['commit'] + '; release string matched only'})
    for entry in entries:
        if entry.get('supplied') and not entry['supplied']['ref'].get('matches_cargo_vcs_info', True):
            caveats.append({'package': entry['name'] + '@' + entry['version'],
                            'caveat': 'the crate\'s .cargo_vcs_info.json commit is not in the upstream repository; texts taken from '
                                      + entry['supplied']['ref']['kind'] + ' ' + entry['supplied']['ref']['name'] + ' (see SOURCE notes)'})
    lock_hash = hashlib.sha256((root / 'Cargo.lock').read_bytes()).hexdigest()
    manifest_hash = hashlib.sha256((root / 'Cargo.toml').read_bytes()).hexdigest()
    summary = {'status': 'complete' if not unresolved else 'incomplete', 'target': target, 'toolchain': toolchain,
               'own': [{'name': p['name'], 'version': p['version'], 'license': p.get('license')} for p in own],
               'own_files_included': sorted(own_texts), 'cargo_lock_sha256': lock_hash, 'cargo_toml_sha256': manifest_hash,
               'packages': entries, 'rust_std': stdlib, 'unresolved': unresolved, 'caveats': caveats, 'output': str(output)}
    (output / 'THIRD-PARTY-NOTICES.md').write_text(render_markdown(summary), encoding='utf-8')
    (output / 'third-party-notices.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return summary


def render_markdown(summary):
    lines = ['# Third-party notices for compiled Primordial applications', '',
             'Generated by `primordial notices` from the resolved Cargo graph of the Primordial native',
             'runtime. Target `' + summary['target'] + '`; toolchain:', '', '```', summary['toolchain'], '```', '',
             'Cargo.lock SHA-256 `' + summary['cargo_lock_sha256'] + '`; Cargo.toml SHA-256 `' + summary['cargo_toml_sha256'] + '`.',
             'Status: **' + summary['status'] + '**. Each crate directory beside this file holds the verbatim license and',
             'notice files for that crate. "Notice source" says where they came from: `' + CRATE_SOURCE + '` means the',
             'files were in the crate\'s published source; "supplied from upstream repository ..." means the crate shipped',
             'none and the texts were taken from the named repository reference, hash-verified against the record',
             'packaged with Primordial. "Selected terms" records which branch of an OR expression this bundle relies',
             'on; every AND component is kept. This inventory is evidence for the listed target only; other targets',
             'resolve different crates.', '']
    if summary['own']:
        lines.append('## Primordial runtime')
        lines.append('')
        for own in summary['own']:
            lines.append('- `' + own['name'] + ' ' + own['version'] + '` — declared license `' + str(own['license']) + '`; see `' + '`, `'.join(summary['own_files_included'] or ['(not found)']) + '` in this directory.')
        lines.append('')
    lines += ['## Rust standard library', '']
    std = summary['rust_std']
    if std['status'] == 'found':
        lines.append('Compiled binaries contain Rust standard-library code. Its copyright inventory is installed with the toolchain, not copied here:')
        lines.append('')
        for entry in std['files']:
            lines.append('- `' + entry['path'] + '` (SHA-256 `' + entry['sha256'] + '`)')
    elif std['status'] == 'supplied':
        lines.append('Compiled binaries contain Rust standard-library code. This toolchain\'s sysroot (`' + std['sysroot'] + '`) ships no')
        lines.append('`share/doc/rust/COPYRIGHT*` inventory. The files in `' + std['directory'] + '/` are **' + std['basis'] + '**: ' + std['label'] + ',')
        lines.append('for rustc release `' + std['release'] + '` (commit-hash ' + ('matches' if std['commit_matches_tag'] else '**does not match**') + ' the tag commit). They are not shipped by this sysroot.')
        lines.append('')
        for entry in std['files']:
            lines.append('- `' + std['directory'] + '/' + entry['path'] + '` (SHA-256 `' + entry['sha256'] + '`) from ' + entry['url'])
        lines.append('')
        for limit in std['limits']:
            lines.append('**Limit:** ' + limit)
    else:
        lines.append('**Unresolved:** ' + std['reason'] + '.')
    lines += ['', '## Crates', '', '| Crate | Version | Declared license | Selected terms | Notice files | Notice source |', '|---|---|---|---|---|---|']
    for entry in summary['packages']:
        terms = ', '.join(entry['selected_terms']) if entry['selected_terms'] else '**unresolved**'
        names = ', '.join('`' + f['path'] + '`' for f in entry['files']) or '**none found**'
        lines.append('| ' + entry['name'] + ' | ' + entry['version'] + ' | ' + str(entry['declared_license']) + ' | ' + terms + ' | ' + names + ' | ' + (entry['notice_source'] or '**none**') + ' |')
    lines += ['', '## Unresolved items', '']
    if summary['unresolved']:
        for item in summary['unresolved']:
            lines.append('- `' + item['package'] + '`: ' + item['reason'])
    else:
        lines.append('None for this target.')
    lines += ['', '## Caveats (not missing texts)', '']
    if summary.get('caveats'):
        for item in summary['caveats']:
            lines.append('- `' + item['package'] + '`: ' + item['caveat'])
    else:
        lines.append('None.')
    lines.append('')
    return '\n'.join(lines)
