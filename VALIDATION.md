# NeonTide Miner 0.2.2 — validation record

Updated: 2026-12-07. Independent source and artifact checks ran in a Linux workspace. Mac execution evidence came from the maintainer's supplied logs, build receipt and reports.

## Published compiled beta

[NeonTide Miner 0.2.2 beta](https://github.com/neontide-miner/neontide-miner/releases/tag/v0.2.2-beta.1) is published as a **pre-release** with tag `v0.2.2-beta.1`, targeting source commit `6c83f8a9b22707d78956728edd1bd7e0f867cc2a`.

Release file: [`NeonTide-Miner-0.2.2-unnotarized-arm64.zip`](https://github.com/neontide-miner/neontide-miner/releases/download/v0.2.2-beta.1/NeonTide-Miner-0.2.2-unnotarized-arm64.zip), 11,137,871 bytes.

SHA-256:

```text
c40d6bb9381b87a9d6bf94f05b59211fdc824d1503ca2a5ad4889fce72a7eaac
```

The supplied ZIP matches the maintainer's `SHA256SUMS.txt`. After publication, the public GitHub asset was downloaded and verified to be byte-for-byte identical to the supplied ZIP, with the same SHA-256 and passing ZIP CRCs. The release also provides `FIRST-OPEN.txt` and `build-receipt.json`. The public receipt retains the build evidence and reduces the two local app/archive paths to filenames. The signed application ZIP was not modified.

### Independent artifact checks

- All **129 ZIP entries** passed CRC validation.
- The archive's **19 symlinks** were checked for safe internal destinations.
- The **128 application entries** are identical to those in the separately supplied `NeonTide Miner.app.zip`; the versioned release ZIP also includes `FIRST-OPEN.txt`.
- All **55 Mach-O binaries** are arm64. Their encoded minimum macOS versions are 11.0 or 13.0, consistent with the app's macOS 13 deployment target.
- **1,533 signed code pages** matched their embedded CodeDirectory hashes. This is an offline integrity check, not Apple's `codesign` verification, notarization, or a Gatekeeper acceptance test.

### Maintainer evidence for this build

The supplied receipt records version 0.2.2, arm64, a macOS 13 deployment target, Python 3.14.10, PyInstaller 6.22.3 and a passed bundled-helper self-test. It identifies the build as ad hoc signed and unnotarized, with no paid Apple developer account required.

The maintainer separately confirmed that the app opened on the M4 Mac mini, then reported that it was working and mining had started. Those are maintainer reports, not an independently observed GUI session. The receipt's `gui_execution_test` field remains a build-time reminder to perform that test; it is not a machine-recorded pass. A session log or accepted-share report has not yet been supplied for review, so credited user and developer pool shares are not established.

The published artifact completes the build that earlier entries below describe as blocked. Documentation bundled within the signed app records the earlier preparation stage; this current record and the GitHub release notes contain the later results.

## Source checks passed in the Linux workspace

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

## Earlier GitHub build attempt

The macOS build for commit `486fe4d241bd66b88bb57f1acd616e2f108416e4` was requested, but GitHub could not allocate a hosted arm64 runner. The job failed before compilation with an internal server error and a runner-capacity notice. No application artifact was produced by that attempt: https://github.com/neontide-miner/neontide-miner/actions/runs/47954677051.

## Earlier maintainer Mac build attempts

The maintainer supplied a build log on 2026-12-07 from an Apple Silicon Mac reporting macOS 27.2.1, Python 3.14.10 and PyInstaller 6.22.3. The six packaging tests and all 84 backend unit tests shown in that log passed. The ARM SHA2 native helper compiled, was bundled with Python, loaded 113 TLS trust anchors, and passed its native and parallel scanner self-tests. The native self-test reported 258 digest vectors, 5,872 scan cases, 32,768 audited candidates and 136 retained winners; all 328 parallel production-wrapper cases passed. These are results from the supplied log, not an independently repeated Mac run here.

That build stopped during SwiftUI compilation because the command-line toolchain could not load `SwiftUIMacros.StateMacro` for three `@State` interface flags. The missing `$advanced`, `$showLogs` and `$followLog` errors followed from that failure. The source now keeps those flags as writable `@Published` properties in the existing `MinerController`, with bindings through `$model`. Defaults and single-window behavior are preserved.

A second maintainer log confirms that the revised Swift interface compiled and the bundle's architecture/deployment-target inspections completed. That attempt stopped during signing: the old `Contents/Helpers/miner-helper/_internal/python3.14` layout was interpreted as a malformed nested bundle. No finished application or distribution ZIP was produced by either reported attempt.

The next maintainer attempt stopped earlier in the offline test gate: two assertions expected `/var/...` while the release command correctly resolved the same temporary directory to `/private/var/...`. The test expectations now resolve the app path, and both affected fixtures deliberately use real symlinks on every test host. This fixed the test mismatch without changing the release command or its signing checks. The maintainer then supplied the completed build documented above.

The builder uses PyInstaller's console `BUNDLE` target to produce a proper `miner-helper.app`, then embeds it directly in `Contents/Helpers`. PyInstaller places code and data in the appropriate MacOS, Frameworks and Resources locations. A pre-collected manifest receives the hash of the final processed native library; re-signing only the helper bundle seals that resource while preserving the native library's bytes. Both helper and outer app retain strict deep signature verification and frozen self-tests. The supplied final ZIP contains this corrected bundle layout.

Layout references: [Apple's bundle-placement guidance](https://developer.apple.com/documentation/bundleresources/placing-content-in-a-bundle) and [PyInstaller's bundle specification](https://pyinstaller.org/en/stable/spec-files.html#spec-file-options-for-a-macos-bundle).

## Remaining verification limits

- An independent Mac build or independent execution of Apple's signing verification tools. The published app was built by the maintainer; the GitHub Actions attempt failed before compilation.
- Opening the public browser-downloaded ZIP on a Mac, including Gatekeeper's first-open flow and execution without the maintainer's build environment.
- Runtime testing on macOS 13 or other Apple Silicon Mac models. Encoded deployment targets do not prove compatibility on every supported operating system.
- Independent review of the reported live mining session, including TLS negotiation, public-pool authorization, Stop/drain behavior and credited user/developer shares.
- Real Mac thermal events, sleep transitions, sustained performance or power measurements.
- A live mainnet block submission or payout.

The independent Linux checks did not execute the Mac application. The completed artifact, receipt and maintainer's reported launch/mining start provide different evidence from the source tests and archive audit; none proves credited pool rewards.

## Remaining beta limitations

Native Stratum V2 is deferred. Pool difficulty and reward policy are controlled by the pool, and some pools may be unsuitable for CPU workers. Ordinary shares may be dropped during overload; verified full-target hits get a separate priority queue and a local evidence record. A connection or extranonce change can still prevent submission, and a network-target candidate is not chain confirmation. Saved pool evidence includes the header and coinbase, not all transactions needed to reconstruct the complete pool block.

There is no automatic update service, battery-aware pause, persistent share leaderboard or independent pool block-confirmation alert. Thermal protection requests graceful stopping when macOS reports serious/critical pressure; it is not a temperature guarantee. No predictive advantage, ASIC advantage or income claim is established.

This release uses free ad hoc signing. Apple notarization and a paid developer membership are intentionally not required. Read FIRST-OPEN.txt for the supported per-app first-open procedure.
