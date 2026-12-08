"""Offline tests for the free-release boundaries; does not emulate a Mac build."""
from pathlib import Path
import plistlib
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_mac
import public_release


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
            path = Path(folder)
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
                    patch.dict('os.environ', {'NOTARY_PROFILE': 'ignored-on-free-path'}):
                self.assertEqual(public_release.main(), 0)
            self.assertTrue((path/'dist/NeonTide-Miner-0.2.2-unnotarized-arm64.zip').exists())
            self.assertTrue((path/'dist/SHA256SUMS.txt').exists())
            self.assertFalse(any('notarytool' in command or 'stapler' in command or 'spctl' in command
                                 for command in commands))

    def test_notarization_requires_explicit_flag_and_credentials(self):
        with patch.object(public_release.platform, 'system', return_value='Darwin'), \
                patch.object(public_release.sys, 'argv', ['public_release.py', '--notarize']), \
                patch.dict('os.environ', {}, clear=True), \
                patch.object(public_release.subprocess, 'run') as run:
            with self.assertRaises(SystemExit) as result:
                public_release.main()
            self.assertEqual(result.exception.code, 2)
            run.assert_not_called()

    def test_macho_target_guard_rejects_newer_dependencies(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path/'lib.dylib').write_bytes(b'\xcf\xfa\xed\xfe')
            with patch.object(build_mac, 'run', return_value='arm64'), \
                    patch.object(build_mac, 'deployment_targets', return_value=['14.0']):
                with self.assertRaisesRegex(RuntimeError, 'requires macOS 14.0'):
                    build_mac.validate_binaries(path)

    def test_frozen_helper_with_empty_or_unverified_trust_store_fails(self):
        import json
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
