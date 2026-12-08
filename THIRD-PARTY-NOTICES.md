# Dependencies and notices

## Python

The finished helper includes the Python interpreter and the standard-library modules it uses. Python is distributed under the Python Software Foundation license and included component licenses. Preserve the Python license materials from the exact build interpreter in the public package.

Official licensing information: <https://docs.python.org/3/license.html>

## PyInstaller

PyInstaller is the build-time bundler. Its documented licensing exception permits distribution of generated application bundles under an application-selected license, subject to the licenses of the application's dependencies. This package does not modify PyInstaller.

Official licensing information: <https://pyinstaller.org/en/stable/license.html>

## Apple frameworks

The native interface uses macOS system frameworks. Xcode/Command Line Tools and an Apple silicon Mac are used for the application build; they are not redistributed with this source project.

## Bitcoin Core

Bitcoin Core is a separate application installed and operated by the user. It is not bundled in the release archive. The included integration-test script can use a separately installed Core executable to create an isolated disposable regtest chain.

## Project source

Official application releases are free to download and run. This release does not apply an open-source license to the project source. See LICENSE.txt and preserve the exact dependency notices generated during the build.

## Certificate authorities

The compiled helper bundles certifi so verified TLS does not depend on a build-machine certificate path. Its Mozilla CA bundle and package are distributed under their own notices (MPL-2.0). The builder includes the certifi license and unmodified package source. No certificate validation is disabled. Official source: <https://github.com/certifi/python-certifi>.
