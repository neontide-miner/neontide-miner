#!/usr/bin/env python3
"""Build a self-contained Apple Silicon app and an unnotarized download ZIP.

Only this source project's .build, .build-venv and dist directories are used.
No node is contacted, mining started, security setting changed or upload made.
No paid Apple developer account is required for the default ad hoc signature.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / 'backend'
APP_NAME = 'NeonTide Miner'
APP_EXECUTABLE = 'NeonTideMiner'
PYINSTALLER_VERSION = '6.22.3'
CERTIFI_VERSION = '2026.11.20'
MIN_MACOS = '13.0'
MACHO_MAGIC = {b'\xfe\xed\xfa\xce', b'\xce\xfa\xed\xfe', b'\xfe\xed\xfa\xcf',
               b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca',
               b'\xca\xfe\xba\xbf', b'\xbf\xba\xfe\xca'}


def run(args, *, capture=False, env=None):
    shown = [str(x) for x in args]
    if '-c' in shown and len(shown) > shown.index('-c') + 1 and '\n' in shown[shown.index('-c') + 1]:
        shown[shown.index('-c') + 1] = '<inline build inspection>'
    print('  ' + ' '.join(shown), flush=True)
    result = subprocess.run([str(x) for x in args], check=True, text=True,
                            capture_output=capture, cwd=ROOT, env=env)
    return result.stdout.strip() if capture else ''


def version_tuple(value):
    pieces = tuple(int(p) for p in value.split('.'))
    return (pieces + (0, 0, 0))[:3]


def require_mac():
    if platform.system() != 'Darwin':
        raise RuntimeError('Build this project on an Apple Silicon Mac. This environment cannot build or sign a macOS app.')
    if platform.machine().lower() != 'arm64':
        raise RuntimeError('Use native arm64 Python on the Apple Silicon Mac, not an Intel Python running under Rosetta.')
    if not (3, 10) <= sys.version_info[:2] <= (3, 14):
        raise RuntimeError(f'Found Python {platform.python_version()} at {sys.executable}. '
                           'The build kit requires native Python 3.10 through 3.14. '
                           'Run bash build-mac.command to select a compatible installed Python. '
                           'The finished app will include that runtime.')
    if sys.version_info[:3] == (3, 10, 0):
        raise RuntimeError('Python 3.10.0 has a known PyInstaller incompatibility. Use a maintained Python patch release.')
    if version_tuple(platform.mac_ver()[0]) < version_tuple(MIN_MACOS):
        raise RuntimeError('This app targets macOS 13 or later.')
    for tool in ('xcrun', 'codesign', 'ditto', 'otool', 'lipo'):
        if not shutil.which(tool):
            raise RuntimeError(f'Missing {tool}. Install Apple command line developer tools or Xcode, then rerun.')
    run(['xcrun', '--find', 'swiftc'], capture=True)
    run(['xcrun', '--find', 'clang'], capture=True)


def is_macho(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open('rb') as handle:
        return handle.read(4) in MACHO_MAGIC


def deployment_targets(binary):
    """Read both modern LC_BUILD_VERSION and old minimum-version commands."""
    output = run(['otool', '-l', binary], capture=True)
    targets, section = [], None
    for line in output.splitlines():
        line = line.strip()
        if line.startswith('cmd '):
            section = line.split()[1]
        elif section == 'LC_BUILD_VERSION' and line.startswith('minos '):
            targets.append(line.split()[1])
        elif section == 'LC_VERSION_MIN_MACOSX' and line.startswith('version '):
            targets.append(line.split()[1])
    return targets


def validate_binaries(directory):
    checked = []
    for binary in sorted(directory.rglob('*')):
        if not is_macho(binary):
            continue
        archs = run(['lipo', '-archs', binary], capture=True).split()
        if archs != ['arm64']:
            raise RuntimeError(f'Expected arm64-only binary, found {archs}: {binary}')
        targets = deployment_targets(binary)
        if not targets:
            raise RuntimeError(f'Cannot establish the deployment target for {binary}')
        if any(version_tuple(v) > version_tuple(MIN_MACOS) for v in targets):
            raise RuntimeError(
                f'Bundled dependency {binary.name} requires macOS {max(targets, key=version_tuple)}. '
                'Use a Python distribution built to support macOS 13 or earlier, such as a compatible '
                'python.org universal2 build, and recreate .build-venv. A newer Homebrew Python may target newer macOS.')
        checked.append({'path': str(binary.relative_to(directory)), 'architectures': archs,
                        'minimum_macos': targets})
    if not checked:
        raise RuntimeError('No Mach-O binaries were produced.')
    return checked


def dependency_notices(python, resources):
    """Preserve runtime licenses and the unmodified certifi source in the bundle."""
    script = r'''
import importlib.metadata, json, pathlib, sys, sysconfig
base = pathlib.Path(sys.base_prefix)
stdlib = pathlib.Path(sysconfig.get_path('stdlib'))
candidates = [base/'LICENSE.txt', base/'LICENSE', stdlib/'LICENSE.txt',
              base/'Resources/English.lproj/Documentation/LICENSE.txt',
              base/'Resources/LICENSE.txt']
python_license = next((p for p in candidates if p.is_file()), None)
items = []
if python_license:
    items.append({'name':'CPython-LICENSE.txt','text':python_license.read_text(errors='replace')})
else:
    import builtins
    printer = getattr(builtins, 'license', None)
    if printer is not None and hasattr(printer, '_Printer__setup'):
        printer._Printer__setup()
        text = '\n'.join(printer._Printer__lines)
        if len(text) > 1000:
            items.append({'name':'CPython-LICENSE.txt','text':text})
for distribution_name, prefix in [('pyinstaller', 'PyInstaller'), ('certifi', 'Certifi')]:
    dist = importlib.metadata.distribution(distribution_name)
    for item in dist.files or []:
        relative = pathlib.Path(str(item))
        name = relative.name
        p = pathlib.Path(dist.locate_file(item))
        if not p.is_file():
            continue
        if name.lower() in ('copying.txt', 'license', 'license.txt'):
            items.append({'name':prefix+'-'+name,'text':p.read_text(errors='replace')})
        elif distribution_name == 'certifi' and relative.parts[0] == 'certifi' and p.suffix in ('.py', '.pem'):
            items.append({'name':str(pathlib.Path('CertifiSource') / relative),
                          'text':p.read_text(encoding='utf-8')})
print(json.dumps({'python':sys.version,'certifi':importlib.metadata.version('certifi'),'notices':items}))
'''
    data = json.loads(run([python, '-c', script], capture=True))
    names = {n['name'] for n in data['notices']}
    if ('CPython-LICENSE.txt' not in names or not any(n.startswith('PyInstaller-') for n in names)
            or not any(n.startswith('Certifi-') for n in names)):
        raise RuntimeError('Could not collect the CPython, PyInstaller and certifi license notices from the build environment.')
    notice_dir = resources / 'ThirdPartyNotices'
    notice_dir.mkdir()
    for notice in data['notices']:
        destination = notice_dir / notice['name']
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(notice['text'], encoding='utf-8')
    (notice_dir / 'README.txt').write_text(
        'This app bundles CPython and certifi and was packaged using PyInstaller. Their notices are included here.\n'
        'CPython version: ' + data['python'] + '\n'
        'PyInstaller version: ' + PYINSTALLER_VERSION + '\n'
        'certifi version: ' + data['certifi'] + '\n'
        'Unmodified certifi source and CA bundle: CertifiSource/certifi/\n'
        'certifi upstream: https://github.com/certifi/python-certifi\n'
        'These notices do not grant a license to the separate NeonTide Miner application source.\n')
    return data['python']


def write_checksums(artifacts, destination):
    """Checksum the exact downloadable bytes after signing and ZIP creation."""
    lines = []
    for path in sorted(artifacts, key=lambda p: p.name):
        digest = hashlib.sha256()
        with path.open('rb') as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b''):
                digest.update(chunk)
        lines.append(f'{digest.hexdigest()}  {path.name}\n')
    destination.write_text(''.join(lines), encoding='utf-8')


def make_download_archive(app, archive, first_open):
    """Keep the Mac bundle intact and put first-open help beside it in the ZIP."""
    if not first_open.is_file():
        raise RuntimeError('Missing first-open instructions: ' + str(first_open))
    with tempfile.TemporaryDirectory(prefix='neontide-download-', dir=archive.parent) as temporary:
        download = Path(temporary)
        run(['ditto', app, download / app.name])
        shutil.copy2(first_open, download / 'FIRST-OPEN.txt')
        if archive.exists():
            archive.unlink()
        run(['ditto', '-c', '-k', '--sequesterRsrc', download, archive])


def check_frozen_helper(helper, version):
    about = json.loads(run([helper, '--about'], capture=True))
    if (about.get('frozen') is not True or about.get('machine') != 'arm64'
            or about.get('application_version') != version):
        raise RuntimeError('The bundled helper reports an unexpected architecture, runtime or app version.')
    trust = about.get('tls_trust', {})
    if (trust.get('certificate_authorities', 0) < 1
            or trust.get('hostname_verification') is not True
            or trust.get('certificate_verification') != 'required'):
        raise RuntimeError('The bundled helper could not load a verified TLS trust store.')
    print(f"  Frozen helper verified; {trust['certificate_authorities']} TLS trust anchors loaded.", flush=True)


def helper_executable(helper_app):
    """The console executable inside the canonical PyInstaller helper bundle."""
    return helper_app / 'Contents/MacOS/miner-helper'


def nested_helper_executable(outer_app):
    return helper_executable(outer_app / 'Contents/Helpers/miner-helper.app')


def append_helper_bundle(spec):
    """Keep makespec's console EXE and let BUNDLE arrange signed code/data."""
    source = spec.read_text(encoding='utf-8')
    tree = ast.parse(source, filename=str(spec))
    collects = [node for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(name, ast.Name) and name.id == 'coll' for name in node.targets)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name) and node.value.func.id == 'COLLECT']
    console_exes = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == 'EXE'
                    and any(keyword.arg == 'console' and isinstance(keyword.value, ast.Constant)
                            and keyword.value.value is True for keyword in node.keywords)]
    if not collects or not console_exes:
        raise RuntimeError('Expected makespec to produce a console EXE and onedir COLLECT named coll.')
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'BUNDLE'
           for node in ast.walk(tree)):
        raise RuntimeError('The generated helper specification already contains a BUNDLE.')
    source += ('\n\napp = BUNDLE(\n'
               '    coll,\n'
               f'    name={"miner-helper.app"!r},\n'
               f'    bundle_identifier={"work.zackary.NeonTideMiner.Helper"!r},\n'
               f'    info_plist={dict(LSMinimumSystemVersion=MIN_MACOS)!r},\n'
               ')\n')
    spec.write_text(source, encoding='utf-8')


