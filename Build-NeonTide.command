#!/bin/bash
# Owner's build shortcut. End users open the finished .app, not this file.
set -euo pipefail
neontide_project_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
bash "$neontide_project_dir/build-mac.command" "$@"
open "$neontide_project_dir/dist"
