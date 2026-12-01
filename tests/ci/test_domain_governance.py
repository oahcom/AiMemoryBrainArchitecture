import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lock = load_module(
    "domain_write_lock",
    "scripts/ci/check_domain_write_lock.py",
)
scheduler = load_module(
    "baseline_scheduler",
    "scripts/ci/rebuild_baseline.py",
)


def lease(pr, paths, expires="2999-01-01T00:00:00Z",
          owner="B", domain="domain-memory-domain"):
    return {
        "lease_id": "lease-%s" % pr,
        "repo": "oahcom/AiMemoryBrainArchitecture",
        "pr_number": pr,
        "owner_pr": pr,
        "owner": owner,
        "domain_ids": [domain],
        "mode": "write",
        "paths": paths,
        "base_sha": "a" * 40,
        "status": "active",
        "expires_at": expires,
    }


class PathTests(unittest.TestCase):
    def test_segment_boundary_no_conflict(self):
        self.assertFalse(lock.paths_overlap("src/a", "src/ab"))

    def test_nested_path_conflict(self):
        self.assertTrue(lock.paths_overlap("src/a", "src/a/b"))

    def test_exact_path_conflict(self):
        self.assertTrue(lock.paths_overlap("Cargo.toml", "Cargo.toml"))

    def test_unicode_casefold_and_nfc(self):
        self.assertTrue(
            lock.paths_overlap("src/École", "src/e\u0301COLE")
        )

    def test_invalid_paths(self):
        for value in (
            "", "/etc/passwd", "../secret", "src/../secret",
            "src\\file", "src/*.rs", "src/file?", "src//file",
            "C:/temp/file", "src/./file",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    lock.normalize_path(value)

    def test_duplicate_normalized_path(self):
        item = lease(1, ["src/A", "src/a"])
        with self.assertRaises(lock.InvalidMetadata):
            lock.validate_lease(item)

    def test_owner_pr_mismatch(self):
        item = lease(1, ["crates/memory-domain/src/"])
        item["owner_pr"] = 2
        with self.assertRaises(lock.InvalidMetadata):
            lock.validate_lease(item)


class DomainTests(unittest.TestCase):
    def setUp(self):
        self.domains = [
            {"id": "domain-memory-domain", "owner": "B",
             "paths": ["crates/memory-domain/"]},
            {"id": "domain-workspace", "owner": "A",
             "paths": ["Cargo.toml", "Cargo.lock"]},
            {"id": "domain-work-item-registry", "owner": "I",
             "paths": ["14-ai-development/work-items/INDEX.md"]},
        ]

    def test_crate_domain_ownership(self):
        item = lease(1, ["crates/memory-domain/src/lib.rs"])
        lock.validate_domain_ownership(item, self.domains)

    def test_cargo_toml_has_explicit_domain(self):
        item = lease(
            1, ["Cargo.toml"], owner="A", domain="domain-workspace"
        )
        lock.validate_domain_ownership(item, self.domains)

    def test_index_has_explicit_domain(self):
        item = lease(
            1, ["14-ai-development/work-items/INDEX.md"],
            owner="I", domain="domain-work-item-registry"
        )
        lock.validate_domain_ownership(item, self.domains)

    def test_unknown_domain_rejected(self):
        item = lease(1, ["crates/memory-domain/src/lib.rs"])
        item["domain_ids"] = ["unknown"]
        with self.assertRaises(lock.InvalidMetadata):
            lock.validate_domain_ownership(item, self.domains)

    def test_wrong_owner_rejected(self):
        item = lease(1, ["crates/memory-domain/src/lib.rs"], owner="A")
        with self.assertRaises(lock.InvalidMetadata):
            lock.validate_domain_ownership(item, self.domains)


class LeaseTests(unittest.TestCase):
    def test_same_domain_double_write_conflicts(self):
        a = lease(1, ["crates/memory-domain/src/"])
        b = lease(2, ["crates/memory-domain/src/lib.rs"])
        self.assertTrue(lock.paths_overlap(a["paths"][0], b["paths"][0]))

    def test_expired_lease_is_reclaimable(self):
        expired = lease(
            1, ["crates/memory-domain/src/"],
            expires="2000-01-01T00:00:00Z",
        )
        replacement = lease(2, ["crates/memory-domain/src/lib.rs"])
        self.assertFalse(
            lock.is_live(expired, lock.datetime.now(lock.timezone.utc))
        )
        self.assertTrue(
            lock.is_live(replacement, lock.datetime.now(lock.timezone.utc))
        )

    def test_old_owner_cannot_write_after_expiry(self):
        expired = lease(
            1, ["crates/memory-domain/src/"],
            expires="2000-01-01T00:00:00Z",
        )
        now = lock.datetime.now(lock.timezone.utc)
        self.assertFalse(lock.is_live(expired, now))


class EventTests(unittest.TestCase):
    def setUp(self):
        self.state = {
            "schema_version": 1,
            "revision": 0,
            "leases": [],
            "events": [],
            "dead_letters": [],
            "work_items": [
                {"work_item_id": "PARENT", "status": "MERGED",
                 "parent_work_item_id": None},
                {"work_item_id": "CHILD1", "status": "READY",
                 "parent_work_item_id": "PARENT"},
                {"work_item_id": "CHILD2", "status": "ACTIVE",
                 "parent_work_item_id": "PARENT"},
                {"work_item_id": "CHILD3", "status": "DONE",
                 "parent_work_item_id": "PARENT"},
            ],
        }
        self.event = {
            "event_type": "WORK_ITEM_MERGED",
            "work_item_id": "PARENT",
            "source_pr": 10,
            "source_sha": "a" * 40,
            "new_base": "b" * 40,
        }
        self.event["event_id"] = scheduler.event_id(
            "PARENT", "WORK_ITEM_MERGED"
        )

    def test_parent_merge_marks_ready_and_active(self):
        result = scheduler.apply_event(self.state, self.event, 0)
        self.assertEqual(result["result"], "APPLIED")
        statuses = {
            x["work_item_id"]: x["status"]
            for x in self.state["work_items"]
        }
        self.assertEqual(statuses["CHILD1"], "REBASE_REQUIRED")
        self.assertEqual(statuses["CHILD2"], "REBASE_REQUIRED")
        self.assertEqual(statuses["CHILD3"], "DONE")

    def test_duplicate_event_same_payload_is_idempotent(self):
        first = scheduler.apply_event(self.state, self.event, 0)
        revision = self.state["revision"]
        second = scheduler.apply_event(
            self.state, self.event, revision
        )
        self.assertEqual(first, second)
        self.assertEqual(self.state["revision"], revision)

    def test_same_event_id_different_payload_rejected(self):
        scheduler.apply_event(self.state, self.event, 0)
        changed = dict(self.event)
        changed["source_sha"] = "c" * 40
        result = scheduler.apply_event(
            self.state, changed, self.state["revision"]
        )
        self.assertEqual(result["result"], "REJECTED")
        self.assertEqual(
            self.state["dead_letters"][-1]["reason"],
            "EVENT_PAYLOAD_CONFLICT",
        )

    def test_unknown_work_item_goes_to_dead_letter(self):
        event = dict(self.event)
        event["work_item_id"] = "UNKNOWN"
        event["event_id"] = scheduler.event_id(
            "UNKNOWN", "WORK_ITEM_MERGED"
        )
        result = scheduler.apply_event(self.state, event, 0)
        self.assertEqual(result["result"], "REJECTED")
        self.assertEqual(
            self.state["dead_letters"][-1]["reason"],
            "UNKNOWN_WORK_ITEM",
        )

    def test_unknown_event_type_goes_to_dead_letter(self):
        event = {"event_type": "UNKNOWN", "work_item_id": "PARENT"}
        result = scheduler.apply_event(self.state, event, 0)
        self.assertEqual(result["result"], "REJECTED")
        self.assertEqual(
            self.state["dead_letters"][-1]["reason"],
            "UNKNOWN_EVENT_TYPE",
        )

    def test_cas_conflict(self):
        with self.assertRaises(scheduler.Conflict):
            scheduler.apply_event(self.state, self.event, 5)

    def test_event_id_is_deterministic(self):
        self.assertEqual(
            scheduler.event_id("PARENT", "WORK_ITEM_MERGED"),
            scheduler.event_id("PARENT", "WORK_ITEM_MERGED"),
        )


class VerifyTests(unittest.TestCase):
    def test_unexpectedly_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            import subprocess

            def git(*args):
                return subprocess.check_output(
                    ["git", *args], cwd=repo, text=True
                ).strip()

            git("init")
            git("config", "user.email", "test@example.invalid")
            git("config", "user.name", "Test")
            (repo / "kept.txt").write_text("kept\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "original base")
            original_base = git("rev-parse", "HEAD")

            (repo / "missing.txt").write_text("original\n", encoding="utf-8")
            (repo / "new.txt").write_text("new\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "original head")
            original_head = git("rev-parse", "HEAD")

            git("checkout", "--orphan", "new-base")
            for path in ("missing.txt", "new.txt"):
                p = repo / path
                if p.exists():
                    p.unlink()
            (repo / "kept.txt").write_text("kept\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "new base")
            new_base = git("rev-parse", "HEAD")

            git("checkout", "-b", "rebased")
            (repo / "new.txt").write_text("new\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-m", "rebased")
            new_head = git("rev-parse", "HEAD")

            old_cwd = Path.cwd()
            try:
                import os
                os.chdir(repo)
                report = scheduler.verify(
                    original_base, original_head,
                    new_base, new_head, [],
                )
            finally:
                os.chdir(old_cwd)

            self.assertEqual(report["result"], "FAIL")
            self.assertIn("missing.txt", report["unexpectedly_missing"])

    def test_waiver_requires_all_fields(self):
        with self.assertRaises(scheduler.Invalid):
            scheduler.verify(
                "a", "b", "c", "d",
                [{"path": "x", "reason": "reason"}],
            )


if __name__ == "__main__":
    unittest.main()