def seal_native_manifest(helper_app):
    """Hash final BUNDLE-processed bytes; update only its pre-collected data file.

    The caller must re-sign helper_app without --deep after this change. The
    native dylib must not be re-signed after its bytes have been recorded here.
    """
    contents = helper_app / 'Contents'
    native = contents / 'Frameworks/node_native.dylib'
    manifest_path = contents / 'Resources/native-manifest.json'
    runtime_manifest = contents / 'Frameworks/native-manifest.json'
    if not native.is_file() or not manifest_path.is_file() or manifest_path.is_symlink():
        raise RuntimeError('The helper bundle is missing its native library or pre-collected manifest data.')
    if not runtime_manifest.is_symlink() or runtime_manifest.resolve() != manifest_path.resolve():
        raise RuntimeError('The helper manifest must be cross-linked from Frameworks to Resources by BUNDLE.')
    manifest = {'schema': 1, 'library': 'node_native.dylib',
                'sha256': hashlib.sha256(native.read_bytes()).hexdigest(),
                'platform': 'Darwin', 'machine': 'arm64'}
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest


def replace_generated_directory(source, destination):
    if destination.exists():
        if destination.is_symlink() or not destination.is_dir():
            raise RuntimeError(f'Refusing to replace unexpected output: {destination}')
        shutil.rmtree(destination)
    run(['ditto', source, destination])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', default='0.2.2')
    parser.add_argument('--dmg', action='store_true', help='also create a local, unnotarized disk image')
    args = parser.parse_args()
    if not re.fullmatch(r'\d+\.\d+\.\d+', args.version):
        parser.error('version must be three numeric components, for example 0.1.0')
    require_mac()
    identity = os.environ.get('CODE_SIGN_IDENTITY', '').strip()
    if identity and not identity.startswith('Developer ID Application:'):
        raise RuntimeError('CODE_SIGN_IDENTITY must name a Developer ID Application certificate. Leave it unset for the free ad hoc build.')
    if identity:
        print('Building Developer ID-signed software. Notarization is a separate manual release step.', flush=True)
    else:
        print('Building an ad hoc-signed app. No Apple developer account is required. The download will be unnotarized.', flush=True)
    signing = ['codesign', '--force', '--sign', identity or '-']
    if identity:
        signing += ['--options', 'runtime', '--timestamp']
    for needed in ('app/NeonTideMiner.swift', 'backend/worker.py', 'backend/parallel_native.c',
                   'backend/node_native.c', 'backend/sha_core.c', 'Info.plist', 'FIRST-OPEN.txt'):
        if not (ROOT / needed).is_file():
            raise RuntimeError('Missing project file: ' + needed)
    venv = ROOT / '.build-venv'
    if not venv.exists():
        run([sys.executable, '-m', 'venv', venv])
    python = venv / 'bin/python3'
    architecture = run([python, '-c', 'import platform;print(platform.machine())'], capture=True)
    if architecture != 'arm64':
        raise RuntimeError('The existing .build-venv is not arm64. Recreate that build-only environment using native Python.')
    run([python, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', ROOT / 'requirements-build.txt'])
    installed = run([python, '-c', 'import PyInstaller;print(PyInstaller.__version__)'], capture=True)
    if installed != PYINSTALLER_VERSION:
        raise RuntimeError('Unexpected PyInstaller version: ' + installed)
    installed_certifi = run([python, '-c', 'import certifi;print(certifi.__version__)'], capture=True)
    if installed_certifi != CERTIFI_VERSION:
        raise RuntimeError('Unexpected certifi version: ' + installed_certifi)
    run([python, '-m', 'unittest', 'test_packaging', 'test_build_launcher'])
    # These boundary/lifecycle suites are mocked and offline. They exercise
    # worker dispatch, frozen-path guards and scoped sleep assertions without
    # touching a node or starting actual mining work.
    for suite in ('test_worker.py', 'test_keep_awake.py', 'test_stratum.py'):
        if not (BACKEND / suite).is_file():
            raise RuntimeError('Missing offline build preflight: backend/' + suite)
        run([python, '-m', 'unittest', 'discover', '-s', BACKEND, '-p', suite])
    work = ROOT / '.build'
    work.mkdir(exist_ok=True)
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='neontide-', dir=work) as temporary:
        stage = Path(temporary)
        native = stage / 'node_native.dylib'
        cflags = ['xcrun', 'clang', '-O3', '-std=c11', '-fPIC', '-dynamiclib', '-arch', 'arm64',
                  '-march=armv8-a+crypto', '-mmacosx-version-min=' + MIN_MACOS]
        run(cflags + [BACKEND / 'parallel_native.c', '-o', native])
        # Collect these as DATA so BUNDLE places them in Resources and adds the
        # Frameworks cross-links expected by the frozen Python runtime. The
        # placeholder deliberately cannot pass runtime native verification.
        manifest_source = stage / 'native-manifest.json'
        manifest_source.write_text(json.dumps({
            'schema': 1, 'library': 'node_native.dylib', 'sha256': '0' * 64,
            'platform': 'Darwin', 'machine': 'arm64',
        }, indent=2) + '\n', encoding='utf-8')
        build_info_source = stage / 'build-info.json'
        build_info_source.write_text(json.dumps({
            'system': 'Darwin', 'machine': 'arm64', 'minimum_macos': MIN_MACOS,
            'compiler_flags': cflags, 'pyinstaller_version': PYINSTALLER_VERSION,
            'source_sha256': {name: hashlib.sha256((BACKEND / name).read_bytes()).hexdigest()
                              for name in ('node_native.c', 'sha_core.c', 'parallel_native.c')},
        }, indent=2) + '\n', encoding='utf-8')
        makespec = [venv / 'bin/pyi-makespec', '--onedir', '--console', '--name', 'miner-helper',
                    '--contents-directory', '_internal', '--target-arch', 'arm64',
                    '--specpath', stage, '--paths', BACKEND,
                    '--add-binary', str(native) + ':.', '--collect-data', 'certifi',
                    '--add-data', str(manifest_source) + ':.',
                    '--add-data', str(build_info_source) + ':.']
        for filename in ('node_native.c', 'sha_core.c', 'parallel_native.c'):
            makespec += ['--add-data', str(BACKEND / filename) + ':.']
        for module in ('engine', 'miner', 'benchmark', 'keep_awake', 'parallel_lab', 'stratum', 'certifi',
                       'test_engine', 'test_parallel', 'test_miner', 'test_developer_fee'):
            makespec += ['--hidden-import', module]
        if identity:
            makespec += ['--codesign-identity', identity]
        makespec.append(BACKEND / 'worker.py')
        env = dict(os.environ, MACOSX_DEPLOYMENT_TARGET=MIN_MACOS,
                   PYINSTALLER_STRICT_BUNDLE_CODESIGN_ERROR='1')
        run(makespec, env=env)
        spec = stage / 'miner-helper.spec'
        append_helper_bundle(spec)
        run([python, '-m', 'PyInstaller', '--noconfirm', '--clean',
             '--distpath', stage / 'helper-dist', '--workpath', stage / 'pyinstaller-work', spec], env=env)
        helper_app = stage / 'helper-dist/miner-helper.app'
        helper = helper_executable(helper_app)
        if not helper.is_file():
            raise RuntimeError('PyInstaller did not produce the expected helper app executable.')
        if not (helper_app / 'Contents/Frameworks/certifi/cacert.pem').is_file():
            raise RuntimeError('The frozen helper is missing its TLS certificate bundle.')
        # BUNDLE has finished all Mach-O relocation/signing. Fill in the final
        # native hash, then seal the helper's changed resource envelope. Omitting
        # --deep here is intentional: nested native signatures stay unchanged.
        native_manifest = seal_native_manifest(helper_app)
        run(signing + [helper_app])
        signed_native = helper_app / 'Contents/Frameworks/node_native.dylib'
        if hashlib.sha256(signed_native.read_bytes()).hexdigest() != native_manifest['sha256']:
            raise RuntimeError('Helper bundle signing changed the native library after its manifest was sealed.')
        run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', helper_app])
        print('Checking the FROZEN helper; no external Python or compiler may be used at runtime.', flush=True)
        check_frozen_helper(helper, args.version)
        run([helper, 'selftest'])
        app = stage / (APP_NAME + '.app')
        contents = app / 'Contents'
        (contents / 'MacOS').mkdir(parents=True)
        resources = contents / 'Resources'
        resources.mkdir()
        (contents / 'Helpers').mkdir()
        run(['ditto', helper_app, contents / 'Helpers/miner-helper.app'])
        with (ROOT / 'Info.plist').open('rb') as handle:
            info = plistlib.load(handle)
        info['CFBundleShortVersionString'] = args.version
        info['CFBundleIdentifier'] = os.environ.get('BUNDLE_IDENTIFIER', info['CFBundleIdentifier'])
        icon = ROOT / 'app/AppIcon.icns'
        if icon.is_file():
            shutil.copy2(icon, resources / 'AppIcon.icns')
            info['CFBundleIconFile'] = 'AppIcon'
        with (contents / 'Info.plist').open('wb') as handle:
            plistlib.dump(info, handle)
        for filename in ('README.md', 'PRIVACY.md', 'VALIDATION.md', 'LICENSE', 'LICENSE.txt'):
            if (ROOT / filename).is_file():
                shutil.copy2(ROOT / filename, resources / filename)
        python_version = dependency_notices(python, resources)
        sdk = run(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], capture=True)
        executable = contents / 'MacOS' / APP_EXECUTABLE
        swift_flags = ['xcrun', 'swiftc', '-parse-as-library', '-swift-version', '5', '-O',
                       '-target', 'arm64-apple-macos' + MIN_MACOS, '-sdk', sdk,
                       '-framework', 'SwiftUI', '-framework', 'AppKit', '-framework', 'Foundation']
        run(swift_flags + [ROOT / 'app/NeonTideMiner.swift', '-o', executable])
        binary_checks = validate_binaries(app)
        metadata = {'version': args.version, 'architecture': 'arm64', 'minimum_macos': MIN_MACOS,
                    'stage_when_built': 'developer-id-unnotarized' if identity else 'ad-hoc-unnotarized',
                    'python': python_version, 'pyinstaller': PYINSTALLER_VERSION,
                    'certifi': CERTIFI_VERSION, 'apple_developer_account_required': bool(identity),
                    'binary_checks': binary_checks, 'frozen_selftest': 'passed',
                    'gui_execution_test': 'must be performed on this Mac',
                    'notarization_performed_by_builder': False}
        (resources / 'BUILD-METADATA.json').write_text(json.dumps(metadata, indent=2) + '\n')
        # Sign the outer app once, after its correctly signed helper is nested.
        # This also signs the main Swift executable; --deep would risk changing
        # the native dylib after its runtime manifest was sealed.
        run(signing + [app])
        run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', app])
        # Test again from the final nested location, after outer signing.
        final_helper = nested_helper_executable(app)
        check_frozen_helper(final_helper, args.version)
        run([final_helper, 'selftest'])
        target_app = dist / (APP_NAME + '.app')
        replace_generated_directory(app, target_app)
        label = 'signed-unnotarized' if identity else 'unnotarized'
        archive = dist / f'NeonTide-Miner-{args.version}-{label}-arm64.zip'
        make_download_archive(target_app, archive, ROOT / 'FIRST-OPEN.txt')
        artifacts = [archive]
        if args.dmg:
            dmg_source = stage / 'dmg-source'
            dmg_source.mkdir()
            run(['ditto', target_app, dmg_source / target_app.name])
            shutil.copy2(ROOT / 'FIRST-OPEN.txt', dmg_source / 'FIRST-OPEN.txt')
            (dmg_source / 'Applications').symlink_to('/Applications')
            dmg = dist / f'NeonTide-Miner-{args.version}-{label}-arm64.dmg'
            run(['hdiutil', 'create', '-volname', APP_NAME, '-srcfolder', dmg_source,
                 '-ov', '-format', 'UDZO', dmg])
            artifacts.append(dmg)
        write_checksums(artifacts, dist / 'SHA256SUMS.txt')
        (dist / 'build-receipt.json').write_text(json.dumps(dict(metadata, app=str(target_app),
                                                              archive=str(archive)), indent=2) + '\n')
    print('\nBuilt: ' + str(target_app), flush=True)
    print('Archive: ' + str(archive), flush=True)
    print('Open the app on this Mac to test its interface. No node connection or mining was started by this build.', flush=True)
    if not identity:
        print('This app is ad hoc signed and unnotarized. A downloaded copy may require Privacy & Security > Open Anyway on first launch.', flush=True)
        print('Share the ZIP and SHA256SUMS.txt only after testing this app on a Mac. Do not disable Gatekeeper.', flush=True)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('BUILD STOPPED: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
