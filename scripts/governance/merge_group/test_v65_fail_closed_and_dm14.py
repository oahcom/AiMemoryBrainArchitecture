import builtins
import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
CANDIDATE_PATH = REPO_ROOT / "scripts" / "governance" / "merge_group" / "candidate.py"
DM_CHECK_PATH = REPO_ROOT / "scripts" / "check_document_management.py"


def _load_module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TestCandidateIsolationFailClosed(unittest.TestCase):
    def test_runner_type_error_returns_exit_code_2(self):
        candidate = _load_module("candidate_under_test", CANDIDATE_PATH)

        def bad_runner(cmd=None):
            raise TypeError("simulated signature/type mismatch")

        fake_ci = types.SimpleNamespace(run_isolated_candidate=bad_runner)
        with mock.patch.dict(sys.modules, {"candidate_isolation": fake_ci}):
            rc = candidate._exec_members("echo hi", [{"number": 1, "body": "test"}], repo_dir=pathlib.Path("."), base_sha="base123", head_sha="head456")

        self.assertEqual(rc, 2)

    def test_unimportable_runner_with_working_unshare_returns_exit_code_2(self):
        candidate = _load_module("candidate_under_test", CANDIDATE_PATH)
        real_import = builtins.__import__

        def block_ci_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name == "candidate_isolation" or (
                fromlist and "candidate_isolation" in fromlist
            ):
                raise ImportError("blocked for test")
            return real_import(name, globals, locals, fromlist, level)

        probe_ok = subprocess.CompletedProcess(
            args=["unshare", "--net", "true"], returncode=0, stdout="", stderr=""
        )

        with (
            mock.patch.object(builtins, "__import__", side_effect=block_ci_import),
            mock.patch("shutil.which", return_value="/usr/bin/unshare"),
            mock.patch("subprocess.run", return_value=probe_ok) as run_mock,
        ):
            rc = candidate._exec_members("echo hi", [{"number": 1, "body": "test"}], repo_dir=pathlib.Path("."), base_sha="base123", head_sha="head456")

        self.assertEqual(rc, 2)
        for call in run_mock.call_args_list:
            self.assertEqual(call.args[0], ["unshare", "--net", "true"])

    def test_exec_members_passes_argv_and_env_to_real_run_isolated_candidate(self):
        import importlib
        import shutil
        import subprocess
        import tempfile
        from pathlib import Path
        from unittest import mock

        try:
            from scripts.governance.merge_group import candidate, candidate_isolation
        except ImportError:
            candidate = importlib.import_module("candidate")
            candidate_isolation = importlib.import_module("candidate_isolation")

        captured_exec: list[tuple[tuple, dict]] = []

        def fake_export(repo_dir, sha, dest_dir=None, *args, **kwargs):
            target = Path(dest_dir) if dest_dir is not None else Path(repo_dir) / ".fake_export"
            target.mkdir(parents=True, exist_ok=True)
            return target

        def fake_exec_runner(*args, **kwargs):
            captured_exec.append((args, kwargs))
            command = args[0]
            config_path = pathlib.Path(command[command.index("-c") + 2])
            config = __import__("json").loads(config_path.read_text(encoding="utf-8"))
            pathlib.Path(config["ready_marker"]).write_text("READY\n", encoding="utf-8")
            return subprocess.CompletedProcess(
                args=args[0] if args else [],
                returncode=0,
                stdout="",
                stderr="",
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            repo_dir = Path(tmpdir)
            with (
                mock.patch.object(
                    candidate_isolation, "export_readonly_source", side_effect=fake_export
                ),
                mock.patch.object(
                    subprocess, "run", side_effect=fake_exec_runner
                ),
                mock.patch.object(
                    candidate_isolation,
                    "run_isolated_candidate",
                    wraps=candidate_isolation.run_isolated_candidate,
                ) as spy_run,
                mock.patch.object(
                    shutil,
                    "which",
                    side_effect=lambda cmd: (
                        "/usr/bin/unshare" if cmd == "unshare" else None
                    ),
                ),
            ):
                rc = candidate._exec_members(
                    "echo hi",
                    [{"number": 1, "body": "ok"}],
                    repo_dir=repo_dir,
                    base_sha="base123",
                    head_sha="head456",
                )

        self.assertEqual(rc, 0)
        spy_run.assert_called_once_with(
            repo_dir=repo_dir,
            base_sha="base123",
            head_sha="head456",
            command=["echo", "hi"],
            source_env={"PR_NUMBER": "1", "PR_BODY": "ok"},
        )
        self.assertEqual(len(captured_exec), 1)
        call_args, call_kwargs = captured_exec[0]
        flat_cmd = list(
            call_args[0]
            if call_args
            else call_kwargs.get("args", call_kwargs.get("command", []))
        )
        self.assertIn("echo", flat_cmd)
        self.assertIn("hi", flat_cmd)
        passed_env = call_kwargs.get("env", {})
        self.assertEqual(passed_env.get("PR_NUMBER"), "1")
        self.assertEqual(passed_env.get("PR_BODY"), "ok")


class TestDocumentManagementDM14SkipOrder(unittest.TestCase):
    def test_dm14_ignores_skipped_dir_and_catches_active_dir_collision(self):
        mod = _load_module("check_document_management_under_test", DM_CHECK_PATH)

        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            gov_dir = root / "00-governance"
            skipped = gov_dir / "ignored_dir"
            skipped.mkdir(parents=True)
            (skipped / "Readme.md").write_text("a", encoding="utf-8")
            (skipped / "readme.md").write_text("b", encoding="utf-8")

            _, problems_skipped_only = mod.scan_root(
                root, "00-governance", skip=("00-governance/ignored_dir",)
            )
            self.assertEqual(
                [p for p in problems_skipped_only if "DM-14" in str(p)], []
            )

            active = gov_dir / "active_dir"
            active.mkdir(parents=True)
            (active / "Note.md").write_text("a", encoding="utf-8")
            (active / "note.md").write_text("b", encoding="utf-8")

            _, problems_with_active = mod.scan_root(
                root, "00-governance", skip=("00-governance/ignored_dir",)
            )
            self.assertTrue(
                any("DM-14" in str(p) for p in problems_with_active),
                f"Expected DM-14 collision in active_dir, got: {problems_with_active}",
            )


class TestMetadataDefectRemediationDM14(unittest.TestCase):
    BASE_FM = '---\ndocument_metadata:\n  steward: "E Owner / Architecture Governance"\n  domain: "memory-compiler"\n  role: "normative-standard"\n  lifecycle:\n    approval:\n      decision_status: "Draft"\n      approver: null\n      decision_date: null\n      approved_version: null\n      approval_scope:\n        type: "Full-document"\n      approval_applicability: "Not-Applicable-To-Current-Version"\n      evidence_reference:\n        - "Issue #3120"\n        - "Issue #1868"\n      revocation: null\n    evidence_verification:\n      verification_status: "Unverified"\n      last_verified_date: null\n      last_verification_note: "Normative Phase 1 Event Store contract frozen for Issue #3120 review; formal Owner ratification pending."\n    usage_status: "Active"\n    modification_status: "Modified"\n    supersession:\n      supersedes: []\n      supersession_reason: null\n      effective_date: null\n    archival:\n      archived_date: null\n      archived_reason: null\n      archived_reference: null\n  authority:\n    canonical_status: "Non-Canonical"\n    canonical_scope: null\n    canonical_scope_id: null\n    canonical_scope_keywords:\n      - "phase-1-event-store"\n      - "idempotency-ingress"\n      - "accepted-receipt"\n      - "commit-watermark"\n    canonical_conflict_status: "None"\n    canonical_conflict_resolution: null\n    normative_status: "Normative"\n  bilingual_counterpart:\n    source: "04-memory-compiler/phase-1-event-store-contract.md"\n    en: "04-memory-compiler/phase-1-event-store-contract.md"\n    zh-CN: "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"\n    mirrors: []\n---\n'
    HEAD_FM = '---\ndocument_metadata:\n  steward: "E Owner / Architecture Governance"\n  domain: "memory-compiler"\n  role: "normative-standard"\n  lifecycle:\n    approval:\n      decision_status: "Draft"\n      approver: null\n      decision_date: null\n      approved_version: null\n      approval_scope:\n        type: "Full-document"\n      approval_applicability: "Not-Applicable-To-Current-Version"\n      evidence_reference:\n        - "Issue #3120"\n        - "Issue #1868"\n      revocation: null\n    evidence_verification:\n      verification_status: "Unverified"\n      last_verified_date: null\n      last_verification_note: "Normative Phase 1 Event Store contract frozen for Issue #3120 review; formal Owner ratification pending."\n    usage_status: "Active"\n    modification_status: "Modified"\n    supersession:\n      supersedes: []\n      supersession_reason: null\n      effective_date: null\n    archival:\n      archived_date: null\n      archival_reason: null\n      archival_reference: null\n  authority:\n    canonical_status: "Non-Canonical"\n    canonical_scope: null\n    canonical_scope_id: null\n    canonical_scope_keywords:\n      - "phase-1-event-store"\n      - "idempotency-ingress"\n      - "accepted-receipt"\n      - "commit-watermark"\n    canonical_conflict_status: "None"\n    canonical_conflict_resolution: null\n    normative_status: "Normative"\n  bilingual_counterpart:\n    source: null\n    en: "docs/en/04-memory-compiler/phase-1-event-store-contract.md"\n    zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md"\n---\n'
    BODY = "# Phase 1 Body\n\nUnchanged normative text.\n"

    def _init_repo(self, tmp: str, base_doc: str, head_doc: str) -> tuple[pathlib.Path, str]:
        root = pathlib.Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.name", "t"], cwd=root, check=True)
        rel = "04-memory-compiler/phase-1-event-store-contract.md"
        doc_p = root / rel
        doc_p.parent.mkdir(parents=True, exist_ok=True)
        doc_p.write_bytes(base_doc.encode("utf-8"))
        subprocess.run(["git", "add", rel], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=root, check=True)
        base_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        doc_p.write_bytes(head_doc.encode("utf-8"))
        subprocess.run(["git", "add", rel], cwd=root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "head"], cwd=root, check=True)
        return root, base_sha

    def test_valid_dm02_dm12_remediation_allowed(self):
        mod = _load_module("check_document_management_dm14_rem", DM_CHECK_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root, base_sha = self._init_repo(tmp, self.BASE_FM + self.BODY, self.HEAD_FM + self.BODY)
            self.assertTrue(
                mod._is_metadata_defect_remediation(
                    root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                )
            )

    def test_body_or_crlf_change_rejected(self):
        mod = _load_module("check_document_management_dm14_rem2", DM_CHECK_PATH)
        for bad_body in (
            "# Phase 1 Body\n\nTampered text.\n",
            "# Phase 1 Body\r\n\r\nUnchanged normative text.\r\n",
        ):
            with tempfile.TemporaryDirectory() as tmp:
                root, base_sha = self._init_repo(tmp, self.BASE_FM + self.BODY, self.HEAD_FM + bad_body)
                self.assertFalse(
                    mod._is_metadata_defect_remediation(
                        root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                    )
                )

    def test_status_canonical_and_archival_value_tampering_rejected(self):
        mod = _load_module("check_document_management_dm14_rem3", DM_CHECK_PATH)
        tampered_variants = [
            self.HEAD_FM.replace('decision_status: "Draft"', 'decision_status: "Approved"', 1),
            self.HEAD_FM.replace('canonical_status: "Non-Canonical"', 'canonical_status: "Canonical"', 1),
            self.HEAD_FM.replace("archival_reason: null", 'archival_reason: "tampered"', 1),
        ]
        for bad_fm in tampered_variants:
            self.assertNotEqual(bad_fm, self.HEAD_FM)
            with tempfile.TemporaryDirectory() as tmp:
                root, base_sha = self._init_repo(tmp, self.BASE_FM + self.BODY, bad_fm + self.BODY)
                self.assertFalse(
                    mod._is_metadata_defect_remediation(
                        root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                    )
                )

    def test_clean_archive_modification_rejected(self):
        mod = _load_module("check_document_management_dm14_rem4", DM_CHECK_PATH)
        clean = self.HEAD_FM + self.BODY
        tampered = self.HEAD_FM.replace('steward: "E Owner / Architecture Governance"', 'steward: "Tampered"', 1) + self.BODY
        with tempfile.TemporaryDirectory() as tmp:
            root, base_sha = self._init_repo(tmp, clean, tampered)
            self.assertFalse(
                mod._is_metadata_defect_remediation(
                    root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                )
            )


    def test_unaffected_bilingual_counterpart_mutation_rejected(self):
        mod = _load_module("check_document_management_dm14_rem5", DM_CHECK_PATH)
        # Base has valid source: null and valid en: docs/en/..., only zh-CN is defective.
        base_partial = self.BASE_FM.replace(
            '    source: "04-memory-compiler/phase-1-event-store-contract.md"\n'
            '    en: "04-memory-compiler/phase-1-event-store-contract.md"\n',
            '    source: null\n'
            '    en: "docs/en/04-memory-compiler/phase-1-event-store-contract.md"\n',
            1,
        )
        # Mutating the unaffected en pointer must be rejected fail-closed.
        tampered_en = self.HEAD_FM.replace(
            'en: "docs/en/04-memory-compiler/phase-1-event-store-contract.md"',
            'en: "docs/en/04-memory-compiler/other-file.md"',
            1,
        )
        # Adding additional_mirrors must be rejected fail-closed.
        tampered_extra = self.HEAD_FM.replace(
            'zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md"\n---',
            'zh-CN: "docs/zh-CN/04-memory-compiler/phase-1-event-store-contract.md"\n'
            '    additional_mirrors:\n'
            '      - "docs/en/04-memory-compiler/extra.md"\n---',
            1,
        )
        for bad_fm in (tampered_en, tampered_extra):
            with tempfile.TemporaryDirectory() as tmp:
                root, base_sha = self._init_repo(
                    tmp, base_partial + self.BODY, bad_fm + self.BODY
                )
                self.assertFalse(
                    mod._is_metadata_defect_remediation(
                        root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                    )
                )

    def test_valid_source_mutation_rejected(self):
        mod = _load_module("check_document_management_dm14_rem6", DM_CHECK_PATH)
        # Mirror with valid source pointing to canonical doc, defective zh-CN.
        base_mirror = self.BASE_FM.replace(
            '    source: "04-memory-compiler/phase-1-event-store-contract.md"\n'
            '    en: "04-memory-compiler/phase-1-event-store-contract.md"\n',
            '    source: "04-memory-compiler/canonical-other.md"\n'
            '    en: null\n',
            1,
        )
        tampered_src = self.HEAD_FM.replace(
            '    source: null\n'
            '    en: "docs/en/04-memory-compiler/phase-1-event-store-contract.md"\n',
            '    source: "04-memory-compiler/hijacked.md"\n'
            '    en: null\n',
            1,
        )
        with tempfile.TemporaryDirectory() as tmp:
            root, base_sha = self._init_repo(
                tmp, base_mirror + self.BODY, tampered_src + self.BODY
            )
            self.assertFalse(
                mod._is_metadata_defect_remediation(
                    root, base_sha, "04-memory-compiler/phase-1-event-store-contract.md"
                )
            )


if __name__ == "__main__":
    unittest.main()
