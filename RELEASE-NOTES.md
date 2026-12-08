# NeonTide Miner 0.2.2 beta — Stratum V1

Try Bitcoin mining on the Apple Silicon Mac you already own.

Published **December 7, 2026** as [v0.2.2-beta.1](https://github.com/neontide-miner/neontide-miner/releases/tag/v0.2.2-beta.1), a pre-release from source commit `6c83f8a9b22707d78956728edd1bd7e0f867cc2a`.

## Download

[**Download NeonTide Miner 0.2.2 beta for Apple Silicon**](https://github.com/neontide-miner/neontide-miner/releases/download/v0.2.2-beta.1/NeonTide-Miner-0.2.2-unnotarized-arm64.zip). Unzip, move the app to Applications, then open. This compiled ZIP bundles the runtime; no Terminal or Python installation is needed. It targets Apple Silicon Macs running macOS 13 or later. Intel Macs are not supported by this build.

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

## Release evidence

The maintainer supplied the completed Mac build and reports that the app opens and has started mining on an M4 Mac mini. The build receipt records a passed bundled-helper self-test. Independent archive checks verified the ZIP checksum and CRCs, its internal links, and 55 arm64 Mach-O files with minimum deployment targets no newer than macOS 13. Offline checks also verified 1,533 signed code pages against their embedded hashes; this was not an independent run of Apple's `codesign` or Gatekeeper. The public GitHub download was retrieved after publication and matched the original ZIP byte for byte.

The released ZIP's SHA-256 is:

```text
c40d6bb9381b87a9d6bf94f05b59211fdc824d1503ca2a5ad4889fce72a7eaac
```

The assets include `SHA256SUMS.txt`, `FIRST-OPEN.txt` and `build-receipt.json`. The public receipt uses filenames for its app/archive locations. The signed application ZIP is unchanged.

## Beta limitations

Pool difficulty and payout rules apply; an accepted share or a full-target candidate is not proof of a confirmed block. CPU mining is unlikely to earn meaningful rewards and uses electricity. No predictive advantage or guaranteed earnings are claimed. Native V2, automatic updates and battery-aware pause are not included.

This remains a pre-release. The maintainer's reported mining start has not yet been accompanied by a reviewed session log or accepted-share evidence. Credited user/developer pool shares, the first-open experience after a browser download, macOS 13 and other Mac models remain unverified. Build success and a mining start do not establish a payout. See the current `VALIDATION.md` for the complete evidence; documentation bundled inside the signed app reflects the earlier build preparation stage.

Report issues: https://github.com/neontide-miner/neontide-miner/issues
X: https://x.com/NeonTideMiner
Reddit: https://www.reddit.com/user/NeonTideMiner/
