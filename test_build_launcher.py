"""Exercise interpreter selection without installing Python or starting a build."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


LAUNCHER = Path(__file__).with_name('build-mac.command')


class BuildLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='neontide-launcher-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.project = self.root / 'project with spaces'
        self.project.mkdir()
        self.bin = self.root / 'bin'
        self.framework = self.root / 'Frameworks/Python.framework/Versions'
        self.brew = self.root / 'homebrew'
        self.bin.mkdir()
        for tool in ('dirname', 'readlink'):
            (self.bin / tool).symlink_to(shutil.which(tool))
        self.marker = self.root / 'launched.json'
        # Substitute only installation roots in a private test copy. The real
        # launcher and machine's Python installations are left untouched.
        self.launcher = self.project / 'build-mac.command'
        self.launcher.write_text(LAUNCHER.read_text().replace(
            '/Library/Frameworks/Python.framework/Versions', str(self.framework)
        ).replace('/opt/homebrew', str(self.brew)))
        (self.project / 'build_mac.py').write_text('# The fake interpreter records this launch.\n')
        uname = self.bin / 'uname'
        uname.write_text('#!/bin/sh\nprintf "Darwin\\n"\n')
        uname.chmod(0o755)
        self.env = dict(os.environ, PATH=str(self.bin))
        self.env.pop('NEONTIDE_BUILD_PYTHON', None)

    def interpreter(self, path, version=(3, 14, 10), architecture='arm64'):
        path.parent.mkdir(parents=True, exist_ok=True)
        # Run the actual launcher's Python probe with a simulated interpreter
        # identity. A successful handoff records argv instead of building.
        probe = path.with_name(path.name + '.probe.py')
        probe.write_text(
            'import json, pathlib, platform, sys\n'
            'if sys.argv[1:3] == ["-I", "-c"]:\n'
            '    platform.system = lambda: "Darwin"\n'
            f'    platform.machine = lambda: {architecture!r}\n'
            f'    sys.version_info = {version!r}\n'
            '    exec(sys.argv[3])\n'
            'else:\n'
            f'    pathlib.Path({str(self.marker)!r}).write_text(json.dumps({{"python": {str(path)!r}, "args": sys.argv[1:]}}))\n')
        path.write_text('#!/bin/sh\nexec ' + shlex.quote(sys.executable) + ' ' +
                        shlex.quote(str(probe)) + ' "$@"\n')
        path.chmod(0o755)
        return path

    def run_launcher(self, *arguments):
        return subprocess.run(['/bin/bash', str(self.launcher), *arguments], env=self.env,
                              text=True, capture_output=True, timeout=10)

    def selected(self):
        return json.loads(self.marker.read_text())

    def test_python_org_install_wins_over_path(self):
        official = self.interpreter(self.framework / '3.14/bin/python3.14')
        self.interpreter(self.bin / 'python3.13', version=(3, 13, 9))
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected()['python'], str(official))

    def test_versioned_python_beats_unsupported_default(self):
        selected = self.interpreter(self.bin / 'python3.12', version=(3, 12, 10))
        self.interpreter(self.bin / 'python3', version=(3, 9, 6))
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected()['python'], str(selected))

    def test_intel_and_python_3100_are_rejected(self):
        self.interpreter(self.framework / '3.14/bin/python3.14', architecture='x86_64')
        self.interpreter(self.framework / '3.10/bin/python3.10', version=(3, 10, 0))
        selected = self.interpreter(self.bin / 'python3.11', version=(3, 11, 9))
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected()['python'], str(selected))

    def test_homebrew_is_fallback_even_if_first_on_path(self):
        brew = self.interpreter(self.brew / 'bin/python3.14')
        selected = self.interpreter(self.bin / 'python3.12', version=(3, 12, 10))
        self.env['PATH'] = str(brew.parent) + ':' + self.env['PATH']
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected()['python'], str(selected))
        selected.unlink()
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected()['python'], str(brew))

    def test_override_and_argument_spaces_are_preserved(self):
        self.interpreter(self.framework / '3.14/bin/python3.14')
        override = self.interpreter(self.root / 'chosen Python/python3.12', version=(3, 12, 10))
        self.env['NEONTIDE_BUILD_PYTHON'] = str(override)
        arguments = ['--version', 'value with spaces $literal', '--dmg']
        result = self.run_launcher(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.selected(), {'python': str(override),
                                         'args': [str(self.project / 'build_mac.py'), *arguments]})

    def test_bad_override_does_not_silently_fall_back(self):
        self.interpreter(self.framework / '3.14/bin/python3.14')
        override = self.interpreter(self.bin / 'python3.15', version=(3, 15, 0))
        self.env['NEONTIDE_BUILD_PYTHON'] = str(override)
        result = self.run_launcher()
        self.assertEqual(result.returncode, 1)
        self.assertIn('NEONTIDE_BUILD_PYTHON', result.stderr)
        self.assertFalse(self.marker.exists())

    def test_no_supported_interpreter_gives_install_and_rerun(self):
        self.interpreter(self.bin / 'python3', version=(3, 15, 1))
        result = self.run_launcher('--dmg')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Python 3.14 macOS universal2', result.stderr)
        self.assertIn('https://www.python.org/downloads/macos/', result.stderr)
        self.assertIn('--dmg', result.stderr)
        self.assertFalse(self.marker.exists())


if __name__ == '__main__':
    unittest.main()
