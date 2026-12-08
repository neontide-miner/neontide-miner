#!/usr/bin/env python3
"""Offline protocol, RPC, payout and candidate-preservation checks."""
import base64
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import signal
import struct
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace
from unittest import mock

import miner


def read_compact(data, offset):
    first = data[offset]
    offset += 1
    sizes = {253: 2, 254: 4, 255: 8}
    if first < 253:
        return first, offset
    size = sizes[first]
    return int.from_bytes(data[offset:offset + size], "little"), offset + size


def decode_tx(data, offset=0):
    """Independent transaction reader used to inspect bytes actually produced."""
    start = offset
    version = data[offset:offset + 4]
    offset += 4
    witness = data[offset:offset + 2] == b"\x00\x01"
    if witness:
        offset += 2
    vin_start = offset
    nvin, offset = read_compact(data, offset)
    inputs = []
    for _ in range(nvin):
        outpoint = data[offset:offset + 36]
        offset += 36
        size, offset = read_compact(data, offset)
        script = data[offset:offset + size]
        offset += size
        sequence = data[offset:offset + 4]
        offset += 4
        inputs.append((outpoint, script, sequence))
    vin_end = offset
    nvout, offset = read_compact(data, offset)
    outputs = []
    for _ in range(nvout):
        amount = int.from_bytes(data[offset:offset + 8], "little")
        offset += 8
        size, offset = read_compact(data, offset)
        outputs.append((amount, data[offset:offset + size]))
        offset += size
    vout_end = offset
    witnesses = []
    if witness:
        for _ in range(nvin):
            count, offset = read_compact(data, offset)
            items = []
            for _ in range(count):
                size, offset = read_compact(data, offset)
                items.append(data[offset:offset + size])
                offset += size
            witnesses.append(items)
    lock = data[offset:offset + 4]
    offset += 4
    return {
        "inputs": inputs, "outputs": outputs, "witnesses": witnesses,
        "stripped": version + data[vin_start:vin_end] + data[vin_end:vout_end] + lock,
        "raw": data[start:offset], "end": offset,
    }


def sample_tx(witness=False, discriminator=1):
    version = struct.pack("<I", 2)
    vin = (b"\x01" + bytes([discriminator]) * 32 + bytes(4) +
           b"\x00" + b"\xfe\xff\xff\xff")
    vout = b"\x01" + struct.pack("<Q", 1000) + b"\x01\x51"
    raw = (version + (b"\x00\x01" if witness else b"") + vin + vout +
           (b"\x01\x02\xaa\xbb" if witness else b"") + bytes(4))
    return {"data": raw.hex(), "hash": miner.sha2(raw)[::-1].hex(),
            "txid": miner.sha2(version + vin + vout + bytes(4))[::-1].hex(), "depends": []}


def template(transactions=None):
    txs = list(transactions or [])
    wtxids = [bytes.fromhex(tx["hash"])[::-1] for tx in txs]
    commitment = bytes.fromhex("6a24aa21a9ed") + miner.sha2(
        miner.merkle([bytes(32)] + wtxids) + bytes(32))
    return {
        "bits": "207fffff", "target": "{:064x}".format(miner.target_from_bits("207fffff")),
        "height": 1, "coinbasevalue": 5_000_000_000,
        "previousblockhash": "11" * 32, "curtime": 1_760_000_001,
        "mintime": 1_760_000_000, "version": 0x20000000, "vbrequired": 0,
        "rules": ["csv", "!segwit", "taproot"], "transactions": txs,
        "default_witness_commitment": commitment.hex(),
    }


class MemoryReport:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.messages = []

    def emit(self, text=""):
        self.messages.append(str(text))

    def command(self, command):
        pass


