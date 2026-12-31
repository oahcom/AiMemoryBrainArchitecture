"""Stdlib-only contract unit tests for scripts/check_declared_check_contexts.py."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_declared_check_contexts as checker

SCRIPT_PATH = SCRIPTS_DIR / "check_declared_check_contexts.py"

BASE_WORKFLOW = (
    "name: CI Gates\n"
    "on: pull_request\n"
    "jobs:\n"
    "  fmt:\n"
    "    name: Rust format (hard gate)\n"
    "    runs-on: ubuntu-latest\n"
    "    steps:\n"
    "      - name: Run rustfmt\n"
    "        run: true\n"
    "  audit:\n"
    "    runs-on: ubuntu-latest\n"
    "    steps:\n"
    "      - run: true\n"
)


def _make_doc(contexts: list[str], *, fence_lang: str = "text") -> str:
    body = "\n".join(contexts)
    return (
        "# PR-GOVERNANCE-001\n\n"
        "<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->\n"
        f"```{fence_lang}\n"
        f"{body}\n"
        "```\n"
    )


class _FakeHttpResponse:
    def __init__(self, payload: object) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def __enter__(self) -> _FakeHttpResponse:
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return self._raw


class HelperParsingContractTests(unittest.TestCase):
    def test_strip_yaml_comment_respects_quotes_and_whitespace(self) -> None:
        self.assertEqual(checker.strip_yaml_comment("# full line comment"), "")
        self.assertEqual(checker.strip_yaml_comment("jobs:  # trailing"), "jobs:  ")
        self.assertEqual(checker.strip_yaml_comment("jobs:\t# tab comment"), "jobs:\t")
        self.assertEqual(
            checker.strip_yaml_comment('    name: "Build #7"  # trailing'),
            '    name: "Build #7"  ',
        )
        self.assertEqual(
            checker.strip_yaml_comment("    name: 'Check #3' # note"),
            "    name: 'Check #3' ",
        )
        self.assertEqual(
            checker.strip_yaml_comment("    name: Gate#NoSpace"),
            "    name: Gate#NoSpace",
        )
        multi = "a: 1 # c1\n# c2\nb: 2"
        self.assertEqual(len(checker.strip_yaml_comments(multi).splitlines()), 3)

    def test_declared_contexts_parsing_and_missing_cases(self) -> None:
        doc = (
            "Intro\n"
            "  <!-- declared-check-contexts: v2 -->\n"
            "Some prose before fence\n"
            "```text\n"
            "  Gate A  \n"
            "\n"
            "Gate B\n"
            "```\n"
            "Ignored After Fence\n"
        )
        self.assertEqual(checker.declared_contexts(doc), ["Gate A", "Gate B"])
        self.assertIsNone(checker.declared_contexts("# No marker here\n```text\nA\n```\n"))
        self.assertIsNone(checker.declared_contexts("<!-- declared-check-contexts -->\nNo fence\n"))
        self.assertIsNone(
            checker.declared_contexts("<!-- declared-check-contexts -->\n```text\n   \n```\n")
        )

    def test_produced_contexts_handles_comments_quotes_and_section_end(self) -> None:
        wf = (
            "name: Top\n"
            "jobs:  # inline comment\n"
            "    name: OrphanBeforeAnyJob\n"
            "  # commented_job:\n"
            "  #   name: Commented Gate\n"
            "  alpha:\n"
            '    name: "Gate #1"  # display name with hash\n'
            "    steps:\n"
            "      - name: Step Name Must Not Count\n"
            "  beta:\n"
            "    name: 'Single Quoted'\n"
            "  gamma:\n"
            "    runs-on: ubuntu-latest\n"
            "env:\n"
            "  not_a_job:\n"
            "    name: Must Not Be Collected\n"
        )
        found = checker.produced_contexts(wf)
        self.assertEqual(found, {"alpha", "Gate #1", "beta", "Single Quoted", "gamma"})
        self.assertNotIn("OrphanBeforeAnyJob", found)
        self.assertNotIn("commented_job", found)
        self.assertNotIn("Commented Gate", found)
        self.assertNotIn("Step Name Must Not Count", found)
        self.assertNotIn("not_a_job", found)
        self.assertNotIn("Must Not Be Collected", found)

    def test_workflow_files_collects_sorted_yml_and_yaml_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wf_dir = Path(tmp)
            (wf_dir / "z.yml").write_text("", encoding="utf-8")
            (wf_dir / "a.yaml").write_text("", encoding="utf-8")
            (wf_dir / "m.yml").write_text("", encoding="utf-8")
            (wf_dir / "notes.txt").write_text("", encoding="utf-8")
            (wf_dir / "config.json").write_text("{}", encoding="utf-8")
            names = [p.name for p in checker.workflow_files(wf_dir)]
            self.assertEqual(names, ["a.yaml", "m.yml", "z.yml"])


class BranchResolutionAndFetchContractTests(unittest.TestCase):
    def test_is_protected_branch_patterns(self) -> None:
        self.assertTrue(checker.is_protected_branch("main"))
        self.assertTrue(checker.is_protected_branch("release/2026-12-24"))
        self.assertTrue(checker.is_protected_branch("release/hotfix-1"))
        self.assertFalse(checker.is_protected_branch("MAIN"))
        self.assertFalse(checker.is_protected_branch("feature/release/1"))
        self.assertFalse(checker.is_protected_branch("release"))

    def test_resolve_target_branches_explicit_and_env(self) -> None:
        self.assertEqual(
            checker.resolve_target_branches([" main ", "release/2026-12-24", "main", "  "]),
            ["main", "release/2026-12-24"],
        )
        self.assertEqual(checker.resolve_target_branches(["", "   "]), ["main"])

        with mock.patch.dict(os.environ, {"GITHUB_BASE_REF": "release/2026-12-24"}, clear=False):
            self.assertEqual(checker.resolve_target_branches(None), ["main", "release/2026-12-24"])
        with mock.patch.dict(os.environ, {"GITHUB_BASE_REF": "main"}, clear=False):
            self.assertEqual(checker.resolve_target_branches(None), ["main"])
        with mock.patch.dict(os.environ, {"GITHUB_BASE_REF": "feature/dev"}, clear=False):
            self.assertEqual(checker.resolve_target_branches(None), ["main"])
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(checker.resolve_target_branches(None), ["main"])

    def test_fetch_protected_contexts_url_headers_and_token_precedence(self) -> None:
        captured: list[object] = []

        def fake_urlopen(req: object, timeout: int = 20) -> _FakeHttpResponse:
            captured.append((req, timeout))
            return _FakeHttpResponse(
                {"protection": {"required_status_checks": {"contexts": ["gate-a", "gate-b"]}}}
            )

        with mock.patch.dict(
            os.environ,
            {"GITHUB_API_URL": "https://api.example.test/", "GITHUB_TOKEN": "tok-primary", "GH_TOKEN": "tok-fb"},
            clear=True,
        ), mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = checker.fetch_protected_contexts(repo="org/repo", branch="release/2026-12-24", timeout=15)

        self.assertEqual(res, ["gate-a", "gate-b"])
        req, timeout = captured[0]
        self.assertEqual(timeout, 15)
        self.assertEqual(
            req.full_url,
            "https://api.example.test/repos/org/repo/branches/release%2F2026-12-24",
        )
        self.assertEqual(req.get_header("Authorization"), "Bearer tok-primary")
        self.assertEqual(req.get_header("Accept"), "application/vnd.github+json")
        self.assertEqual(req.get_header("User-agent"), "declared-check-contexts")

        captured.clear()
        with mock.patch.dict(os.environ, {"GH_TOKEN": "tok-gh"}, clear=True), mock.patch(
            "urllib.request.urlopen", side_effect=fake_urlopen
        ):
            checker.fetch_protected_contexts(api="https://api.github.com/")
        self.assertEqual(captured[0][0].get_header("Authorization"), "Bearer tok-gh")

        captured.clear()
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch(
            "urllib.request.urlopen", side_effect=fake_urlopen
        ):
            checker.fetch_protected_contexts(api="https://api.github.com")
        self.assertIsNone(captured[0][0].get_header("Authorization"))

    def test_fetch_protected_contexts_rejects_malformed_payload(self) -> None:
        bad_payloads = [
            {"protection": {"required_status_checks": {"contexts": "not-a-list"}}},
            {"protection": {"required_status_checks": {"contexts": ["ok", 123]}}},
        ]
        for payload in bad_payloads:
            with mock.patch(
                "urllib.request.urlopen", return_value=_FakeHttpResponse(payload)
            ):
                with self.assertRaises(ValueError):
                    checker.fetch_protected_contexts(api="https://api.github.com")

        with mock.patch("urllib.request.urlopen", return_value=_FakeHttpResponse({})):
            with self.assertRaises(KeyError):
                checker.fetch_protected_contexts(api="https://api.github.com")


class MainAndCliContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def _write_repo(
        self,
        *,
        declared: list[str] | None = None,
        workflows: dict[str, str] | None = None,
        doc_override: str | None = None,
    ) -> None:
        if doc_override is not None:
            doc = self.root / checker.DOC_PATH
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(doc_override, encoding="utf-8")
        elif declared is not None:
            doc = self.root / checker.DOC_PATH
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(_make_doc(declared), encoding="utf-8")

        if workflows is not None:
            wf_dir = self.root / checker.WORKFLOWS
            wf_dir.mkdir(parents=True, exist_ok=True)
            for name, content in workflows.items():
                (wf_dir / name).write_text(content, encoding="utf-8")

    def _run_main(
        self,
        *,
        protection: object = None,
        branches: list[str] | None = None,
    ) -> tuple[int, str]:
        err = io.StringIO()
        with mock.patch.dict(os.environ, {"GITHUB_BASE_REF": ""}, clear=False), redirect_stdout(
            io.StringIO()
        ), redirect_stderr(err):
            rc = checker.main(self.root, protection=protection, branches=branches)
        return rc, err.getvalue()

    def test_incomplete_on_missing_doc_block_or_workflows(self) -> None:
        self._write_repo(workflows={"ci.yml": BASE_WORKFLOW})
        rc, err = self._run_main(protection=["audit"])
        self.assertEqual(rc, 2)
        self.assertIn("declaring document is absent", err)

        self._write_repo(doc_override="# Governance\nNo block\n", workflows={"ci.yml": BASE_WORKFLOW})
        rc, err = self._run_main(protection=["audit"])
        self.assertEqual(rc, 2)
        self.assertIn("no declared-context block found", err)

        with tempfile.TemporaryDirectory() as empty_tmp:
            empty_root = Path(empty_tmp)
            doc = empty_root / checker.DOC_PATH
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(_make_doc(["audit"]), encoding="utf-8")
            buf = io.StringIO()
            with redirect_stderr(buf):
                rc_empty = checker.main(empty_root, protection=["audit"])
            self.assertEqual(rc_empty, 2)
            self.assertIn("no workflows under", buf.getvalue())

    def test_single_branch_pass_subset_and_yaml_merge(self) -> None:
        extra_wf = "jobs:\n  extra_job:\n    name: Extra YAML Gate\n"
        self._write_repo(
            declared=["Rust format (hard gate)", "audit", "Extra YAML Gate"],
            workflows={"a.yml": BASE_WORKFLOW, "b.yaml": extra_wf},
        )
        rc, err = self._run_main(protection=["audit"])
        self.assertEqual(rc, 0, err)
        self.assertIn("DECLARED CHECK CONTEXTS: PASS", err)
        self.assertIn("declared=3 required=1", err)

    def test_single_branch_violations_unproduced_duplicate_and_undocumented(self) -> None:
        self._write_repo(
            declared=["Rust format (hard gate)", "Missing Job"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        rc, err = self._run_main(protection=["Rust format (hard gate)"])
        self.assertEqual(rc, 1)
        self.assertIn("'Missing Job'", err)
        self.assertIn("1 of 2 unproduced", err)

        self._write_repo(
            declared=["audit", "audit"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        rc, err = self._run_main(protection=["audit"])
        self.assertEqual(rc, 1)
        self.assertIn("more than once", err)
        self.assertIn("1 duplicated", err)

        self._write_repo(
            declared=["audit"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        rc, err = self._run_main(protection=["audit", "Undocumented Gate"])
        self.assertEqual(rc, 1)
        self.assertIn("main requires 'Undocumented Gate'", err)
        self.assertIn("DECLARED CHECK CONTEXTS: VIOLATION", err)

    def test_single_branch_invalid_protection_and_incomplete_precedence(self) -> None:
        self._write_repo(
            declared=["Ghost Context"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        for bad in ([], "not-a-list", ["audit", 42]):
            rc, err = self._run_main(protection=bad)
            self.assertEqual(rc, 2, f"expected 2 for {bad!r}: {err}")
            self.assertIn("INCOMPLETE", err)
            self.assertNotIn("Ghost Context", err)

        with mock.patch.object(
            checker, "fetch_protected_contexts", side_effect=OSError("api down")
        ):
            rc, err = self._run_main(protection=None)
        self.assertEqual(rc, 2)
        self.assertIn("OSError: api down", err)
        self.assertNotIn("Ghost Context", err)

    def test_multi_branch_dict_validation_pass_violation_and_incomplete(self) -> None:
        self._write_repo(
            declared=["Rust format (hard gate)", "audit"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        rc, err = self._run_main(protection={})
        self.assertEqual(rc, 2)
        self.assertIn("branch protection mapping is empty", err)

        for bad_val in (None, [], "bad", ["audit", 99]):
            rc, err = self._run_main(protection={"main": ["audit"], "release/2026-12-24": bad_val})
            self.assertEqual(rc, 2)
            self.assertIn("release/2026-12-24", err)

        rc, err = self._run_main(
            protection={"main": ["Rust format (hard gate)", "audit"], "release/2026-12-24": ["audit"]}
        )
        self.assertEqual(rc, 0, err)
        self.assertIn("across 2 branch(es)", err)
        self.assertIn("DECLARED CHECK CONTEXTS: PASS", err)

        rc, err = self._run_main(
            protection={"main": ["audit"], "release/2026-12-24": ["audit", "Release Gate"]}
        )
        self.assertEqual(rc, 1)
        self.assertIn("release/2026-12-24 requires 'Release Gate'", err)
        self.assertIn("DECLARED CHECK CONTEXTS: VIOLATION", err)

    def test_multi_branch_dict_rejects_unproduced_and_duplicate_declarations(self) -> None:
        self._write_repo(declared=["audit", "NoSuchJob"], workflows={"ci.yml": BASE_WORKFLOW})
        rc, err = self._run_main(protection={"main": ["audit"], "release/2026-12-24": ["audit"]})
        self.assertEqual(rc, 1)
        self.assertIn("'NoSuchJob'", err)

        self._write_repo(declared=["audit", "audit"], workflows={"ci.yml": BASE_WORKFLOW})
        rc, err = self._run_main(protection={"main": ["audit"], "release/2026-12-24": ["audit"]})
        self.assertEqual(rc, 1)
        self.assertIn("more than once", err)

    def test_multi_branch_fetch_path_and_failure(self) -> None:
        self._write_repo(
            declared=["Rust format (hard gate)", "audit"],
            workflows={"ci.yml": BASE_WORKFLOW},
        )
        payloads = {
            "main": ["Rust format (hard gate)", "audit"],
            "release/2026-12-24": ["audit"],
        }
        with mock.patch.object(
            checker, "fetch_protected_contexts", side_effect=lambda branch="main": payloads[branch]
        ):
            rc, err = self._run_main(branches=["main", "release/2026-12-24"])
        self.assertEqual(rc, 0, err)
        self.assertIn("across 2 branch(es)", err)

        def fail_release(branch: str = "main") -> list[str]:
            if branch == "release/2026-12-24":
                raise RuntimeError("http 503")
            return ["audit"]

        with mock.patch.object(checker, "fetch_protected_contexts", side_effect=fail_release):
            rc, err = self._run_main(branches=["main", "release/2026-12-24"])
        self.assertEqual(rc, 2)
        self.assertIn("release/2026-12-24", err)
        self.assertIn("RuntimeError: http 503", err)

    def test_validate_branch_protection_direct_error_cases(self) -> None:
        buf = io.StringIO()
        with redirect_stderr(buf):
            self.assertEqual(checker._validate_branch_protection("main", None, ["a"], {"a"}), 2)
            self.assertEqual(checker._validate_branch_protection("main", [], ["a"], {"a"}), 2)
            self.assertEqual(checker._validate_branch_protection("main", [1], ["a"], {"a"}), 2)
            self.assertEqual(checker._validate_branch_protection("main", ["a"], ["a"], set()), 1)
            self.assertEqual(checker._validate_branch_protection("main", ["a"], ["a"], {"a"}), 0)
        self.assertIn("no job in .github/workflows produces it", buf.getvalue())

    def test_parse_cli_and_subprocess_isolated_mode(self) -> None:
        self.assertEqual(checker._parse_cli([]), (None, None))
        self.assertEqual(
            checker._parse_cli(["/tmp/repo", "--branch", "main", "--branch", "release/2026-12-24"]),
            ("/tmp/repo", ["main", "release/2026-12-24"]),
        )
        proc = subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH), str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("INCOMPLETE: declaring document is absent", proc.stderr)


if __name__ == "__main__":
    unittest.main()
