"""A scoped macOS idle-sleep assertion for explicitly requested CPU work."""
from contextlib import contextmanager
import os
import subprocess
import sys


def _macos():
    return sys.platform == 'darwin'


@contextmanager
def during_work():
    child = None
    if _macos():
        try:
            child = subprocess.Popen(
                ['/usr/bin/caffeinate', '-ims', '-w', str(os.getpid())],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, close_fds=True)
        except OSError as exc:
            raise RuntimeError('Could not start the macOS keep-awake helper.') from exc
    try:
        yield
    finally:
        if child is not None:
            try:
                if child.poll() is None:
                    child.terminate()
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                # Only this owned sleep-assertion process is force-stopped;
                # the mining worker and its candidate-drain path are untouched.
                try:
                    child.kill()
                    child.wait(timeout=5)
                except (OSError, subprocess.TimeoutExpired):
                    pass
            except OSError:
                # It may have exited between poll and terminate. The -w parent
                # PID also bounds its lifetime if the worker itself exits.
                pass
