"""Source artifact must be exact tracked files, never a runner working-directory dump."""
from pathlib import Path
import unittest, sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from build_source_snapshot import tracked_paths
class SourceSnapshotContractTests(unittest.TestCase):
 def test_git_source_excludes_runner_bytecode(self):
  paths=tracked_paths()
  self.assertGreater(len(paths),150)
  self.assertFalse(any("__pycache__" in x or x.endswith(".pyc") for x in paths))
 def test_workflow_builds_verified_inner_zip_not_dot_archive(self):
  body=(ROOT/".github/workflows/validate.yml").read_text()
  for marker in ("scripts/build_source_snapshot.py", "scripts/validate_source_snapshot.py", "path: /tmp/lwai-source-", "Run complete runtime and contract test discovery"):
   self.assertIn(marker,body)
  self.assertNotIn("! .git/**",body)
if __name__=="__main__":unittest.main()
