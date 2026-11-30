from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.ci import migrate_legacy_findings as migrator


class MigrateLegacyFindingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.work_item = (
            self.root / "14-ai-development/work-items/AID-2026-067"
        )
        self.work_item.mkdir(parents=True)
        self.manifest = self.work_item / "manifest.yaml"
        self.manifest.write_bytes(b"title: Fixture\r\n")

        self.ledger_path = self.root / "legacy-findings-ledger.json"
        self.entry = {
            "finding_id": migrator.finding_id(
                "14-ai-development/work-items/AID-2026-067/manifest.yaml",
                "top_level.repository.required",
                "/repository",
            ),
            "manifest_path": (
                "14-ai-development/work-items/AID-2026-067/manifest.yaml"
            ),
            "rule_id": "top_level.repository.required",
            "pointer": "/repository",
            "disposition": "OPEN",
        }
        self.write_ledger()

    def write_ledger(self, entries=None):
        payload = {"findings": entries if entries is not None else [self.entry]}
        self.ledger_path.write_text(
            json.dumps(payload, indent=2) + "\n",
            encoding="utf-8",
        )

    def args(self, *extra):
        return [
            "--root", str(self.root),
            "--ledger", str(self.ledger_path),
            "--aid", "AID-2026-067",
            *extra,
        ]

    def test_dry_run_does_not_write_files(self):
        before_manifest = self.manifest.read_bytes()
        before_ledger = self.ledger_path.read_bytes()
        self.assertEqual(migrator.main(self.args()), 0)
        self.assertEqual(self.manifest.read_bytes(), before_manifest)
        self.assertEqual(self.ledger_path.read_bytes(), before_ledger)

    def test_apply_requires_explicit_allowlist(self):
        argv = [
            "--root", str(self.root),
            "--ledger", str(self.ledger_path),
            "--apply",
            "--resolution-commit", "a" * 40,
            "--resolution-evidence", "PR #1",
        ]
        self.assertEqual(migrator.main(argv), 2)

    def test_non_allowlisted_rule_is_rejected(self):
        self.entry["rule_id"] = "session_evidence.ref.pattern"
        self.write_ledger()
        self.assertEqual(
            migrator.main(self.args("--only", "session_evidence.ref.pattern")),
            2,
        )

    def test_repository_value_is_inserted_deterministically(self):
        self.assertEqual(
            migrator.main(self.args(
                "--apply",
                "--resolution-commit", "a" * 40,
                "--resolution-evidence", "PR #1",
            )),
            0,
        )
        self.assertEqual(
            self.manifest.read_bytes(),
            b'repository: "oahcom/AiMemoryBrainArchitecture"\r\ntitle: Fixture\r\n',
        )
        ledger = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        migrated = ledger["findings"][0]
        self.assertEqual(migrated["disposition"], "MIGRATED")
        self.assertEqual(migrated["finding_id"], self.entry["finding_id"])
        self.assertEqual(migrated["resolution_commit"], "a" * 40)
        self.assertEqual(migrated["resolution_evidence"], "PR #1")

    def test_work_item_id_is_derived_from_directory(self):
        self.entry["rule_id"] = "top_level.work_item_id.required"
        self.entry["pointer"] = "/work_item_id"
        self.entry["finding_id"] = migrator.finding_id(
            self.entry["manifest_path"],
            self.entry["rule_id"],
            self.entry["pointer"],
        )
        self.write_ledger()
        self.assertEqual(
            migrator.main(self.args(
                "--apply",
                "--resolution-commit", "a" * 40,
                "--resolution-evidence", "PR #1",
            )),
            0,
        )
        self.assertEqual(
            self.manifest.read_bytes(),
            b"work_item_id: AID-2026-067\r\ntitle: Fixture\r\n",
        )

    def test_aid_2026_025_is_rejected(self):
        excluded_dir = (
            self.root / "14-ai-development/work-items/AID-2026-025"
        )
        excluded_dir.mkdir(parents=True)
        excluded_manifest = excluded_dir / "manifest.yaml"
        excluded_manifest.write_bytes(b"title: Fixture\r\n")
        self.entry["manifest_path"] = (
            "14-ai-development/work-items/AID-2026-025/manifest.yaml"
        )
        self.entry["rule_id"] = "top_level.work_item_id.required"
        self.entry["pointer"] = "/work_item_id"
        self.entry["finding_id"] = migrator.finding_id(
            self.entry["manifest_path"],
            self.entry["rule_id"],
            self.entry["pointer"],
        )
        self.write_ledger()

        self.assertEqual(
            migrator.main(self.args("--aid", "AID-2026-025")),
            2,
        )
        self.assertEqual(
            migrator.main(self.args(
                "--aid", "AID-2026-025",
                "--apply",
                "--resolution-commit", "b" * 40,
                "--resolution-evidence", "PR #1",
            )),
            2,
        )

    def test_equivalent_manifest_edit_migrates_pending_ledger_entry(self):
        self.manifest.write_bytes(
            b'repository: "oahcom/AiMemoryBrainArchitecture"\r\n'
            b"title: Fixture\r\n"
        )
        manifest_before = self.manifest.read_bytes()

        self.assertEqual(
            migrator.main(self.args(
                "--apply",
                "--resolution-commit", "d" * 40,
                "--resolution-evidence", "PR #3",
            )),
            0,
        )

        self.assertEqual(self.manifest.read_bytes(), manifest_before)
        ledger = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        migrated = ledger["findings"][0]
        self.assertEqual(migrated["disposition"], "MIGRATED")
        self.assertEqual(migrated["resolution_commit"], "d" * 40)
        self.assertEqual(migrated["resolution_evidence"], "PR #3")

    def test_repeat_apply_is_idempotent(self):
        apply_args = self.args(
            "--apply",
            "--resolution-commit", "a" * 40,
            "--resolution-evidence", "PR #1",
        )
        self.assertEqual(migrator.main(apply_args), 0)
        first_manifest = self.manifest.read_bytes()
        first_ledger = self.ledger_path.read_bytes()
        self.assertEqual(migrator.main(apply_args), 0)
        self.assertEqual(self.manifest.read_bytes(), first_manifest)
        self.assertEqual(self.ledger_path.read_bytes(), first_ledger)
    def test_rollback_restores_first_file_byte_for_byte(self):
        second_dir = (
            self.root / "14-ai-development/work-items/AID-2026-068"
        )
        second_dir.mkdir(parents=True)
        second_manifest = second_dir / "manifest.yaml"
        second_manifest.write_bytes(b"title: Second\r\n")

        self.entry2 = dict(self.entry)
        self.entry2["manifest_path"] = (
            "14-ai-development/work-items/AID-2026-068/manifest.yaml"
        )
        self.entry2["finding_id"] = migrator.finding_id(
            self.entry2["manifest_path"],
            self.entry2["rule_id"],
            self.entry2["pointer"],
        )
        self.write_ledger([dict(self.entry), self.entry2])

        first_before = self.manifest.read_bytes()
        second_before = second_manifest.read_bytes()
        original_write_bytes = Path.write_bytes

        def fail_on_second_manifest_write(path, data):
            if path.resolve() == second_manifest.resolve():
                raise OSError("injected second-write failure")
            return original_write_bytes(path, data)

        with mock.patch.object(
            Path, "write_bytes", new=fail_on_second_manifest_write
        ):
            self.assertEqual(
                migrator.main(self.args(
                    "--aid", "AID-2026-068",
                    "--apply",
                    "--resolution-commit", "b" * 40,
                    "--resolution-evidence", "PR #1",
                )),
                2,
            )

        self.assertEqual(self.manifest.read_bytes(), first_before)
        self.assertEqual(second_manifest.read_bytes(), second_before)

    def test_crlf_is_preserved_and_ledger_identity_is_stable(self):
        original_id = self.entry["finding_id"]
        self.manifest.write_bytes(b"title: Fixture\r\nowner: test\r\n")
        self.assertEqual(
            migrator.main(self.args(
                "--apply",
                "--resolution-commit", "c" * 40,
                "--resolution-evidence", "PR #2",
            )),
            0,
        )
        result = self.manifest.read_bytes()
        self.assertIn(b"\r\n", result)
        self.assertNotIn(b"\n", result.replace(b"\r\n", b""))
        ledger = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        self.assertEqual(ledger["findings"][0]["finding_id"], original_id)


if __name__ == "__main__":
    unittest.main()
