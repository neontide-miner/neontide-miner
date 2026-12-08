#!/usr/bin/env python3
"""Package an existing Mac app; notarization is a separate opt-in option.

The default needs no paid Apple account, no credentials and no network access.
Nothing is uploaded to GitHub or a website. Use --notarize only if you have
already chosen to use a paid Developer ID certificate and notarytool profile.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import subprocess
import sys

from build_mac import make_download_archive, write_checksums

ROOT = Path(__file__).resolve().parent


def run(args, *, capture=False):
    result = subprocess.run([str(x) for x in args], check=True, capture_output=capture, text=True)
    return result.stdout if capture else ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=ROOT / 'dist/NeonTide Miner.app')
    parser.add_argument('--notarize', action='store_true',
                        help='optional: submit a Developer ID-signed app to Apple using existing credentials')
    parser.add_argument('--keychain-profile',
                        help='name of credentials already stored by xcrun notarytool store-credentials')
    args = parser.parse_args()
    if platform.system() != 'Darwin':
        parser.error('This release step runs on a Mac.')
    if args.notarize:
        args.keychain_profile = args.keychain_profile or os.environ.get('NOTARY_PROFILE')
    if args.notarize and not args.keychain_profile:
        parser.error('Supply --keychain-profile with an existing notarytool keychain profile; credentials are never requested by this script.')
    if args.keychain_profile and not args.notarize:
        parser.error('Notarization is opt-in. Use --notarize with a keychain profile, or omit the profile for free packaging.')
    app = args.app.expanduser().resolve()
    with (app / 'Contents/Info.plist').open('rb') as handle:
        info = plistlib.load(handle)
    version = info.get('CFBundleShortVersionString')
    if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise RuntimeError('The app version must be three numeric components before it can be packaged.')
    signature = subprocess.run(['codesign', '-d', '--verbose=4', str(app)],
                               capture_output=True, text=True, check=True).stderr
    if args.notarize and ('Authority=Developer ID Application:' not in signature or 'runtime' not in signature):
        raise RuntimeError('Notarization requires a Developer ID Application signature with hardened runtime. Omit --notarize to package the free ad hoc build.')
    run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', app])
    helper = app / 'Contents/Helpers/miner-helper.app/Contents/MacOS/miner-helper'
    run([helper, 'selftest'])
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    if not args.notarize:
        archive = dist / f'NeonTide-Miner-{version}-unnotarized-arm64.zip'
        make_download_archive(app, archive, ROOT / 'FIRST-OPEN.txt')
        write_checksums([archive], dist / 'SHA256SUMS.txt')
        print('Unnotarized download archive: ' + str(archive), flush=True)
        print('No Apple account, upload or notarization was used. Test the app on a Mac before sharing.', flush=True)
        print('Downloaded copies may need Privacy & Security > Open Anyway on first launch.', flush=True)
        return 0
    upload = dist / f'NeonTide-Miner-{version}-notary-upload.zip'
    if upload.exists():
        upload.unlink()
    run(['ditto', '-c', '-k', '--sequesterRsrc', '--keepParent', app, upload])
    print('Submitting this signed build to Apple notarization. This is not App Store submission or website publication.', flush=True)
    result = run(['xcrun', 'notarytool', 'submit', upload, '--keychain-profile', args.keychain_profile,
                  '--wait', '--output-format', 'json'], capture=True)
    receipt = json.loads(result)
    (dist / f'notarization-{version}.json').write_text(json.dumps(receipt, indent=2) + '\n')
    if receipt.get('status') != 'Accepted':
        raise RuntimeError('Apple did not accept this notarization submission. Review the saved submission ID and retrieve its notarytool log; nothing was published.')
    run(['xcrun', 'stapler', 'staple', app])
    run(['xcrun', 'stapler', 'validate', app])
    run(['codesign', '--verify', '--deep', '--strict', '--verbose=2', app])
    run(['spctl', '--assess', '--type', 'execute', '--verbose=2', app])
    archive = dist / f'NeonTide-Miner-{version}-notarized-arm64.zip'
    if archive.exists():
        archive.unlink()
    run(['ditto', '-c', '-k', '--sequesterRsrc', '--keepParent', app, archive])
    write_checksums([archive], dist / 'SHA256SUMS.txt')
    print('Notarized download archive: ' + str(archive), flush=True)
    print('No website upload or public release has been performed.', flush=True)
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print('RELEASE STOPPED: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
