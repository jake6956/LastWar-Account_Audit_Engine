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
        for path in ('engine/modules/core/persistence.txt', 'engine/BOOTSTRAP_FULL.txt', 'contracts/runtime-checkpoint-recovery.md'):
            text = (ROOT/path).read_text()
            with self.subTest(path=path):
                for token in ('ABORTED', 'claimed completed effects', 'safe-to-replay evidence', 'first unresolved verification', 'prior verified writes'):
                    self.assertIn(token, text)


    def test_session_provenance_has_one_shared_owner(self):
        core = (ROOT / 'engine/modules/core/persistence.txt').read_text()
        guidance = (ROOT / 'engine/modules/core/guidance.txt').read_text()
        full = (ROOT / 'engine/BOOTSTRAP_FULL.txt').read_text()
        start, end = 'SESSION PROVENANCE', 'RUNTIME SESSION METADATA'
        lines = core.splitlines()
        exact = '\n'.join(lines[lines.index(start):lines.index(end)]).rstrip('\n')
        self.assertEqual(full.splitlines().count(start), 1)
        self.assertEqual(full.count(exact), 1)
        self.assertIn('Apply core.persistence SESSION PROVENANCE', guidance)
        for body in (core, full):
            for token in ('independent of host IDs', 'safe host exposure, user-supplied input/file only',
                          'Never solicit chat links or GUIDs for provenance', 'Host ref: observability only',
                          'identity/authentication/routing/recovery order/deduplication/idempotency/game evidence'):
                self.assertIn(token, body)

    def test_batch_boundary_has_single_runtime_owner(self):
        core = (ROOT / 'engine/modules/core/persistence.txt').read_text()
        guidance = (ROOT / 'engine/modules/core/guidance.txt').read_text()
        capsule = (ROOT / 'engine/standalone/03-state-storage-onboarding.txt').read_text()
        full = (ROOT / 'engine/BOOTSTRAP_FULL.txt').read_text()
        heading, end = 'WAITING_USER / DONE BOUNDARY', 'ACCOUNT ISOLATION'
        exact = heading + '\n' + core.split('\n' + heading + '\n', 1)[1].split('\n' + end + '\n', 1)[0].rstrip()
        self.assertEqual(core.splitlines().count(heading), 1)
        self.assertEqual(full.count(exact), 1)
        self.assertEqual(full.splitlines().count(heading), 1)
        self.assertIn('@source-section core.persistence | ' + heading + ' | ' + end, capsule)
        self.assertNotIn('\n' + heading + '\n', capsule)
        self.assertNotIn('\n' + heading + '\n', guidance)
        self.assertIn('Apply core.persistence WAITING_USER / DONE BOUNDARY', guidance)
        for clause in ('name inputs', '`reply done`', 'Await user completion before analysis',
                       'Persist WAITING_USER/exact input if durable', 'clarify before mixing',
                       'Context loss never closes'):
            self.assertIn(clause, exact)
        self.assertIn('an unambiguous equivalent', guidance)
        self.assertIn('not a new batch or unrelated question', guidance)

    def test_recovery_sections_are_exact_unique_projections(self):
        core = (ROOT / 'engine/modules/core/persistence.txt').read_text()
        adapter = (ROOT / 'engine/modules/adapters/storage.txt').read_text()
        full = (ROOT / 'engine/BOOTSTRAP_FULL.txt').read_text()
        for owner, start, end in (
            (core, 'HOT RECOVERY LEDGER / CATCH-UP', 'RECOVERY-FIRST RELOAD'),
            (core, 'RECOVERY-FIRST STARTUP', 'WAITING_USER / BATCH RECOVERY'),
            (adapter, 'AUTHORITATIVE JOURNAL RULE', 'CORE OPERATIONS'),
        ):
            lines = owner.splitlines()
            self.assertEqual(lines.count(start), 1)
            self.assertEqual(lines.count(end), 1)
            self.assertLess(lines.index(start), lines.index(end))
            exact = '\n'.join(lines[lines.index(start):lines.index(end)]).rstrip('\n')
            self.assertEqual(full.count(exact), 1)
            self.assertEqual(full.splitlines().count(start), 1)
        for mode in (core, full):
            for token in ('Never purge canonical history/Corrections by ledger TTL',
                          'workspace/release events exclude account-private values',
                          'Missing ledger: reconstruct only verified artifacts',
                          'COMMITTED only after intended durable end state verified',
                          'host_session_ref is never an idempotency key'):
                self.assertIn(token, mode)


if __name__ == '__main__':
    unittest.main()
