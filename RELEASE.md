# Free GitHub release — NeonTide Miner 0.2.2 beta

The selected distribution route is GitHub Releases with an ad hoc-signed, unnotarized Apple Silicon app. There is **no paid Apple developer account, no certificate purchase and no mandatory notarization**. Stratum V1 ships in this version; V2 is deferred.

Repository: https://github.com/neontide-miner/neontide-miner

## Published beta — December 7, 2026

- [Release: v0.2.2-beta.1](https://github.com/neontide-miner/neontide-miner/releases/tag/v0.2.2-beta.1), marked **Pre-release**.
- [Compiled Apple Silicon app ZIP](https://github.com/neontide-miner/neontide-miner/releases/download/v0.2.2-beta.1/NeonTide-Miner-0.2.2-unnotarized-arm64.zip).
- Release source target: `6c83f8a9b22707d78956728edd1bd7e0f867cc2a`.
- Assets: the versioned app ZIP, `SHA256SUMS.txt`, `FIRST-OPEN.txt` and `build-receipt.json`.
- ZIP SHA-256: `c40d6bb9381b87a9d6bf94f05b59211fdc824d1503ca2a5ad4889fce72a7eaac`.

The public download was retrieved and verified to match the maintainer's original ZIP byte for byte. The app was built on the maintainer's Mac; it was not produced by GitHub Actions. The maintainer reports that the app opened and mining started. Credited shares, the browser-download first-open experience and broader Mac compatibility remain pending. See [VALIDATION.md](VALIDATION.md) for the receipt, archive checks and their limits.

The instructions below describe the build, test and publication workflow for maintainers. End users can use the compiled download above.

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

The earlier GitHub Actions attempt failed before compilation because a hosted runner could not be allocated; it produced no app. The published beta was subsequently built on the maintainer's Mac. For a future Actions build, inspect the actual successful build log and receipt before using its artifact.

## 2. Run the built app on a real Mac

For the published beta, the maintainer has reported opening the app and starting mining on the M4 Mac mini. A reviewed session log with credited user/developer shares and a clean Stop result is still needed; keep those separate from the reported mining start.

Open the app, enter your own pool identity, choose Balanced and the ten-minute run, and start after reviewing the contribution. Check that the helper starts, TLS connects, jobs arrive, hashes increase and Stop exits. An accepted share may take longer than ten minutes because the pool controls share difficulty. Record accepted shares separately from simply receiving work. Test the contribution OFF setting, then ON if you wish, and ensure labels distinguish user and developer work.

Download the exact ZIP intended for release through a browser and open that copy on a supported Mac. This checks the first-open experience and bundled helper without relying on build-machine paths or an external Python install. Test the minimum supported macOS release before claiming broad compatibility. Keep the release marked **pre-release** while platform/pool testing is limited.

The supported first-open instructions are in `FIRST-OPEN.txt`: attempt to open the app, then **System Settings > Privacy & Security > Open Anyway**, and confirm **Open**. A damaged-app or malware warning requires investigation; do not tell users to disable Gatekeeper. Apple guide: https://support.apple.com/en-us/102445

## 3. Preserve the beta and publish future updates

The existing release uses tag **v0.2.2-beta.1**, title **NeonTide Miner 0.2.2 beta — Apple Silicon**, and **Pre-release**. Preserve its tag target and verified ZIP. A later application build should receive a new version/tag and its own checksum rather than silently replacing this artifact.

For each update, create a release from the matching source commit, adapt `RELEASE-NOTES.md` with the actual evidence, and attach the corresponding:

1. `NeonTide-Miner-0.2.2-unnotarized-arm64.zip`
2. `SHA256SUMS.txt`
3. `FIRST-OPEN.txt`
4. `build-receipt.json`

Use the new version in filenames for future builds. The published 0.2.2 receipt retains the build metadata while reducing local app/archive paths to filenames. Any documentation corrections after a build belong in the release notes/current source documentation; modifying files inside a signed app changes the artifact and can invalidate its signatures.

The distribution is free to download and run. Keep the dependency licenses in the app. The source is not under an open-source license in this release; do not label it MIT, GPL or open source. Do not include credentials, RPC cookies, account passwords, signing material, personal node paths or historical personal mining logs in the public repository.

No build script publishes, buys a developer account, or posts to social media automatically. `public-release.sh` can repackage an existing app for free; its optional `--notarize` path is not part of this release process.

## 4. Announce the available beta

The compiled beta is now available. Use the copy in `LAUNCH-KIT.md` as a starting point and link to the published release or versioned app download. Keep the experimental status, optional developer work and unnotarized first-open step clear. X and Reddit accounts supplied by the owner: `NeonTideMiner` on both. No new website or hosting purchase is necessary. Publishing a GitHub release does not itself post an announcement to either account.
