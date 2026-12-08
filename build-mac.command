#!/bin/bash
set -euo pipefail
neontide_project_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
exec python3 "$neontide_project_dir/build_mac.py" "$@"
