"""Read-only bundled resources and writable per-user application data."""
import os
from pathlib import Path
import sys

RESOURCE_ROOT = Path(__file__).resolve().parent
DATA_OVERRIDE = 'NEONTIDE_MINER_DATA_DIR'


def application_data_dir():
    override = os.environ.get(DATA_OVERRIDE)
    if override:
        return Path(override).expanduser().resolve()
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'NeonTideMiner'
    # Source and portable test runs also keep generated data outside the source tree.
    return Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local' / 'share'))).expanduser() / 'NeonTideMiner'


def default_runs_dir():
    return application_data_dir() / 'runs'


def default_bitcoin_dir():
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'Bitcoin'
    return Path.home() / '.bitcoin'


def worker_command(*arguments):
    if getattr(sys, 'frozen', False):
        return [sys.executable, *map(str, arguments)]
    return [sys.executable, str(RESOURCE_ROOT / 'worker.py'), *map(str, arguments)]
