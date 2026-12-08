# NeonTide Miner 0.2.2 beta — Stratum V1

Try Bitcoin mining on the Apple Silicon Mac you already own.

## Download

Choose `NeonTide-Miner-0.2.2-unnotarized-arm64.zip` from this release's assets. Unzip, move the app to Applications, then open. This compiled ZIP bundles the runtime; no Terminal or Python installation is needed. Requires an Apple Silicon Mac and macOS 13 or later. Intel Macs are not supported by this build.

This free build is **ad hoc signed and not notarized by Apple**. After a blocked first opening, macOS may require **System Settings > Privacy & Security > Open Anyway**. See `FIRST-OPEN.txt` and [Apple's guide](https://support.apple.com/en-us/102445). Do not bypass damaged-app or malware warnings.

## Included

- Stratum V1 TCP/TLS pools and direct local Bitcoin Core mining.
- Public Pool Solo/PPLNS presets, Braiins advanced preset, custom pool settings.
- CPU worker selection; Light, Balanced and Maximum presets.
- Session hashrate, accepted/rejected shares, best share difficulty and local reports.
- Default ten-minute run, explicit Start/Stop, thermal-pressure stop request.
- Optional developer work up to 1%, ON by default and disclosed before mining. You can disable it. Developer rewards use separate jobs; no additional block-reward deduction.

## Fixes in this version

- V1-only setup; V2 is deferred to a later update.
- Pool-mode accepted shares on the main screen.
- Clearer connection validation, connection check and stop messages.
- Free ad hoc build and GitHub build workflow; no paid Apple account required.
- Bundled certificate authorities for TLS and release checksum output.
- Corrected Python helper bundle layout and newer SwiftUI command-line build compatibility.
- Corrected build-test path comparisons for macOS temporary-directory aliases.
- Improved Stratum job/share handling and saved full-target candidate evidence.
- Requests a CPU-friendly starting share difficulty from Public Pool and logs the actual pool assignment. Pool policy still controls the accepted difficulty.

## Beta limitations

Pool difficulty and payout rules apply; an accepted share or a full-target candidate is not proof of a confirmed block. CPU mining is unlikely to earn meaningful rewards and uses electricity. No predictive advantage or guaranteed earnings are claimed. Native V2, automatic updates and battery-aware pause are not included.

For exact testing evidence, see `VALIDATION.md` in the matching source commit. Keep this release marked pre-release until its Mac installation and real-pool smoke test are recorded. Build success alone is not evidence of credited pool rewards.

Report issues: https://github.com/neontide-miner/neontide-miner/issues
X: https://x.com/NeonTideMiner
Reddit: https://www.reddit.com/user/NeonTideMiner/
