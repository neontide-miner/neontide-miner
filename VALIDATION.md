# NeonTide Miner 0.2.2 — validation record

Date: 2026-12-07. Environment: Linux development workspace, not a Mac.

## Passed here

- **84 backend unit tests**, including 19 new release regressions and the previous 65 cases.
- **Six packaging boundary tests**. Total distinct unittest cases: **90**.
- Actual command-line worker self-test using compiled portable C: **258 independent digest vectors, 5,872 scan cases, 32,768 exhaustively audited candidates and 136 retained winners** for the selected four-lane scanner. Concurrent and invalid-input checks passed.
- Parallel scanner checks across widths 1, 2, 4 and 8, including exact target comparison, lane tails, nonce boundaries and production wrapper handling. All 328 production wrapper cases passed. The C source hashes match the existing exact scanner.
- Python bytecode compilation, shell syntax, Info.plist and workflow structure checks.
- Manual source review of GUI consent, worker selection, Stop/drain, thermal-state subscription and V1-only setup.

The worker self-test also re-ran 37 node/legacy regression cases already counted in the 84; those are not additional distinct tests. Portable C results prove correctness for this build, not Apple Silicon instruction execution or speed.

## Release regressions covered

Known-answer genesis coinbase/header/hash, disjoint stop-time candidate handling, retained older Stratum jobs when clean_jobs=false, full-target archival before stale filtering, priority full-target queue, archive-failure submission fallback, malformed pool messages, compact target boundaries, verified TLS context, private serialized reports, legacy reward-split flag rejection, worker packaging and the free/optional-notarization boundary.

The final three regressions exercise a real local TCP mock pool: one initial Public Pool difficulty suggestion before authorization, server-assigned difficulty taking precedence, unsupported/delayed suggestion responses isolated from share accounting, and other hosts/ports left unchanged. All 25 Stratum tests and the full 84-test backend suite passed after this patch. This local transport check does not establish compatibility with a live public pool.

## Not performed here

- SwiftUI type checking or compilation against a macOS SDK.
- A Mac .app build or GitHub Actions execution.
- Opening a downloaded app on a Mac, including Gatekeeper's first-open flow.
- Frozen app TLS handshake, public-pool authorization or credited user/developer shares.
- Real Mac thermal events, sleep transitions, sustained performance or power measurements.
- A live mainnet block submission or payout.

No compiled Mac application was produced by this Linux run. The supplied source/build kit creates the app only when its build runs successfully on an Apple Silicon Mac or GitHub's macOS runner. The builder verifies the bundled runtime, signatures, architecture, deployment target and certificate store there. Actual results belong in a later build receipt; do not infer them from these source checks.

## Remaining beta limitations

Native Stratum V2 is deferred. Pool difficulty and reward policy are controlled by the pool, and some pools may be unsuitable for CPU workers. Ordinary shares may be dropped during overload; verified full-target hits get a separate priority queue and a local evidence record. A connection or extranonce change can still prevent submission, and a network-target candidate is not chain confirmation. Saved pool evidence includes the header and coinbase, not all transactions needed to reconstruct the complete pool block.

There is no automatic update service, battery-aware pause, persistent share leaderboard or independent pool block-confirmation alert. Thermal protection requests graceful stopping when macOS reports serious/critical pressure; it is not a temperature guarantee. No predictive advantage, ASIC advantage or income claim is established.

This release uses free ad hoc signing. Apple notarization and a paid developer membership are intentionally not required. Read FIRST-OPEN.txt for the supported per-app first-open procedure.
