#!/usr/bin/env python3
"""Sustained offline comparison of the exact v0.9 and interleaved CPU engines.

Uses the live miner's normal native-call size and Python batch scheduling.
No RPC, wallet access, block templates, or block submission.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import struct
import sys
import time

ROOT = Path(__file__).resolve().parent
NONCE_SPACE = 1 << 32
GENESIS = bytes.fromhex(
    "01000000" + "00" * 32
    + "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
    + "29ab5f49ffff001d1dac2b7c"
)


def sha256d(data):
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def prefix_for(seed, round_index, epoch):
    """A different deterministic 76-byte synthetic header prefix per epoch."""
    # Encode epoch explicitly so a wrapped nonce is never reused with the same
    # prefix within a trial; the other bytes keep rounds/seed distinguishable.
    tag = ("NeonTide sustained v12:{}:{}".format(seed, round_index)).encode()
    return (hashlib.sha256(tag + b":a").digest()
            + hashlib.sha256(tag + b":b").digest()
            + struct.pack("<QI", epoch, round_index & 0xffffffff))


def work_batches(seed, round_index, batches, threads, chunk):
    """Reproduce the production nonce assignment and refresh at 2**32."""
    epoch, nonce = 0, 0
    prefix = prefix_for(seed, round_index, epoch)
    for _ in range(batches):
        if nonce == NONCE_SPACE:
            epoch += 1
            nonce = 0
            prefix = prefix_for(seed, round_index, epoch)
        jobs = [(n, min(chunk, NONCE_SPACE - n)) for n in
                range(nonce, min(nonce + chunk * threads, NONCE_SPACE), chunk)]
        yield prefix, jobs
        nonce += sum(count for _, count in jobs)


def quick_reference_checks(engine):
    """Check winners and nonce boundaries before a no-hit speed measurement."""
    genesis_nonce = int.from_bytes(GENESIS[-4:], "little")
    expected = sha256d(GENESIS)
    if expected[::-1].hex() != "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f":
        raise RuntimeError("Python Genesis reference failed")
    if engine.digest(GENESIS[:76], genesis_nonce) != expected:
        raise RuntimeError("Native Genesis digest mismatch")
    checks = 1
    for prefix, start, count in (
        (GENESIS[:76], genesis_nonce - 3, 17),
        (prefix_for(1201703, 0, 0), 0, 11),
        (prefix_for(1201703, 0, 1), (1 << 32) - 17, 17),
    ):
        digests = [sha256d(prefix + struct.pack("<I", start + i)) for i in range(count)]
        minimum = min(int.from_bytes(d, "little") for d in digests)
        for target in (0, minimum, max(0, minimum - 1), (1 << 256) - 1):
            found = next((i for i, d in enumerate(digests)
                          if int.from_bytes(d, "little") <= target), None)
            scanned = count if found is None else found + 1
            skipped = sum(int.from_bytes(d, "little") >> 224 > target >> 224
                          for d in digests[:scanned])
            expected_scan = (scanned, None if found is None else start + found,
                             None if found is None else digests[found], skipped)
            if engine.scan(prefix, start, count, target, True) != expected_scan:
                raise RuntimeError("Reference scan mismatch at nonce {}".format(start))
            checks += 1
    return checks


def timed_trial(engine, pool, *, seed, round_index, batches, threads, chunk, progress=True):
    """Time equal work, including ctypes and production-style scheduling."""
    checked = assigned = calls = 0
    started = last_progress = time.perf_counter()
    for batch_index, (prefix, jobs) in enumerate(
            work_batches(seed, round_index, batches, threads, chunk), 1):
        futures = {pool.submit(engine.scan, prefix, n, count, 0, True): count
                   for n, count in jobs}
        assigned += sum(count for _, count in jobs)
        calls += len(jobs)
        for future in as_completed(futures):
            scanned, nonce, digest, skipped = future.result()
            if scanned != futures[future] or nonce is not None or digest is not None:
                raise RuntimeError("Unexpected hit or incomplete no-hit benchmark scan")
            if not 0 <= skipped <= scanned:
                raise RuntimeError("Invalid early-rejection count")
            checked += scanned
        now = time.perf_counter()
        if progress and now - last_progress >= 5:
            print("    {:,}/{:,} batches | {:.2f} MH/s".format(
                batch_index, batches, checked / (now - started) / 1e6), flush=True)
            last_progress = now
    seconds = time.perf_counter() - started
    if checked != assigned or not checked or seconds <= 0:
        raise RuntimeError("Benchmark work accounting failed")
    return {"hashes": checked, "seconds": seconds, "hashes_per_second": checked / seconds,
            "dispatch_batches": batches, "native_calls": calls}


def summarize(rounds, modes):
    result = {}
    for mode in modes:
        trials = [r["modes"][str(mode)] for r in rounds]
        ratios = [t["ratio_to_v09"] for t in trials]
        result[str(mode)] = {
            "median_hashes_per_second": statistics.median(t["hashes_per_second"] for t in trials),
            "median_paired_ratio": statistics.median(ratios),
            "min_paired_ratio": min(ratios),
            "max_paired_ratio": max(ratios),
            "total_hashes": sum(t["hashes"] for t in trials),
            "total_seconds": sum(t["seconds"] for t in trials),
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, default=10)
    parser.add_argument("--chunk", type=int, default=262144,
                        help="nonces per native scan (live miner default: 262144)")
    parser.add_argument("--batches", "--chunks", dest="batches", type=int, default=512,
                        help="dispatch batches per mode; each has up to --threads scans")
    parser.add_argument("--rounds", type=int, default=4)
    parser.add_argument("--lanes", type=int, nargs="+", choices=(1, 2, 4, 8), default=[1, 4])
    parser.add_argument("--seed", type=int, default=1201703)
    parser.add_argument("--allow-portable-bench", action="store_true",
                        help="diagnostic timings only; cannot establish M4 performance")
    from runtime_paths import default_runs_dir
    parser.add_argument("--output-dir", type=Path, default=default_runs_dir())
    args = parser.parse_args(argv)
    if not 1 <= args.threads <= 64 or not 1 <= args.chunk <= 2**24:
        parser.error("threads must be 1..64 and chunk must be 1..16777216")
    if not 1 <= args.batches <= 65536 or not 2 <= args.rounds <= 32:
        parser.error("batches must be 1..65536 and rounds must be 2..32")
    if 1 not in args.lanes or len(args.lanes) < 2 or len(set(args.lanes)) != len(args.lanes):
        parser.error("--lanes must include baseline 1 and at least one other distinct width")
    if args.rounds % len(args.lanes):
        parser.error("rounds must be a multiple of the number of widths for balanced ordering")

    from engine import NativeEngine, ensure_built
    print("NeonTide v1.2 sustained CPU comparison | OFFLINE", flush=True)
    print("Same exact target test, normal Python scheduling; no node or mining access.", flush=True)
    ensure_built()
    engines = {mode: NativeEngine(lanes=mode) for mode in args.lanes}
    hardware = all("ARM SHA2" in e.backend and "PORTABLE" not in e.backend for e in engines.values())
    print("Backend: " + engines[1].backend, flush=True)
    if not hardware and not args.allow_portable_bench:
        raise RuntimeError("Native ARM SHA2 is unavailable. Run this benchmark on the M4; "
                           "portable timings cannot measure its performance.")
    checks = {str(mode): quick_reference_checks(engine) for mode, engine in engines.items()}
    print("PASS: independent digest, first-hit, equality and nonce-boundary checks for all widths.", flush=True)
    print("{} workers | {:,} nonces per call | {:,} batches per mode | {} paired rounds".format(
        args.threads, args.chunk, args.batches, args.rounds), flush=True)
    print("Baseline is original v0.9 exact C rebuilt with the same compiler flags as the new widths.", flush=True)

    rounds = []
    modes = list(args.lanes)
    from keep_awake import during_work
    with during_work(), ThreadPoolExecutor(max_workers=args.threads) as pool:
        for mode in modes:
            timed_trial(engines[mode], pool, seed=args.seed, round_index=0,
                        batches=2, threads=args.threads, chunk=min(32768, args.chunk), progress=False)
        for round_index in range(1, args.rounds + 1):
            offset = (round_index - 1) % len(modes)
            order = modes[offset:] + modes[:offset]
            values = {}
            for mode in order:
                print("Round {}/{}: width {}...".format(round_index, args.rounds, mode), flush=True)
                value = timed_trial(engines[mode], pool, seed=args.seed, round_index=round_index,
                                    batches=args.batches, threads=args.threads, chunk=args.chunk)
                values[str(mode)] = value
                print("  {:.3f} MH/s | {:,} hashes | {:.3f}s".format(
                    value["hashes_per_second"] / 1e6, value["hashes"], value["seconds"]), flush=True)
            if len({value["hashes"] for value in values.values()}) != 1:
                raise RuntimeError("Paired modes did not process equal work")
            base = values["1"]["hashes_per_second"]
            for value in values.values():
                value["ratio_to_v09"] = value["hashes_per_second"] / base
            rounds.append({"round": round_index, "order": order, "modes": values})
    summary = summarize(rounds, modes)
    source_names = ("node_native.c", "sha_core.c", "parallel_native.c", "engine.py", "benchmark.py")
    sources = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
               for name in source_names if (ROOT / name).is_file()}
    build_metadata = {}
    # Keep only non-secret build metadata; filename is supplied by build_native.py.
    for name in ("native-build.json", "build-info.json", "node_native-build.json"):
        path = ROOT / name
        if path.is_file():
            build_metadata = json.loads(path.read_text())
            break
    report = {
        "version": "1.2", "kind": "sustained-production-batch-offline-benchmark",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "hardware_sha2": hardware, "machine": platform.machine(), "os": platform.platform(),
        "python": sys.version, "backend_per_mode": {str(k): e.backend for k, e in engines.items()},
        "threads": args.threads, "chunk": args.chunk, "batches_per_mode": args.batches,
        "seed": args.seed, "quick_reference_checks_per_mode": checks,
        "target": "0" * 64, "source_sha256": sources, "build_metadata": build_metadata,
        "rounds": rounds, "summary": summary,
        "unique_timed_candidates": sum(r["modes"]["1"]["hashes"] for r in rounds),
        "timed_hash_evaluations_including_replays": sum(
            v["hashes"] for r in rounds for v in r["modes"].values()),
        "limitations": [
            "Offline synthetic headers and a zero no-hit target; no RPC or block submission.",
            "Measured wall time includes native scans, ctypes calls, Python dispatch and batch barriers.",
            "Node RPC latency, actual template construction, network tip changes and live submission are outside this timing.",
            "Original exact baseline and new widths are compiled together; this is not a comparison against the previously installed binary.",
            "Modes within a paired round replay identical work. Fresh prefixes are used across rounds; timing replays are not independent cryptographic evidence.",
            "No probability-per-hash advantage, ASIC acceleration, or energy-efficiency claim is established.",
            "CPU contention, scheduling, temperature and compiler can affect the result; portable emulation cannot establish M4 performance.",
        ],
    }
    args.output_dir.expanduser().mkdir(parents=True, exist_ok=True)
    path = args.output_dir.expanduser() / ("v12-benchmark-{}-{}.json".format(
        datetime.now().strftime("%Y%m%d-%H%M%S"), os.getpid()))
    with path.open("x") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print("\nMedian paired results:", flush=True)
    for mode in modes:
        s = summary[str(mode)]
        print("  Width {}: {:.3f} MH/s | {:.5f}x ({:+.2f}%) | paired range {:.5f}x..{:.5f}x".format(
            mode, s["median_hashes_per_second"] / 1e6, s["median_paired_ratio"],
            100 * (s["median_paired_ratio"] - 1), s["min_paired_ratio"], s["max_paired_ratio"]), flush=True)
    print("Report: " + str(path.resolve()), flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("Stopped. No node connection or mining operation was started.", file=sys.stderr)
        sys.exit(130)
    except (OSError, ValueError, RuntimeError) as exc:
        print("STOP: " + str(exc), file=sys.stderr)
        sys.exit(1)
