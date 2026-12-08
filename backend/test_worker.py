"""Packaging-boundary tests; these do not contact a node or start mining."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest import mock

import engine
import miner
import runtime_paths
import test_runner
import worker


class WorkerPackagingTests(unittest.TestCase):
    def test_help_does_not_start_miner_or_build(self):
        with mock.patch.object(miner, 'main') as mine, mock.patch.object(engine, 'ensure_built') as build:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(worker.main([]), 0)
                self.assertEqual(worker.main(['--help']), 0)
            mine.assert_not_called()
            build.assert_not_called()

    def test_mining_requires_explicit_public_address(self):
        with mock.patch.object(miner, 'RPC') as rpc, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                worker.main(['mine'])
            self.assertEqual(caught.exception.code, 2)
            rpc.assert_not_called()

    def test_dispatch_passes_argument_array_without_shell(self):
        arguments = ['check', '--datadir', '/Volumes/A Node/Bitcoin', '--port', '8332']
        with mock.patch.object(miner, 'main', return_value=7) as call:
            self.assertEqual(worker.main(arguments), 7)
            call.assert_called_once_with(arguments)

    def test_legacy_reward_split_is_rejected_in_all_argument_forms(self):
        with mock.patch.object(miner, 'mine') as mine, \
                contextlib.redirect_stderr(io.StringIO()):
            for flag in ('--developer-fee', '--developer-fee=true', '--developer-f', '--developer-fe'):
                with self.subTest(flag=flag), self.assertRaises(SystemExit) as caught:
                    worker.main(['mine', '--address', 'fixture', flag])
                self.assertEqual(caught.exception.code, 2)
            mine.assert_not_called()

    def test_unknown_command_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            worker.main(['arbitrary.py'])
        self.assertEqual(caught.exception.code, 2)

    def test_test_suite_is_allowlisted(self):
        with self.assertRaises(ValueError):
            test_runner.command('../arbitrary.py')

    def test_frozen_subprocess_invokes_worker_not_python_script(self):
        with mock.patch.object(sys, 'frozen', True, create=True), mock.patch.object(sys, 'executable', '/App/miner-helper'):
            self.assertEqual(test_runner.command('engine', '--lanes', '4'),
                             ['/App/miner-helper', '_test', 'engine', '--lanes', '4'])

    def test_source_subprocess_uses_worker_entry(self):
        with mock.patch.object(sys, 'frozen', False, create=True):
            cmd = test_runner.command('parallel')
        self.assertEqual(cmd[0], sys.executable)
        self.assertEqual(Path(cmd[1]).name, 'worker.py')
        self.assertEqual(cmd[2:], ['_test', 'parallel'])

    def test_about_is_one_json_object_and_no_node_call(self):
        fake = mock.Mock(backend='test backend', hardware_sha2=False)
        with mock.patch.object(engine, 'ensure_built'), mock.patch.object(engine, 'NativeEngine', return_value=fake), \
                mock.patch.object(miner, 'RPC') as rpc:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(worker.main(['--about']), 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result['backend'], 'test backend')
            self.assertEqual(result['supported_lanes'], [1, 2, 4, 8])
            rpc.assert_not_called()

    def test_mac_data_defaults_are_per_user_and_not_bundle(self):
        with mock.patch.object(sys, 'platform', 'darwin'), mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch.object(Path, 'home', return_value=Path('/Users/example')):
            self.assertEqual(runtime_paths.default_runs_dir(),
                             Path('/Users/example/Library/Application Support/NeonTideMiner/runs'))
            self.assertEqual(runtime_paths.default_bitcoin_dir(),
                             Path('/Users/example/Library/Application Support/Bitcoin'))

    def test_data_override_for_isolated_runs(self):
        with tempfile.TemporaryDirectory() as temporary, \
                mock.patch.dict(os.environ, {runtime_paths.DATA_OVERRIDE: temporary}):
            self.assertEqual(runtime_paths.default_runs_dir(), Path(temporary).resolve() / 'runs')

    def manifest_fixture(self, directory):
        library = Path(directory) / engine.LIBRARY.name
        library.write_bytes(b'fixture-library-bytes')
        info = {'schema': 1, 'library': library.name,
                'sha256': hashlib.sha256(library.read_bytes()).hexdigest(),
                'platform': platform.system(), 'machine': platform.machine().lower()}
        manifest = Path(directory) / 'native-manifest.json'
        manifest.write_text(json.dumps(info))
        return library, manifest, info

    def test_frozen_ensure_verifies_and_never_compiles(self):
        with tempfile.TemporaryDirectory() as temporary:
            library, manifest, info = self.manifest_fixture(temporary)
            with mock.patch.object(engine, 'ROOT', Path(temporary)), \
                    mock.patch.object(engine, 'LIBRARY', library), \
                    mock.patch.object(sys, 'frozen', True, create=True), \
                    mock.patch.dict(sys.modules, {'build_native': None}):
                self.assertEqual(engine.ensure_built(), library)

    def test_modified_library_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            library, manifest, info = self.manifest_fixture(temporary)
            library.write_bytes(b'modified')
            with self.assertRaises(RuntimeError):
                engine.verify_bundled_library(library, manifest)

    def test_wrong_platform_or_architecture_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            library, manifest, info = self.manifest_fixture(temporary)
            for key in ('platform', 'machine', 'library'):
                changed = dict(info)
                changed[key] = 'incorrect'
                manifest.write_text(json.dumps(changed))
                with self.assertRaises(RuntimeError):
                    engine.verify_bundled_library(library, manifest)

    def test_missing_or_invalid_manifest_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            library, manifest, info = self.manifest_fixture(temporary)
            for text in ('{', '[]', '{}', '{"sha256":null}'):
                manifest.write_text(text)
                with self.assertRaises(RuntimeError):
                    engine.verify_bundled_library(library, manifest)
            manifest.unlink()
            with self.assertRaises(RuntimeError):
                engine.verify_bundled_library(library, manifest)


if __name__ == '__main__':
    unittest.main(verbosity=2)
