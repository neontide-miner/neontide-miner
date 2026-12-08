# Build the first NeonTide app — no paid Apple account

GitHub repository: https://github.com/neontide-miner/neontide-miner

This download is the **0.2.2 source/build kit**, not a precompiled .app. Build once on your M4 or use the included GitHub workflow. The resulting app bundles its runtime for everyone else.

## On your M4

1. Download `neontide-miner-v022-source.zip` to Downloads and unzip it.
2. Open Terminal and paste:

```bash
cd "$HOME/Downloads/neontide-miner-v022" && bash build-mac.command
```

3. When the build succeeds, paste:

```bash
open "$HOME/Downloads/neontide-miner-v022/dist"
```

Open **NeonTide Miner.app** from that folder. The same folder contains **NeonTide-Miner-0.2.2-unnotarized-arm64.zip** and **SHA256SUMS.txt** for GitHub Releases. The build needs native Python and Apple's free Command Line Tools. If Command Line Tools are missing, use `xcode-select --install` once. No Apple developer membership is needed.

## On GitHub

Upload the extracted source files to the repository root, including `.github/workflows/mac-preview.yml`. Run **Actions > Build Mac app (free, unnotarized) > Run workflow**. After the workflow succeeds, download its artifact and extract the compiled app ZIP inside it. This workflow builds and tests offline; it does not mine on GitHub.

## First release

Run the app on your Mac, confirm pool connection, hashes and Stop, then upload the compiled ZIP, its checksum and FIRST-OPEN.txt to a GitHub **pre-release**. Use RELEASE-NOTES.md as the body. The free build is not notarized; downloaded copies may require **System Settings > Privacy & Security > Open Anyway** once after trying to open it. Do not disable Gatekeeper.

Stratum V1 is this release. V2 can follow. X and Reddit use NeonTideMiner; ready-to-edit posts are in LAUNCH-KIT.md.
