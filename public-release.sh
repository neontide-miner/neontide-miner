#!/bin/bash
# Package the existing app for download without a paid developer account.
# Apple notarization happens only with an explicit --notarize option and an
# existing notarytool keychain profile. This script never publishes a release.
set -euo pipefail
neontide_project_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
exec python3 "$neontide_project_dir/public_release.py" "$@"
