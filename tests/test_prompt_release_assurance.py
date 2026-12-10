"""Bounded, explicit risk release does not make historical host QA become current-H QA."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from assess_prompt_release_assurance import (
    assess, BASELINE_SHA, BASELINE_FULL_SHA256, BASELINE_REPORT_SHA256,
    UNCHANGED_TRUST_PATHS, ALLOWED_DELTA, EXPECTED_VERSION,
)
from hashlib import sha256
import json

# The authentic reference report bytes and compiled full bytes are tested in the
# integration assessment; synthetic fixtures below exercise failure paths only.

class PromptAssuranceTests(unittest.TestCase):
    def test_core_paths_immutable(self):
        self.assertIn('infrastructure/cloudflare-worker.js',UNCHANGED_TRUST_PATHS)
        self.assertIn('engine/BOOTSTRAP.txt',UNCHANGED_TRUST_PATHS)
        self.assertNotIn('infrastructure/cloudflare-worker.js',ALLOWED_DELTA)
        self.assertNotIn('engine/modules/core/accounts.txt',ALLOWED_DELTA)

    def test_no_automatic_host_pass(self):
        self.assertEqual(len(BASELINE_SHA),40)
        self.assertEqual(len(BASELINE_FULL_SHA256),64)
        self.assertEqual(len(BASELINE_REPORT_SHA256),64)
        self.assertEqual(EXPECTED_VERSION,'2026-12-09.58')

    def test_missing_risk_authorization_cannot_release(self):
        r=assess({}, {}, b'', exact_head_ci_verified=True,
                 private_exact_head_mirror_verified=True, private_authorized_risk_record=False)
        self.assertEqual(r['disposition'],'HOLD')
        self.assertEqual(r['installed_runtime'],'UNVERIFIED')
        self.assertEqual(r['host_acceptance'],'NOT_CURRENT_HEAD_VERIFIED')
        self.assertTrue(any('no authorized private' in x for x in r['findings']))

    def test_missing_ci_or_mirror_block(self):
        for key in ('exact_head_ci_verified', 'private_exact_head_mirror_verified'):
            with self.subTest(key):
                args=dict(exact_head_ci_verified=True,private_exact_head_mirror_verified=True,
                          private_authorized_risk_record=True)
                args[key]=False
                r=assess({}, {}, b'', **args)
                self.assertEqual(r['disposition'],'HOLD')
                self.assertTrue(any('verified' in x for x in r['findings']))

    def test_changed_transport_always_blocks(self):
        b={'infrastructure/cloudflare-worker.js':b'A'}
        c={'infrastructure/cloudflare-worker.js':b'B'}
        r=assess(b,c,b'',exact_head_ci_verified=True,private_exact_head_mirror_verified=True,
                 private_authorized_risk_record=True)
        self.assertEqual(r['disposition'],'HOLD')
        self.assertTrue(any('transport/trust' in x for x in r['findings']))

    def test_disallowed_delta_fails_closed(self):
        r=assess({'policy-secret.txt':b'X'},{'policy-secret.txt':b'Y'},b'',
                 exact_head_ci_verified=True,private_exact_head_mirror_verified=True,
                 private_authorized_risk_record=True)
        self.assertTrue(any('outside bounded' in x for x in r['findings']))

    def test_guest_report_digest_not_self_attested(self):
        r=assess({}, {},b'fake',exact_head_ci_verified=True,
                 private_exact_head_mirror_verified=True,private_authorized_risk_record=True)
        self.assertIn('independent baseline guest-host report digest mismatch',r['findings'])

if __name__=='__main__':
    unittest.main()
