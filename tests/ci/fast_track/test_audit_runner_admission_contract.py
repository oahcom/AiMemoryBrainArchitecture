#!/usr/bin/env python3
"""Stdlib-only contract unit tests for scripts/ci/audit_runner_admission.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "audit_runner_admission.py"
SUBPROCESS_TIMEOUT = 30


def _load_module():
    spec = importlib.util.spec_from_file_location(
        "audit_runner_admission_under_test",
        SCRIPT_PATH,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load_module()


class UncommentAndIndentContractTests(unittest.TestCase):
    """Verify YAML comment stripping and leading-space indentation rules."""

    def test_uncomment_strips_full_inline_comments_and_trailing_space(self) -> None:
        self.assertEqual(MOD.uncomment("# full line comment"), "")
        self.assertEqual(MOD.uncomment("   # indented comment"), "")
        self.assertEqual(
            MOD.uncomment("    runs-on: ubuntu-latest   # hosted runner  "),
            "    runs-on: ubuntu-latest",
        )
        self.assertEqual(MOD.uncomment("  build:   \t "), "  build:")

    def test_uncomment_preserves_hash_without_preceding_whitespace(self) -> None:
        self.assertEqual(MOD.uncomment("name: release#1"), "name: release#1")
        self.assertEqual(
            MOD.uncomment("value: foo#bar # real comment"),
            "value: foo#bar",
        )

    def test_uncomment_preserves_hash_inside_single_and_double_quotes(self) -> None:
        self.assertEqual(
            MOD.uncomment("runs-on: 'ubuntu-latest # literal' # trailing"),
            "runs-on: 'ubuntu-latest # literal'",
        )
        self.assertEqual(
            MOD.uncomment('runs-on: "ubuntu-latest # literal" # trailing'),
            'runs-on: "ubuntu-latest # literal"',
        )

    def test_uncomment_handles_double_quote_escapes_and_single_quote_literal_backslash(
        self,
    ) -> None:
        self.assertEqual(
            MOD.uncomment(r'name: "quoted \" # still inside" # outside'),
            r'name: "quoted \" # still inside"',
        )
        self.assertEqual(
            MOD.uncomment(r'name: "ends with slash \\" # outside'),
            r'name: "ends with slash \\"',
        )
        self.assertEqual(
            MOD.uncomment(r"name: 'literal\' # outside"),
            r"name: 'literal\'",
        )

    def test_indent_of_counts_only_leading_spaces(self) -> None:
        self.assertEqual(MOD.indent_of(""), 0)
        self.assertEqual(MOD.indent_of("jobs:"), 0)
        self.assertEqual(MOD.indent_of("  build:"), 2)
        self.assertEqual(MOD.indent_of("    runs-on: ubuntu-latest"), 4)
        self.assertEqual(MOD.indent_of("\tbuild:"), 0)
        self.assertEqual(MOD.indent_of("  \tbuild:"), 2)


class ParseJobHeadersContractTests(unittest.TestCase):
    """Verify static job header discovery under top-level jobs:."""

    def test_returns_empty_when_jobs_section_missing_commented_or_indented(
        self,
    ) -> None:
        self.assertEqual(MOD.parse_job_headers(["name: empty", "on: push"]), [])
        self.assertEqual(
            MOD.parse_job_headers(["# jobs:", "  fake:", "    runs-on: ubuntu-latest"]),
            [],
        )
        self.assertEqual(
            MOD.parse_job_headers(
                ["wrapper:", "  jobs:", "  fake:", "    runs-on: ubuntu-latest"]
            ),
            [],
        )

    def test_parses_multiple_jobs_with_inline_comments_and_single_quotes(self) -> None:
        lines = [
            "name: ci",
            "jobs: # top-level jobs",
            "  build: # first job",
            "    runs-on: ubuntu-latest",
            "  'lint-check':",
            "    runs-on: ubuntu-latest",
        ]
        self.assertEqual(
            MOD.parse_job_headers(lines),
            [
                ("build", 2, 4),
                ("lint-check", 4, 6),
            ],
        )

    def test_stops_at_next_top_level_key_but_not_at_top_level_comments(self) -> None:
        lines = [
            "name: ci",
            "jobs:",
            "  first:",
            "    runs-on: ubuntu-latest",
            "# comment at column 0 does not terminate jobs",
            "  second:",
            "    runs-on: ubuntu-latest",
            "concurrency:",
            "  group: ci-${{ github.ref }}",
            "  cancel-in-progress: true",
        ]
        self.assertEqual(
            MOD.parse_job_headers(lines),
            [
                ("first", 2, 5),
                ("second", 5, 7),
            ],
        )


class ParseRunsOnContractTests(unittest.TestCase):
    """Verify runs-on extraction and fail-closed rejection of ambiguous forms."""

    def test_inline_scalar_unquoted_single_quoted_and_inline_comment(self) -> None:
        lines_plain = ["  job:", "    runs-on: ubuntu-latest"]
        self.assertEqual(MOD.parse_runs_on(lines_plain, 0, len(lines_plain)), ["ubuntu-latest"])

        lines_quoted = ["  job:", "    runs-on: 'ubuntu-latest' # comment"]
        self.assertEqual(MOD.parse_runs_on(lines_quoted, 0, len(lines_quoted)), ["ubuntu-latest"])

    def test_block_sequence_handles_blanks_comments_and_stops_at_sibling_key(self) -> None:
        lines = [
            "  job:",
            "    runs-on: # block list",
            "",
            "      # hosted runner label",
            "      - 'ubuntu-latest' # inline comment",
            "    steps:",
            "      - run: echo ok",
        ]
        self.assertEqual(MOD.parse_runs_on(lines, 0, len(lines)), ["ubuntu-latest"])

    def test_block_sequence_returns_multiple_labels(self) -> None:
        lines = [
            "  job:",
            "    runs-on:",
            "      - self-hosted",
            "      - linux",
            "      - x64",
        ]
        self.assertEqual(
            MOD.parse_runs_on(lines, 0, len(lines)),
            ["self-hosted", "linux", "x64"],
        )

    def test_rejects_missing_and_duplicate_runs_on_as_none(self) -> None:
        missing = ["  job:", "    steps:", "      - run: echo hi"]
        self.assertIsNone(MOD.parse_runs_on(missing, 0, len(missing)))

        duplicate = [
            "  job:",
            "    runs-on: ubuntu-latest",
            "    runs-on: ubuntu-latest",
        ]
        self.assertIsNone(MOD.parse_runs_on(duplicate, 0, len(duplicate)))

    def test_rejects_empty_block_mapping_and_wrong_indentation_as_none(self) -> None:
        empty_block = [
            "  job:",
            "    runs-on:",
            "    steps:",
            "      - run: echo hi",
        ]
        self.assertIsNone(MOD.parse_runs_on(empty_block, 0, len(empty_block)))

        runner_group_mapping = [
            "  job:",
            "    runs-on:",
            "      group: ubuntu-runners",
            "      labels: ubuntu-latest",
        ]
        self.assertIsNone(
            MOD.parse_runs_on(runner_group_mapping, 0, len(runner_group_mapping))
        )

        wrong_indent_5 = [
            "  job:",
            "    runs-on:",
            "     - ubuntu-latest",
        ]
        self.assertIsNone(MOD.parse_runs_on(wrong_indent_5, 0, len(wrong_indent_5)))

        wrong_indent_8 = [
            "  job:",
            "    runs-on:",
            "        - ubuntu-latest",
        ]
        self.assertIsNone(MOD.parse_runs_on(wrong_indent_8, 0, len(wrong_indent_8)))

    def test_ignores_nested_runs_on_not_at_indent_4(self) -> None:
        nested = [
            "  job:",
            "    strategy:",
            "      runs-on: ubuntu-latest",
        ]
        self.assertIsNone(MOD.parse_runs_on(nested, 0, len(nested)))


class AuditWorkflowContractTests(unittest.TestCase):
    """Verify per-workflow fail-closed admission auditing."""

    def _audit_text(self, content: str, filename: str = "ci.yml") -> tuple[Path, int, list[str]]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / filename
            path.write_text(content, encoding="utf-8")
            count, violations = MOD.audit_workflow(path)
            return path, count, violations

    def test_accepts_inline_single_quoted_and_single_item_block_ubuntu_latest(
        self,
    ) -> None:
        workflow = (
            "name: valid\n"
            "on: [push, pull_request]\n"
            "jobs:\n"
            "  inline_job:\n"
            "    runs-on: ubuntu-latest # hosted\n"
            "    steps:\n"
            "      - run: echo 1\n"
            "  'quoted_job':\n"
            "    runs-on: 'ubuntu-latest'\n"
            "    steps:\n"
            "      - run: echo 2\n"
            "  block_job:\n"
            "    runs-on:\n"
            "      - ubuntu-latest\n"
            "    steps:\n"
            "      - run: echo 3\n"
        )
        _, count, violations = self._audit_text(workflow)
        self.assertEqual(count, 3)
        self.assertEqual(violations, [])

    def test_fails_closed_when_workflow_has_no_discoverable_jobs(self) -> None:
        for payload in ("", "# only comments\n", "name: no-jobs\non: push\n", "jobs:\n  # none\n"):
            path, count, violations = self._audit_text(payload)
            self.assertEqual(count, 0)
            self.assertEqual(violations, [f"{path}: no statically discoverable jobs"])

    def test_rejects_non_ubuntu_latest_scalars_flow_lists_and_double_quotes(
        self,
    ) -> None:
        bad_specs = [
            ("ubuntu_24", "ubuntu-24.04", "['ubuntu-24.04']"),
            ("macos", "macos-latest", "['macos-latest']"),
            ("windows", "windows-latest", "['windows-latest']"),
            ("self_hosted_scalar", "self-hosted", "['self-hosted']"),
            ("flow_self_hosted", "[self-hosted, linux]", "['[self-hosted, linux]']"),
            ("flow_ubuntu", "[ubuntu-latest]", "['[ubuntu-latest]']"),
            ("double_quoted", '"ubuntu-latest"', """['"ubuntu-latest"']"""),
            ("dynamic_expr", "${{ matrix.runner }}", "['${{ matrix.runner }}']"),
        ]
        for job_name, runs_on_expr, expected_repr in bad_specs:
            with self.subTest(job=job_name, runs_on=runs_on_expr):
                workflow = (
                    "name: bad\n"
                    "on: push\n"
                    "jobs:\n"
                    f"  {job_name}:\n"
                    f"    runs-on: {runs_on_expr}\n"
                )
                path, count, violations = self._audit_text(workflow)
                self.assertEqual(count, 1)
                self.assertEqual(
                    violations,
                    [
                        f"{path}:{job_name}: expected runs-on: ubuntu-latest; "
                        f"found {expected_repr}"
                    ],
                )

    def test_rejects_multi_label_block_even_when_ubuntu_latest_included(self) -> None:
        workflow = (
            "name: extra-label\n"
            "on: push\n"
            "jobs:\n"
            "  build:\n"
            "    runs-on:\n"
            "      - ubuntu-latest\n"
            "      - self-hosted\n"
        )
        path, count, violations = self._audit_text(workflow)
        self.assertEqual(count, 1)
        self.assertEqual(
            violations,
            [
                f"{path}:build: expected runs-on: ubuntu-latest; "
                "found ['ubuntu-latest', 'self-hosted']"
            ],
        )

    def test_rejects_missing_duplicate_reusable_and_object_runs_on(self) -> None:
        workflow = (
            "name: unsupported\n"
            "on: push\n"
            "jobs:\n"
            "  reusable_call:\n"
            "    uses: ./.github/workflows/callee.yml\n"
            "  duplicate_runs_on:\n"
            "    runs-on: ubuntu-latest\n"
            "    runs-on: ubuntu-latest\n"
            "  group_object:\n"
            "    runs-on:\n"
            "      group: corp-runners\n"
            "      labels: ubuntu-latest\n"
        )
        path, count, violations = self._audit_text(workflow)
        self.assertEqual(count, 3)
        self.assertEqual(
            violations,
            [
                f"{path}:reusable_call: runs-on is missing, dynamic, or unsupported",
                f"{path}:duplicate_runs_on: runs-on is missing, dynamic, or unsupported",
                f"{path}:group_object: runs-on is missing, dynamic, or unsupported",
            ],
        )

    def test_mixed_workflow_counts_all_jobs_and_reports_only_offenders(self) -> None:
        workflow = (
            "name: mixed\n"
            "on: pull_request\n"
            "jobs:\n"
            "  good:\n"
            "    runs-on: ubuntu-latest\n"
            "  missing:\n"
            "    steps:\n"
            "      - run: echo nope\n"
            "  bad_runner:\n"
            "    runs-on: [self-hosted, linux]\n"
        )
        path, count, violations = self._audit_text(workflow)
        self.assertEqual(count, 3)
        self.assertEqual(len(violations), 2)
        self.assertTrue(all(":good:" not in item for item in violations))
        self.assertIn(f"{path}:missing: runs-on is missing, dynamic, or unsupported", violations)
        self.assertIn(
            f"{path}:bad_runner: expected runs-on: ubuntu-latest; found ['[self-hosted, linux]']",
            violations,
        )


class MainAndCliContractTests(unittest.TestCase):
    """Verify CLI exit codes, file discovery (.yml/.yaml), and output contract."""

    def _run_cli(self, cwd: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-S", str(SCRIPT_PATH)],
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=SUBPROCESS_TIMEOUT,
            check=False,
        )

    def test_cli_exits_2_when_workflow_dir_missing_or_has_no_yaml_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_missing = self._run_cli(root)
            self.assertEqual(res_missing.returncode, 2)
            self.assertEqual(res_missing.stdout, "")
            self.assertIn(
                "::error::no workflow files found in .github/workflows",
                res_missing.stderr,
            )

            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "README.md").write_text("not a workflow\n", encoding="utf-8")
            res_empty = self._run_cli(root)
            self.assertEqual(res_empty.returncode, 2)
            self.assertEqual(res_empty.stdout, "")
            self.assertIn(
                "::error::no workflow files found in .github/workflows",
                res_empty.stderr,
            )

    def test_cli_audits_both_yml_and_yaml_and_exits_0_when_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "a.yml").write_text(
                "jobs:\n"
                "  j1:\n"
                "    runs-on: ubuntu-latest\n"
                "  j2:\n"
                "    runs-on:\n"
                "      - ubuntu-latest\n",
                encoding="utf-8",
            )
            (wf_dir / "b.yaml").write_text(
                "jobs:\n"
                "  j3:\n"
                "    runs-on: 'ubuntu-latest'\n",
                encoding="utf-8",
            )
            (wf_dir / "notes.txt").write_text("ignored\n", encoding="utf-8")

            res = self._run_cli(root)
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertEqual(res.stderr, "")
            self.assertEqual(
                res.stdout,
                "GitHub-hosted runner policy: 3 job(s) audited, 0 violation(s)\n",
            )

    def test_cli_exits_1_and_emits_error_annotations_with_yml_before_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "a.yml").write_text(
                "jobs:\n  ok:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            (wf_dir / "z.yml").write_text(
                "jobs:\n  bad:\n    runs-on: self-hosted\n",
                encoding="utf-8",
            )
            (wf_dir / "b.yaml").write_text(
                "name: empty-yaml\non: push\n",
                encoding="utf-8",
            )

            res = self._run_cli(root)
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stderr, "")
            lines = res.stdout.splitlines()
            self.assertEqual(len(lines), 3)
            self.assertEqual(
                lines[0],
                "::error::.github/workflows/z.yml:bad: expected runs-on: ubuntu-latest; found ['self-hosted']",
            )
            self.assertEqual(
                lines[1],
                "::error::.github/workflows/b.yaml: no statically discoverable jobs",
            )
            self.assertEqual(
                lines[2],
                "GitHub-hosted runner policy: 2 job(s) audited, 2 violation(s)",
            )

    def test_main_in_process_with_patched_workflow_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wf_dir = Path(tmp) / "workflows"
            wf_dir.mkdir()

            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with mock.patch.object(MOD, "WORKFLOW_DIR", wf_dir), contextlib.redirect_stdout(
                stdout_buf
            ), contextlib.redirect_stderr(stderr_buf):
                rc_empty = MOD.main()
            self.assertEqual(rc_empty, 2)
            self.assertIn(f"::error::no workflow files found in {wf_dir}", stderr_buf.getvalue())

            (wf_dir / "ok.yml").write_text(
                "jobs:\n  test:\n    runs-on: ubuntu-latest\n",
                encoding="utf-8",
            )
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()
            with mock.patch.object(MOD, "WORKFLOW_DIR", wf_dir), contextlib.redirect_stdout(
                stdout_buf
            ), contextlib.redirect_stderr(stderr_buf):
                rc_ok = MOD.main()
            self.assertEqual(rc_ok, 0)
            self.assertEqual(
                stdout_buf.getvalue(),
                "GitHub-hosted runner policy: 1 job(s) audited, 0 violation(s)\n",
            )

    def test_cli_passes_against_live_repository_workflows(self) -> None:
        res = self._run_cli(REPO_ROOT)
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        match = re.fullmatch(
            r"GitHub-hosted runner policy: (\d+) job\(s\) audited, 0 violation\(s\)\n",
            res.stdout,
        )
        self.assertIsNotNone(match, msg=f"unexpected output: {res.stdout!r}")
        assert match is not None
        self.assertGreater(int(match.group(1)), 0)


if __name__ == "__main__":
    unittest.main()
