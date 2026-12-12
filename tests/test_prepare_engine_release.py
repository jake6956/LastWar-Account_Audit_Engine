"""Offline candidate metadata derivation; no network, promotion or private state."""
from pathlib import Path
import copy
import json
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_engine_release import parse_reviews, plan_release, validate_release_projections, LATEST, MANIFEST, PLAN, MIGRATIONS, FULL, LOADER
from build_bootstrap_full import compile_bootstrap
from build_source_snapshot import git_blob_sha1


class ReleasePreparationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for directory in ("engine", "releases"):
            shutil.copytree(ROOT / directory, self.root / directory)
        self.latest = self.read(LATEST)
        self.base = self.latest["engine_version"]
        date, seq = self.base.rsplit(".", 1)
        self.version = f"{date}.{int(seq)+1}"
        self.args = dict(predecessor=self.base, version=self.version, kind="engine_only_test",
                         summary="Synthetic metadata-only release", tests=["test_preview_and_exact_derivation"])

    def read(self, path):
        return json.loads((self.root / path).read_text())

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_preview_and_exact_derivation(self):
        before = self.snapshot()
        first = plan_release(self.root, **self.args)
        self.assertEqual(first, plan_release(self.root, **self.args))
        self.assertEqual(before, self.snapshot())
        self.assertEqual(len(first), 7)
        self.assertEqual(json.loads(first[MANIFEST])["modules"], self.read(MANIFEST)["modules"])
        self.assertEqual(json.loads(first[PLAN])["source_module_digests"], self.read(PLAN)["source_module_digests"])
        for path, data in first.items():
            (self.root / path).write_bytes(data)
        self.assertEqual(compile_bootstrap(root=self.root).encode(), first[FULL])
        validate_release_projections(self.read(LATEST), self.read(f"releases/{self.version}.json"), self.read(MIGRATIONS))
        self.assertEqual(self.read(MIGRATIONS)["edges"][:-1], json.loads(before[MIGRATIONS])["edges"])
        self.assertEqual((self.root / f"releases/{self.base}.json").read_bytes(), before[f"releases/{self.base}.json"])
        self.assertTrue(self.read(LATEST)["migration"]["local_state_action"] == "preserve")

    def test_refuses_invalid_inputs_without_writes(self):
        for changed in (dict(version=self.base), dict(version="2026-99-99.90"), dict(predecessor="2026-01-01.1"),
                        dict(kind="schema_breaking"), dict(tests=[])):
            with self.subTest(changed=changed):
                before = self.snapshot()
                with self.assertRaises(ValueError):
                    plan_release(self.root, **{**self.args, **changed})
                self.assertEqual(before, self.snapshot())
        (self.root / f"releases/{self.version}.json").write_text("{}")
        before = self.snapshot()
        with self.assertRaises(ValueError):
            plan_release(self.root, **self.args)
        self.assertEqual(before, self.snapshot())

    def test_stale_fingerprints_not_silently_accepted(self):
        plan = self.read(PLAN)
        owner = next(iter(plan["source_module_digests"]))
        plan["source_module_digests"][owner] = "0" * 40
        (self.root / PLAN).write_text(json.dumps(plan))
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "manifest/plan fingerprint disagreement"):
            plan_release(self.root, **self.args)
        self.assertEqual(before, self.snapshot())

    def edit_module(self, owner, *, bump=True):
        entry = next(m for m in self.read(MANIFEST)["modules"] if m["module_id"] == owner)
        path = self.root / entry["path"]
        body = path.read_text()
        if bump:
            body = body.replace(f"module_version: {entry['module_version']}",
                                f"module_version: {self.version}.1", 1)
        path.write_text(body + "\nSYNTHETIC REVIEW FIXTURE\n")
        return path, git_blob_sha1(path.read_bytes())

    def test_all_module_bytes_checked_before_preparation(self):
        # core.accounts has no exact source-section in the current fallback.
        owner = "core.accounts"
        path, digest = self.edit_module(owner)
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, f"{owner}={digest}"):
            plan_release(self.root, **self.args)
        self.assertEqual(before, self.snapshot())

    def test_exact_review_derives_both_metadata_projections(self):
        owners = ("core.accounts", "core.operating")
        reviewed = {owner: self.edit_module(owner)[1] for owner in owners}
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "core.accounts") as exc:
            plan_release(self.root, **self.args)
        self.assertIn("core.operating", str(exc.exception))
        result = plan_release(self.root, **self.args, reviewed_modules=reviewed)
        self.assertEqual(result, plan_release(self.root, **self.args, reviewed_modules=reviewed))
        self.assertEqual(before, self.snapshot())
        prior = self.read(MANIFEST)
        for old, new in zip(prior["modules"], json.loads(result[MANIFEST])["modules"]):
            expected = copy.deepcopy(old)
            if old["module_id"] in owners:
                expected["module_version"] = f"{self.version}.1"
                expected["integrity"]["digest"] = reviewed[old["module_id"]]
            self.assertEqual(new, expected)
        plan = self.read(PLAN)
        self.assertEqual(json.loads(result[PLAN])["source_module_digests"],
                         {**plan["source_module_digests"], **reviewed})
        for rel, data in result.items():
            (self.root / rel).write_bytes(data)
        self.assertEqual(compile_bootstrap(root=self.root).encode(), result[FULL])

    def test_review_cannot_authorize_other_bytes_or_modules(self):
        owner = "core.accounts"
        path, digest = self.edit_module(owner)
        path.write_bytes(path.read_bytes() + b"later edit\n")
        unchanged = next(m for m in self.read(MANIFEST)["modules"] if m["module_id"] == "core.operating")
        actual = git_blob_sha1(path.read_bytes())
        before = self.snapshot()
        for review in ({owner: digest}, {"unknown": actual},
                       {owner: actual, "core.operating": unchanged["integrity"]["digest"]}):
            with self.subTest(review=review), self.assertRaises(ValueError):
                plan_release(self.root, **self.args, reviewed_modules=review)
            self.assertEqual(before, self.snapshot())

    def test_review_requires_new_version_and_unambiguous_identity(self):
        owner = "core.accounts"
        path, digest = self.edit_module(owner, bump=False)
        with self.assertRaisesRegex(ValueError, "distinct module version"):
            plan_release(self.root, **self.args, reviewed_modules={owner: digest})
        path.write_bytes(path.read_bytes() + b"\nmodule_id: other.module\n")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "ambiguous module_id"):
            plan_release(self.root, **self.args, reviewed_modules={owner: git_blob_sha1(path.read_bytes())})
        self.assertEqual(before, self.snapshot())

    def test_review_cli_requires_unique_exact_hashes(self):
        item = "core.accounts=" + "a" * 40
        self.assertEqual(parse_reviews([item]), {"core.accounts": "a" * 40})
        for values in ([item, item], ["core.accounts"], ["core.accounts=HEAD"], ["=" + "a" * 40]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                parse_reviews(values)

    def test_archive_and_migration_drift_rejected(self):
        archive = self.read(f"releases/{self.base}.json")
        migrations = self.read(MIGRATIONS)
        for key, value in (("engine_api_version", "99"), ("notes", "drift"), ("channel", "RC")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_release_projections(self.latest, {**archive, key: value}, migrations)
        for field, value in (("notes", "drift"), ("schema_from", "1.0"), ("local_state_action", "rewrite")):
            bad = copy.deepcopy(migrations)
            next(e for e in bad["edges"] if e["to"] == self.base)[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_release_projections(self.latest, archive, bad)
        bad = copy.deepcopy(migrations)
        bad["edges"].append(copy.deepcopy(next(e for e in bad["edges"] if e["to"] == self.base)))
        with self.assertRaises(ValueError):
            validate_release_projections(self.latest, archive, bad)

    def test_other_supported_predecessors_are_not_forbidden(self):
        archive = self.read(f"releases/{self.base}.json")
        migrations = self.read(MIGRATIONS)
        existing = next(e for e in migrations["edges"] if e["to"] == self.base)
        additional = {**existing, "from": migrations["edges"][0]["from"]}
        migrations["edges"].append(additional)
        validate_release_projections(self.latest, archive, migrations)
