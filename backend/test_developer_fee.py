"""Optional coinbase split checks using an independent transaction reader."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import miner
import test_miner


USER = b'\x00\x14' + b'\x11' * 20
DEVELOPER = b'\x00\x14' + b'\x22' * 20
COMMITMENT = bytes.fromhex('6a24aa21a9ed') + bytes(range(32))


class DeveloperFeeTests(unittest.TestCase):
    def test_fee_off_preserves_prechange_transaction_bytes(self):
        fixtures = [
            ((1, 50, b'\x51', b'', b'n'), '4bb372252cf10d27fe72f893f374cdf938b073ff18b3ff8612e93cb39bbfd75e'),
            ((840000, 312500777, b'\x00\x14' + b'\x33' * 20, COMMITMENT, b'testextra'),
             '5b25372fe0837dfc285c3ede4737ff6d5e347793a44091e6e50243f21ad3b4cb'),
        ]
        for arguments, fingerprint in fixtures:
            raw, txid = miner.coinbase(*arguments)
            self.assertEqual(hashlib.sha256(raw).hexdigest(), fingerprint)
            self.assertEqual(miner.coinbase(*arguments, developer_script=None), (raw, txid))

    def test_exact_split_rounding_and_witness_output_order(self):
        raw, txid = miner.coinbase(840000, 312500777, USER, COMMITMENT, b'extra', developer_script=DEVELOPER)
        decoded = test_miner.decode_tx(raw)
        self.assertEqual(decoded['outputs'], [(309375770, USER), (3125007, DEVELOPER), (0, COMMITMENT)])
        self.assertEqual(decoded['witnesses'], [[bytes(32)]])
        self.assertEqual(txid, miner.sha2(decoded['stripped']))
        miner.verify_coinbase_payout(raw, 312500777, USER, COMMITMENT, developer_script=DEVELOPER)

    def test_integer_boundary_amounts_preserve_every_satoshi(self):
        expected = [(0, 0), (1, 0), (99, 0), (100, 1), (101, 1), (miner.MAX_MONEY, 21000000000000)]
        for total, fee in expected:
            raw, _ = miner.coinbase(1, total, USER, b'', b'x', developer_script=DEVELOPER)
            outputs = test_miner.decode_tx(raw)['outputs']
            self.assertEqual(outputs, [(total - fee, USER), (fee, DEVELOPER)])
            self.assertEqual(sum(v for v, _ in outputs), total)
            miner.verify_coinbase_payout(raw, total, USER, b'', developer_script=DEVELOPER)

    def test_identical_user_and_developer_address_is_valid(self):
        raw, _ = miner.coinbase(1, 10001, USER, b'', b'x', developer_script=USER)
        self.assertEqual(test_miner.decode_tx(raw)['outputs'], [(9901, USER), (100, USER)])
        miner.verify_coinbase_payout(raw, 10001, USER, b'', developer_script=USER)

    def test_invalid_developer_scripts_fail_before_serialization(self):
        for script in (b'', bytes(10001), '51', 1):
            with self.assertRaises(ValueError):
                miner.coinbase(1, 10000, USER, b'', b'x', developer_script=script)

    def test_full_template_keeps_transactions_and_recomputes_merkle_root(self):
        tx = test_miner.sample_tx(True)
        template = test_miner.template([tx])
        template['coinbasevalue'] = 5000012345
        prefix, body, _ = miner.make_block(template, USER, extra=b'extra', developer_script=DEVELOPER)
        count, offset = test_miner.read_compact(body, 0)
        cb = test_miner.decode_tx(body, offset)
        self.assertEqual(count, 2)
        self.assertEqual(cb['outputs'][:2], [(4950012222, USER), (50000123, DEVELOPER)])
        self.assertEqual(cb['outputs'][2], (0, bytes.fromhex(template['default_witness_commitment'])))
        self.assertEqual(body[cb['end']:], bytes.fromhex(tx['data']))
        expected_root = miner.merkle([miner.sha2(cb['stripped']), bytes.fromhex(tx['txid'])[::-1]])
        self.assertEqual(prefix[36:68], expected_root)

    def test_independent_verifier_rejects_wrong_amounts_even_when_total_matches(self):
        raw, _ = miner.coinbase(1, 10001, USER, b'', b'x', developer_script=DEVELOPER)
        modified = raw.replace(struct.pack('<Q', 9901), struct.pack('<Q', 9900), 1)
        modified = modified.replace(struct.pack('<Q', 100), struct.pack('<Q', 101), 1)
        self.assertEqual(sum(v for v, _ in test_miner.decode_tx(modified)['outputs']), 10001)
        with self.assertRaisesRegex(ValueError, 'amount, script or output order'):
            miner.verify_coinbase_payout(modified, 10001, USER, b'', developer_script=DEVELOPER)

    def test_independent_verifier_rejects_wrong_recipient_or_total(self):
        raw, _ = miner.coinbase(1, 10001, USER, b'', b'x', developer_script=USER)
        with self.assertRaises(ValueError):
            miner.verify_coinbase_payout(raw, 10001, USER, b'', developer_script=DEVELOPER)
        raw, _ = miner.coinbase(1, 10002, USER, b'', b'x', developer_script=DEVELOPER)
        with self.assertRaisesRegex(ValueError, 'total mismatch'):
            miner.verify_coinbase_payout(raw, 10001, USER, b'', developer_script=DEVELOPER)

    def test_plan_covers_subsidy_and_fees_and_defaults_off(self):
        enabled = miner.reward_plan(5000200000, 'user-public-address', True)
        self.assertEqual(enabled['developer_satoshis'], 50002000)
        self.assertEqual(enabled['miner_satoshis'], 4950198000)
        self.assertEqual(enabled['developer_address'], miner.DEVELOPER_FEE_ADDRESS)
        disabled = miner.reward_plan(5000200000, 'user-public-address')
        self.assertFalse(disabled['developer_fee_enabled'])
        self.assertIsNone(disabled['developer_address'])
        self.assertEqual(disabled['miner_satoshis'], 5000200000)
        self.assertEqual(disabled['developer_satoshis'], 0)

    def test_disabled_policy_never_validates_or_selects_developer_address(self):
        rpc = mock.Mock()
        self.assertIsNone(miner.selected_developer_script(rpc, SimpleNamespace()))
        self.assertIsNone(miner.selected_developer_script(rpc, SimpleNamespace(developer_fee=False)))
        rpc.assert_not_called()

    def test_enabled_policy_validates_fixed_recipient_without_network_rewrite(self):
        rpc = mock.Mock(return_value={'isvalid': False})
        with self.assertRaisesRegex(ValueError, 'Developer fee address is invalid for this network'):
            miner.selected_developer_script(rpc, SimpleNamespace(developer_fee=True))
        rpc.assert_called_once_with('validateaddress', miner.DEVELOPER_FEE_ADDRESS)

    def test_cli_opt_in_is_explicit_and_fixed_recipient_has_no_override(self):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch.object(miner, 'mine', return_value=0) as run, \
                mock.patch.object(miner, 'during_work', return_value=contextlib.nullcontext()), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            base = ['mine', '--address', 'user-public-address', '--output-dir', directory]
            self.assertEqual(miner.main(base), 0)
            self.assertFalse(run.call_args.args[0].developer_fee)
            self.assertEqual(miner.main(base + ['--developer-fee']), 0)
            self.assertTrue(run.call_args.args[0].developer_fee)
            with self.assertRaises(SystemExit) as rejected:
                miner.main(base + ['--developer-address', 'replacement'])
            self.assertEqual(rejected.exception.code, 2)

    def test_opted_in_candidate_keeps_split_and_metadata_through_sigint(self):
        fixture = test_miner.LifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.args.developer_fee = True
        fixture.work['coinbasevalue'] = 5000200000
        original_rpc = fixture.fake_rpc

        def rpc(method, *arguments):
            result = original_rpc(method, *arguments)
            if method == 'validateaddress' and arguments[0] == miner.DEVELOPER_FEE_ADDRESS:
                return {'isvalid': True, 'scriptPubKey': '52'}
            return result

        fixture.fake_rpc = rpc
        self.assertEqual(fixture.run_mine(interrupt=True), 0)
        files = list(fixture.report.directory.glob('candidate-*.hex'))
        self.assertEqual(len(files), 2)
        for file in files:
            block = bytes.fromhex(file.read_text().strip())
            _, offset = test_miner.read_compact(block, 80)
            outputs = test_miner.decode_tx(block, offset)['outputs']
            self.assertEqual(outputs[:2], [(4950198000, b'\x51'), (50002000, b'\x52')])
            plan = json.loads(file.with_suffix('.json').read_text())['reward_plan']
            self.assertTrue(plan['developer_fee_enabled'])
            self.assertEqual(plan['developer_satoshis'], 50002000)
            self.assertEqual(plan['developer_address'], miner.DEVELOPER_FEE_ADDRESS)
        self.assertEqual(len(fixture.saved_at_submit), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
