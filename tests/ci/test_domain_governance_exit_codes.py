import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lock = load_module(
    "lock_exit_tests",
    "scripts/ci/check_domain_write_lock.py",
)
scheduler = load_module(
    "scheduler_exit_tests",
    "scripts/ci/rebuild_baseline.py",
)


def make_lease(pr, path, expiry):
    return {
        "lease_id": "lease-%d" % pr,
        "repo": "oahcom/AiMemoryBrainArchitecture",
        "pr_number": pr,
        "owner_pr": pr,
        "owner": "B",
        "domain_ids": ["domain-memory-domain"],
        "mode": "write",
        "paths": [path],
        "base_sha": "a" * 40,
        "status": "active",
        "expires_at": expiry,
    }


class LockExitCodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.domains = self.root / "domains.json"
        self.state = self.root / "state.json"
        self.domains.write_text(json.dumps({
            "schema_version": 1,
            "domains": [{
                "id": "domain-memory-domain",
                "owner": "B",
                "paths": ["crates/memory-domain/"],
            }],
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def write_state(self, leases):
        self.state.write_text(json.dumps({
            "schema_version": 1,
            "revision": 1,
            "leases": leases,
        }), encoding="utf-8")

    def check(self, pr):
        return lock.check(
            self.root, self.domains, self.state, pr, "write"
        )

    def test_same_domain_double_write_exit_one(self):
        future = (datetime.now(timezone.utc) +
                  timedelta(days=10)).isoformat()
        first = make_lease(
            101, "crates/memory-domain/src/", future
        )
        second = make_lease(
            102, "crates/memory-domain/src/lib.rs", future
        )
        self.write_state([first, second])
        self.assertEqual(self.check(102), lock.EXIT_CONFLICT)

    def test_expired_old_owner_cannot_write(self):
        past = (datetime.now(timezone.utc) -
                timedelta(days=1)).isoformat()
        old = make_lease(
            101, "crates/memory-domain/src/", past
        )
        self.write_state([old])
        with self.assertRaises(lock.InvalidMetadata):
            self.check(101)

    def test_new_owner_can_acquire_after_expiry(self):
        past = (datetime.now(timezone.utc) -
                timedelta(days=1)).isoformat()
        future = (datetime.now(timezone.utc) +
                  timedelta(days=10)).isoformat()
        old = make_lease(
            101, "crates/memory-domain/src/", past
        )
        new = make_lease(
            102, "crates/memory-domain/src/lib.rs", future
        )
        self.write_state([old, new])
        self.assertEqual(self.check(102), lock.EXIT_PASS)


class EventOrderingTests(unittest.TestCase):
    def test_parent_not_merged_is_dead_lettered(self):
        state = {
            "schema_version": 1,
            "revision": 0,
            "leases": [],
            "events": [],
            "dead_letters": [],
            "work_items": [
                {
                    "work_item_id": "PARENT",
                    "status": "ACTIVE",
                    "parent_work_item_id": None,
                },
                {
                    "work_item_id": "CHILD",
                    "status": "READY",
                    "parent_work_item_id": "PARENT",
                },
            ],
        }
        event = {
            "event_type": "WORK_ITEM_MERGED",
            "work_item_id": "PARENT",
            "source_pr": 101,
            "source_sha": "a" * 40,
            "new_base": "b" * 40,
        }
        event["event_id"] = scheduler.event_id(
            "PARENT", "WORK_ITEM_MERGED"
        )

        result = scheduler.apply_event(state, event, 0)

        self.assertEqual(result["result"], "REJECTED")
        self.assertEqual(
            state["dead_letters"][-1]["reason"],
            "PARENT_NOT_MERGED",
        )
        child = next(
            x for x in state["work_items"]
            if x["work_item_id"] == "CHILD"
        )
        self.assertEqual(child["status"], "READY")


if __name__ == "__main__":
    unittest.main()
