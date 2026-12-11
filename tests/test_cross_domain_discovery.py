"""Synthetic dispatch/coverage witnesses; not a semantic classifier or host execution."""
import json
import unittest
from pathlib import Path
from test_decision_comparison import compare

ROOT = Path(__file__).resolve().parents[1]
MODULES = {m['module_id']: m for m in json.loads((ROOT/'engine/MANIFEST.json').read_text())['modules']}


def select_material(intents, loaded=(), unavailable=()):
    """Caller supplies evidenced semantic categories, not raw user wording."""
    active = set(loaded)
    missing = set()
    def visit(mid):
        if mid in active or mid in missing:
            return
        if mid in unavailable:
            missing.add(mid)
            return
        for dep in MODULES[mid]['dependencies']:
            visit(dep)
        if any(dep not in active for dep in MODULES[mid]['dependencies']):
            missing.add(mid)
        else:
            active.add(mid)
    for mid, module in MODULES.items():
        if module['required'] or set(intents).intersection(module.get('activation', {}).get('intents', [])):
            visit(mid)
    return active, missing


class CrossDomainDiscoveryTests(unittest.TestCase):
    def test_material_evidence_expands_initial_scope_not_all_modules(self):
        initial, missing = select_material(['hero optimization'])
        self.assertFalse(missing)
        self.assertIn('domain.gear-heroes-skills-ew', initial)
        self.assertNotIn('domain.research-drone-progression', initial)
        expanded, missing = select_material(['research'], initial)
        self.assertFalse(missing)
        self.assertTrue(initial < expanded)
        self.assertIn('domain.research-drone-progression', expanded)
        self.assertNotIn('domain.season-stores-paid', expanded)
        self.assertEqual(select_material(['research'], expanded), (expanded, set()))

    def test_material_unavailable_capability_blocks_coverage(self):
        active, missing = select_material(['research'], unavailable=['domain.research-drone-progression'])
        self.assertIn('domain.research-drone-progression', missing)
        self.assertNotIn('domain.research-drone-progression', active)
        self.assertEqual(compare(('hero',), [{'hero': 2}], coverage_verified=not missing, objective_resolved=True)[0], 'EVIDENCE_REQUIRED')

    def test_research_discovery_changes_winner(self):
        flags = dict(coverage_verified=True, objective_resolved=True)
        self.assertEqual(compare(('hero','hold'), [{'hero':2,'hold':1}], **flags)[1], ('hero',))
        self.assertEqual(compare(('hero','hold','research'), [{'hero':2,'hold':1,'research':3}], **flags)[1], ('research',))
        # A supported changed premise reopens the comparison rather than treating a prior winner as evidence.
        self.assertEqual(compare(('hero','hold','research'), [{'hero':4,'hold':1,'research':3}], **flags)[1], ('hero',))

    def test_exact_owner_projection_and_dispatch_handoff(self):
        owner=(ROOT/'engine/modules/core/recommendation-governance.txt').read_text()
        full=(ROOT/'engine/BOOTSTRAP_FULL.txt').read_text()
        section=owner.split('\nDISCOVERY / ADAPTIVE COMPARISON\n',1)[1].split('\nPROACTIVE CERTAINTY\n',1)[0].strip()
        self.assertEqual(full.count('DISCOVERY / ADAPTIVE COMPARISON\n'+section),1)
        for clause in ('provisional','current global evidence','explicit scope','cross-domain combinations','newly relevant capabilities','confounders','single outcome does not establish causation','existing private state','NO FALSE WINNER'):
            self.assertIn(clause, section)
        dispatcher=(ROOT/'engine/modules/release/dispatcher.txt').read_text()
        self.assertIn('newly material semantic work categories',dispatcher)
        self.assertIn('rather than certifying coverage',dispatcher)
        self.assertTrue(MODULES['core.recommendation-governance']['required'])
        self.assertTrue(MODULES['release.dispatcher']['required'])

if __name__ == '__main__':
    unittest.main()
