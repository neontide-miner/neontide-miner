"""Keep-awake lifecycle checks; no system sleep settings are changed."""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

import benchmark
import engine
import keep_awake
import miner
import worker


class KeepAwakeTests(unittest.TestCase):
    def child(self):
        child = mock.Mock()
        child.poll.return_value = None
        child.wait.return_value = 0
        return child

    def test_non_mac_does_not_start_a_process(self):
        with mock.patch.object(keep_awake, '_macos', return_value=False), \
                mock.patch.object(keep_awake.subprocess, 'Popen') as launch:
            with keep_awake.during_work():
                pass
            launch.assert_not_called()

    def test_owned_helper_uses_devnull_and_is_cleaned_up(self):
        child = self.child()
        with mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', return_value=child) as launch:
            with keep_awake.during_work():
                child.terminate.assert_not_called()
            launch.assert_called_once_with(
                ['/usr/bin/caffeinate', '-ims', '-w', str(os.getpid())],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, close_fds=True)
            child.terminate.assert_called_once()
            child.wait.assert_called_once_with(timeout=5)

    def test_work_exception_still_cleans_up(self):
        child = self.child()
        with mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', return_value=child):
            with self.assertRaisesRegex(RuntimeError, 'work failure'):
                with keep_awake.during_work():
                    raise RuntimeError('work failure')
            child.terminate.assert_called_once()

    def test_slow_assertion_helper_is_killed_without_mining_process_signals(self):
        child = self.child()
        child.wait.side_effect = [subprocess.TimeoutExpired('caffeinate', 5), 0]
        with mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', return_value=child):
            with keep_awake.during_work():
                pass
            child.kill.assert_called_once()
            self.assertEqual(child.wait.call_count, 2)

    def test_failed_assertion_start_does_not_begin_work(self):
        with mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', side_effect=OSError('missing')):
            with self.assertRaisesRegex(RuntimeError, 'keep-awake'):
                with keep_awake.during_work():
                    self.fail('Work began after assertion startup failed')

    def test_mine_only_after_valid_arguments_and_not_check_selftest_or_help(self):
        child = self.child()
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', return_value=child) as launch, \
                mock.patch.object(miner, 'mine', return_value=0) as mine, \
                mock.patch.object(miner, 'check_node'), \
                mock.patch.object(miner.Report, 'command'), \
                mock.patch.object(engine, 'ensure_built'), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(worker.main(['check', '--output-dir', directory]), 0)
            self.assertEqual(worker.main(['selftest', '--output-dir', directory]), 0)
            for args in (['--help'], ['mine', '--help'], ['benchmark', '--help'], ['mine']):
                try:
                    worker.main(args)
                except SystemExit:
                    pass
            launch.assert_not_called()
            self.assertEqual(worker.main(['mine', '--address', 'fixture-public-address', '--output-dir', directory]), 0)
            launch.assert_called_once()
            mine.assert_called_once()
            child.terminate.assert_called_once()

    def test_benchmark_scope_cleans_up_if_timing_fails(self):
        child = self.child()
        fake = mock.Mock(backend='ARM SHA2 / exact fixture')
        with mock.patch.object(keep_awake, '_macos', return_value=True), \
                mock.patch.object(keep_awake.subprocess, 'Popen', return_value=child) as launch, \
                mock.patch.object(engine, 'ensure_built'), \
                mock.patch.object(engine, 'NativeEngine', return_value=fake), \
                mock.patch.object(benchmark, 'quick_reference_checks', return_value=13), \
                mock.patch.object(benchmark, 'timed_trial', side_effect=RuntimeError('timing failure')), \
                contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'timing failure'):
                worker.main(['benchmark', '--threads', '1', '--batches', '1', '--rounds', '2'])
            launch.assert_called_once()
            child.terminate.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
