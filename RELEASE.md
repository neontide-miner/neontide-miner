# Free GitHub release — NeonTide Miner 0.2.2 beta

The selected distribution route is GitHub Releases with an ad hoc-signed, unnotarized Apple Silicon app. There is **no paid Apple developer account, no certificate purchase and no mandatory notarization**. Stratum V1 ships in this version; V2 is deferred.

Repository: https://github.com/neontide-miner/neontide-miner

## 1. Build the compiled app

### On the maintainer's M4

Use native arm64 Python 3.10–3.14 and the free Apple Command Line Tools. This is a one-time build requirement for the maintainer, not the end user. From the extracted source directory:

```bash
bash build-mac.command
```

Or open `Build-NeonTide.command`; it builds and opens `dist` on success. If the system has no Command Line Tools, run `xcode-select --install` once and complete Apple's installer. A paid Apple account is not needed. The build prints a clear error if its Python or platform requirements are missing.

Outputs on a successful build:

- `dist/NeonTide Miner.app`
- `dist/NeonTide-Miner-0.2.2-unnotarized-arm64.zip`
- `dist/SHA256SUMS.txt`
- `dist/build-receipt.json`

The ZIP includes the app and `FIRST-OPEN.txt`. Keep its internal folder layout intact. Do not distribute an extracted helper by itself. The source ZIP is a different artifact and must not be labeled as the app download.

### On GitHub's public macOS runner

Upload the source tree to the public repository with `app`, `backend`, root scripts/docs and `.github/workflows/mac-preview.yml` at the repository root. Do not upload the source ZIP as a replacement for the source tree. Include the hidden `.github` folder.

Open **Actions > Build Mac app (free, unnotarized) > Run workflow** on the default branch. After a successful run, download the `NeonTide-Miner-arm64-UNNOTARIZED` artifact. It contains the compiled release ZIP, checksum and build receipt. Extract that outer Actions artifact once; keep the inner app ZIP unchanged for Releases.

The workflow is manually triggered, read-only for repository contents, and guarded to run only on a public repository. It performs build and short offline correctness checks. It does not connect to a pool or mine live Bitcoin on GitHub. GitHub currently documents free standard runners for public repositories and arm64 for `macos-26`: https://docs.github.com/en/actions/reference/runners/github-hosted-runners. The app still targets macOS 13; every bundled Mach-O dependency is checked against that minimum. A newer build host does not change that deployment target.

This source package does not claim that the workflow has already run. Inspect the actual successful build log and receipt before publishing an app.

## 2. Run the built app on a real Mac

Open the app, enter your own pool identity, choose Balanced and the ten-minute run, and start after reviewing the contribution. Check that the helper starts, TLS connects, jobs arrive, hashes increase and Stop exits. An accepted share may take longer than ten minutes because the pool controls share difficulty. Record accepted shares separately from simply receiving work. Test the contribution OFF setting, then ON if you wish, and ensure labels distinguish user and developer work.

Download the exact ZIP intended for release through a browser and open that copy on a supported Mac. This checks the first-open experience and bundled helper without relying on build-machine paths or an external Python install. Test the minimum supported macOS release before claiming broad compatibility. Keep the release marked **pre-release** while platform/pool testing is limited.

The supported first-open instructions are in `FIRST-OPEN.txt`: attempt to open the app, then **System Settings > Privacy & Security > Open Anyway**, and confirm **Open**. A damaged-app or malware warning requires investigation; do not tell users to disable Gatekeeper. Apple guide: https://support.apple.com/en-us/102445

## 3. Publish the GitHub beta

Create a release from the exact tested source commit with tag **v0.2.2-beta.1**, title **NeonTide Miner 0.2.2 beta — Apple Silicon** and **Set as a pre-release** selected.

Use `RELEASE-NOTES.md` as the body and attach:

1. `NeonTide-Miner-0.2.2-unnotarized-arm64.zip`
2. `SHA256SUMS.txt`
3. `FIRST-OPEN.txt`

The distribution is free to download and run. Keep the dependency licenses in the app. The source is not under an open-source license in this release; do not label it MIT, GPL or open source. Do not include credentials, RPC cookies, account passwords, signing material, personal node paths or historical personal mining logs in the public repository.

No build script publishes, buys a developer account, or posts to social media automatically. `public-release.sh` can repackage an existing app for free; its optional `--notarize` path is not part of this release process.

## 4. Announce the available beta

Use the copy in `LAUNCH-KIT.md` after the actual compiled release is available. Link to GitHub Releases, not a source archive. X and Reddit accounts supplied by the owner: `NeonTideMiner` on both. No new website or hosting purchase is necessary.
