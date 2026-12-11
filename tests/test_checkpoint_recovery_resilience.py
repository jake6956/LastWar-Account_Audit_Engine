"""Synthetic checkpoint fault injection, not an actual provider/host trace."""
import unittest
from pathlib import Path
from reference_runtime import RuntimeModel

ROOT = Path(__file__).resolve().parents[1]


class CheckpointRecoveryResilienceTests(unittest.TestCase):
    def setup_checkpoint(self):
        rt = RuntimeModel()
        rt.create_account('A')
        cp = rt.create_checkpoint('C', scope='ACCOUNT', account_id='A', objective='synthetic recovery', pending_actions=['one', 'two', 'three'])
        return rt, cp

    def test_terminal_and_waiting_checkpoints_do_not_execute(self):
        for state in ('COMMITTED', 'ABORTED', 'WAITING_USER'):
            with self.subTest(state=state):
                rt, cp = self.setup_checkpoint()
                cp.status = state
                cp.pending_user_input = 'reply done' if state == 'WAITING_USER' else None
                before = rt.journal
                rt.resume_checkpoint('C', durable_probe=lambda _: self.fail('unexpected read'), apply_action=lambda _: self.fail('unexpected write'))
                self.assertEqual(cp.status, state)
                self.assertEqual(rt.journal, before)
                if state != 'WAITING_USER':
                    with self.assertRaises(RuntimeError):
                        rt.enter_waiting_user('C', 'reply done')

    def test_missing_or_wrong_account_scope_cannot_write_or_resume(self):
        for scope in ('ACCOUNT', 'AUDIT'):
            rt = RuntimeModel(); rt.create_account('A')
            before = rt.journal
            for account in (None, '', 'B'):
                with self.subTest(scope=scope, account=account), self.assertRaises(RuntimeError):
                    rt.create_checkpoint('C', scope=scope, account_id=account, objective='invalid')
            self.assertEqual(rt.checkpoints, {})
            self.assertEqual(rt.journal, before)
        rt, cp = self.setup_checkpoint(); cp.account_id = None
        with self.assertRaises(RuntimeError):
            rt.resume_checkpoint('C', durable_probe=lambda _: self.fail('unexpected read'), apply_action=lambda _: self.fail('unexpected write'))

    def test_unavailable_or_nonliteral_probe_never_authorizes_replay(self):
        def unavailable(_):
            raise OSError('read unavailable')
        for probe in (unavailable, lambda _: None, lambda _: 0, lambda _: 1, lambda _: 'False'):
            rt, cp = self.setup_checkpoint()
            rt.resume_checkpoint('C', durable_probe=probe, apply_action=lambda _: self.fail('unexpected write'))
            self.assertEqual(cp.status, 'RECOVERY_REQUIRED')
            self.assertEqual(cp.pending_actions, ['one', 'two', 'three'])
            self.assertFalse(rt.journal[-1].verified)

    def test_failure_after_each_write_stops_dependents_and_recovers_without_replay(self):
        for failed in ('one', 'two', 'three'):
            for fault in ('write_ack_lost', 'readback_unavailable', 'readback_not_verified'):
                with self.subTest(failed=failed, fault=fault):
                    rt, cp = self.setup_checkpoint(); effects = set(); calls = []; fault_active = True
                    def probe(action):
                        if fault_active and action == failed and action in effects:
                            if fault == 'readback_unavailable': raise OSError('readback lost')
                            if fault == 'readback_not_verified': return False
                        return action in effects
                    def apply(action):
                        self.assertNotIn(action, effects)
                        calls.append(action); effects.add(action)
                        if fault_active and action == failed and fault == 'write_ack_lost': raise OSError('ack lost')
                    rt.resume_checkpoint('C', durable_probe=probe, apply_action=apply)
                    index = ['one','two','three'].index(failed)
                    self.assertEqual(cp.status, 'RECOVERY_REQUIRED')
                    self.assertEqual(calls, ['one','two','three'][:index+1])
                    self.assertEqual(cp.pending_actions, ['one','two','three'][index:])
                    self.assertFalse(any(e.event_type == 'COMMIT' for e in rt.journal))
                    fault_active = False
                    rt.resume_checkpoint('C', durable_probe=probe, apply_action=apply)
                    self.assertEqual(cp.status, 'COMMITTED')
                    self.assertEqual(calls, ['one','two','three'])
                    self.assertEqual(cp.pending_actions, [])
                    self.assertEqual(cp.last_safe_point, 'three')
                    before = rt.journal
                    rt.resume_checkpoint('C', durable_probe=probe, apply_action=apply)
                    self.assertEqual(rt.journal, before)

    def test_completed_claim_conflict_blocks_dependents_not_blind_replay(self):
        rt, cp = self.setup_checkpoint()
        cp.completed_actions = ['one']; cp.pending_actions = ['two', 'three']; cp.last_safe_point = 'one'
        rt.resume_checkpoint('C', durable_probe=lambda _: False, apply_action=lambda _: self.fail('unexpected write'))
        self.assertEqual(cp.status, 'RECOVERY_REQUIRED')
        self.assertEqual(cp.pending_actions, ['two', 'three'])
        self.assertEqual(cp.last_safe_point, 'one')
        effects = {'one'}
        rt.resume_checkpoint('C', durable_probe=effects.__contains__, apply_action=effects.add)
        self.assertEqual(cp.status, 'COMMITTED')
        self.assertEqual(effects, {'one', 'two', 'three'})

    def test_owner_contract_and_compiled_recovery_preserve_semantics(self):
        for path in ('engine/modules/core/persistence.txt', 'engine/standalone/03-state-storage-onboarding.txt', 'engine/BOOTSTRAP_FULL.txt', 'contracts/runtime-checkpoint-recovery.md'):
            text = (ROOT/path).read_text()
            with self.subTest(path=path):
                for token in ('ABORTED', 'claimed completed effects', 'safe-to-replay evidence', 'first unresolved verification', 'prior verified writes'):
                    self.assertIn(token, text)


if __name__ == '__main__':
    unittest.main()
