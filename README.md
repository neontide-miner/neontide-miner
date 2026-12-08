# NeonTide Miner

**Try Bitcoin mining on the Apple Silicon Mac you already own.**

Free experimental Bitcoin CPU miner for macOS 13 or later. Version **0.2.2 beta** uses **Stratum V1** or your own local Bitcoin Core node. Stratum V2 is planned for a later release. Mining starts only after you press Start and confirm.

## Download and open

Use the **compiled app ZIP** under [GitHub Releases](https://github.com/neontide-miner/neontide-miner/releases): `NeonTide-Miner-0.2.2-unnotarized-arm64.zip`. This source package does not contain a compiled Mac application; that ZIP appears only after the macOS build succeeds and it is uploaded.

1. Unzip the compiled app ZIP and move **NeonTide Miner.app** to Applications.
2. Open it. Because this free distribution is ad hoc signed and not notarized by Apple, macOS may block the first opening. After attempting to open the app, use **System Settings > Privacy & Security > Open Anyway**, then confirm **Open** for the app you downloaded from this repository.
3. Choose a pool, enter your own public receiving address or the pool's worker username, and choose CPU workers.
4. Review the developer contribution setting. Press **Start mining**, then confirm. The first run defaults to ten minutes.

A compiled app bundles Python, its required certificate bundle, and the native hashing engine. End users do not need Terminal, Homebrew, Xcode, Python, or a paid Apple developer account. Managed Macs may restrict unnotarized apps. A damaged-app or malware warning is a different problem: stop and report it instead of disabling system protection.

[Apple's first-open instructions](https://support.apple.com/en-us/102445) explain the per-app exception. See [FIRST-OPEN.txt](FIRST-OPEN.txt) for the short guide.

## What is included

- Native Apple Silicon SHA-256d hashing with one or four nonce lanes.
- Selectable CPU workers, plus Light, Balanced and Maximum presets. macOS schedules the workers; this does not pin physical cores.
- Public Pool Solo and PPLNS presets, Braiins advanced preset and custom Stratum V1 TCP/TLS endpoints. CPU compatibility, share difficulty and payouts depend on the pool.
- Requests starting share difficulty 1 on the known Public Pool V1 endpoints. The pool chooses the actual difficulty; its assigned value appears in the activity log.
- Direct mining through a synchronized Bitcoin Core node on localhost.
- Session hashrate, hashes checked, user pool accepted/rejected shares and best share difficulty; node mode shows the work height.
- Start/Stop controls, local reports, independent hash verification, full-target candidate records and graceful shutdown.
- A request to stop when macOS reports serious or critical thermal pressure; no automatic restart. This is not a temperature guarantee or a battery safeguard.

**There is no demonstrated predictive advantage.** This is real hashing for learning and experimentation. CPU mining consumes electricity and is unlikely to earn meaningful rewards. Neither a share nor an unconfirmed full-target candidate proves that a Bitcoin block was accepted. The app cannot guarantee a block or a payout.

## Optional developer work

**Enabled by default, optional, disclosed before each mining session.** Up to 1% of counted mining work is assigned separately to Public Pool PPLNS for NeonTide development. Turn the setting off to send all mining work to your selected destination.

Developer receiving address: `bc1qfg5pgypg6ndnpzfzkt6ydkvsu44lx2as2aa6nn`.

The developer work has its own jobs and rewards. This is a work allocation, not an extra deduction from your block reward or pool payment. The app never uses this address as your default receiving address. It does not collect catch-up debt while the developer pool has no usable work, and checks, benchmarks and self-tests do not mine for the developer. The cap uses completed user candidates and a conservative upper bound on reserved developer candidates; actual allocation can be below 1%. See [PRIVACY.md](PRIVACY.md).

## Build once on an Apple Silicon Mac

This section is for the maintainer, not the app's end users. Use native arm64 Python 3.10–3.14 and Apple's free Command Line Tools on macOS 13 or later. No Apple developer membership or signing certificate is required.

From the extracted source directory:

```bash
bash build-mac.command
```

The launcher selects a supported native Python automatically, preferring python.org installations. If it cannot find one, install the free Python 3.14 macOS installer from [Python.org](https://www.python.org/downloads/macos/), complete its `Install Certificates.command` step, then rerun the same command. An explicit interpreter can be selected with `NEONTIDE_BUILD_PYTHON=/absolute/path/to/python3.14`. The launcher does not install software or change your system Python settings.

The builder runs offline correctness checks, bundles the runtime, builds the SwiftUI app, applies ad hoc signatures and writes the compiled app ZIP plus `SHA256SUMS.txt` into `dist`. See [RELEASE.md](RELEASE.md) for the GitHub build alternative and publication steps.

## Status and help

The source-level checks and untested Mac/live-pool paths are listed in [VALIDATION.md](VALIDATION.md). Treat 0.2.2 as a beta until the built app has been run on real Macs. Open an [issue](https://github.com/neontide-miner/neontide-miner/issues) with your Mac model, macOS version and a redacted error log. Never post a seed phrase, private key, RPC cookie or pool password.

Project: [GitHub](https://github.com/neontide-miner/neontide-miner) · [X: @NeonTideMiner](https://x.com/NeonTideMiner) · [Reddit: u/NeonTideMiner](https://www.reddit.com/user/NeonTideMiner/).

The application is offered free to download and run. This release does not grant an open-source license to the project source. Third-party components retain their own licenses; see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