class SerializationTests(unittest.TestCase):
    def test_compact_size_boundaries(self):
        cases = {0: "00", 252: "fc", 253: "fdfd00", 65535: "fdffff",
                 65536: "fe00000100", 2**32 - 1: "feffffffff",
                 2**32: "ff0000000001000000", 2**64 - 1: "ffffffffffffffffff"}
        for value, expected in cases.items():
            self.assertEqual(miner.compact_size(value).hex(), expected)
        for invalid in (-1, 2**64, 1.5, True):
            with self.assertRaises(ValueError):
                miner.compact_size(invalid)

    def test_bip34_height_encoding(self):
        self.assertEqual(miner.height_push(0), b"\x00")
        for height in range(1, 17):
            self.assertEqual(miner.height_push(height), bytes([0x50 + height]))
        for height, encoded in [(17, "0111"), (127, "017f"), (128, "028000"),
                                (255, "02ff00"), (256, "020001"), (840000, "0340d10c")]:
            self.assertEqual(miner.height_push(height).hex(), encoded)
        for height in (-1, 2**31):
            with self.assertRaises(ValueError):
                miner.height_push(height)

    def test_target_decoding_and_invalid_compacts(self):
        self.assertEqual(miner.target_from_bits("1d00ffff"), 0xffff << 208)
        self.assertEqual(miner.target_from_bits("01010000"), 1)
        self.assertEqual(miner.target_from_bits("03008000"), 32768)
        for bits in ("1d80ffff", "00000000", "01000001", "23000001", "21010000",
                     "ffff", "garbage"):
            with self.assertRaises(ValueError):
                miner.target_from_bits(bits)

    def test_merkle_odd_leaf_duplication(self):
        a, b, c = [miner.sha2(bytes([n])) for n in range(3)]
        expected = miner.sha2(miner.sha2(a + b) + miner.sha2(c + c))
        self.assertEqual(miner.merkle([a, b, c]), expected)
        self.assertEqual(miner.merkle([a]), a)
        with self.assertRaises(ValueError):
            miner.merkle([])

    def test_coinbase_pays_every_satoshi_to_only_payout(self):
        script = b"\x00\x14" + b"\x33" * 20
        commitment = bytes.fromhex(template()["default_witness_commitment"])
        raw, txid = miner.coinbase(840000, 312500777, script, commitment, b"testextra")
        tx = decode_tx(raw)
        self.assertEqual(tx["end"], len(raw))
        self.assertEqual(tx["outputs"], [(312500777, script), (0, commitment)])
        self.assertEqual(tx["witnesses"], [[bytes(32)]])
        self.assertEqual(txid, miner.sha2(tx["stripped"]))
        self.assertNotEqual(txid, miner.sha2(raw))
        self.assertEqual(tx["inputs"][0][0], bytes(32) + b"\xff" * 4)
        self.assertTrue(tx["inputs"][0][1].startswith(bytes.fromhex("0340d10c")))
        self.assertTrue(2 <= len(tx["inputs"][0][1]) <= 100)

    def test_coinbase_without_witness_and_bad_inputs(self):
        raw, txid = miner.coinbase(1, 50, b"\x51", b"", b"n")
        tx = decode_tx(raw)
        self.assertEqual(tx["outputs"], [(50, b"\x51")])
        self.assertEqual(tx["witnesses"], [])
        self.assertEqual(txid, miner.sha2(raw))
        self.assertEqual(tx["inputs"][0][1], b"\x51\x01n")
        for kwargs in ({"value": -1}, {"value": miner.MAX_MONEY + 1}, {"extra": b""},
                       {"extra": bytes(76)}, {"script": b""}, {"commitment": b"bad"}):
            params = dict(height=1, value=50, script=b"\x51", commitment=b"", extra=b"x")
            params.update(kwargs)
            with self.assertRaises(ValueError):
                miner.coinbase(**params)

    def test_complete_template_and_witness_serialization(self):
        txs = [sample_tx(False, 1), sample_tx(True, 2)]
        txs[1]["depends"] = [1]
        work = template(txs)
        work["vbrequired"] = 4
        work["curtime"] = work["mintime"] - 1
        prefix, body, target = miner.make_block(work, b"\x51", extra=b"test-extra")
        self.assertEqual(len(prefix), 76)
        self.assertEqual(int.from_bytes(prefix[:4], "little"), work["version"] | 4)
        self.assertEqual(prefix[4:36], bytes.fromhex(work["previousblockhash"])[::-1])
        self.assertEqual(int.from_bytes(prefix[68:72], "little"), work["mintime"])
        self.assertEqual(prefix[72:], bytes.fromhex(work["bits"])[::-1])
        self.assertEqual(target, int(work["target"], 16))
        count, offset = read_compact(body, 0)
        self.assertEqual(count, 3)
        cb = decode_tx(body, offset)
        self.assertEqual(body[cb["end"]:], b"".join(bytes.fromhex(tx["data"]) for tx in txs))
        expected_root = miner.merkle([miner.sha2(cb["stripped"])] +
                                    [bytes.fromhex(tx["txid"])[::-1] for tx in txs])
        self.assertEqual(prefix[36:68], expected_root)
        self.assertEqual(miner.make_block(work, b"\x51", extra=b"test-extra"), (prefix, body, target))
        self.assertNotEqual(miner.make_block(work, b"\x51", extra=b"other-extra")[0], prefix)

    def test_template_rejects_target_commitment_data_and_dependency_mismatch(self):
        mutations = [
            lambda t: t.update(target="00" * 32),
            lambda t: t.update(default_witness_commitment="6a24aa21a9ed" + "ff" * 32),
            lambda t: t.update(rules=["!unknown-consensus-rule"]),
            lambda t: t["transactions"][0].update(data="010203"),
            lambda t: t["transactions"][0].update(depends=[1]),
            lambda t: t.update(default_witness_commitment=""),
        ]
        for mutate in mutations:
            work = template([sample_tx(True)])
            mutate(work)
            with self.assertRaises(ValueError):
                miner.make_block(work, b"\x51", extra=b"x")


