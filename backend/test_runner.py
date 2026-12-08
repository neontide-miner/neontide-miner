"""Allowlisted self-test subprocesses for source and frozen worker builds."""
import argparse
import unittest

from runtime_paths import worker_command


def command(suite, *arguments):
    if suite not in ('engine', 'parallel', 'miner'):
        raise ValueError('Unknown self-test suite')
    return worker_command('_test', suite, *arguments)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices=('engine', 'parallel', 'miner'))
    parser.add_argument('--lanes', type=int, choices=(1, 2, 4, 8), default=4)
    args = parser.parse_args(argv)
    if args.suite == 'engine':
        import test_engine
        test_engine.run_tests(lanes=args.lanes)
    elif args.suite == 'parallel':
        import test_parallel
        test_parallel.run_tests()
    else:
        import test_miner
        import test_developer_fee
        suite = unittest.TestSuite([
            unittest.defaultTestLoader.loadTestsFromModule(test_miner),
            unittest.defaultTestLoader.loadTestsFromModule(test_developer_fee),
        ])
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        return 0 if result.wasSuccessful() else 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
