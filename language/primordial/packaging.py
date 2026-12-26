# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reproducible package builds: staged inputs, normalized sdist, hashed receipt.

The wheel that setuptools writes is already deterministic under SOURCE_DATE_EPOCH.
Its sdist is not: the tar carries filesystem timestamps and owner fields and the
gzip header carries the build time. This module rebuilds the sdist with fixed
metadata and records every input and artifact hash so two clean roots can be
compared by receipt rather than by trust. See design/reproducibility.md.
"""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

from .frontend import Diagnostic

DEFAULT_EPOCH = 1792972800  # experimental fixed value from ops/decisions/distribution-readiness.md, not a release date
STAGED_FILES = ['pyproject.toml', 'MANIFEST.in', 'README.md', 'LICENSE', 'NOTICE', 'SPEC.md', 'SPEC-v1.md']
STAGED_DIRS = ['primordial', 'apps', 'examples']
IGNORED = shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo', 'target', 'out', '*.sqlite', '*.sqlite-wal', '*.sqlite-shm', '.DS_Store')
HOOK = 'import sys; from setuptools import build_meta; print(getattr(build_meta, sys.argv[1])(sys.argv[2]))'
NORMALIZATION = ('tar: GNU format, members sorted by name, mtime=epoch, uid=gid=0, empty uname/gname, '
                 'mode 0644 for files and 0755 for directories/executables, no symlinks or links; '
                 'gzip: mtime=0, no filename, level 9')


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def reject_symlinks(source, name):
    """Refuse a symbolic link anywhere among the inputs under source/name before anything is copied.

    Links are walked without following them, so a link to a directory is reported rather
    than descended. Names the IGNORED patterns exclude are not inputs and are not inspected.
    """
    top = source / name
    if top.is_symlink():
        raise Diagnostic('E_PACKAGE_INPUT', 'Symbolic links are not package inputs: ' + name)
    if not top.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(top, followlinks=False):
        here = Path(dirpath)
        ignored = IGNORED(dirpath, dirnames + filenames)
        dirnames[:] = [entry for entry in dirnames if entry not in ignored]
        for entry in sorted(dirnames + [entry for entry in filenames if entry not in ignored]):
            if (here / entry).is_symlink():
                raise Diagnostic('E_PACKAGE_INPUT', 'Symbolic links are not package inputs: ' + (here / entry).relative_to(source).as_posix())


def stage_sources(source, stage):
    """Copy only the allowlisted implementation inputs; return {relative path: sha256}."""
    source = Path(source)
    stage = Path(stage)
    for name in STAGED_FILES:
        reject_symlinks(source, name)
        if not (source / name).is_file():
            raise Diagnostic('E_PACKAGE_INPUT', 'Missing package input: ' + name)
    for name in STAGED_DIRS:
        reject_symlinks(source, name)
        if not (source / name).is_dir():
            raise Diagnostic('E_PACKAGE_INPUT', 'Missing package input directory: ' + name)
    for name in STAGED_FILES:
        shutil.copyfile(source / name, stage / name, follow_symlinks=False)
    for name in STAGED_DIRS:
        # symlinks=True keeps any link that appeared after the walk as a link in the stage,
        # so the check below can still see it instead of a dereferenced copy.
        shutil.copytree(source / name, stage / name, ignore=IGNORED, symlinks=True)
    inputs = {}
    for path in sorted(stage.rglob('*')):
        if path.is_symlink():
            raise Diagnostic('E_PACKAGE_INPUT', 'Symbolic links are not package inputs: ' + str(path.relative_to(stage)))
        if path.is_file():
            inputs[path.relative_to(stage).as_posix()] = sha256_file(path)
    return inputs


def aggregate(mapping):
    return sha256_bytes(''.join(name + '\0' + digest + '\n' for name, digest in sorted(mapping.items())).encode('utf-8'))


def build_environment(epoch):
    env = {key: value for key, value in os.environ.items() if key not in {'PYTHONPATH', 'PYTHONHOME'}}
    env.update(SOURCE_DATE_EPOCH=str(epoch), PYTHONHASHSEED='0', PYTHONDONTWRITEBYTECODE='1')
    return env


def setuptools_version(env):
    probe = subprocess.run([sys.executable, '-c', 'import setuptools; print(setuptools.__version__)'],
                           env=env, capture_output=True, text=True, timeout=120)
    if probe.returncode:
        raise Diagnostic('E_PACKAGE_TOOLCHAIN', 'setuptools is required in the building interpreter: ' + probe.stderr.strip()[-500:])
    return probe.stdout.strip()


def run_hook(hook, stage, destination, env):
    result = subprocess.run([sys.executable, '-c', HOOK, hook, str(destination)], cwd=stage, env=env,
                            capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise Diagnostic('E_PACKAGE_BUILD', hook + ' failed: ' + (result.stdout + result.stderr)[-4000:])
    name = result.stdout.strip().splitlines()[-1]
    produced = Path(destination) / name
    if not produced.is_file():
        raise Diagnostic('E_PACKAGE_BUILD', hook + ' reported ' + name + ' but it was not written to ' + str(destination))
    return produced


def tar_content(path):
    """{member name: sha256 or None for directories}, rejecting unsafe members."""
    content = {}
    with tarfile.open(path, 'r:*') as archive:
        for member in archive.getmembers():
            if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                raise Diagnostic('E_PACKAGE_MEMBER', 'Unsupported archive member: ' + member.name)
            if member.name.startswith('/') or '..' in member.name.split('/'):
                raise Diagnostic('E_PACKAGE_MEMBER', 'Archive member escapes its root: ' + member.name)
            if member.isdir():
                content[member.name] = None
            elif member.isfile():
                content[member.name] = sha256_bytes(archive.extractfile(member).read())
            else:
                raise Diagnostic('E_PACKAGE_MEMBER', 'Unsupported archive member type: ' + member.name)
    return content


def normalize_sdist(source, destination, epoch):
    """Rewrite a source distribution with fixed metadata; return its content map."""
    source = Path(source)
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise Diagnostic('E_HOST_IO', 'Normalized archive output already exists')
    content = tar_content(source)
    with tarfile.open(source, 'r:*') as archive:
        members = {member.name: member for member in archive.getmembers()}
        payload = io.BytesIO()
        with tarfile.open(fileobj=payload, mode='w', format=tarfile.GNU_FORMAT) as out:
            for name in sorted(content):
                original = members[name]
                info = tarfile.TarInfo(name)
                info.mtime = int(epoch)
                info.uid = info.gid = 0
                info.uname = info.gname = ''
                if original.isdir():
                    info.type = tarfile.DIRTYPE
                    info.mode = 0o755
                    out.addfile(info)
                else:
                    data = archive.extractfile(original).read()
                    info.type = tarfile.REGTYPE
                    info.size = len(data)
                    info.mode = 0o755 if original.mode & 0o111 else 0o644
                    out.addfile(info, io.BytesIO(data))
    compressed = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=compressed, mtime=0, compresslevel=9) as stream:
        stream.write(payload.getvalue())
    with destination.open('xb') as out:
        out.write(compressed.getvalue())
    if tar_content(destination) != content:
        destination.unlink()
        raise Diagnostic('E_PACKAGE_BUILD', 'Normalized archive content does not match the raw archive')
    return content


def describe_wheel(path):
    with zipfile.ZipFile(path) as wheel:
        names = wheel.namelist()
    return {'sha256': sha256_file(path), 'bytes': Path(path).stat().st_size, 'members': len(names)}


def build_distribution(source, output, *, epoch=DEFAULT_EPOCH):
    """Stage, build, normalize and receipt a distribution into a new output directory."""
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise Diagnostic('E_HOST_IO', 'Package output already exists')
    if not output.parent.is_dir():
        raise Diagnostic('E_HOST_IO', 'Package output parent does not exist')
    env = build_environment(epoch)
    tools = setuptools_version(env)
    with tempfile.TemporaryDirectory(prefix='primordial-package-') as folder:
        stage = Path(folder) / 'stage'
        stage.mkdir()
        inputs = stage_sources(source, stage)
        raw_dir = Path(folder) / 'raw'
        raw_dir.mkdir()
        raw_sdist = run_hook('build_sdist', stage, raw_dir, env)
        wheel = run_hook('build_wheel', stage, raw_dir, env)
        output.mkdir()
        (output / 'raw').mkdir()
        shutil.copyfile(raw_sdist, output / 'raw' / raw_sdist.name)
        shutil.copyfile(wheel, output / wheel.name)
        content = normalize_sdist(raw_sdist, output / raw_sdist.name, epoch)
    receipt = {
        'kind': 'distribution-build-receipt', 'epoch': int(epoch), 'normalization': NORMALIZATION,
        'interpreter': sys.version.split()[0], 'setuptools': tools, 'platform': platform.platform(),
        'inputs': inputs, 'inputs_sha256': aggregate(inputs),
        'artifacts': {
            wheel.name: describe_wheel(output / wheel.name),
            raw_sdist.name: {'sha256': sha256_file(output / raw_sdist.name), 'bytes': (output / raw_sdist.name).stat().st_size,
                             'members': len(content), 'content_sha256': aggregate({k: v or 'dir' for k, v in content.items()})},
        },
        'raw_sdist_sha256': sha256_file(output / 'raw' / raw_sdist.name),
        'limits': 'One build root. Identity across roots is shown by comparing receipts, not by this file alone. '
                  'The raw sdist is diagnostic output and is expected to differ between builds.',
    }
    (output / 'build-receipt.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    return receipt


def compare_receipts(first, second):
    """Report whether two build receipts describe byte-identical release artifacts."""
    a = json.loads(Path(first).read_text(encoding='utf-8'))
    b = json.loads(Path(second).read_text(encoding='utf-8'))
    artifact_differences = []
    for name in sorted(set(a['artifacts']) | set(b['artifacts'])):
        left = a['artifacts'].get(name, {}).get('sha256')
        right = b['artifacts'].get(name, {}).get('sha256')
        if left != right:
            artifact_differences.append({'artifact': name, 'first': left, 'second': right})
    input_differences = sorted(name for name in set(a['inputs']) | set(b['inputs']) if a['inputs'].get(name) != b['inputs'].get(name))
    environment = {key: [a.get(key), b.get(key)] for key in ('epoch', 'interpreter', 'setuptools', 'platform') if a.get(key) != b.get(key)}
    return {'identical': not artifact_differences, 'artifact_differences': artifact_differences,
            'input_differences': input_differences, 'environment_differences': environment,
            'raw_sdist_identical': a.get('raw_sdist_sha256') == b.get('raw_sdist_sha256')}
