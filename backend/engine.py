"""Checked native Bitcoin PoW engine. No RPC, wallet, or network operations."""
import ctypes as C
import hashlib
import hmac
import json
import pathlib
import platform
import sys

ROOT = pathlib.Path(__file__).resolve().parent
LIBRARY = ROOT / ('node_native.dylib' if sys.platform == 'darwin' else 'node_native.so')
MAX_TARGET = (1 << 256) - 1
DEFAULT_CHUNK = 262144


def verify_bundled_library(library=None, manifest=None):
    """Check the post-packaging native bytes before ctypes loads them.

    Packaging writes the manifest after PyInstaller's Mach-O rewriting and
    nested-code signing, then signs the outer app. Source build-info hashes are
    intentionally not used here because packaging may change the dylib bytes.
    """
    library = LIBRARY if library is None else pathlib.Path(library)
    manifest = ROOT / 'native-manifest.json' if manifest is None else pathlib.Path(manifest)
    try:
        info = json.loads(manifest.read_text())
        expected = info['sha256']
        valid = (info.get('schema') == 1 and info.get('library') == library.name
                 and info.get('platform') == platform.system()
                 and info.get('machine') == platform.machine().lower()
                 and isinstance(expected, str) and len(expected) == 64
                 and all(c in '0123456789abcdef' for c in expected))
        if not valid or not hmac.compare_digest(hashlib.sha256(library.read_bytes()).hexdigest(), expected):
            raise ValueError('manifest or library mismatch')
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise RuntimeError('Bundled hashing engine verification failed. Reinstall the complete application.') from None
    return library


def ensure_built():
    """Use verified bundled code, or build locally during source development."""
    if getattr(sys, 'frozen', False):
        return verify_bundled_library()
    from build_native import ensure_built as build
    return build()


def _check_range(prefix, start, count):
    if not (isinstance(prefix, bytes) and len(prefix) == 76 and
            isinstance(start, int) and isinstance(count, int) and
            0 <= start < 2**32 and 0 < count < 2**32 and start + count <= 2**32):
        raise ValueError('Expected a 76-byte prefix and a nonempty uint32 nonce range')


class NativeEngine:
    def __init__(self, lanes=4):
        if type(lanes) is not int or lanes not in (1, 2, 4, 8):
            raise ValueError('lanes must be 1, 2, 4 or 8')
        if getattr(sys, 'frozen', False):
            verify_bundled_library()
        if not LIBRARY.exists():
            raise RuntimeError('Native engine is not built; call ensure_built() or run sh build.sh')
        self.lanes = lanes
        self.lib = C.CDLL(str(LIBRARY))
        self.lib.node_backend.argtypes = []
        self.lib.node_backend.restype = C.c_char_p
        original_backend = self.lib.node_backend().decode('ascii')
        self.hardware_sha2 = original_backend.startswith('ARM SHA2')
        self.backend = original_backend + ' | {}-lane exact scanning'.format(lanes)
        self.lib.node_digest.argtypes = [C.c_char_p, C.c_uint32, C.c_void_p]
        self.lib.node_digest.restype = None
        self.lib.node_scan.argtypes = [C.c_char_p, C.c_uint32, C.c_uint32,
                                      C.c_char_p, C.c_int, C.POINTER(C.c_uint32),
                                      C.c_void_p, C.POINTER(C.c_uint64),
                                      C.POINTER(C.c_uint64)]
        self.lib.node_scan.restype = C.c_int
        self.lib.parallel_scan.argtypes = list(self.lib.node_scan.argtypes)
        self.lib.parallel_scan.restype = C.c_int

    def digest(self, prefix, nonce):
        _check_range(prefix, nonce, 1)
        out = C.create_string_buffer(32)
        self.lib.node_digest(prefix, nonce, out)
        return out.raw

    def scan(self, prefix, start, count, target, exact=True):
        """Return (scanned, hit nonce or None, hit digest or None, skipped).

        skipped counts exact high-word early rejections, not discarded winners.
        Full Python hashlib verification of any hit belongs before submission.
        """
        _check_range(prefix, start, count)
        if not isinstance(target, int) or not 0 <= target <= MAX_TARGET:
            raise ValueError('Target must be an unsigned 256-bit integer')
        if exact not in (False, True):
            raise ValueError('exact must be boolean')
        nonce = C.c_uint32()
        out = C.create_string_buffer(32)
        scanned, skipped = C.c_uint64(), C.c_uint64()
        scan = self.lib.parallel_scan if exact else self.lib.node_scan
        mode = self.lanes if exact else 0
        status = scan(prefix, start, count, target.to_bytes(32, 'little'),
                      mode, C.byref(nonce), out, C.byref(scanned), C.byref(skipped))
        done, rejected = scanned.value, skipped.value
        if status not in (0, 1) or not 1 <= done <= count or not 0 <= rejected <= done:
            raise RuntimeError('Native engine returned invalid scan metadata')
        if not exact and rejected:
            raise RuntimeError('Full engine reported an early rejection')
        if status == 0:
            if done != count:
                raise RuntimeError('Exhausted scan did not cover the full range')
            return done, None, None, rejected
        value = out.raw
        if nonce.value != start + done - 1 or int.from_bytes(value, 'little') > target or rejected >= done:
            raise RuntimeError('Native engine returned an invalid winner')
        return done, nonce.value, value, rejected
