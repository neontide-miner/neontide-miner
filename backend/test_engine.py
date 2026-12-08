"""Independent SHA256d checks for both native paths (standard library only).

These verify the engine actually built on this computer. Portable emulation
does not measure or prove the performance of the Apple ARM SHA2 backend.
"""
import concurrent.futures
import ctypes as C
import hashlib
import json
import random
import struct

from engine import MAX_TARGET, NativeEngine, ensure_built


def reference(prefix, nonce):
    header = prefix + struct.pack('<I', nonce)
    return hashlib.sha256(hashlib.sha256(header).digest()).digest()


def run_tests(verbose=True, lanes=4):
    ensure_built()
    engine = NativeEngine(lanes=lanes)
    rng = random.Random(0x909B10C)
    counts = {'backend': engine.backend, 'digest_vectors': 0, 'scan_cases': 0,
              'exhaustive_candidates': 0, 'retained_winners': 0,
              'concurrent_cases': 0, 'invalid_argument_cases': 0}

    def random_prefix():
        return bytes(rng.getrandbits(8) for _ in range(76))

    def check_digest(prefix, nonce):
        expected = reference(prefix, nonce)
        actual = engine.digest(prefix, nonce)
        if actual != expected:
            raise AssertionError('Native digest differs from hashlib at nonce %d' % nonce)
        counts['digest_vectors'] += 1
        return expected

    def expected_scan(start, digests, target, exact):
        values = [int.from_bytes(d, 'little') for d in digests]
        index = next((i for i, value in enumerate(values) if value <= target), None)
        scanned = len(digests) if index is None else index + 1
        skipped = sum((value >> 224) > (target >> 224) for value in values[:scanned]) if exact else 0
        return (scanned, None if index is None else start + index,
                None if index is None else digests[index], skipped)

    def check_scan(prefix, start, digests, target):
        for exact in (False, True):
            actual = engine.scan(prefix, start, len(digests), target, exact=exact)
            expected = expected_scan(start, digests, target, exact)
            if actual != expected:
                raise AssertionError('Scan mismatch: start=%d count=%d target=%064x exact=%r; %r != %r' %
                                     (start, len(digests), target, exact, actual, expected))
            counts['scan_cases'] += 1

    genesis = bytes.fromhex(
        '01000000' + '00' * 32 +
        '3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a' +
        '29ab5f49ffff001d1dac2b7c')
    genesis_nonce = struct.unpack('<I', genesis[76:])[0]
    genesis_digest = check_digest(genesis[:76], genesis_nonce)
    if genesis_digest[::-1].hex() != '000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f':
        raise AssertionError('Genesis known-answer vector failed')
    value = int.from_bytes(genesis_digest, 'little')
    for target in (0, value - 1, value, value + 1, 0xffff << 208, MAX_TARGET):
        check_scan(genesis[:76], genesis_nonce, [genesis_digest], target)
    start = genesis_nonce - 31
    digests = [reference(genesis[:76], n) for n in range(start, start + 64)]
    for target in (0, value - 1, value, value + 1, 0xffff << 208):
        check_scan(genesis[:76], start, digests, target)

    # Exact target equality plus lower-word decisions on equal high words.
    # A high-word tie must never count as an early rejection.
    for _ in range(256):
        prefix = random_prefix()
        nonce = rng.randrange(1 << 32)
        d = check_digest(prefix, nonce)
        value = int.from_bytes(d, 'little')
        hi = value >> 224
        targets = {0, MAX_TARGET, value, max(0, value - 1), min(MAX_TARGET, value + 1),
                   hi << 224, (hi << 224) | ((1 << 224) - 1)}
        if hi:
            targets.add((hi << 224) - 1)
        if hi < 0xffffffff:
            targets.add((hi + 1) << 224)
        for target in sorted(targets):
            check_scan(prefix, nonce, [d], target)

    # Includes little-endian nonce changes, boundary crossings and the final
    # valid nonce. Every exact skipped count is checked against hashlib.
    tasks = []
    for i in range(32):
        prefix = random_prefix()
        count = 257
        starts = [0, 1, 255, 256, (1 << 32) - count]
        start = starts[i] if i < len(starts) else rng.randrange((1 << 32) - count + 1)
        digests = [reference(prefix, n) for n in range(start, start + count)]
        values = [int.from_bytes(d, 'little') for d in digests]
        targets = {0, MAX_TARGET, (1 << 248) - 1, min(values)}
        for v in (values[0], values[count // 2], values[-1], min(values)):
            targets.update((max(0, v - 1), v, min(MAX_TARGET, v + 1)))
        for target in sorted(targets):
            check_scan(prefix, start, digests, target)
        tasks.append((prefix, start, digests, (1 << 248) - 1))
    prefix = random_prefix()
    last_digest = check_digest(prefix, (1 << 32) - 1)
    for target in (0, int.from_bytes(last_digest, 'little'), MAX_TARGET):
        check_scan(prefix, (1 << 32) - 1, [last_digest], target)

    # Replay scan-to-next-winner until each range is exhausted. Compare all
    # hits, including their full digests, against independent enumeration.
    for _ in range(8):
        prefix = random_prefix()
        count, start, target = 4096, rng.randrange((1 << 32) - 4096 + 1), (1 << 248) - 1
        digests = [reference(prefix, n) for n in range(start, start + count)]
        expected = [(start + i, d) for i, d in enumerate(digests)
                    if int.from_bytes(d, 'little') <= target]
        for exact in (False, True):
            found, offset = [], 0
            while offset < count:
                result = engine.scan(prefix, start + offset, count - offset, target, exact=exact)
                exp = expected_scan(start + offset, digests[offset:], target, exact)
                if result != exp:
                    raise AssertionError('Winner replay differs from independent reference')
                scanned, nonce, d, _skipped = result
                offset += scanned
                if nonce is not None:
                    found.append((nonce, d))
                counts['scan_cases'] += 1
            if found != expected:
                raise AssertionError('Native scan dropped or added a target winner')
        counts['exhaustive_candidates'] += count
        counts['retained_winners'] += len(expected)

    # Shared-library calls release the GIL; engine state must remain local.
    def concurrent_scan(task):
        prefix, start, ds, target = task
        return engine.scan(prefix, start, len(ds), target)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        actuals = list(pool.map(concurrent_scan, tasks))
    for task, actual in zip(tasks, actuals):
        prefix, start, ds, target = task
        if actual != expected_scan(start, ds, target, True):
            raise AssertionError('Concurrent scan changed result')
        counts['concurrent_cases'] += 1

    bad_args = [
        (b'x' * 75, 0, 1, 0), (b'x' * 77, 0, 1, 0),
        (prefix, -1, 1, 0), (prefix, 1 << 32, 1, 0),
        (prefix, 0, 0, 0), (prefix, 0, 1 << 32, 0),
        (prefix, (1 << 32) - 1, 2, 0),
        (prefix, 0, 1, -1), (prefix, 0, 1, 1 << 256),
        (prefix, 0.5, 1, 0), (prefix, 0, 1.5, 0), (prefix, 0, 1, 0.5),
    ]
    for args in bad_args:
        try:
            engine.scan(*args)
        except ValueError:
            counts['invalid_argument_cases'] += 1
        else:
            raise AssertionError('Invalid scan arguments were accepted')
    for start, count, exact in ((0, 0, 1), (0xffffffff, 2, 1), (0, 1, 2)):
        nonce, scanned, skipped = C.c_uint32(9), C.c_uint64(9), C.c_uint64(9)
        out = C.create_string_buffer(b'x' * 32, 32)
        result = engine.lib.node_scan(prefix, start, count, bytes(32), exact,
                                      C.byref(nonce), out, C.byref(scanned), C.byref(skipped))
        if result != -1 or any((nonce.value, scanned.value, skipped.value)) or out.raw != bytes(32):
            raise AssertionError('C ABI did not reject and clear invalid range')
        counts['invalid_argument_cases'] += 1
    if verbose:
        print('Native engine self-test PASSED')
        print(json.dumps(counts, indent=2, sort_keys=True))
    return counts


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lanes', type=int, choices=(1, 2, 4, 8), default=4)
    run_tests(lanes=parser.parse_args().lanes)
