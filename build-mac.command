#!/bin/bash
# Maintainer build launcher. End users need only the finished .app.
set -euo pipefail
neontide_project_dir="$(cd -- "$(dirname -- "$0")" && pwd)"

if [[ "$(uname -s)" != "Darwin" ]]; then
    printf '%s\n' 'BUILD STOPPED: Build this project on an Apple Silicon Mac.' >&2
    exit 1
fi

neontide_python_probe='import platform, sys
ok = (platform.system() == "Darwin" and platform.machine().lower() == "arm64"
      and (3, 10) <= sys.version_info[:2] <= (3, 14)
      and sys.version_info[:3] != (3, 10, 0))
raise SystemExit(0 if ok else 1)'

neontide_try_python() {
    local candidate="$1"
    shift
    [[ -x "$candidate" ]] || return 1
    if "$candidate" -I -c "$neontide_python_probe" >/dev/null 2>&1; then
        printf 'Using build Python: %s\n' "$candidate"
        exec "$candidate" "$neontide_project_dir/build_mac.py" "$@"
    fi
    return 1
}

neontide_is_homebrew() {
    local candidate="$1" target=""
    case "$candidate" in
        /opt/homebrew/*|/usr/local/Cellar/*|/usr/local/opt/*|/usr/local/Homebrew/*) return 0 ;;
    esac
    if [[ -L "$candidate" ]]; then
        target="$(readlink "$candidate" 2>/dev/null || true)"
        case "$target" in
            *Cellar/*|*Homebrew/*|/opt/homebrew/*) return 0 ;;
        esac
    fi
    return 1
}

neontide_python_help() {
    printf '%s\n' \
        'No supported native arm64 build Python was found.' \
        'Install the free Python 3.14 macOS universal2 installer from python.org:' \
        '  open https://www.python.org/downloads/macos/' \
        'Then rerun this command (no Apple developer account is needed):' >&2
    printf '  bash %q' "$neontide_project_dir/build-mac.command" >&2
    local argument
    for argument in "$@"; do printf ' %q' "$argument" >&2; done
    printf '\n' >&2
}

# An explicit override is honored, including paths with spaces. Never silently
# replace an invalid override with a different interpreter.
if [[ -n "${NEONTIDE_BUILD_PYTHON:-}" ]]; then
    neontide_try_python "$NEONTIDE_BUILD_PYTHON" "$@" || true
    printf 'BUILD STOPPED: NEONTIDE_BUILD_PYTHON is not a supported native arm64 Python: %s\n' "$NEONTIDE_BUILD_PYTHON" >&2
    neontide_python_help "$@"
    exit 1
fi

# Official python.org builds are preferred for their older-macOS support.
for neontide_version in 3.14 3.13 3.12 3.11 3.10; do
    for neontide_name in "python$neontide_version" python3; do
        neontide_try_python "/Library/Frameworks/Python.framework/Versions/$neontide_version/bin/$neontide_name" "$@" || true
    done
done

# Try versioned interpreters before the generic python3 (often Apple's 3.9).
# Homebrew candidates are deferred; their bundled libraries can require a newer
# macOS. The builder still checks every actual Mach-O deployment target.
for neontide_phase in ordinary homebrew; do
    for neontide_name in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
        neontide_candidate="$(command -v "$neontide_name" 2>/dev/null || true)"
        [[ -n "$neontide_candidate" ]] || continue
        if neontide_is_homebrew "$neontide_candidate"; then
            [[ "$neontide_phase" == homebrew ]] || continue
        else
            [[ "$neontide_phase" == ordinary ]] || continue
        fi
        neontide_try_python "$neontide_candidate" "$@" || true
    done
done

# Native Homebrew may be installed without its bin directory on PATH.
for neontide_version in 3.14 3.13 3.12 3.11 3.10; do
    neontide_try_python "/opt/homebrew/bin/python$neontide_version" "$@" || true
    neontide_try_python "/opt/homebrew/opt/python@$neontide_version/bin/python$neontide_version" "$@" || true
done
neontide_try_python /opt/homebrew/bin/python3 "$@" || true

neontide_python_help "$@"
exit 1
