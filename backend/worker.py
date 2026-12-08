#!/usr/bin/env python3
"""NeonTide Miner's explicit-action command-line worker.

The app invokes this executable directly with arguments. Running it with no
arguments displays help and never starts mining or connects to a node.
"""
import argparse
from contextlib import redirect_stdout
import json
import os
import platform
import sys

from runtime_paths import application_data_dir, default_bitcoin_dir


def about():
    from engine import NativeEngine, ensure_built
    from stratum import DEV_ADDRESS, DEV_URL, tls_context
    # Keep stdout a single JSON object, including on a first source-mode build.
    with redirect_stdout(sys.stderr):
        ensure_built()
    engine = NativeEngine(lanes=4)
    trust = tls_context()
    print(json.dumps({
        'application': 'NeonTide Miner', 'application_version': '0.2.2', 'engine_version': '1.2',
        'tls_trust': {'certificate_authorities': trust.cert_store_stats()['x509_ca'],
                      'hostname_verification': trust.check_hostname,
                      'certificate_verification': 'required'},
        'platform': platform.system(), 'machine': platform.machine(),
        'cpu_count': os.cpu_count() or 1,
        'frozen': bool(getattr(sys, 'frozen', False)),
        'backend': engine.backend, 'hardware_sha2': engine.hardware_sha2,
        'supported_lanes': [1, 2, 4, 8], 'default_lanes': 4,
        'application_data_directory': str(application_data_dir()),
        'default_bitcoin_directory': str(default_bitcoin_dir()),
        'developer_work': {'maximum_percent': 1, 'address': DEV_ADDRESS, 'pool': DEV_URL, 'requires_explicit_consent': True},
    }), flush=True)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description=__doc__,
        usage='%(prog)s --about | {check,mine,pool-check,pool-mine,selftest,benchmark} [options]')
    if not argv or argv in (['-h'], ['--help']):
        parser.print_help()
        print('\ncheck: inspect the chosen local Core node and payout address')
        print('selftest: run offline correctness checks')
        print('benchmark: compare exact scanner widths offline')
        print('mine: start an explicitly requested local-node mining session')
        print('pool-check / pool-mine: check or mine a selected Stratum V1 endpoint')
        print('\nUse COMMAND --help for command options.')
        return 0
    if argv == ['--about']:
        return about()
    if argv[0] in ('pool-check', 'pool-mine'):
        import stratum
        return stratum.main(argv)
    if any(arg.split('=', 1)[0] == '--developer-fee' for arg in argv):
        parser.error('legacy reward split is not supported by this app')
    if argv[0] in ('check', 'mine', 'selftest'):
        import miner
        return miner.main(argv)
    if argv[0] == 'benchmark':
        import benchmark
        return benchmark.main(argv[1:])
    if argv[0] == '_test':
        import test_runner
        return test_runner.main(argv[1:])
    parser.error('unknown command; use --help')


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print('Stopped.', flush=True)
        raise SystemExit(130)
    except (OSError, RuntimeError, ValueError) as exc:
        print('STOP: ' + str(exc), file=sys.stderr, flush=True)
        raise SystemExit(1)
