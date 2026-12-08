# NeonTide Miner

**Try Bitcoin mining on the Apple Silicon Mac you already own.**

[**Download NeonTide Miner 0.2.2 beta for Apple Silicon**](https://github.com/neontide-miner/neontide-miner/releases/download/v0.2.2-beta.1/NeonTide-Miner-0.2.2-unnotarized-arm64.zip) · [Release notes and checksums](https://github.com/neontide-miner/neontide-miner/releases/tag/v0.2.2-beta.1)

Free experimental Bitcoin CPU miner for macOS 13 or later. Version **0.2.2 beta** uses **Stratum V1** or your own local Bitcoin Core node. Stratum V2 is planned for a later release. Mining starts only after you press Start and confirm.

## Download and open

The download above contains **NeonTide Miner.app** and a short first-open guide. Choose the versioned app ZIP from the release assets; GitHub's automatic source archives are for building the project.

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

Developer work earns its own rewards; there is no additional deduction from your block reward or pool payment. Enter your own receiving address for your work. Checks, benchmarks and self-tests do not mine for the developer. Actual developer allocation can be below 1%. See [PRIVACY.md](PRIVACY.md) for details.

## Build once on an Apple Silicon Mac

Maintainers can rebuild with native arm64 Python 3.10–3.14 and Apple's free Command Line Tools. From the extracted source directory:

```bash
bash build-mac.command
```

The launcher selects a supported Python. The builder runs correctness checks and writes the app, release ZIP, checksum and receipt into `dist`. Full setup and release steps are in [QUICKSTART-MAINTAINER.md](QUICKSTART-MAINTAINER.md) and [RELEASE.md](RELEASE.md). No paid Apple developer account is required.

## Status and help

The compiled beta was published on **December 7, 2026**. The maintainer reports that it opens and has started mining on an M4 Mac mini. The release archive was checked against its SHA-256 checksum. Testing on other Macs, macOS 13, the downloaded app's first-open flow, and credited user/developer pool shares remains pending. See [VALIDATION.md](VALIDATION.md) for the evidence and limits.

Open an [issue](https://github.com/neontide-miner/neontide-miner/issues) with your Mac model, macOS version and a redacted error log. Never post a seed phrase, private key, RPC cookie or pool password.

Project: [GitHub](https://github.com/neontide-miner/neontide-miner) · [X: @NeonTideMiner](https://x.com/NeonTideMiner) · [Reddit: u/NeonTideMiner](https://www.reddit.com/user/NeonTideMiner/).

The application is offered free to download and run. This release does not grant an open-source license to the project source. Third-party components retain their own licenses; see [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
