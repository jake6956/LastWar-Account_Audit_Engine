"""Executable manifest mutation gates and no-storage startup dependency coverage."""
import sys,unittest,copy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from validate_release import validate_dag,validate_manifest_topology
MANIFEST=json.loads((ROOT/"engine/MANIFEST.json").read_text())
class ManifestHardeningTests(unittest.TestCase):
 def assertReject(self,m):
  with self.assertRaises(SystemExit):
   validate_dag(m["modules"]);validate_manifest_topology(m,m["modules"])
 def test_current_graph_valid(self):
  validate_dag(MANIFEST["modules"]);validate_manifest_topology(MANIFEST,MANIFEST["modules"])
 def test_entrypoint_must_be_mandatory(self):
  m=copy.deepcopy(MANIFEST);m["entrypoint_module"]="domain.gear-heroes-skills-ew";self.assertReject(m)
 def test_duplicate_paths_rejected(self):
  m=copy.deepcopy(MANIFEST);m["modules"][2]["path"]=m["modules"][1]["path"];self.assertReject(m)
 def test_orphan_files_rejected(self):
  m=copy.deepcopy(MANIFEST);m["modules"]=m["modules"][:-1];self.assertReject(m)
 def test_optional_activation_required(self):
  m=copy.deepcopy(MANIFEST);next(x for x in m["modules"] if x["module_id"]=="flow.onboarding").pop("activation");self.assertReject(m)
 def test_invalid_activation_value_rejected(self):
  m=copy.deepcopy(MANIFEST);next(x for x in m["modules"] if x["module_id"]=="flow.onboarding")["activation"]["intents"]=[""];self.assertReject(m)
 def test_no_storage_onboarding_path(self):
  by={x["module_id"]:x for x in MANIFEST["modules"]}
  stack=["flow.onboarding"];resolved=set()
  while stack:
   x=stack.pop()
   if x in resolved:continue
   resolved.add(x);stack+=by[x]["dependencies"]
  self.assertNotIn("adapters.storage",resolved)
  self.assertIn("core.persistence",resolved)
  self.assertIn("onboarding_required",by["flow.onboarding"]["activation"]["system_events"])
  self.assertIn("persistence_setup",by["adapters.storage"]["activation"]["system_events"])
if __name__=="__main__":unittest.main()
