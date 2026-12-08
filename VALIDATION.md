# NeonTide Miner 0.2.2 — validation record

Date: 2026-12-07. Environment: Linux development workspace, not a Mac.

## Passed here

- **84 backend unit tests**, including 19 new release regressions and the previous 65 cases.
- **Nine packaging boundary tests** and **seven build-launcher selection tests**. Total distinct unittest cases: **100**.
- Actual command-line worker self-test using compiled portable C: **258 independent digest vectors, 5,872 scan cases, 32,768 exhaustively audited candidates and 136 retained winners** for the selected four-lane scanner. Concurrent and invalid-input checks passed.
- Parallel scanner checks across widths 1, 2, 4 and 8, including exact target comparison, lane tails, nonce boundaries and production wrapper handling. All 328 production wrapper cases passed. The C source hashes match the existing exact scanner.
- Python bytecode compilation, shell syntax, Info.plist and workflow structure checks.
- Manual source review of GUI consent, worker selection, Stop/drain, thermal-state subscription and V1-only setup.

The worker self-test also re-ran 37 node/legacy regression cases already counted in the 84; those are not additional distinct tests. Portable C results prove correctness for this build, not Apple Silicon instruction execution or speed.

## Release regressions covered

Known-answer genesis coinbase/header/hash, disjoint stop-time candidate handling, retained older Stratum jobs when clean_jobs=false, full-target archival before stale filtering, priority full-target queue, archive-failure submission fallback, malformed pool messages, compact target boundaries, verified TLS context, private serialized reports, legacy reward-split flag rejection, worker packaging and the free/optional-notarization boundary.

The final three regressions exercise a real local TCP mock pool: one initial Public Pool difficulty suggestion before authorization, server-assigned difficulty taking precedence, unsupported/delayed suggestion responses isolated from share accounting, and other hosts/ports left unchanged. All 25 Stratum tests and the full 84-test backend suite passed after this patch. This local transport check does not establish compatibility with a live public pool.

The seven launcher tests cover selection of native supported Python, rejection of old/new unsupported versions and Intel interpreters, python.org priority, Homebrew fallback, explicit override, argument/path quoting, and an actionable missing-Python message. They use isolated mock interpreter installations without changing the host's Python installations.

The nine packaging tests include a failed-signature gate that prevents helper execution and release artifacts, the canonical nested helper executable path, and real filesystem checks for the native manifest's Resources/Frameworks cross-link and final-library checksum. The successful and failed-signature release fixtures now use actual symlinked project directories, so their expected paths exercise the same canonicalization as macOS temporary folders. Both original failures were reproduced with a symlink before the fix; all 16 launcher and packaging tests passed together afterward. Output from the mocked successful packaging call is captured so it cannot be mistaken for a built archive. The signing gate uses a mock; these tests do not emulate Apple's signing implementation.

## GitHub build attempt

The macOS build for commit `486fe4d241bd66b88bb57f1acd616e2f108416e4` was requested, but GitHub could not allocate a hosted arm64 runner. The job failed before compilation with an internal server error and a runner-capacity notice. No application artifact was produced by that attempt: https://github.com/neontide-miner/neontide-miner/actions/runs/47954677051.

## Maintainer Mac build report

The maintainer supplied a build log on 2026-12-07 from an Apple Silicon Mac reporting macOS 27.2.1, Python 3.14.10 and PyInstaller 6.22.3. The six packaging tests and all 84 backend unit tests shown in that log passed. The ARM SHA2 native helper compiled, was bundled with Python, loaded 113 TLS trust anchors, and passed its native and parallel scanner self-tests. The native self-test reported 258 digest vectors, 5,872 scan cases, 32,768 audited candidates and 136 retained winners; all 328 parallel production-wrapper cases passed. These are results from the supplied log, not an independently repeated Mac run here.

That build stopped during SwiftUI compilation because the command-line toolchain could not load `SwiftUIMacros.StateMacro` for three `@State` interface flags. The missing `$advanced`, `$showLogs` and `$followLog` errors followed from that failure. The source now keeps those flags as writable `@Published` properties in the existing `MinerController`, with bindings through `$model`. Defaults and single-window behavior are preserved.

A second maintainer log confirms that the revised Swift interface compiled and the bundle's architecture/deployment-target inspections completed. That attempt stopped during signing: the old `Contents/Helpers/miner-helper/_internal/python3.14` layout was interpreted as a malformed nested bundle. No finished application or distribution ZIP was produced by either reported attempt.

The next maintainer attempt stopped earlier in the offline test gate: two assertions expected `/var/...` while the release command correctly resolved the same temporary directory to `/private/var/...`. The test expectations now resolve the app path, and both affected fixtures deliberately use real symlinks on every test host. This fixes the test mismatch without changing the release command or its signing checks. The corrected bundle layout has not yet completed a Mac build.

The current builder uses PyInstaller's console `BUNDLE` target to produce a proper `miner-helper.app`, then embeds it directly in `Contents/Helpers`. PyInstaller places code and data in the appropriate MacOS, Frameworks and Resources locations. A pre-collected manifest receives the hash of the final processed native library; re-signing only the helper bundle seals that resource while preserving the native library's bytes. Both helper and outer app retain strict deep signature verification and frozen self-tests. Source review and offline packaging tests passed; successful signing and opening of this revised layout still require a Mac rebuild.

Layout references: [Apple's bundle-placement guidance](https://developer.apple.com/documentation/bundleresources/placing-content-in-a-bundle) and [PyInstaller's bundle specification](https://pyinstaller.org/en/stable/spec-files.html#spec-file-options-for-a-macos-bundle).

## Not performed here

- SwiftUI type checking or compilation against a macOS SDK.
- A completed Mac .app build or successful GitHub Actions compilation.
- Opening a downloaded app on a Mac, including Gatekeeper's first-open flow.
- Frozen app TLS handshake, public-pool authorization or credited user/developer shares.
- Real Mac thermal events, sleep transitions, sustained performance or power measurements.
- A live mainnet block submission or payout.

No compiled Mac application was produced by this Linux run. The supplied source/build kit creates the app only when its build runs successfully on an Apple Silicon Mac or GitHub's macOS runner. The builder verifies the bundled runtime, signatures, architecture, deployment target and certificate store there. Actual results belong in a later build receipt; do not infer them from these source checks.

## Remaining beta limitations

Native Stratum V2 is deferred. Pool difficulty and reward policy are controlled by the pool, and some pools may be unsuitable for CPU workers. Ordinary shares may be dropped during overload; verified full-target hits get a separate priority queue and a local evidence record. A connection or extranonce change can still prevent submission, and a network-target candidate is not chain confirmation. Saved pool evidence includes the header and coinbase, not all transactions needed to reconstruct the complete pool block.

There is no automatic update service, battery-aware pause, persistent share leaderboard or independent pool block-confirmation alert. Thermal protection requests graceful stopping when macOS reports serious/critical pressure; it is not a temperature guarantee. No predictive advantage, ASIC advantage or income claim is established.

This release uses free ad hoc signing. Apple notarization and a paid developer membership are intentionally not required. Read FIRST-OPEN.txt for the supported per-app first-open procedure.
