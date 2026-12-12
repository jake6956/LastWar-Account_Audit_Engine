"""Source ZIP inventory and provenance come from immutable C, not the index."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_source_snapshot import build, committed_blobs, git
from validate_source_snapshot import validate


class SourceSnapshotContractTests(unittest.TestCase):
    def test_git_source_excludes_runner_bytecode(self):
        paths = committed_blobs(git("rev-parse", "HEAD").decode().strip())
        self.assertGreater(len(paths), 150)
        self.assertFalse(any("__pycache__" in x or x.endswith(".pyc") for x in paths))

    def test_workflow_builds_verified_inner_zip_not_dot_archive(self):
        body = (ROOT / ".github/workflows/validate.yml").read_text()
        for marker in ("scripts/build_source_snapshot.py", "scripts/validate_source_snapshot.py", "path: /tmp/lwai-source-", "Run complete runtime and contract test discovery"):
            self.assertIn(marker, body)
        self.assertNotIn("! .git/**", body)

    def fixture(self, directory):
        root = Path(directory) / "repo"
        root.mkdir()
        git("init", "-q", root=root)
        for name in ("one.txt", "two.txt"):
            (root / name).write_text(name, encoding="utf-8")
        git("add", ".", root=root)
        git("update-index", "--chmod=+x", "two.txt", root=root)
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixture", root=root)
        return root, git("rev-parse", "HEAD", root=root).decode().strip()

    def test_source_inventory_cannot_be_redefined_by_staged_changes(self):
        with tempfile.TemporaryDirectory() as td:
            root, sha = self.fixture(td)
            full = Path(td) / "full.zip"
            changed = Path(td) / "changed.zip"
            incomplete = Path(td) / "incomplete.zip"
            build(full, sha, root=root)
            git("rm", "--cached", "one.txt", root=root)
            (root / "new.txt").write_text("not committed", encoding="utf-8")
            git("add", "new.txt", root=root)
            build(changed, sha, root=root)
            self.assertEqual(full.read_bytes(), changed.read_bytes())
            self.assertEqual(validate(str(changed), sha, root=root), 2)
            with zipfile.ZipFile(changed) as src, zipfile.ZipFile(incomplete, "w") as dst:
                self.assertEqual(src.namelist(), ["one.txt", "two.txt"])
                self.assertEqual(src.getinfo("two.txt").external_attr >> 16, 0o100755)
                dst.writestr(src.getinfo("two.txt"), src.read("two.txt"))
            with self.assertRaisesRegex(RuntimeError, "committed Git tree paths"):
                validate(str(incomplete), sha, root=root)

    def test_dirty_bytes_and_tampered_zip_modes_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root, sha = self.fixture(td)
            full, tampered, failed = [Path(td) / name for name in ("full.zip", "tampered.zip", "failed.zip")]
            build(full, sha, root=root)
            with zipfile.ZipFile(full) as src, zipfile.ZipFile(tampered, "w") as dst:
                for info in src.infolist():
                    if info.filename == "two.txt":
                        info.external_attr = 0o120777 << 16
                    dst.writestr(info, src.read(info.filename))
            with self.assertRaisesRegex(RuntimeError, "source mode mismatch"):
                validate(str(tampered), sha, root=root)
            (root / "one.txt").write_text("modified", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "dirty committed source"):
                build(failed, sha, root=root)
            self.assertFalse(failed.exists())
            # A genuine missing committed file must fail, not shrink the inventory.
            (root / "one.txt").unlink()
            git("rm", "--cached", "one.txt", root=root)
            with self.assertRaisesRegex(RuntimeError, "missing/symlink committed source"):
                build(failed, sha, root=root)
            self.assertFalse(failed.exists())


if __name__ == "__main__":
    unittest.main()
