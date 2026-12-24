#!/usr/bin/env python3
"""Unit and CLI contract tests for scripts/check_traceability.py."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_PATH = SCRIPTS_DIR / "check_traceability.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_traceability as mod  # noqa: E402

VALID_SHA = "a" * 40


def _valid_manifest_fields(aid: str, **overrides) -> dict:
    fields = {
        "work_item_id": aid,
        "title": "Sample work item",
        "date": "2026-12-24",
        "tracking_issue": "#42",
        "base_commit_sha": VALID_SHA,
    }
    fields.update(overrides)
    return fields


def _valid_requirement(**overrides) -> dict:
    item = {
        "requirement_id": "REQ-01",
        "authority_url": "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/42",
        "linked_docs": ["docs/spec.md"],
        "linked_work_items": ["AID-2026-001"],
        "session_acceptance": {"acceptance_state": "ACCEPTED", "evidence_refs": ["ev-1"]},
        "independent_review": {
            "required": True,
            "status": "PASSED",
            "implementation_identity": "session-impl",
            "reviewer_identity": "session-review",
            "evidence_refs": ["rev-1"],
            "blocker_reason": None,
            "exception_ref": None,
        },
    }
    item.update(overrides)
    return item


class _TempRepoTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.root = Path(self._tmpdir.name)
        (self.root / mod.WORK_ITEMS_DIR).mkdir(parents=True, exist_ok=True)
        (self.root / "00-governance").mkdir(parents=True, exist_ok=True)

    def write_text(self, rel: str, content: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        return path

    def write_registry(self, payload: object) -> Path:
        return self.write_text(str(mod.REGISTRY_PATH), json.dumps(payload))

    def write_index(self, lines: list[str]) -> Path:
        return self.write_text(str(mod.INDEX_PATH), "\n".join(lines) + "\n")

    def make_reporter(self) -> tuple[mod.Reporter, io.StringIO, io.StringIO]:
        out, err = io.StringIO(), io.StringIO()
        return mod.Reporter(out, err), out, err


class TestReporterAndParsers(_TempRepoTestCase):
    def test_reporter_error_warn_unknown_and_verdict_codes(self) -> None:
        rep, out, err = self.make_reporter()
        self.assertEqual(mod.summarize(rep, 2, 3), 0)
        self.assertIn("PASS TRACEABILITY: 2 requirements / 3 work items / 0 errors / 0 warnings", err.getvalue())

        rep.warn("advisory")
        rep.unknown("shallow db")
        self.assertEqual(rep.warnings, 2)
        self.assertTrue(rep.indeterminate)
        self.assertEqual(mod.summarize(rep, 1, 1), 2)
        self.assertIn("INCOMPLETE TRACEABILITY:", err.getvalue())

        rep.error("plain failure")
        rep.error("path failure", path="14-ai-development/work-items/AID-2026-001")
        self.assertEqual(rep.errors, 2)
        self.assertEqual(mod.summarize(rep, 1, 1), 1)
        out_lines = out.getvalue().splitlines()
        self.assertEqual(out_lines[0], "ERROR plain failure")
        self.assertEqual(out_lines[1], "001. 14-ai-development/work-items/AID-2026-001 -> ERROR path failure")

    def test_parse_registry_valid_and_failure_paths(self) -> None:
        reg = self.write_registry({"requirements": [{"requirement_id": "REQ-01"}]})
        self.assertEqual(mod.parse_registry(reg), [{"requirement_id": "REQ-01"}])

        with self.assertRaisesRegex(mod.CheckFailure, "cannot read registry"):
            mod.parse_registry(self.root / "missing.yaml")

        cases = [
            ("requirements:\n  - id: REQ-01\n", "JSON-compatible YAML subset"),
            ("[]", "registry root must be an object"),
            ('{"requirements": {}}', "registry requirements must be an array"),
            ('{"requirements": ["bad"]}', r"requirements\[0\] must be an object"),
        ]
        for raw, pattern in cases:
            bad = self.write_text("bad.yaml", raw)
            with self.assertRaisesRegex(mod.CheckFailure, pattern):
                mod.parse_registry(bad)

    def test_parse_manifest_top_level_wraps_oserror_and_value_error(self) -> None:
        with self.assertRaisesRegex(mod.CheckFailure, "cannot read manifest"):
            mod.parse_manifest_top_level(self.root / "nope.yaml")

        manifest = self.write_text("m.yaml", "work_item_id: AID-2026-001\n")
        with mock.patch.object(mod, "parse_manifest_fields", return_value={"work_item_id": "AID-2026-001"}):
            self.assertEqual(mod.parse_manifest_top_level(manifest), {"work_item_id": "AID-2026-001"})

        with mock.patch.object(mod, "parse_manifest_fields", side_effect=ValueError("bad yaml")):
            with self.assertRaisesRegex(mod.CheckFailure, "invalid manifest .* bad yaml"):
                mod.parse_manifest_top_level(manifest)

    def test_safe_repo_path_and_repo_relative_path(self) -> None:
        doc = self.write_text("docs/a.md", "ok\n")
        self.assertEqual(mod.safe_repo_path(self.root, "docs/a.md"), doc.resolve())
        self.assertEqual(mod.repo_relative_path(self.root, doc), "docs/a.md")

        for bad in ("", None, 123, "/etc/passwd", "../escape.md", "docs/../a.md"):
            self.assertIsNone(mod.safe_repo_path(self.root, bad))  # type: ignore[arg-type]

        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        ext_file = Path(outside.name) / "secret.md"
        ext_file.write_text("x\n", encoding="utf-8")
        (self.root / "docs" / "escape.md").symlink_to(ext_file)
        self.assertIsNone(mod.safe_repo_path(self.root, "docs/escape.md"))

    def test_git_object_type_paths(self) -> None:
        def _cp(rc: int, stdout: str = "") -> subprocess.CompletedProcess:
            return subprocess.CompletedProcess(["git"], rc, stdout=stdout, stderr="")

        with mock.patch.object(mod.subprocess, "run", return_value=_cp(0, "commit\n")):
            self.assertEqual(mod.git_object_type(self.root, VALID_SHA), ("commit", None))

        with mock.patch.object(mod.subprocess, "run", side_effect=[_cp(128), _cp(0, "true\n")]):
            obj, err = mod.git_object_type(self.root, VALID_SHA)
            self.assertIsNone(obj)
            self.assertIn("shallow object database", err or "")

        with mock.patch.object(mod.subprocess, "run", side_effect=[_cp(128), _cp(0, "false\n")]):
            self.assertEqual(mod.git_object_type(self.root, VALID_SHA), ("", None))

        with mock.patch.object(mod.subprocess, "run", side_effect=[_cp(128), _cp(1)]):
            obj, err = mod.git_object_type(self.root, VALID_SHA)
            self.assertIsNone(obj)
            self.assertIn("shallow state", err or "")

        with mock.patch.object(mod.subprocess, "run", side_effect=OSError("no git")):
            obj, err = mod.git_object_type(self.root, VALID_SHA)
            self.assertIsNone(obj)
            self.assertIn("cannot execute git cat-file", err or "")


class TestAcceptanceValidation(_TempRepoTestCase):
    def test_validate_acceptance_passed_and_not_required(self) -> None:
        rep, _, _ = self.make_reporter()
        mod.validate_acceptance("REQ-01", _valid_requirement(), rep)
        self.assertEqual((rep.errors, rep.warnings), (0, 0))

        item = _valid_requirement(
            independent_review={"required": False, "status": "NOT_REQUIRED", "reviewer_identity": None, "evidence_refs": []}
        )
        mod.validate_acceptance("REQ-02", item, rep)
        self.assertEqual((rep.errors, rep.warnings), (0, 0))

    def test_validate_acceptance_blocked_and_pending_states(self) -> None:
        rep, _, err = self.make_reporter()
        blocked = _valid_requirement(
            independent_review={
                "required": True,
                "status": "BLOCKED",
                "blocker_reason": "external freeze",
                "exception_ref": "EX-01",
                "implementation_identity": "impl-a",
                "reviewer_identity": None,
                "evidence_refs": [],
            }
        )
        mod.validate_acceptance("REQ-03", blocked, rep)
        self.assertEqual((rep.errors, rep.warnings), (0, 1))
        self.assertIn("explicitly BLOCKED", err.getvalue())

        pending = _valid_requirement(
            independent_review={"required": True, "status": "PENDING", "reviewer_identity": None, "evidence_refs": []}
        )
        mod.validate_acceptance("REQ-04", pending, rep)
        self.assertEqual((rep.errors, rep.warnings), (0, 2))
        self.assertIn("review is pending", err.getvalue())

    def test_validate_acceptance_negative_paths(self) -> None:
        rep, out, _ = self.make_reporter()
        bad_session = {
            "acceptance_state": "LEGACY",
            "session_acceptance": {"acceptance_state": " ", "evidence_refs": [""]},
            "independent_review": {"required": "yes", "status": "PASSED", "evidence_refs": []},
        }
        mod.validate_acceptance("REQ-10", bad_session, rep)
        text = out.getvalue()
        self.assertIn("retains legacy acceptance_state", text)
        self.assertIn("session_acceptance.acceptance_state is required", text)
        self.assertIn("session_acceptance.evidence_refs must be an array", text)
        self.assertIn("independent_review.required must be boolean", text)

        bad_passed = _valid_requirement(
            independent_review={
                "required": True,
                "status": "PASSED",
                "implementation_identity": "same-session",
                "reviewer_identity": "same-session",
                "evidence_refs": [],
                "blocker_reason": "stale",
                "exception_ref": "EX-1",
            }
        )
        rep2, out2, _ = self.make_reporter()
        mod.validate_acceptance("REQ-11", bad_passed, rep2)
        text2 = out2.getvalue()
        self.assertIn("reviewer must differ from implementation identity", text2)
        self.assertIn("PASSED requires review evidence_refs", text2)
        self.assertIn("must not retain active blocker fields", text2)

        bad_combos = [
            {"required": False, "status": "PENDING", "reviewer_identity": "r", "evidence_refs": ["e"]},
            {"required": True, "status": "NOT_REQUIRED", "evidence_refs": []},
            {"required": True, "status": "BLOCKED", "reviewer_identity": "r", "evidence_refs": ["e"]},
            {"required": True, "status": "PENDING", "reviewer_identity": "r", "evidence_refs": []},
            {"required": True, "status": "INVALID", "evidence_refs": []},
        ]
        for idx, review in enumerate(bad_combos):
            r, _, _ = self.make_reporter()
            mod.validate_acceptance(f"REQ-2{idx}", _valid_requirement(independent_review=review), r)
            self.assertGreater(r.errors, 0, msg=f"expected errors for {review}")


class TestRegistryAndManifestIdentity(_TempRepoTestCase):
    def test_validate_registry_happy_path_and_no_work_item_exemption(self) -> None:
        self.write_text("docs/spec.md", "# spec\n")
        self.write_index(["| [AID-2026-001](AID-2026-001/manifest.yaml) |"])
        self.write_text("14-ai-development/work-items/AID-2026-001/manifest.yaml", "stub\n")
        rep, _, _ = self.make_reporter()
        reqs = [
            _valid_requirement(),
            _valid_requirement(
                requirement_id="REQ-02",
                authority_url="https://github.com/oahcom/AiMemoryBrainArchitecture/issues/43",
                linked_work_items=[],
                no_work_item_yet=True,
                no_work_item_yet_reason="Planned for next sprint",
            ),
        ]
        with mock.patch.object(mod, "parse_manifest_top_level", return_value=_valid_manifest_fields("AID-2026-001")):
            rids, issues = mod.validate_registry(self.root, reqs, rep)
        self.assertEqual(rep.errors, 0)
        self.assertEqual(rids, {"REQ-01", "REQ-02"})
        self.assertEqual(issues, {"42", "43"})

    def test_validate_registry_t01_t02_t03_t07_failures(self) -> None:
        self.write_index(["# empty index"])
        rep, out, _ = self.make_reporter()
        reqs = [
            _valid_requirement(
                requirement_id="REQ-1",
                authority_url="https://example.com/issues/1",
                linked_docs=["../escape.md", "docs/missing.md"],
                linked_work_items=["BAD-ID", "AID-2026-099"],
            ),
            _valid_requirement(
                requirement_id="REQ-05",
                linked_docs="not-a-list",
                linked_work_items=[],
                no_work_item_yet=False,
                no_work_item_yet_reason="",
            ),
            _valid_requirement(
                requirement_id="REQ-05",
                authority_url="https://github.com/oahcom/AiMemoryBrainArchitecture/issues/0",
                linked_docs=[],
                linked_work_items=[],
                no_work_item_yet=True,
                no_work_item_yet_reason="   ",
            ),
        ]
        mod.validate_registry(self.root, reqs, rep)
        text = out.getvalue()
        self.assertIn("T-01 requirements[0] has invalid requirement_id", text)
        self.assertIn("T-01 duplicate requirement_id REQ-05", text)
        self.assertIn("authority_url must be a non-empty GitHub Issue URL", text)
        self.assertIn("T-02 REQ-1 has unsafe linked_docs path", text)
        self.assertIn("T-02 REQ-1 references missing document docs/missing.md", text)
        self.assertIn("T-02 REQ-05 linked_docs must be an array", text)
        self.assertIn("T-03 REQ-1 has invalid linked work item 'BAD-ID'", text)
        self.assertIn("T-03 REQ-1 links AID-2026-099", text)
        self.assertIn("T-07 REQ-05 needs linked_work_items or no_work_item_yet=true", text)

    def test_manifest_identity_standard_legacy_and_stage0(self) -> None:
        mpath = self.write_text("14-ai-development/work-items/AID-2026-014/manifest.yaml", "stub\n")
        rep, out, err = self.make_reporter()

        self.assertTrue(
            mod.manifest_identity("AID-2026-014", _valid_manifest_fields("AID-2026-014"), mpath, rep, self.root)
        )
        self.assertEqual((rep.errors, rep.warnings), (0, 0))

        legacy_fields = {"aid": "AID-2026-014", "title": "Legacy", "date": "2026-01-01"}
        self.assertTrue(mod.manifest_identity("AID-2026-014", legacy_fields, mpath, rep, self.root))
        self.assertIn("uses legacy aid identity key", err.getvalue())

        bad_legacy = {"aid": "AID-2026-999", "title": "Bad", "date": "2026-01-01"}
        self.assertFalse(mod.manifest_identity("AID-2026-999", bad_legacy, mpath, rep, self.root))
        self.assertIn("001. 14-ai-development/work-items/AID-2026-014/manifest.yaml -> ERROR", out.getvalue())

        stage0_ok = {
            "record_type": mod.STAGE_0_RECORD_TYPE,
            "work_item_id": "AID-2026-014",
            "title": "Stage 0",
            "registration_status": "REGISTERED",
            "date": "2026-01-01",
        }
        self.assertTrue(mod.manifest_identity("AID-2026-014", stage0_ok, mpath, rep, self.root))
        self.assertIn("validated Stage 0 registration record", err.getvalue())

        stage0_bad = {"record_type": mod.STAGE_0_RECORD_TYPE, "work_item_id": "AID-2026-014"}
        self.assertFalse(mod.manifest_identity("AID-2026-014", stage0_bad, mpath, rep, self.root))
        self.assertIn("T-04 Stage 0 manifest", out.getvalue())


class TestIndexManifestsAndCli(_TempRepoTestCase):
    def test_validate_index_and_manifests_t04_t05_t06(self) -> None:
        self.write_text("14-ai-development/work-items/AID-2026-001/manifest.yaml", "m1\n")
        self.write_text("14-ai-development/work-items/AID-2026-002/manifest.yaml", "m2\n")
        self.write_text("14-ai-development/work-items/AID-2026-003/manifest.yaml", "m3\n")
        for aid in ("AID-2026-004", "AID-2026-005", "AID-2026-006"):
            (self.root / mod.WORK_ITEMS_DIR / aid).mkdir()

        self.write_index([
            "| [AID-2026-001](AID-2026-001/manifest.yaml) |",
            "| [AID-2026-001](AID-2026-001/manifest.yaml) |",
            "| [AID-2026-004](AID-2026-004) |",
            "| [AID-2026-007](AID-2026-007/manifest.yaml) |",
            "| [AID-2026-008](AID-2026-001/manifest.yaml) |",
            "| [AID-2026-009](../escape/manifest.yaml) |",
            "<!-- [AID-2026-005](AID-2026-005) -->",
            "```markdown",
            "[AID-2026-006](AID-2026-006)",
            "```",
        ])

        manifest_map = {
            "AID-2026-001": _valid_manifest_fields("AID-2026-001", tracking_issue="#42", base_commit_sha=VALID_SHA),
            "AID-2026-002": _valid_manifest_fields("AID-2026-002", tracking_issue="#99", base_commit_sha="short"),
            "AID-2026-003": _valid_manifest_fields("AID-2026-003", tracking_issue="free text", base_commit_sha=None),
        }

        rep, out, err = self.make_reporter()
        with mock.patch.object(mod, "parse_manifest_top_level", side_effect=lambda p: manifest_map[p.parent.name]), \
             mock.patch.object(mod, "git_object_type", return_value=("commit", None)):
            count, ids = mod.validate_index_and_manifests(self.root, {"42"}, rep)

        self.assertEqual(count, 3)
        self.assertIn("AID-2026-001", ids)
        out_text, err_text = out.getvalue(), err.getvalue()
        self.assertIn("T-04 duplicate INDEX entry AID-2026-001", out_text)
        self.assertIn("T-04 INDEX entry AID-2026-007 has no work-item directory", out_text)
        self.assertIn("T-04 INDEX id AID-2026-008 does not match linked directory/path", out_text)
        self.assertIn("T-04 AID-2026-009 has unsafe manifest path", out_text)
        self.assertIn("T-04 AID directory AID-2026-005 has neither manifest.yaml nor INDEX entry", out_text)
        self.assertIn("T-04 AID directory AID-2026-006 has neither manifest.yaml nor INDEX entry", out_text)
        self.assertNotIn("AID-2026-004", out_text)
        self.assertIn("T-05 AID-2026-002 tracking_issue='#99'", err_text)
        self.assertIn("T-05 AID-2026-003 tracking_issue is descriptive/free text", err_text)
        self.assertIn("T-06 AID-2026-002 base_commit_sha='short'", err_text)
        self.assertIn("T-06 AID-2026-003 has no base_commit_sha", err_text)

    def test_validate_index_rejects_symlinks_and_handles_t06_git_outcomes(self) -> None:
        real_dir = self.root / "real_aid"
        real_dir.mkdir()
        (self.root / mod.WORK_ITEMS_DIR / "AID-2026-010").symlink_to(real_dir)

        aid11 = self.root / mod.WORK_ITEMS_DIR / "AID-2026-011"
        aid11.mkdir()
        (aid11 / "manifest.yaml").symlink_to(self.write_text("external.yaml", "stub\n"))

        for aid in ("AID-2026-012", "AID-2026-013", "AID-2026-014"):
            self.write_text(f"14-ai-development/work-items/{aid}/manifest.yaml", "m\n")
        self.write_index(["| [AID-2026-012](AID-2026-012/manifest.yaml) |"])

        git_outcomes = {"a" * 40: ("", None), "b" * 40: ("blob", None), "c" * 40: (None, "shallow repo")}
        shas = {"AID-2026-012": "a" * 40, "AID-2026-013": "b" * 40, "AID-2026-014": "c" * 40}

        def _fake_parse(path: Path) -> dict:
            return _valid_manifest_fields(path.parent.name, tracking_issue=123, base_commit_sha=shas[path.parent.name])

        rep, out, err = self.make_reporter()
        with mock.patch.object(mod, "parse_manifest_top_level", side_effect=_fake_parse), \
             mock.patch.object(mod, "git_object_type", side_effect=lambda _r, s: git_outcomes[s]):
            mod.validate_index_and_manifests(self.root, set(), rep)

        out_text, err_text = out.getvalue(), err.getvalue()
        self.assertIn("T-04 refusing symlink AID directory AID-2026-010", out_text)
        self.assertIn("T-04 refusing symlink manifest for AID-2026-011", out_text)
        self.assertIn("is not a string", err_text)
        self.assertIn("absent from the complete local Git object database", err_text)
        self.assertIn("resolves to blob, not a commit", err_text)
        self.assertIn("cannot verify base_commit_sha", err_text)
        self.assertTrue(rep.indeterminate)

    def test_run_check_missing_vs_malformed_registry_and_symlink_rejection(self) -> None:
        self.write_index(["# empty"])
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(mod.run_check(self.root, out, err), 1)
        self.assertIn("ERROR required registry unavailable:", out.getvalue())
        self.assertIn("FAIL TRACEABILITY: 0 requirements / 0 work items / 1 errors / 0 warnings", err.getvalue())

        self.write_text(str(mod.REGISTRY_PATH), "{not valid json")
        out2, err2 = io.StringIO(), io.StringIO()
        self.assertEqual(mod.run_check(self.root, out2, err2), 2)
        self.assertIn("WARN cannot complete traceability check:", err2.getvalue())
        self.assertIn("INCOMPLETE TRACEABILITY: 0 requirements / 0 work items / 0 errors / 1 warnings", err2.getvalue())

        real_idx = self.write_text("real_index.md", "# real\n")
        (self.root / mod.INDEX_PATH).unlink()
        (self.root / mod.INDEX_PATH).symlink_to(real_idx)
        out3, err3 = io.StringIO(), io.StringIO()
        self.assertEqual(mod.run_index_check(self.root, out3, err3), 1)
        self.assertIn("cannot complete INDEX/manifest check:", out3.getvalue())

    def test_run_index_check_and_cli_subprocess_modes(self) -> None:
        (self.root / mod.WORK_ITEMS_DIR / "AID-2026-001").mkdir()
        self.write_index(["| [AID-2026-001](AID-2026-001) |"])

        proc_idx = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), "--index-only"],
            cwd=str(self.root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", check=False,
        )
        self.assertEqual(proc_idx.returncode, 0, msg=proc_idx.stderr)
        self.assertIn("PASS TRACEABILITY: 0 requirements / 0 work items / 0 errors / 0 warnings", proc_idx.stderr)

        proc_full = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH)],
            cwd=str(self.root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", check=False,
        )
        self.assertEqual(proc_full.returncode, 1)
        self.assertIn("ERROR required registry unavailable:", proc_full.stdout)
        self.assertIn("FAIL TRACEABILITY: 0 requirements / 0 work items / 1 errors / 0 warnings", proc_full.stderr)


if __name__ == "__main__":
    unittest.main()
