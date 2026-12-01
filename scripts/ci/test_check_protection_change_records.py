import json
import tempfile
import unittest
from pathlib import Path

import check_protection_change_records as checker

RECORDS_DIR = checker.RECORDS_DIR
BASELINE = checker.BASELINE_PATH
AID = "AID-2026-550"


def record_text(record_id="PCR-2026-001", **overrides):
    data = {
        "schema_version": 1,
        "record_id": record_id,
        "recorded_at": "2026-12-01T05:49:23Z",
        "change_type": "observed_drift",
        "detection": {
            "detected_at": "2026-12-01T05:20:19Z",
            "detected_by": "test harness",
            "detection_method": "unit test",
        },
        "attribution": {
            "status": "unattributable",
            "actor": None,
            "actor_identity": None,
            "source": "audit log unavailable",
            "explanation": "no attribution claimed",
        },
        "change": {
            "changed_at": None,
            "changed_at_status": "unknown",
            "before": {"contexts_count": 22, "fingerprint": None, "completeness": "partial"},
            "after": {"contexts_count": 23, "fingerprint": None, "completeness": "partial"},
            "diff": {"only_base": [], "only_live": ["New context"], "changed": []},
        },
        "governance": {
            "aid": AID,
            "pr": None,
            "authorization_status": "retrospective_unattributed",
        },
        "evidence": ["unit test evidence"],
    }
    for dotted, value in overrides.items():
        node = data
        parts = dotted.split("__")
        for part in parts[:-1]:
            node = node[part]
        node[parts[-1]] = value
    return json.dumps(data, indent=2)


def baseline_doc(contexts):
    fingerprint = {
        "contexts": list(contexts),
        "strict": True,
        "enforce_admins": True,
        "required_signatures": False,
        "required_linear_history": False,
        "allow_force_pushes": False,
        "allow_deletions": False,
        "block_creations": False,
        "required_conversation_resolution": False,
        "lock_branch": False,
        "allow_fork_syncing": False,
        "required_pull_request_reviews": None,
    }
    return {"schema_version": 4, "fingerprint": fingerprint, "summary_fingerprint": {}}


class ChangeRecordTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.records = {}
        self.baseline = baseline_doc(["A", "B"])
        self.aids = [AID]

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, records=None, baseline=None, aids=None):
        records = self.records if records is None else records
        baseline = self.baseline if baseline is None else baseline
        aids = self.aids if aids is None else aids
        records_dir = self.root / RECORDS_DIR
        records_dir.mkdir(parents=True, exist_ok=True)
        for name in list(records_dir.glob("*.yaml")):
            name.unlink()
        for name, text in records.items():
            (records_dir / name).write_bytes(text.encode("utf-8"))
        (self.root / BASELINE).parent.mkdir(parents=True, exist_ok=True)
        (self.root / BASELINE).write_bytes(json.dumps(baseline).encode("utf-8"))
        for aid in aids:
            manifest = self.root / checker.WORK_ITEMS_DIR / aid / "manifest.yaml"
            manifest.parent.mkdir(parents=True, exist_ok=True)
            manifest.write_bytes(f"work_item_id: {aid}\n".encode("utf-8"))

    def base_reader(self, base_records=None, base_baseline=None):
        base_records = {} if base_records is None else base_records
        base_baseline = (
            json.dumps(baseline_doc(["A", "B"]))
            if base_baseline is None
            else json.dumps(base_baseline)
        )
        listing = json.dumps(sorted(base_records)).encode("utf-8")

        def reader(posix_path):
            if posix_path.startswith("__list__"):
                return listing
            if posix_path == BASELINE:
                return base_baseline.encode("utf-8")
            name = posix_path.rsplit("/", 1)[-1]
            text = base_records.get(name)
            return None if text is None else text.encode("utf-8")

        return reader

    def run_check(self, **kwargs):
        return checker.check(self.root, self.base_reader(**kwargs))

    def test_clean_append_only_history_passes(self):
        self.records = {"PCR-2026-001.yaml": record_text()}
        self.write()
        code, errors = self.run_check(base_records={"PCR-2026-001.yaml": record_text()})
        self.assertEqual(code, 0, errors)

    def test_deleted_record_fails(self):
        self.records = {}
        self.write()
        code, errors = self.run_check(base_records={"PCR-2026-001.yaml": record_text()})
        self.assertEqual(code, 1)
        self.assertTrue(any("APPEND_ONLY" in e and "deleted" in e for e in errors), errors)

    def test_modified_record_fails(self):
        base_text = record_text()
        self.records = {"PCR-2026-001.yaml": base_text.replace("unit test evidence", "rewritten")}
        self.write()
        code, errors = self.run_check(base_records={"PCR-2026-001.yaml": base_text})
        self.assertEqual(code, 1)
        self.assertTrue(any("APPEND_ONLY" in e and "modified" in e for e in errors), errors)

    def test_baseline_edit_without_record_fails(self):
        self.records = {"PCR-2026-001.yaml": record_text()}
        self.baseline = baseline_doc(["A", "B", "C"])
        self.write()
        code, errors = self.run_check(
            base_records={"PCR-2026-001.yaml": record_text()},
            base_baseline=baseline_doc(["A", "B"]),
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("BASELINE_EDIT" in e for e in errors), errors)

    def test_baseline_edit_with_matching_new_record_passes(self):
        self.records = {
            "PCR-2026-001.yaml": record_text(),
            "PCR-2026-002.yaml": record_text(
                "PCR-2026-002",
                change__after__contexts_count=3,
            ),
        }
        self.baseline = baseline_doc(["A", "B", "New context"])
        self.write()
        code, errors = self.run_check(
            base_records={"PCR-2026-001.yaml": record_text()},
            base_baseline=baseline_doc(["A", "B"]),
        )
        self.assertEqual(code, 0, errors)

    def test_unattributable_record_naming_an_actor_fails(self):
        self.records = {
            "PCR-2026-001.yaml": record_text(attribution__actor="oahcom")
        }
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("must not name an actor" in e for e in errors), errors)

    def test_unattributable_record_asserting_changed_at_fails(self):
        self.records = {
            "PCR-2026-001.yaml": record_text(
                change__changed_at="2026-12-01T05:00:00Z",
                change__changed_at_status="known",
            )
        }
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("cannot assert 'changed_at'" in e for e in errors), errors)

    def test_duplicate_record_id_fails(self):
        self.records = {
            "PCR-2026-001.yaml": record_text(),
            "PCR-2026-777.yaml": record_text(),
        }
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("UNIQUE" in e for e in errors), errors)

    def test_partial_recovery_carrying_a_fingerprint_fails(self):
        record = json.loads(record_text())
        record["change"]["after"]["fingerprint"] = {"strict": True}
        self.records = {"PCR-2026-001.yaml": json.dumps(record)}
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("must not carry a fingerprint" in e for e in errors), errors)

    def test_new_record_citing_a_missing_manifest_fails(self):
        self.records = {"PCR-2026-001.yaml": record_text()}
        self.aids = []
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("does not exist" in e for e in errors), errors)

    def test_approved_change_without_aid_fails(self):
        self.records = {
            "PCR-2026-001.yaml": record_text(
                governance__aid=None,
                governance__authorization_status="approved_with_aid",
            )
        }
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("must cite an AID" in e for e in errors), errors)

    def test_empty_records_directory_fails(self):
        self.write()
        code, errors = self.run_check()
        self.assertEqual(code, 1)
        self.assertTrue(any("no change records present" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
