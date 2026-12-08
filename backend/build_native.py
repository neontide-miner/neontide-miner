#!/usr/bin/env python3
"""Build the exact native scanner locally; no network or node operations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / ('node_native.dylib' if platform.system() == 'Darwin' else 'node_native.so')
BUILD_INFO = ROOT / 'build-info.json'
SOURCES = ('node_native.c', 'sha_core.c', 'parallel_native.c', 'build_native.py', 'build.sh')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_description():
    system, machine = platform.system(), platform.machine().lower()
    if system not in ('Darwin', 'Linux'):
        raise RuntimeError('Supported native build systems are macOS and Linux.')
    compiler = shutil.which('clang') or shutil.which('cc')
    if not compiler:
        raise RuntimeError('C compiler missing. On macOS run xcode-select --install.')
    version = subprocess.run([compiler, '--version'], capture_output=True, text=True, check=False)
    if version.returncode:
        raise RuntimeError('Could not inspect the C compiler: ' + version.stderr[-2000:])
    arm = machine in ('arm64', 'aarch64')
    common = [compiler, '-O3', '-std=c11', '-fPIC', '-dynamiclib' if system == 'Darwin' else '-shared']
    if system == 'Darwin' and not arm:
        raise RuntimeError('Build this Apple Silicon application using a native ARM64 Python on an Apple Silicon Mac.')
    # Distribution baseline: no M4-only instructions; the same build can be
    # tested on the supported Apple Silicon family. macOS 13 is the app minimum.
    options = ([['-arch', 'arm64', '-march=armv8-a+crypto', '-mmacosx-version-min=13.0']]
               if system == 'Darwin' else ([['-march=armv8-a+crypto']] if arm else [[]]))
    description = {
        'schema': 1,
        'system': system,
        'machine': machine,
        'compiler': compiler,
        'compiler_version': version.stdout.strip(),
        'source_sha256': {name: sha256(ROOT / name) for name in SOURCES},
        'candidate_flags': [common + extra for extra in options],
    }
    fingerprint = hashlib.sha256(json.dumps(description, sort_keys=True).encode()).hexdigest()
    return description, fingerprint


def ensure_built(force=False):
    description, fingerprint = build_description()
    if not force and LIBRARY.exists() and BUILD_INFO.exists():
        try:
            previous = json.loads(BUILD_INFO.read_text())
            if (previous.get('fingerprint') == fingerprint and
                    previous.get('library_sha256') == sha256(LIBRARY)):
                return LIBRARY
        except (OSError, ValueError):
            pass
    attempts = []
    with tempfile.TemporaryDirectory(prefix='.native-build-', dir=ROOT) as directory:
        temporary = Path(directory) / LIBRARY.name
        for flags in description['candidate_flags']:
            command = flags + [str(ROOT / 'parallel_native.c'), '-o', str(temporary)]
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            attempts.append({'flags': flags, 'returncode': completed.returncode,
                             'stdout': completed.stdout[-2000:], 'stderr': completed.stderr[-6000:]})
            if completed.returncode == 0:
                info = dict(description, fingerprint=fingerprint, compiler_flags=flags,
                            library_name=LIBRARY.name, library_sha256=sha256(temporary),
                            attempts=attempts)
                temporary_info = Path(directory) / BUILD_INFO.name
                temporary_info.write_text(json.dumps(info, indent=2) + '\n')
                os.replace(temporary, LIBRARY)
                os.replace(temporary_info, BUILD_INFO)
                print('Native build: ' + ' '.join(flags), flush=True)
                return LIBRARY
    errors = '\n'.join(a['stderr'] for a in attempts)
    raise RuntimeError('Native compilation failed:\n' + errors[-12000:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force', action='store_true', help='rebuild even if the fingerprint matches')
    args = parser.parse_args()
    print(ensure_built(force=args.force))


if __name__ == '__main__':
    main()
