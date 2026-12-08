#!/usr/bin/env python3
"""Experimental exact SHA256d solo miner for a local Bitcoin Core node."""
import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager, ExitStack
from threading import Event, RLock
from runtime_paths import default_bitcoin_dir, default_runs_dir
from test_runner import command as test_command
from keep_awake import during_work

ROOT = Path(__file__).resolve().parent
DEFAULT_DATADIR = str(default_bitcoin_dir())
MAX_MONEY = 21_000_000 * 100_000_000
DEVELOPER_FEE_ADDRESS = "bc1qfg5pgypg6ndnpzfzkt6ydkvsu44lx2as2aa6nn"
DEVELOPER_FEE_BASIS_POINTS = 100


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha2(data):
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def compact_size(n):
    require(type(n) is int and 0 <= n < 2**64, "Invalid CompactSize integer")
    if n < 253:
        return bytes([n])
    if n <= 0xffff:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xffffffff:
        return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)


def script_num(n):
    require(type(n) is int and n >= 0, "Invalid nonnegative script number")
    data = n.to_bytes((n.bit_length() + 7) // 8, "little")
    return data + b"\x00" if data and data[-1] & 128 else data


def height_push(height):
    require(type(height) is int and 0 <= height < 2**31, "Invalid block height")
    if height == 0:
        return b"\x00"
    if height <= 16:
        return bytes([0x50 + height])
    data = script_num(height)
    return bytes([len(data)]) + data


def merkle(leaves):
    leaves = list(leaves)
    require(bool(leaves) and all(len(x) == 32 for x in leaves), "Invalid Merkle leaves")
    while len(leaves) > 1:
        if len(leaves) % 2:
            leaves.append(leaves[-1])
        leaves = [sha2(leaves[i] + leaves[i + 1]) for i in range(0, len(leaves), 2)]
    return leaves[0]


def hex_bytes(text, length=None, name="hex value"):
    require(isinstance(text, str), "Invalid " + name)
    try:
        value = bytes.fromhex(text)
    except ValueError:
        raise ValueError("Invalid " + name) from None
    require(length is None or len(value) == length, "Invalid length for " + name)
    return value


def developer_fee_policy():
    return {"optional": True, "default_enabled": False,
            "basis": "subsidy_plus_transaction_fees", "basis_points": DEVELOPER_FEE_BASIS_POINTS,
            "address": DEVELOPER_FEE_ADDRESS, "rounding": "floor_to_satoshi"}


def reward_plan(value, address, developer_fee=False):
    require(type(value) is int and 0 <= value <= MAX_MONEY, "Invalid coinbase value")
    require(type(developer_fee) is bool, "Developer fee choice must be boolean")
    fee = value * DEVELOPER_FEE_BASIS_POINTS // 10000 if developer_fee else 0
    return {"total_satoshis": value, "basis": "subsidy_plus_transaction_fees",
            "miner_address": address, "miner_satoshis": value - fee,
            "developer_fee_enabled": developer_fee,
            "developer_fee_basis_points": DEVELOPER_FEE_BASIS_POINTS if developer_fee else 0,
            "developer_address": DEVELOPER_FEE_ADDRESS if developer_fee else None,
            "developer_satoshis": fee, "rounding": "floor_to_satoshi"}


def coinbase(height, value, script, commitment, extra, *, developer_script=None):
    require(type(value) is int and 0 <= value <= MAX_MONEY, "Invalid coinbase value")
    require(isinstance(script, bytes) and 0 < len(script) <= 10000, "Invalid payout script")
    require(developer_script is None or
            (isinstance(developer_script, bytes) and 0 < len(developer_script) <= 10000),
            "Invalid developer payout script")
    require(isinstance(extra, bytes) and 1 <= len(extra) <= 75, "Invalid coinbase extranonce")
    require(isinstance(commitment, bytes), "Invalid witness commitment")
    if commitment:
        require(len(commitment) >= 38 and commitment[:6] == bytes.fromhex("6a24aa21a9ed"),
                "Invalid witness commitment script")
    sig = height_push(height) + bytes([len(extra)]) + extra
    require(2 <= len(sig) <= 100, "Coinbase scriptSig must be 2..100 bytes")
    vin = b"\x01" + bytes(32) + b"\xff" * 4 + compact_size(len(sig)) + sig + b"\xff" * 4
    output = lambda amount, spk: struct.pack("<Q", amount) + compact_size(len(spk)) + spk
    developer_value = value * DEVELOPER_FEE_BASIS_POINTS // 10000 if developer_script is not None else 0
    vout = compact_size(1 + int(developer_script is not None) + int(bool(commitment)))
    vout += output(value - developer_value, script)
    if developer_script is not None:
        vout += output(developer_value, developer_script)
    if commitment:
        vout += output(0, commitment)
    version, lock = struct.pack("<I", 2), bytes(4)
    stripped = version + vin + vout + lock
    full = (version + b"\x00\x01" + vin + vout + b"\x01\x20" + bytes(32) + lock
            if commitment else stripped)
    return full, sha2(stripped)


def decoded_coinbase_outputs(raw):
    """Read actual serialized outputs independently of the output builder."""
    require(isinstance(raw, bytes), "Invalid serialized coinbase")
    offset = 0

    def take(count):
        nonlocal offset
        require(0 <= count <= len(raw) - offset, "Truncated serialized coinbase")
        value = raw[offset:offset + count]
        offset += count
        return value

    def size():
        marker = take(1)[0]
        if marker < 253:
            return marker
        count = {253: 2, 254: 4, 255: 8}[marker]
        value = int.from_bytes(take(count), "little")
        require(value >= {253: 253, 254: 65536, 255: 2**32}[marker],
                "Noncanonical coinbase CompactSize")
        return value

    require(take(4) == struct.pack("<I", 2), "Unexpected coinbase version")
    witness = raw[offset:offset + 2] == b"\x00\x01"
    if witness:
        take(2)
    require(size() == 1, "Coinbase must contain one input")
    require(take(36) == bytes(32) + b"\xff" * 4, "Invalid coinbase outpoint")
    script_size = size()
    require(2 <= script_size <= 100, "Invalid coinbase scriptSig length")
    take(script_size)
    require(take(4) == b"\xff" * 4, "Unexpected coinbase sequence")
    count = size()
    require(1 <= count <= 3, "Unexpected number of coinbase outputs")
    outputs = []
    for _ in range(count):
        amount = int.from_bytes(take(8), "little")
        script = take(size())
        outputs.append((amount, script))
    if witness:
        require(size() == 1 and size() == 32 and take(32) == bytes(32),
                "Unexpected coinbase witness reserve")
    require(take(4) == bytes(4) and offset == len(raw), "Unexpected coinbase tail")
    return outputs


def verify_coinbase_payout(raw, value, script, commitment, *, developer_script=None):
    """Before hashing, check the real output bytes, amounts and recipients."""
    require(type(value) is int and 0 <= value <= MAX_MONEY, "Invalid coinbase value")
    # Independently express the fixed 1% integer split. No floating-point money.
    fee = value // 100 if developer_script is not None else 0
    expected = [(value - fee, script)]
    if developer_script is not None:
        expected.append((fee, developer_script))
    if commitment:
        expected.append((0, commitment))
    outputs = decoded_coinbase_outputs(raw)
    require(sum(amount for amount, _ in outputs) == value, "Coinbase payout total mismatch")
    require(outputs == expected, "Coinbase payout amount, script or output order mismatch")


def target_from_bits(bits):
    raw = hex_bytes(bits, 4, "compact target")
    value = int.from_bytes(raw, "big")
    exponent, mantissa = value >> 24, value & 0x7fffff
    require(not value & 0x800000 and mantissa != 0, "Negative or zero target")
    target = (mantissa << (8 * (exponent - 3)) if exponent >= 3
              else mantissa >> (8 * (3 - exponent)))
    require(0 < target < 2**256, "Target overflow or zero target")
    return target


def make_block(template, payout_script, extra=None, *, developer_script=None):
    """Build the full template, with an optional explicit 1% coinbase output."""
    target = target_from_bits(template["bits"])
    supplied_target = int.from_bytes(hex_bytes(template["target"], 32, "template target"), "big")
    require(target == supplied_target, "Template bits and target disagree")
    for rule in template.get("rules", []):
        require(isinstance(rule, str), "Invalid template rule")
        require(not rule.startswith("!") or rule[1:] in ("segwit", "csv", "taproot"),
                "Unsupported mandatory template rule: " + rule)
    height, value = template["height"], template["coinbasevalue"]
    require(type(height) is int and height > 0, "Invalid template height")
    txs = template["transactions"]
    require(isinstance(txs, list), "Invalid template transactions")
    raw_transactions, txids, wtxids = [], [], []
    for index, tx in enumerate(txs, 1):
        raw = hex_bytes(tx["data"], name="transaction data")
        txid = hex_bytes(tx["txid"], 32, "transaction ID")[::-1]
        wtxid = hex_bytes(tx["hash"], 32, "witness transaction ID")[::-1]
        require(bool(raw) and sha2(raw) == wtxid, "Template transaction data/hash mismatch")
        require(all(type(dep) is int and 1 <= dep < index for dep in tx.get("depends", [])),
                "Template transaction dependencies are out of order")
        raw_transactions.append(raw)
        txids.append(txid)
        wtxids.append(wtxid)
    commitment = hex_bytes(template.get("default_witness_commitment", ""), name="witness commitment")
    if commitment:
        expected = bytes.fromhex("6a24aa21a9ed") + sha2(merkle([bytes(32)] + wtxids) + bytes(32))
        require(commitment[:38] == expected, "Template witness commitment mismatch")
    else:
        require(all(a == b for a, b in zip(txids, wtxids)), "Witness transactions lack a commitment")
    extra = secrets.token_bytes(12) if extra is None else extra
    cb, cb_txid = coinbase(height, value, payout_script, commitment, extra,
                         developer_script=developer_script)
    verify_coinbase_payout(cb, value, payout_script, commitment,
                          developer_script=developer_script)
    root = merkle([cb_txid] + txids)
    stamp = max(template["curtime"], template.get("mintime", 0))
    require(type(stamp) is int and 0 <= stamp < 2**32, "Invalid block timestamp")
    version, required = template["version"], template.get("vbrequired", 0)
    require(type(version) is int and type(required) is int, "Invalid block version")
    version = (version | required) & 0xffffffff
    previous = hex_bytes(template["previousblockhash"], 32, "previous block hash")[::-1]
    prefix = struct.pack("<I", version) + previous + root + struct.pack("<II", stamp, int(template["bits"], 16))
    body = compact_size(1 + len(txs)) + cb + b"".join(raw_transactions)
    require(len(prefix) == 76, "Invalid header prefix")
    return prefix, body, target


class RPCError(RuntimeError):
    def __init__(self, message, code=None, retryable=False):
        super().__init__(message)
        self.code, self.retryable = code, retryable


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


class RPC:
    def __init__(self, port, cookie, wallet=None, timeout=15):
        require(type(port) is int and 1 <= port <= 65535, "Invalid RPC port")
        require(timeout > 0, "Invalid RPC timeout")
        self.port, self.cookie, self.timeout = port, Path(cookie).expanduser(), timeout
        self.url = "http://127.0.0.1:{}/".format(port)
        if wallet is not None:
            self.url += "wallet/" + urllib.parse.quote(str(wallet), safe="")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        self.counter = 0

    def __call__(self, method, *params):
        try:
            credential = self.cookie.read_bytes().strip()
        except OSError:
            raise RPCError("Cannot read RPC cookie at {}. Check --datadir or --cookie and that Core is running."
                           .format(self.cookie)) from None
        if b":" not in credential:
            raise RPCError("RPC cookie has an invalid format; no credential was printed.")
        self.counter += 1
        payload = {"jsonrpc": "1.0", "id": self.counter, "method": method, "params": list(params)}
        request = urllib.request.Request(
            self.url, json.dumps(payload).encode(),
            {"Authorization": "Basic " + base64.b64encode(credential).decode("ascii"),
             "Content-Type": "application/json"})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                data = json.load(response)
        except urllib.error.HTTPError as exc:
            try:
                data = json.load(exc)
            except (ValueError, OSError):
                data = None
            if not isinstance(data, dict) or data.get("error") is None:
                hint = "Check the cookie/network directory." if exc.code == 401 else "Check the local Core RPC service."
                raise RPCError("RPC HTTP {}. {}".format(exc.code, hint),
                               retryable=exc.code in (429, 500, 502, 503, 504)) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise RPCError("RPC connection to 127.0.0.1:{} failed or timed out. Check Core and its RPC port."
                           .format(self.port), retryable=True) from None
        except ValueError:
            raise RPCError("Core RPC returned invalid JSON.") from None
        if not isinstance(data, dict) or data.get("id") != self.counter:
            raise RPCError("Core RPC returned an unexpected response.")
        if data.get("error") is not None:
            error = data["error"]
            code = error.get("code") if isinstance(error, dict) else None
            message = str(error.get("message", "Unknown RPC error")) if isinstance(error, dict) else "Invalid RPC error"
            raise RPCError("{} failed ({}): {}".format(method, code, message[:400]),
                           code=code, retryable=code == -28)
        if "result" not in data:
            raise RPCError("Core RPC response has no result.")
        return data["result"]


class Report:
    def __init__(self, directory, mode):
        self.directory = Path(directory).expanduser().resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        self.path = self.directory / ("v12-{}-{}.txt".format(mode, stamp))
        self.lock = RLock()
        self.file = os.fdopen(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", buffering=1)

    def emit(self, message=""):
        with self.lock:
            if self.file.closed:
                return
            print(message, flush=True)
            self.file.write(str(message) + "\n")

    def command(self, arguments):
        child = subprocess.Popen(arguments, cwd=ROOT, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True)
        try:
            for line in child.stdout:
                self.emit(line.rstrip("\n"))
            if child.wait() != 0:
                raise RuntimeError("Required self-test failed")
        except BaseException:
            if child.poll() is None:
                child.terminate()
                child.wait()
            raise

    def save_pool_candidate(self, record):
        """Keep verified header evidence even if the pool changes jobs or disconnects."""
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        path = self.directory / ("pool-candidate-{}-{}.json".format(stamp, secrets.token_hex(4)))
        with self.lock:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as candidate:
                json.dump(record, candidate, indent=2, sort_keys=True)
                candidate.write("\n")
                candidate.flush()
                os.fsync(candidate.fileno())
        return path

    def close(self):
        with self.lock:
            if not self.file.closed:
                self.emit("Report: " + str(self.path))
                self.file.close()


def node_state(rpc, chain, report, must_be_ready=False):
    info = rpc("getblockchaininfo")
    require(info.get("chain") == chain, "Wrong network: expected {}, got {}".format(chain, info.get("chain")))
    peers = rpc("getconnectioncount")
    summary = {k: info.get(k) for k in
               ("chain", "blocks", "headers", "initialblockdownload", "verificationprogress", "bestblockhash")}
    summary["connections"] = peers
    report.emit(json.dumps(summary, indent=2))
    ready = not info.get("initialblockdownload", True) and (chain != "main" or peers > 0)
    if must_be_ready and chain == "main" and not ready:
        raise RuntimeError("Core must finish initial sync and have connected peers before mainnet mining.")
    return info, ready


def payout_script(rpc, address, label="Payout"):
    result = rpc("validateaddress", address)
    require(result.get("isvalid") is True, label + " address is invalid for this network")
    script = hex_bytes(result["scriptPubKey"], name="payout script")
    require(bool(script), "Core returned an empty payout script")
    return script


def selected_developer_script(rpc, args):
    enabled = getattr(args, "developer_fee", False)
    require(type(enabled) is bool, "Developer fee choice must be boolean")
    return payout_script(rpc, DEVELOPER_FEE_ADDRESS, "Developer fee") if enabled else None


def report_reward_plan(report, plan):
    if plan["developer_fee_enabled"]:
        report.emit("Reward plan: total {} sat (subsidy + transaction fees); {} sat to miner {}; "
                    "optional developer fee 1% = {} sat to {} (rounded down; miner receives remainder)."
                    .format(plan["total_satoshis"], plan["miner_satoshis"], plan["miner_address"],
                            plan["developer_satoshis"], plan["developer_address"]))
        if plan["miner_address"] == plan["developer_address"]:
            report.emit("Miner and developer addresses are identical; both reward outputs pay this address.")
    else:
        report.emit("Reward plan: developer fee OFF; all {} sat (subsidy + transaction fees) to {}."
                    .format(plan["total_satoshis"], plan["miner_address"]))


def get_template(rpc):
    return rpc("getblocktemplate", {"rules": ["segwit"], "capabilities": ["proposal"]})


def proposal(rpc, prefix, body):
    return rpc("getblocktemplate", {"mode": "proposal", "rules": ["segwit"],
                                    "data": (prefix + bytes(4) + body).hex()})


def check_node(args, report):
    rpc = RPC(args.port, args.cookie, timeout=args.rpc_timeout)
    info, ready = node_state(rpc, args.chain, report)
    script = payout_script(rpc, args.address) if args.address else None
    developer_script = selected_developer_script(rpc, args)
    if script is not None:
        report.emit("Validated payout address: " + args.address)
        report.emit("Payout script: " + script.hex())
    if args.chain == "main" and not ready:
        report.emit("WAITING: initial sync or peer connection is incomplete; no template requested.")
        return
    template = get_template(rpc)
    target = target_from_bits(template["bits"])
    require(target == int(template["target"], 16), "Template target mismatch")
    report.emit("Template: height {}, {} transactions, target {}, coinbase value {} satoshis."
                .format(template["height"], len(template["transactions"]), template["target"], template["coinbasevalue"]))
    if script is not None:
        report_reward_plan(report, reward_plan(template["coinbasevalue"], args.address,
                                               developer_script is not None))
        prefix, body, target = make_block(template, script, developer_script=developer_script)
        outcome = proposal(rpc, prefix, body)
        if outcome is not None:
            raise RuntimeError("Core proposal response: " + str(outcome))
        report.emit("PASS: reward output, complete template and witness commitment passed Core proposal validation.")
    report.emit("PASS: local node check completed. No block or transaction submitted.")


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def persist_candidate(args, report, template, prefix, body, target, nonce, digest):
    header = prefix + struct.pack("<I", nonce)
    require(sha2(header) == digest and int.from_bytes(digest, "little") <= target,
            "Independent winning-header verification failed")
    blockhash = digest[::-1].hex()
    block_path = report.directory / ("candidate-" + blockhash + ".hex")
    metadata_path = block_path.with_suffix(".json")
    # Full bytes are on disk before any submission is attempted.
    block_path.write_text((header + body).hex() + "\n")
    metadata = {"block_hash": blockhash, "height": template["height"], "chain": args.chain,
                "payout_address": args.address, "coinbase_value_satoshis": template["coinbasevalue"],
                "reward_plan": reward_plan(template["coinbasevalue"], args.address,
                                            getattr(args, "developer_fee", False)),
                "nonce": nonce, "target": "{:064x}".format(target),
                "previous_block_hash": template["previousblockhash"],
                "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "status": "saved_before_submission", "block_file": str(block_path)}
    save_json(metadata_path, metadata)
    report.emit("FOUND verified full-target candidate {}; saved {}.".format(blockhash, block_path.name))
    return block_path, metadata_path, metadata


def submit_candidate(rpc, candidate, report):
    block_path, metadata_path, metadata = candidate
    data = block_path.read_text().strip()
    for attempt in range(1, 4):
        try:
            outcome = rpc("submitblock", data)
            break
        except RPCError as exc:
            metadata.update({"status": "submission_rpc_error", "last_error": str(exc), "attempts": attempt})
            save_json(metadata_path, metadata)
            if not exc.retryable or attempt == 3:
                report.emit("Submission could not be confirmed. Candidate remains saved: " + str(block_path))
                raise
            report.emit("Submission RPC failed; retrying saved candidate ({}/3).".format(attempt))
            time.sleep(0.5 * attempt)
    metadata.update({"submitblock_response": outcome, "attempts": attempt,
                     "status": "accepted" if outcome is None else "node_response"})
    save_json(metadata_path, metadata)
    report.emit("submitblock: " + json.dumps(outcome))
    if outcome not in (None, "duplicate", "duplicate-inconclusive"):
        report.emit("Core did not accept this candidate as a new block. Its bytes remain saved.")
        return False
    try:
        header = rpc("getblockheader", metadata["block_hash"])
    except RPCError as exc:
        metadata.update({"status": "acceptance_or_active_chain_unconfirmed", "lookup_error": str(exc)})
        save_json(metadata_path, metadata)
        report.emit("Submission response received, but block lookup could not confirm active-chain status.")
        return False
    confirmations = header.get("confirmations", -1)
    metadata.update({"height": header.get("height"), "confirmations": confirmations,
                     "status": "active_chain" if confirmations >= 1 else "known_not_active"})
    save_json(metadata_path, metadata)
    if confirmations >= 1:
        report.emit("Core reports the block on its active chain at height {}, confirmations {}."
                    .format(header["height"], confirmations))
    else:
        report.emit("Core knows the block, but it is not on the active chain. No active-chain reward is confirmed.")
    return confirmations >= 1


@contextmanager
def stop_on_sigint():
    """Request a stop without interrupting a returned winner's preservation."""
    stopped = Event()
    previous = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, lambda signum, frame: stopped.set())
    try:
        yield stopped
    finally:
        signal.signal(signal.SIGINT, previous)


def mine(args, report):
    from engine import NativeEngine, ensure_built
    rpc = RPC(args.port, args.cookie, timeout=args.rpc_timeout)
    node_state(rpc, args.chain, report, must_be_ready=True)
    script = payout_script(rpc, args.address)
    developer_script = selected_developer_script(rpc, args)
    if developer_script is not None:
        report.emit("Payout: {}. Optional developer fee ON: 1% of subsidy + transaction fees to {}."
                    .format(args.address, DEVELOPER_FEE_ADDRESS))
    else:
        report.emit("Payout: {} (all template coinbase value; no developer fee).".format(args.address))
    report.emit("Payout script: " + script.hex())
    ensure_built()
    report.command(test_command("engine", "--lanes", str(args.lanes)))
    report.command(test_command("parallel"))
    engine = NativeEngine(lanes=args.lanes)
    report.emit("Backend: " + engine.backend)
    report.emit("Exact engine; {} workers. Valid full-target blocks are submitted automatically. Control-C stops."
                .format(args.threads))
    started = last_status = last_tip_check = time.monotonic()
    stop_at = started + args.seconds if args.seconds is not None else float("inf")
    attempts = 0
    from stratum import Contribution
    with ExitStack() as stack, stop_on_sigint() as stopped, ThreadPoolExecutor(max_workers=args.threads) as pool:
        fee = Contribution(getattr(args, "developer_work", False), report.emit, getattr(report, "save_pool_candidate", None))
        stack.callback(fee.close)
        report.emit("Developer work: " + ("up to 1% to Public Pool PPLNS; no reward split" if fee.peer else "off"))
        while not stopped.is_set() and time.monotonic() < stop_at:
            template = get_template(rpc)
            report_reward_plan(report, reward_plan(template["coinbasevalue"], args.address,
                                                   developer_script is not None))
            prefix, body, target = make_block(template, script, developer_script=developer_script)
            accepted = proposal(rpc, prefix, body)
            if accepted is not None:
                if rpc("getbestblockhash") != template["previousblockhash"]:
                    report.emit("Tip changed during proposal validation; refreshing work.")
                    continue
                raise RuntimeError("Core rejected candidate contents: " + str(accepted))
            report.emit("Height {}: proposal passed; {} transactions; target {}."
                        .format(template["height"], len(template["transactions"]), template["target"]))
            refresh_at, nonce = time.monotonic() + args.refresh, 0
            while not stopped.is_set() and nonce < 2**32 and time.monotonic() < min(refresh_at, stop_at):
                jobs = [(n, min(args.chunk, 2**32 - n)) for n in
                        range(nonce, min(nonce + args.chunk * args.threads, 2**32), args.chunk)]
                futures = {pool.submit(engine.scan, prefix, n, count, target, True): (n, count)
                           for n, count in jobs}
                candidates, errors = [], []
                # Resolve all completed work before refreshing or stopping. Preserve
                # every valid candidate even if another worker reports an error.
                for future in as_completed(futures):
                    try:
                        scanned, found_nonce, digest, skipped = future.result()
                        attempts += scanned
                        fee.add_user(scanned)
                        if found_nonce is not None:
                            candidates.append(persist_candidate(args, report, template, prefix, body,
                                                                target, found_nonce, digest))
                    except Exception as exc:
                        errors.append(exc)
                nonce += sum(count for _, count in jobs)
                if stopped.is_set():
                    report.emit("Stop requested; current batch finished and its candidates were checked.")
                if candidates:
                    if errors:
                        report.emit("Another worker reported an error; verified candidates were preserved.")
                    if len(candidates) > 1:
                        report.emit("{} solutions for the same height saved; submitting one.".format(len(candidates)))
                    return 0 if submit_candidate(rpc, candidates[0], report) else 2
                if errors:
                    raise errors[0]
                if stopped.is_set():
                    break
                fee.batch(engine, args.chunk)
                now = time.monotonic()
                if now - last_status >= 5:
                    report.emit("{:,} hashes checked | {:,.0f} hashes/s over this mining session | height {}"
                                .format(attempts, attempts / (now - started), template["height"]))
                    report.emit("DEV_STATS {} {}".format(fee.user, fee.dev))
                    last_status = now
                if now - last_tip_check >= 1:
                    last_tip_check = now
                    if rpc("getbestblockhash") != template["previousblockhash"]:
                        report.emit("New tip; requesting fresh work.")
                        break
    elapsed = time.monotonic() - started
    if stopped.is_set():
        report.emit("Stopped: {:,} hashes in {:.2f}s; no full-target block found in the completed work."
                    .format(attempts, elapsed))
        return 130
    report.emit("Bounded run completed: {:,} hashes in {:.2f}s; no full-target block found."
                .format(attempts, elapsed))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("mode", choices=("check", "selftest", "mine"))
    parser.add_argument("--chain", choices=("main", "regtest"), default="main")
    parser.add_argument("--datadir", default=DEFAULT_DATADIR)
    parser.add_argument("--cookie")
    parser.add_argument("--port", type=int)
    parser.add_argument("--address", help="public receiving address for the block reward")
    parser.add_argument("--developer-fee", action="store_true", default=False,
                        help="opt in to a 1%% coinbase split of subsidy plus fees to " + DEVELOPER_FEE_ADDRESS)
    parser.add_argument("--developer-work", action="store_true", help="explicitly accept up to 1%% work allocation to Public Pool PPLNS")
    parser.add_argument("--threads", type=int, default=min(10, os.cpu_count() or 1))
    parser.add_argument("--lanes", type=int, choices=(1, 2, 4, 8), default=4,
                        help="interleaved nonces per worker; 4 is the new test default, 1 is the original exact path")
    parser.add_argument("--chunk", type=int, default=262144)
    parser.add_argument("--refresh", type=float, default=30)
    parser.add_argument("--seconds", type=float, help="stop after this many mining seconds, or on submission")
    parser.add_argument("--rpc-timeout", type=float, default=15)
    parser.add_argument("--output-dir", default=str(default_runs_dir()))
    args = parser.parse_args(argv)
    if args.developer_work and (args.chain != "main" or args.mode != "mine" or args.developer_fee):
        parser.error("developer work requires mainnet mining without legacy reward split")
    if not 1 <= args.threads <= 64 or not 1 <= args.chunk <= 2**24:
        parser.error("Invalid worker count or chunk size")
    if not 1 <= args.refresh <= 3600 or not 0 < args.rpc_timeout <= 300:
        parser.error("Invalid refresh interval or RPC timeout")
    if args.seconds is not None and not 0 < args.seconds < 10**9:
        parser.error("--seconds must be positive")
    args.port = (8332 if args.chain == "main" else 18443) if args.port is None else args.port
    if not 1 <= args.port <= 65535:
        parser.error("Invalid RPC port")
    if args.mode == "mine" and not args.address:
        parser.error("mine requires --address with your public Bitcoin receiving address")
    network_directory = Path(args.datadir).expanduser() / ("regtest" if args.chain == "regtest" else "")
    args.cookie = Path(args.cookie).expanduser() if args.cookie else network_directory / ".cookie"
    report = Report(args.output_dir, args.mode)
    try:
        report.emit("PoW v1.2 | {} | requested network {}".format(args.mode, args.chain))
        if args.mode == "check":
            check_node(args, report)
        elif args.mode == "selftest":
            from engine import ensure_built
            ensure_built()
            report.command(test_command("engine", "--lanes", str(args.lanes)))
            report.command(test_command("parallel"))
            report.command(test_command("miner"))
            report.emit("PASS: offline tests completed; no node connection or block submission.")
        else:
            with during_work():
                return mine(args, report)
        return 0
    except KeyboardInterrupt:
        report.emit("Stopped. Any candidate already saved remains in the output directory.")
        return 130
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        report.emit("STOP: " + str(exc))
        return 1
    finally:
        report.close()


if __name__ == "__main__":
    sys.exit(main())
