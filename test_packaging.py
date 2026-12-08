"""Offline tests for the free-release boundaries; does not emulate a Mac build."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import plistlib
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_mac
import public_release


def symlinked_release_root(folder):
    """Exercise Mac-style temp-path aliases even on a host without /var links."""
    real = Path(folder)/'real project'
    real.mkdir()
    alias = Path(folder)/'linked project'
    alias.symlink_to(real, target_is_directory=True)
    return alias


class ReleaseBoundaryTests(unittest.TestCase):
    def test_wrong_os_stops_before_build(self):
        with patch.object(build_mac.platform, 'system', return_value='Linux'), patch.object(build_mac, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'Apple Silicon Mac'):
                build_mac.require_mac()
            run.assert_not_called()

    def test_missing_first_open_cannot_emit_download(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(build_mac, 'run') as run:
            path = Path(folder)
            with self.assertRaisesRegex(RuntimeError, 'first-open'):
                build_mac.make_download_archive(path/'app.app', path/'release.zip', path/'missing.txt')
            self.assertFalse((path/'release.zip').exists())
            run.assert_not_called()

    def test_default_packaging_does_not_upload_or_require_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            path = symlinked_release_root(folder)
            app = path/'dist/NeonTide Miner.app'
            (app/'Contents').mkdir(parents=True)
            with (app/'Contents/Info.plist').open('wb') as handle:
                plistlib.dump({'CFBundleShortVersionString': '0.2.2'}, handle)
            commands = []

            def run(args, **kwargs):
                commands.append([str(arg) for arg in args])
                return ''

            def archive(app, destination, first_open):
                destination.write_bytes(b'mocked archive')

            with patch.object(public_release, 'ROOT', path), \
                    patch.object(public_release.platform, 'system', return_value='Darwin'), \
                    patch.object(public_release.sys, 'argv', ['public_release.py']), \
                    patch.object(public_release.subprocess, 'run', return_value=SimpleNamespace(stderr='Signature=adhoc')), \
                    patch.object(public_release, 'run', side_effect=run), \
                    patch.object(public_release, 'make_download_archive', side_effect=archive), \
                    patch.dict('os.environ', {'NOTARY_PROFILE': 'ignored-on-free-path'}), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(public_release.main(), 0)
            self.assertTrue((path/'dist/NeonTide-Miner-0.2.2-unnotarized-arm64.zip').exists())
            self.assertTrue((path/'dist/SHA256SUMS.txt').exists())
            self.assertIn([
                str(app.resolve()/'Contents/Helpers/miner-helper.app/Contents/MacOS/miner-helper'),
                'selftest',
            ], commands)
            self.assertFalse(any('notarytool' in command or 'stapler' in command or 'spctl' in command
                                 for command in commands))

    def test_failed_signature_verification_prevents_execution_and_release(self):
        # Exercise the release gate, not Apple's actual signing implementation.
        with tempfile.TemporaryDirectory() as folder:
            path = symlinked_release_root(folder)
            app = path/'dist/NeonTide Miner.app'
            (app/'Contents').mkdir(parents=True)
            with (app/'Contents/Info.plist').open('wb') as handle:
                plistlib.dump({'CFBundleShortVersionString': '0.2.2'}, handle)
            failure = subprocess.CalledProcessError(1, ['codesign', '--verify'])
            with patch.object(public_release, 'ROOT', path), \
                    patch.object(public_release.platform, 'system', return_value='Darwin'), \
                    patch.object(public_release.sys, 'argv', ['public_release.py']), \
                    patch.object(public_release.subprocess, 'run', return_value=SimpleNamespace(stderr='Signature=adhoc')), \
                    patch.object(public_release, 'run', side_effect=failure) as run, \
                    patch.object(public_release, 'make_download_archive') as archive, \
                    patch.object(public_release, 'write_checksums') as checksums:
                with self.assertRaises(subprocess.CalledProcessError):
                    public_release.main()
            # Only the signature gate ran: no helper self-test or upload command.
            self.assertEqual(run.call_count, 1)
            command = [str(arg) for arg in run.call_args.args[0]]
            self.assertEqual(command[:2], ['codesign', '--verify'])
            self.assertIn('--deep', command)
            self.assertIn('--strict', command)
            self.assertEqual(command[-1], str(app.resolve()))
            archive.assert_not_called()
            checksums.assert_not_called()
            self.assertFalse((path/'dist/SHA256SUMS.txt').exists())
            self.assertFalse(list((path/'dist').glob('*.zip')))

    def test_notarization_requires_explicit_flag_and_credentials(self):
        error_output = io.StringIO()
        with patch.object(public_release.platform, 'system', return_value='Darwin'), \
                patch.object(public_release.sys, 'argv', ['public_release.py', '--notarize']), \
                patch.dict('os.environ', {}, clear=True), \
                patch.object(public_release.subprocess, 'run') as run, \
                redirect_stderr(error_output):
            with self.assertRaises(SystemExit) as result:
                public_release.main()
            self.assertEqual(result.exception.code, 2)
            run.assert_not_called()
        self.assertIn('Supply --keychain-profile', error_output.getvalue())

    def test_macho_target_guard_rejects_newer_dependencies(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path/'lib.dylib').write_bytes(b'\xcf\xfa\xed\xfe')
            with patch.object(build_mac, 'run', return_value='arm64'), \
                    patch.object(build_mac, 'deployment_targets', return_value=['14.0']):
                with self.assertRaisesRegex(RuntimeError, 'requires macOS 14.0'):
                    build_mac.validate_binaries(path)

    def test_native_manifest_records_final_bytes_without_rewriting_library(self):
        # Filesystem contract only; these fixture bytes are not signed Mach-O code.
        with tempfile.TemporaryDirectory() as folder:
            helper = Path(folder)/'miner-helper.app'
            frameworks = helper/'Contents/Frameworks'
            resources = helper/'Contents/Resources'
            frameworks.mkdir(parents=True)
            resources.mkdir()
            native = frameworks/'node_native.dylib'
            final_native_bytes = b'fixture for the final packaged native library'
            native.write_bytes(final_native_bytes)
            resource_manifest = resources/'native-manifest.json'
            resource_manifest.write_text('{}\n')
            runtime_manifest = frameworks/'native-manifest.json'
            runtime_manifest.symlink_to('../Resources/native-manifest.json')

            manifest = build_mac.seal_native_manifest(helper)

            self.assertEqual(manifest['sha256'], hashlib.sha256(final_native_bytes).hexdigest())
            self.assertEqual(json.loads(resource_manifest.read_text()), manifest)
            self.assertEqual(json.loads(runtime_manifest.read_text()), manifest)
            self.assertEqual(native.read_bytes(), final_native_bytes)
            self.assertTrue(runtime_manifest.is_symlink())
            self.assertEqual(runtime_manifest.resolve(), resource_manifest.resolve())

    def test_native_manifest_rejects_missing_or_wrong_runtime_crosslink(self):
        for invalid_shape in ('missing', 'separate_file', 'wrong_link'):
            with self.subTest(invalid_shape=invalid_shape), tempfile.TemporaryDirectory() as folder:
                helper = Path(folder)/'miner-helper.app'
                frameworks = helper/'Contents/Frameworks'
                resources = helper/'Contents/Resources'
                frameworks.mkdir(parents=True)
                resources.mkdir()
                (frameworks/'node_native.dylib').write_bytes(b'native fixture')
                resource_manifest = resources/'native-manifest.json'
                resource_manifest.write_text('{"unchanged":true}\n')
                runtime_manifest = frameworks/'native-manifest.json'
                if invalid_shape == 'separate_file':
                    runtime_manifest.write_text('{}\n')
                elif invalid_shape == 'wrong_link':
                    (resources/'other.json').write_text('{}\n')
                    runtime_manifest.symlink_to('../Resources/other.json')

                with self.assertRaises(RuntimeError):
                    build_mac.seal_native_manifest(helper)
                self.assertEqual(resource_manifest.read_text(), '{"unchanged":true}\n')

    def test_frozen_helper_with_empty_or_unverified_trust_store_fails(self):
        good = {'frozen': True, 'machine': 'arm64', 'application_version': '0.2.2',
                'tls_trust': {'certificate_authorities': 0, 'hostname_verification': True,
                              'certificate_verification': 'required'}}
        with patch.object(build_mac, 'run', return_value=json.dumps(good)):
            with self.assertRaisesRegex(RuntimeError, 'TLS trust store'):
                build_mac.check_frozen_helper(Path('helper'), '0.2.2')
        good['tls_trust'].update(certificate_authorities=100, hostname_verification=False)
        with patch.object(build_mac, 'run', return_value=json.dumps(good)):
            with self.assertRaisesRegex(RuntimeError, 'TLS trust store'):
                build_mac.check_frozen_helper(Path('helper'), '0.2.2')


if __name__ == '__main__':
    unittest.main()
