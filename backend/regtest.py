#!/usr/bin/env python3
"""Run the v1.2 miner against a private, disposable Bitcoin Core regtest node.

This starts and stops only its own child process. No existing node, wallet,
configuration, or blockchain directory is opened. Regtest coins have no value.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import traceback
from runtime_paths import default_runs_dir, worker_command

ROOT = Path(__file__).resolve().parent


def find_core(explicit: str | None) -> Path:
    if explicit:
        found = shutil.which(explicit)
        candidates = [Path(found or explicit).expanduser()]
    else:
        candidates = []
        found = shutil.which("bitcoind")
        if found:
            candidates.append(Path(found))
        candidates.extend(Path(p) for p in (
            "/opt/homebrew/bin/bitcoind", "/usr/local/bin/bitcoind",
            "/Applications/Bitcoin-Qt.app/Contents/MacOS/bitcoind",
            "/Applications/Bitcoin Core.app/Contents/MacOS/bitcoind",
        ))
        candidates.extend(sorted((Path.home() / "Downloads").glob("bitcoin-*/bin/bitcoind"), reverse=True))
        # A GUI-only macOS install can also serve an isolated regtest node.
        # It opens a separate regtest window; there is no use of `open -a`.
        candidates.extend(Path(p) for p in (
            "/Applications/Bitcoin-Qt.app/Contents/MacOS/Bitcoin-Qt",
            "/Applications/Bitcoin Core.app/Contents/MacOS/Bitcoin-Qt",
        ))
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate.resolve()
    raise RuntimeError(
        "Bitcoin Core executable not found. Supply the executable from your Core installation:\n"
        "  python3 regtest.py --bitcoind '/full/path/to/bitcoind'\n"
        "For the standard macOS app you can also supply:\n"
        "  python3 regtest.py --bitcoind '/Applications/Bitcoin-Qt.app/Contents/MacOS/Bitcoin-Qt'\n"
        "Nothing has been installed or downloaded. Your existing node is untouched."
    )


def free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def sats(value) -> int:
    exact = Decimal(str(value)) * 100_000_000
    if exact != exact.to_integral_value():
        raise AssertionError(f"Non-integral satoshi amount: {value}")
    return int(exact)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class Evidence:
    def __init__(self):
        self.data = {
            "suite": "pow-miner-v12-node isolated Core integration",
            "started_utc": datetime.now(timezone.utc).isoformat(),
            "status": "running", "checks": [], "blocks": [],
        }
        self.lines = []

    def log(self, line):
        line = str(line)
        self.lines.append(line)
        print(line, flush=True)

    def passed(self, name, **details):
        self.data["checks"].append({"name": name, "status": "pass", **details})
        self.log("PASS: " + name)


class PrivateNode:
    def __init__(self, binary: Path, keep: bool, evidence: Evidence):
        self.binary, self.keep, self.evidence = binary, keep, evidence
        self.datadir = Path(tempfile.mkdtemp(prefix="pow-v12-regtest-"))
        self.port = free_loopback_port()
        self.cookie = self.datadir / "regtest" / ".cookie"
        self.process = None
        self.log_file = None
        self.rpc = None

    def start(self):
        from miner import RPC
        conf = self.datadir / "bitcoin.conf"
        conf.write_text("# Private v1.2 regression test only.\n", encoding="utf-8")
        flags = [
            str(self.binary), "-regtest", "-server=1",
            f"-datadir={self.datadir}", f"-conf={conf}", "-settings=0",
            "-listen=0", "-connect=0", "-dnsseed=0", "-discover=0",
            "-listenonion=0", "-networkactive=0", "-rpcbind=127.0.0.1",
            "-rpcallowip=127.0.0.1", f"-rpcport={self.port}",
            "-fallbackfee=0.0002", "-printtoconsole=0",
        ]
        if "qt" in self.binary.name.lower():
            self.evidence.log("Starting a separate Bitcoin Core regtest window; it will close after the test.")
        self.log_file = (self.datadir / "process.log").open("wb")
        self.process = subprocess.Popen(flags, stdout=self.log_file, stderr=subprocess.STDOUT)
        self.evidence.data["owned_node"] = {
            "pid": self.process.pid, "rpc_host": "127.0.0.1", "rpc_port": self.port,
            "binary": str(self.binary), "temporary_datadir": str(self.datadir),
            "peer_network_disabled": True,
        }
        deadline = time.monotonic() + 45
        last_error = "cookie not created"
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("Private Core process exited during startup. " + self.tail_log())
            try:
                self.rpc = RPC(self.port, self.cookie, timeout=5)
                info = self.rpc("getblockchaininfo")
                require(info["chain"] == "regtest", "Private node is not on regtest")
                require(info["blocks"] == 0, "Private datadir was not a fresh chain")
                network = self.rpc("getnetworkinfo")
                require(network["networkactive"] is False, "Private node peer network is active")
                require(network["connections"] == 0, "Private node has peer connections")
                self.evidence.data["core_version"] = network["subversion"]
                self.evidence.passed("fresh isolated regtest node, peer network disabled")
                return
            except (AssertionError, KeyboardInterrupt):
                raise
            except Exception as exc:
                last_error = str(exc)
                time.sleep(0.15)
        raise RuntimeError("Private Core startup timed out: " + last_error + "\n" + self.tail_log())

    def tail_log(self):
        parts = []
        for path in (self.datadir / "process.log", self.datadir / "regtest" / "debug.log"):
            if path.exists():
                parts.append(path.name + ":\n" + "\n".join(path.read_text(errors="replace").splitlines()[-25:]))
        return "\n".join(parts)

    def close(self):
        if self.process and self.process.poll() is None:
            # Only this child's cookie and private port are ever used.
            if self.rpc is not None:
                try:
                    self.rpc("stop")
                except Exception:
                    pass
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=5)
        if self.log_file:
            self.log_file.close()
        if self.keep:
            self.evidence.log(f"Private test datadir retained: {self.datadir}")
        else:
            shutil.rmtree(self.datadir)
        self.evidence.data["owned_node_stopped"] = self.process is None or self.process.poll() is not None
        self.evidence.data["temporary_data_retained"] = self.keep


def verify_block(rpc, block_hash, template, payout_script, evidence, label, *, developer_script=None):
    from miner import sha2, target_from_bits, height_push
    block = rpc("getblock", block_hash, 2)
    header = bytes.fromhex(rpc("getblockheader", block_hash, False))
    digest = sha2(header)
    require(len(header) == 80, "Unexpected header length")
    require(digest[::-1].hex() == block_hash, "Independent header hash disagrees with Core")
    require(int.from_bytes(digest, "little") <= target_from_bits(template["bits"]), "Block does not meet its target")
    require(block["height"] == template["height"], "Accepted block height mismatch")
    require(block["confirmations"] >= 1, "Block is not confirmed in the active chain")
    require(rpc("getblockhash", block["height"]) == block_hash, "Block is not active at expected height")
    cb = block["tx"][0]
    require(cb["vin"][0]["coinbase"].startswith(height_push(block["height"]).hex()), "Incorrect coinbase height prefix")
    total = template["coinbasevalue"]
    fee = total // 100 if developer_script is not None else 0
    expected_outputs = [(total - fee, payout_script.hex())]
    if developer_script is not None:
        expected_outputs.append((fee, developer_script.hex()))
    expected_txids = [tx["txid"] for tx in template["transactions"]]
    require([tx["txid"] for tx in block["tx"][1:]] == expected_txids, "Template transactions/order changed")
    commitment = template.get("default_witness_commitment")
    if commitment:
        expected_outputs.append((0, commitment))
    actual_outputs = [(sats(v["value"]), v["scriptPubKey"]["hex"]) for v in cb["vout"]]
    require(actual_outputs == expected_outputs, "Core-decoded coinbase output amounts, scripts or order differ")
    require(sum(value for value, _ in actual_outputs) == total, "Coinbase total subsidy plus fees changed")
    record = {
        "label": label, "height": block["height"], "hash": block_hash,
        "confirmations": block["confirmations"], "transactions": len(block["tx"]),
        "payout_script": payout_script.hex(), "coinbase_value_sats": template["coinbasevalue"],
        "template_fees_sats": sum(tx["fee"] for tx in template["transactions"]),
        "bits": template["bits"], "independent_pow_verified": True,
        "witness_commitment": commitment,
        "developer_fee_enabled": developer_script is not None,
        "developer_script": developer_script.hex() if developer_script is not None else None,
        "developer_satoshis": fee, "miner_satoshis": total - fee,
        "core_decoded_outputs_verified": True,
    }
    evidence.data["blocks"].append(record)
    evidence.passed(label + ": accepted, active, PoW valid, exact payout and transaction order", height=block["height"], hash=block_hash)
    return block


def mine_direct(rpc, engine, payout_script, evidence, label, *, developer_script=None):
    from miner import make_block, sha2
    template = rpc("getblocktemplate", {"rules": ["segwit"]})
    prefix, body, target = make_block(template, payout_script, developer_script=developer_script)
    proposal = prefix + bytes(4) + body
    result = rpc("getblocktemplate", {"mode": "proposal", "data": proposal.hex(), "rules": ["segwit"]})
    require(result is None, f"Core proposal rejected {label}: {result}")
    scanned, nonce, digest, skipped = engine.scan(prefix, 0, 100_000, target, exact=True)
    require(nonce is not None, "Regtest target unexpectedly had no solution in 100,000 candidates")
    header = prefix + struct.pack("<I", nonce)
    verified = sha2(header)
    require(verified == digest and int.from_bytes(verified, "little") <= target, "Native result failed independent hashlib verification")
    block_hash = verified[::-1].hex()
    result = rpc("submitblock", (header + body).hex())
    require(result is None, f"Core submitblock rejected {label}: {result}")
    block = verify_block(rpc, block_hash, template, payout_script, evidence, label,
                         developer_script=developer_script)
    evidence.data["blocks"][-1].update({"scanned": scanned, "exact_early_rejections": skipped, "method": "make_block + native.scan + proposal + submitblock"})
    return template, block


def run_cli(node, command, address, evidence, expected_success=True, expected_error=None, chain="regtest", developer_fee=False):
    args = worker_command(command,
            "--chain", chain, "--datadir", str(node.datadir),
            "--port", str(node.port), "--cookie", str(node.cookie), "--address", address)
    if command == "mine":
        args += ["--threads", "2", "--seconds", "30"]
    if developer_fee:
        args += ["--developer-fee"]
    result = subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=60)
    evidence.log("\n" + "worker " + command + " output:\n" + result.stdout.strip())
    if expected_success:
        require(result.returncode == 0, f"miner.py {command} failed with exit code {result.returncode}")
    else:
        require(result.returncode != 0, f"miner.py {command} unexpectedly accepted an invalid request")
        if expected_error:
            require(expected_error in result.stdout, "CLI refused the request for an unexpected reason")
    return result


def exercise(node, evidence):
    from engine import NativeEngine, ensure_built
    from miner import RPC
    ensure_built()
    engine = NativeEngine()
    evidence.data["native_backend"] = engine.backend
    evidence.log("Native backend: " + engine.backend)
    rpc = node.rpc
    wallet_name = "v12-private-test"
    rpc("createwallet", wallet_name)
    wallet = RPC(node.port, node.cookie, wallet=wallet_name, timeout=15)
    address = wallet("getnewaddress", "v12 test reward", "bech32")
    valid = rpc("validateaddress", address)
    require(valid["isvalid"], "Generated regtest payout address is invalid")
    payout_script = bytes.fromhex(valid["scriptPubKey"])
    evidence.data["regtest_payout_address"] = address

    first_template, first_block = mine_direct(rpc, engine, payout_script, evidence, "empty height-1 block")
    require(first_block["height"] == 1 and len(first_block["tx"]) == 1, "First block fixture was not empty height 1")

    # Only fixture maturity uses Core's generator. All asserted miner blocks
    # are constructed by make_block and hashed by our native engine.
    bootstrap = rpc("generatetoaddress", 100, address)
    require(len(bootstrap) == 100 and rpc("getblockcount") == 101, "Coinbase maturity bootstrap failed")
    evidence.passed("100 fixture blocks matured regtest-only coinbase funds")

    # Explicitly spend a mature SegWit coinbase into a Taproot output, then
    # spend that unconfirmed Taproot output in a child transaction.
    utxos = wallet("listunspent", 1, 9999999)
    candidates = [u for u in utxos if u.get("spendable") and sats(u["amount"]) > 2_000_000]
    require(candidates, "No mature spendable regtest fixture output")
    source = sorted(candidates, key=lambda u: -u["confirmations"])[0]
    taproot = wallet("getnewaddress", "v12 Taproot dependency", "bech32m")
    taproot_script = rpc("validateaddress", taproot)["scriptPubKey"]
    parent_value = sats(source["amount"]) - 100_000
    parent_raw = wallet("createrawtransaction", [{"txid": source["txid"], "vout": source["vout"]}],
                        {taproot: float(Decimal(parent_value) / 100_000_000)})
    parent_signed = wallet("signrawtransactionwithwallet", parent_raw)
    require(parent_signed["complete"], "SegWit parent signing failed")
    parent_txid = rpc("sendrawtransaction", parent_signed["hex"])
    parent_decoded = rpc("decoderawtransaction", parent_signed["hex"])
    parent_out = next(v for v in parent_decoded["vout"] if v["scriptPubKey"]["hex"] == taproot_script)
    child_address = wallet("getnewaddress", "v12 dependency child", "bech32")
    child_value = parent_value - 100_000
    child_raw = wallet("createrawtransaction", [{"txid": parent_txid, "vout": parent_out["n"]}],
                       {child_address: float(Decimal(child_value) / 100_000_000)})
    child_signed = wallet("signrawtransactionwithwallet", child_raw)
    require(child_signed["complete"], "Taproot child signing failed")
    child_txid = rpc("sendrawtransaction", child_signed["hex"])
    child_decoded = rpc("decoderawtransaction", child_signed["hex"])
    require(parent_decoded["vin"][0].get("txinwitness"), "Parent did not spend a witness input")
    require(child_decoded["vin"][0].get("txinwitness"), "Child did not spend a Taproot witness input")
    require(taproot_script.startswith("5120"), "Taproot fixture output has wrong script type")
    evidence.passed("real SegWit parent and unconfirmed Taproot child submitted to private mempool",
                    parent_txid=parent_txid, child_txid=child_txid, total_fee_sats=200_000)

    template = rpc("getblocktemplate", {"rules": ["segwit"]})
    txids = [t["txid"] for t in template["transactions"]]
    require(txids == [parent_txid, child_txid], "Core template did not order both dependency transactions")
    require(template["transactions"][1].get("depends") == [1], "Core did not report the parent dependency")
    require(sum(t["fee"] for t in template["transactions"]) == 200_000, "Unexpected template fees")
    before = rpc("getblockcount")
    run_cli(node, "check", address, evidence)
    require(rpc("getblockcount") == before, "check command unexpectedly mined or submitted a block")
    evidence.passed("CLI check validates actual witness block proposal without submission")

    # Invalid payout is tested against the private node, never a real node.
    run_cli(node, "check", "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", evidence,
            expected_success=False, expected_error="Payout address is invalid for this network")
    require(rpc("getblockcount") == before, "Wrong-network payout test changed private chain")
    evidence.passed("mainnet payout address rejected on regtest")

    run_cli(node, "check", address, evidence, expected_success=False,
            expected_error="Wrong network: expected main, got regtest", chain="main")
    require(rpc("getblockcount") == before, "Chain mismatch test changed private chain")
    evidence.passed("miner refuses a requested-chain mismatch using the private node only")

    run_cli(node, "mine", address, evidence)
    require(rpc("getblockcount") == before + 1, "CLI did not submit exactly one accepted block")
    final_hash = rpc("getbestblockhash")
    block = verify_block(rpc, final_hash, template, payout_script, evidence,
                         "CLI witness and Taproot dependency block")
    evidence.data["blocks"][-1]["method"] = "worker mine with two native worker threads"
    require(block["tx"][1]["vin"][0].get("txinwitness"), "Accepted parent witness missing")
    require(block["tx"][2]["vin"][0].get("txinwitness"), "Accepted child witness missing")
    require(rpc("getrawmempool") == [], "Included dependency transactions remain in mempool")
    require(wallet("gettransaction", parent_txid)["confirmations"] >= 1, "Parent wallet transaction not confirmed")
    require(wallet("gettransaction", child_txid)["confirmations"] >= 1, "Child wallet transaction not confirmed")
    evidence.passed("both witness transactions confirmed; full 200,000-sat fees paid to payout script")

    # The public flag always validates its fixed mainnet recipient. It must not
    # silently substitute a different address on this private test network.
    run_cli(node, "check", address, evidence, expected_success=False,
            expected_error="Developer fee address is invalid for this network", developer_fee=True)
    evidence.passed("fee-enabled regtest CLI rejects fixed mainnet developer recipient")

    # Internal construction tests use explicitly generated, valid regtest
    # scripts for both roles. No public CLI recipient override is introduced.
    developer_address = wallet("getnewaddress", "isolated developer recipient fixture", "bech32")
    developer_validation = rpc("validateaddress", developer_address)
    require(developer_validation["isvalid"], "Regtest developer fixture is invalid")
    developer_script = bytes.fromhex(developer_validation["scriptPubKey"])
    require(developer_script != payout_script, "Two-recipient fixture must use distinct scripts")
    evidence.data["regtest_developer_fixture_address"] = developer_address
    mature = [u for u in wallet("listunspent", 1, 9999999)
              if u.get("spendable") and sats(u["amount"]) > 100000]
    require(mature, "No mature fixture output for fee-split test")
    source = sorted(mature, key=lambda u: -u["confirmations"])[0]
    destination = wallet("getnewaddress", "fee basis transaction", "bech32")
    amount = sats(source["amount"]) - 12345
    raw = wallet("createrawtransaction", [{"txid": source["txid"], "vout": source["vout"]}],
                 {destination: float(Decimal(amount) / 100000000)})
    signed = wallet("signrawtransactionwithwallet", raw)
    require(signed["complete"], "Fee fixture signing failed")
    fee_transaction = rpc("sendrawtransaction", signed["hex"])
    split_template, split_block = mine_direct(rpc, engine, payout_script, evidence,
                    "optional 1% split with transaction fees", developer_script=developer_script)
    require([t["txid"] for t in split_template["transactions"]] == [fee_transaction], "Fee fixture transaction missing")
    require(sum(t["fee"] for t in split_template["transactions"]) == 12345, "Fee fixture must pay exactly 12,345 sat")
    require(split_template["coinbasevalue"] == 5000012345, "Unexpected subsidy-plus-fees test value")
    require(evidence.data["blocks"][-1]["developer_satoshis"] == 50000123, "Developer split did not include fees or rounded incorrectly")
    require(evidence.data["blocks"][-1]["miner_satoshis"] == 4950012222, "Miner did not receive integer remainder")
    evidence.passed("two valid regtest recipients receive exact 99%/1% split including 12,345-sat fees",
                    total_satoshis=5000012345, developer_satoshis=50000123, miner_satoshis=4950012222)

    mine_direct(rpc, engine, payout_script, evidence,
                "same-address optional split", developer_script=payout_script)
    evidence.passed("Core accepts identical user/developer scripts as two outputs preserving the full reward")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bitcoind", help="Path to an installed bitcoind or Bitcoin-Qt executable")
    parser.add_argument("--keep-data", action="store_true", help="Keep this private test datadir for debugging")
    parser.add_argument("--output-dir", type=Path, default=default_runs_dir().parent / "test-results", help="Directory for JSON and text evidence")
    args = parser.parse_args()
    evidence = Evidence()
    node = None
    code = 1
    try:
        binary = find_core(args.bitcoind)
        evidence.log("Isolated Bitcoin Core integration test; all coins are disposable regtest coins.")
        node = PrivateNode(binary, args.keep_data, evidence)
        node.start()
        exercise(node, evidence)
        evidence.data["status"] = "pass"
        evidence.log("\nPASS: actual Bitcoin Core accepted all {} tested miner blocks on the private regtest chain."
                     .format(len(evidence.data["blocks"])))
        code = 0
    except KeyboardInterrupt:
        evidence.data.update(status="interrupted", error="Interrupted by user")
        evidence.log("Interrupted. Stopping only the private test process.")
        code = 130
    except Exception as exc:
        evidence.data.update(status="fail", error=f"{type(exc).__name__}: {exc}")
        evidence.log("FAIL: " + str(exc))
        evidence.data["traceback"] = traceback.format_exc()
        if node:
            evidence.data["core_log_tail"] = node.tail_log()
    finally:
        if node:
            try:
                node.close()
            except Exception as exc:
                evidence.data.update(status="fail", cleanup_error=str(exc))
                evidence.log("Cleanup failed: " + str(exc))
                code = 1
        evidence.data["finished_utc"] = datetime.now(timezone.utc).isoformat()
        output_dir = args.output_dir.expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        json_path = output_dir / ("regtest-" + stamp + ".json")
        text_path = json_path.with_suffix(".txt")
        evidence.log("Evidence: " + str(json_path))
        evidence.log("Readable log: " + str(text_path))
        json_path.write_text(json.dumps(evidence.data, indent=2) + "\n", encoding="utf-8")
        text_path.write_text("\n".join(evidence.lines) + "\n", encoding="utf-8")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