class LocalRPCServer:
    def __init__(self, callback):
        self.requests = []
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                owner.requests.append((self.path, dict(self.headers), payload))
                status, result, error, headers = callback(payload)
                self.send_response(status)
                for key, value in headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(json.dumps({"id": payload["id"], "result": result, "error": error}).encode())

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class RPCTests(unittest.TestCase):
    def test_cookie_rotation_and_wallet_quoting_without_proxy(self):
        with tempfile.TemporaryDirectory() as directory:
            cookie = Path(directory) / ".cookie"
            cookie.write_text("user:first-secret")
            with LocalRPCServer(lambda p: (200, p["params"], None, {})) as server:
                with mock.patch.dict(os.environ, {"HTTP_PROXY": "http://invalid.invalid:1",
                                                  "http_proxy": "http://invalid.invalid:1"}):
                    rpc = miner.RPC(server.port, cookie, wallet="space / wallet")
                    self.assertEqual(rpc("example", 1, {"ok": True}), [1, {"ok": True}])
                    cookie.write_text("user:second-secret")
                    self.assertEqual(rpc("next"), [])
                self.assertEqual(server.requests[0][0], "/wallet/space%20%2F%20wallet")
                auths = [req[1]["Authorization"] for req in server.requests]
                self.assertEqual(auths, ["Basic " + base64.b64encode(x).decode() for x in
                                        (b"user:first-secret", b"user:second-secret")])

    def test_http_error_keeps_core_rpc_message(self):
        with tempfile.TemporaryDirectory() as directory:
            cookie = Path(directory) / ".cookie"
            cookie.write_text("u:p")
            with LocalRPCServer(lambda p: (500, None, {"code": -28, "message": "Loading block index"}, {})) as server:
                with self.assertRaises(miner.RPCError) as caught:
                    miner.RPC(server.port, cookie)("getblocktemplate")
                self.assertEqual(caught.exception.code, -28)
                self.assertTrue(caught.exception.retryable)
                self.assertIn("Loading block index", str(caught.exception))

    def test_rpc_will_not_follow_redirect_with_credentials(self):
        with tempfile.TemporaryDirectory() as directory:
            cookie = Path(directory) / ".cookie"
            cookie.write_text("u:p")
            with LocalRPCServer(lambda p: (302, None, None, {"Location": "http://127.0.0.1:1/leak"})) as server:
                with self.assertRaises(miner.RPCError):
                    miner.RPC(server.port, cookie)("example")
                self.assertEqual(len(server.requests), 1)

    def test_missing_and_bad_cookie_are_helpful_without_disclosure(self):
        with tempfile.TemporaryDirectory() as directory:
            cookie = Path(directory) / ".cookie"
            with self.assertRaisesRegex(miner.RPCError, "Cannot read RPC cookie"):
                miner.RPC(8332, cookie)("getblockchaininfo")
            cookie.write_text("secret-value-without-separator")
            with self.assertRaises(miner.RPCError) as caught:
                miner.RPC(8332, cookie)("getblockchaininfo")
            self.assertNotIn(cookie.read_text(), str(caught.exception))
            for port in (0, -1, 65536):
                with self.assertRaises(ValueError):
                    miner.RPC(port, cookie)


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.report = MemoryReport(self.temp.name)
        self.args = SimpleNamespace(chain="regtest", port=18443, cookie=Path(self.temp.name) / ".cookie",
                                    rpc_timeout=1, address="test-public-address", threads=2,
                                    seconds=5, refresh=30, chunk=64, lanes=4)
        self.work = template()
        self.calls = []
        self.saved_at_submit = []

    def fake_rpc(self, method, *params):
        self.calls.append((method, params))
        if method == "getblockchaininfo":
            return {"chain": self.args.chain, "initialblockdownload": False}
        if method == "getconnectioncount":
            return 1
        if method == "validateaddress":
            return {"isvalid": True, "scriptPubKey": "51"}
        if method == "getblocktemplate":
            return None if params[0].get("mode") == "proposal" else copy.deepcopy(self.work)
        if method == "getbestblockhash":
            return self.work["previousblockhash"]
        if method == "submitblock":
            block = bytes.fromhex(params[0])
            blockhash = miner.sha2(block[:80])[::-1].hex()
            saved = self.report.directory / ("candidate-" + blockhash + ".hex")
            self.assertTrue(saved.exists(), "Complete candidate must exist before submitblock")
            self.assertEqual(saved.read_text().strip(), params[0])
            self.assertEqual(json.loads(saved.with_suffix(".json").read_text())["status"], "saved_before_submission")
            self.saved_at_submit.append(saved)
            return None
        if method == "getblockheader":
            return {"height": self.work["height"], "confirmations": 1}
        raise AssertionError("Unexpected RPC method " + method)

    def run_mine(self, interrupt=False, misses=False, bad_worker=False, clock=None):
        first_call = threading.Event()

        class FakeEngine:
            backend = "unit-test SHA256d reference"

            def __init__(engine, lanes=4):
                self.assertEqual(lanes, self.args.lanes)

            def scan(engine, prefix, start, count, target, exact):
                self.assertTrue(exact)
                if not first_call.is_set():
                    first_call.set()
                    if interrupt:
                        os.kill(os.getpid(), signal.SIGINT)
                if clock is not None:
                    clock[0] = 10
                if bad_worker and start == 0:
                    raise RuntimeError("injected worker error")
                if misses:
                    return count, None, None, count
                for nonce in range(start, start + count):
                    digest = miner.sha2(prefix + struct.pack("<I", nonce))
                    if int.from_bytes(digest, "little") <= target:
                        return nonce - start + 1, nonce, digest, nonce - start
                raise AssertionError("Fixed easy-target fixture contains no winner")

        clock_patch = mock.patch.object(miner.time, "monotonic", side_effect=lambda: clock[0]) if clock is not None else contextlib.nullcontext()
        with mock.patch.object(miner, "RPC", return_value=self.fake_rpc), \
                mock.patch("engine.ensure_built"), mock.patch("engine.NativeEngine", FakeEngine), \
                mock.patch.object(miner.secrets, "token_bytes", return_value=b"\x42" * 12), clock_patch:
            return miner.mine(self.args, self.report)

    def test_disjoint_workers_preserve_all_solutions_before_one_submission(self):
        self.assertEqual(self.run_mine(), 0)
        files = sorted(self.report.directory.glob("candidate-*.hex"))
        self.assertEqual(len(files), 2)
        self.assertEqual(len(self.saved_at_submit), 1)
        nonces = sorted(int.from_bytes(bytes.fromhex(path.read_text().strip())[76:80], "little") for path in files)
        self.assertLess(nonces[0], self.args.chunk)
        self.assertGreaterEqual(nonces[1], self.args.chunk)
        submitted_meta = json.loads(self.saved_at_submit[0].with_suffix(".json").read_text())
        self.assertEqual(submitted_meta["status"], "active_chain")
        self.assertEqual(submitted_meta["payout_address"], self.args.address)

    def test_sigint_drains_saves_and_submits_returned_candidates(self):
        old_handler = signal.getsignal(signal.SIGINT)
        self.assertEqual(self.run_mine(interrupt=True), 0)
        self.assertIs(signal.getsignal(signal.SIGINT), old_handler)
        self.assertEqual(len(list(self.report.directory.glob("candidate-*.hex"))), 2)
        self.assertEqual(len(self.saved_at_submit), 1)
        self.assertTrue(any("Stop requested" in text for text in self.report.messages))

    def test_sigint_without_winner_stops_after_current_batch(self):
        self.assertEqual(self.run_mine(interrupt=True, misses=True), 130)
        self.assertEqual(self.saved_at_submit, [])
        self.assertFalse(list(self.report.directory.glob("candidate-*.hex")))
        self.assertFalse(any(call[0] == "submitblock" for call in self.calls))

    def test_timed_stop_does_not_drop_a_winner(self):
        self.args.seconds = 1
        self.assertEqual(self.run_mine(clock=[0]), 0)
        self.assertEqual(len(self.saved_at_submit), 1)

    def test_one_worker_error_does_not_drop_another_winner(self):
        self.assertEqual(self.run_mine(bad_worker=True), 0)
        self.assertEqual(len(self.saved_at_submit), 1)
        self.assertTrue(any("Another worker reported an error" in text for text in self.report.messages))

    def candidate(self):
        prefix, body, target = miner.make_block(self.work, b"\x51", extra=b"unit-test")
        for nonce in range(1000):
            digest = miner.sha2(prefix + struct.pack("<I", nonce))
            if int.from_bytes(digest, "little") <= target:
                return miner.persist_candidate(self.args, self.report, self.work, prefix, body,
                                               target, nonce, digest)
        self.fail("No easy-target fixture winner")

    def test_wrong_digest_cannot_be_persisted_or_submitted(self):
        prefix, body, target = miner.make_block(self.work, b"\x51", extra=b"x")
        with self.assertRaisesRegex(ValueError, "Independent winning-header verification"):
            miner.persist_candidate(self.args, self.report, self.work, prefix, body, target, 0, bytes(32))
        self.assertFalse(list(self.report.directory.glob("candidate-*.hex")))

    def test_rpc_submission_retries_bounded_and_retains_full_bytes(self):
        candidate = self.candidate()
        rpc = mock.Mock(side_effect=miner.RPCError("temporary connection problem", retryable=True))
        with mock.patch.object(miner.time, "sleep"), self.assertRaises(miner.RPCError):
            miner.submit_candidate(rpc, candidate, self.report)
        self.assertEqual(rpc.call_count, 3)
        self.assertTrue(candidate[0].exists())
        metadata = json.loads(candidate[1].read_text())
        self.assertEqual(metadata["attempts"], 3)
        self.assertEqual(metadata["status"], "submission_rpc_error")

    def test_duplicate_is_confirmed_only_after_active_chain_lookup(self):
        candidate = self.candidate()
        rpc = mock.Mock(side_effect=["duplicate", {"height": 1, "confirmations": -1}])
        self.assertFalse(miner.submit_candidate(rpc, candidate, self.report))
        self.assertEqual(json.loads(candidate[1].read_text())["status"], "known_not_active")
        rpc = mock.Mock(side_effect=["duplicate", {"height": 1, "confirmations": 1}])
        self.assertTrue(miner.submit_candidate(rpc, candidate, self.report))

    def test_unconfirmed_and_rejected_submission_are_not_success(self):
        for response in ("bad-cb-amount", "duplicate-inconclusive", None):
            candidate = self.candidate()
            rpc = mock.Mock(side_effect=[response, miner.RPCError("Block not found", code=-5)])
            self.assertFalse(miner.submit_candidate(rpc, candidate, self.report))
            self.assertTrue(candidate[0].exists())

    def test_check_waits_during_mainnet_sync_without_requesting_work(self):
        self.args.chain = "main"
        self.args.address = None

        def rpc(method, *params):
            self.calls.append(method)
            if method == "getblockchaininfo":
                return {"chain": "main", "initialblockdownload": True}
            if method == "getconnectioncount":
                return 2
            self.fail("Syncing node should not be asked for a template")

        with mock.patch.object(miner, "RPC", return_value=rpc):
            miner.check_node(self.args, self.report)
        self.assertEqual(self.calls, ["getblockchaininfo", "getconnectioncount"])
        self.assertTrue(any("WAITING" in text for text in self.report.messages))

    def test_mainnet_mining_requires_sync_and_peers_and_correct_chain(self):
        for info, peers in [({"chain": "main", "initialblockdownload": True}, 1),
                            ({"chain": "main", "initialblockdownload": False}, 0),
                            ({"chain": "regtest", "initialblockdownload": False}, 1)]:
            rpc = mock.Mock(side_effect=[info, peers])
            with self.assertRaises((RuntimeError, ValueError)):
                miner.node_state(rpc, "main", self.report, must_be_ready=True)

    def test_cli_rejects_explicit_zero_port(self):
        with mock.patch.object(sys, "argv", ["miner.py", "check", "--port", "0"]), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            miner.main()
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
