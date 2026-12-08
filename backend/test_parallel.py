#!/usr/bin/env python3
"""Independent digest, first-hit, replay and wrapper checks for all lane widths."""
import hashlib
import json
from pathlib import Path
import random

from engine import LIBRARY, MAX_TARGET, NativeEngine, ensure_built
import parallel_lab as lab


def run_tests(verbose=True):
    root = Path(__file__).resolve().parent
    if (root / 'parallel_native.c').read_text() != lab.emit_c():
        raise RuntimeError('Generated parallel source differs from the laboratory generator')
    for name, original in lab.ORIGINAL.items():
        if (root / name).read_bytes() != original.encode():
            raise RuntimeError('Original source has changed: ' + name)
    ensure_built()
    checks = lab.selftest(lab.Engine(LIBRARY))
    rng = random.Random(1200401)
    wrapper_cases = replay_winners = 0
    prefix = bytes(rng.getrandbits(8) for _ in range(76))
    start, count, target = 2**32 - 4096, 4096, MAX_TARGET >> 8
    digests = [lab.ref(prefix, start + offset) for offset in range(count)]
    expected = [(start + i, digest) for i, digest in enumerate(digests)
                if int.from_bytes(digest, 'little') <= target]
    for lanes in lab.MODES:
        engine = NativeEngine(lanes=lanes)
        offset, winners = 0, []
        while offset < count:
            result = engine.scan(prefix, start + offset, count - offset, target)
            status, nonce, digest, scanned, skipped = lab.expect(digests[offset:], start + offset, target)
            wanted = (scanned, nonce if status else None, digest if status else None, skipped)
            if result != wanted:
                raise RuntimeError('Production wrapper replay mismatch at width {}'.format(lanes))
            offset += result[0]
            if result[1] is not None:
                winners.append((result[1], result[2]))
            wrapper_cases += 1
        if winners != expected:
            raise RuntimeError('Production wrapper did not recover every reference winner')
        replay_winners += len(winners)
        # exact=False must still use the original full scanner at every width.
        for exact in (False, True):
            for width_count in (1, 3, 4, 5, 7, 8, 9, 17):
                s = 2**32 - width_count
                ds = [lab.ref(prefix, s + i) for i in range(width_count)]
                minimum = min(int.from_bytes(d, 'little') for d in ds)
                for t in (0, MAX_TARGET, minimum, max(0, minimum - 1)):
                    status, nonce, digest, scanned, skipped = lab.expect(ds, s, t)
                    wanted = (scanned, nonce if status else None, digest if status else None,
                              skipped if exact else 0)
                    if engine.scan(prefix, s, width_count, t, exact=exact) != wanted:
                        raise RuntimeError('Production exact/full wrapper mismatch')
                    wrapper_cases += 1
    for invalid in (0, 3, 16, True, 4.0, '4'):
        try:
            NativeEngine(lanes=invalid)
        except ValueError:
            pass
        else:
            raise RuntimeError('Invalid lane selector was accepted')
    checks.update(production_wrapper_cases=wrapper_cases,
                  replay_candidates_per_width=count,
                  replay_winners_per_width=len(expected),
                  replay_winners_all_widths=replay_winners,
                  source_sha256={name: hashlib.sha256(original.encode()).hexdigest()
                                 for name, original in lab.ORIGINAL.items()})
    if verbose:
        print('Parallel scanner self-test PASSED')
        print(json.dumps(checks, indent=2, sort_keys=True))
    return checks


if __name__ == '__main__':
    run_tests()
