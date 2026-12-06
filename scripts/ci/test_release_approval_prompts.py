#!/usr/bin/env python3
"""Regression tests for release approval prompt behavior (Issues #2819/#2820)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_approval as ra  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA = "a" * 40

EXPECTED_REQUIRED_CONTEXTS = (
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
    "crate-layering",
    "rt-gates",
    "rust-workspace-test",
)


class ReleaseApprovalPromptRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = ra.load_release_owners()

    def _build_prompt(self, **overrides: object) -> str:
        args: dict[str, object] = {
            "release_branch": "release-staging/2026-12-05",
            "release_sha": SHA,
            "pr_numbers": [2819, 2820],
            "changed_files": [
                "scripts/ci/release_approval.py",
                "scripts/ci/test_release_approval.py",
            ],
            "diff_summary": "Release approval prompt and regression-test changes.",
        }
        args.update(overrides)
        return ra.build_owner_review_prompt(
            REPO_ROOT,
            "D",
            self.config,
            **args,  # type: ignore[arg-type]
        )

    def test_issue_2819_integrated_candidate_prs_and_required_checks(self) -> None:
        default_prompt = self._build_prompt()

        # With only pr_numbers supplied, explain both possible PR categories
        # without inventing the state or category of any individual PR.
        self.assertIn("may contain either or both of these categories", default_prompt)
        self.assertIn("Integrated PRs", default_prompt)
        self.assertIn("Candidate PRs", default_prompt)
        self.assertIn("PRs still OPEN on GitHub", default_prompt)
        self.assertIn(
            "Do not infer an individual PR's category or GitHub state",
            default_prompt,
        )
        self.assertIn(
            "NEVER reject solely because their GitHub state is not OPEN",
            default_prompt,
        )

        integrated_prompt = self._build_prompt(
            pr_numbers=[2819, 2820, 2821],
            integrated_prs=[2819, "#2819", 2820],
            candidate_prs=[2821, "2821"],
        )
        self.assertIn("Integrated PRs: #2819, #2820", integrated_prompt)
        self.assertIn("Candidate PRs: #2821", integrated_prompt)
        self.assertIn("These are MERGED into", integrated_prompt)
        self.assertIn("remain OPEN on GitHub", integrated_prompt)

        empty_candidate_prompt = self._build_prompt(
            integrated_prs=[2819],
            candidate_prs=[],
        )
        self.assertIn("(none — explicitly empty)", empty_candidate_prompt)

        with self.assertRaises(ValueError):
            self._build_prompt(integrated_prs=[2819], candidate_prs=[2819])

        required = ra._load_required_status_checks(REPO_ROOT)
        self.assertEqual(required, EXPECTED_REQUIRED_CONTEXTS)

        checks_section = default_prompt.split(
            "## Main Required Status Checks", 1
        )[1].split("\n## ", 1)[0]
        for context in EXPECTED_REQUIRED_CONTEXTS:
            self.assertIn(f"- `{context}`", checks_section)

        # Repository hygiene may be discussed as a non-required signal,
        # but must not appear as an item in the required-check list.
        self.assertNotIn("- `Repository hygiene`", checks_section)
        self.assertIn("Other checks", checks_section)
        self.assertIn("Repository hygiene", checks_section)

        self.assertIn("must NOT independently justify rejecting", default_prompt)
        self.assertIn("real defect", default_prompt)
        self.assertIn("rejected_prs", default_prompt)

        explicit_checks = ("required-check-A", "required-check-B")
        explicit_prompt = self._build_prompt(required_status_checks=explicit_checks)
        self.assertIn("- `required-check-A`", explicit_prompt)
        self.assertIn("- `required-check-B`", explicit_prompt)
        self.assertNotIn("- `Repository hygiene`", explicit_prompt)

        for invalid in ((), [], ["valid", ""], ["valid", 7], "not-a-sequence"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    self._build_prompt(required_status_checks=invalid)  # type: ignore[arg-type]

    def test_issue_2820_single_turn_override_and_mandatory_approval_block(self) -> None:
        prompt = self._build_prompt()

        self.assertIn("## Single-Turn Automated Release Train Mode Override", prompt)
        for authoritative_input in (
            "`release_sha`",
            "`included_prs`",
            "`changed_files`",
            "`diff_summary`",
        ):
            self.assertIn(authoritative_input, prompt)

        self.assertIn("single-turn", prompt.lower())
        self.assertIn("stateless", prompt.lower())
        self.assertIn("Do not stop for clarification", prompt)
        self.assertIn("or output `INPUTS REQUIRED`", prompt)
        self.assertIn("Regardless of APPROVE or REJECT", prompt)
        self.assertIn("valid `AIMBA_RELEASE_APPROVAL:` block", prompt)
        self.assertIn("verdict: APPROVE or REJECT", prompt)
        self.assertIn("rejected_prs:", prompt)
        self.assertIn("summary:", prompt)

        # Existing anti-bias and trusted-session directives remain intact.
        self.assertIn("Anti-Bias & Independent Verification", prompt)
        self.assertIn("skeptical and adversarial", prompt)
        self.assertIn("Do NOT anchor on green CI checks", prompt)
        self.assertIn("exact repository file paths, symbols", prompt)
        self.assertIn("ANY real defect or material unverified risk", prompt)
        self.assertIn("session_id: NOT_AVAILABLE", prompt)
        self.assertIn("Never fabricate a session UUID", prompt)
        self.assertIn(
            "trusted dispatcher binds your verified `session_id` automatically",
            prompt,
        )

    def test_issue_2820_owner_i_v2_bilingual_release_train_override(self) -> None:
        owner_i_path = (
            REPO_ROOT
            / "14-ai-development"
            / "prompts"
            / "owners"
            / "I"
            / "owner-session-v2.md"
        )
        content = owner_i_path.read_text(encoding="utf-8")

        # Preserve the original interactive-mode clarification requirement.
        english_original = (
            "If the Work Item does not identify the authoritative "
            "security/governance sources and allowed paths, stop and "
            "request clarification rather than guessing."
        )
        chinese_original = (
            "如果 Work Item 没有明确列出权威安全/治理源文档和允许修改路径，"
            "必须停止并请求澄清，不得猜测。"
        )
        self.assertIn(english_original, content)
        self.assertIn(chinese_original, content)

        # The Release Train Gate exception must be explicit in both languages.
        for phrase in (
            "Single-Turn Automated Release Train Mode Override",
            "single-turn, stateless automated Release Train Gate mode",
            "`release_sha`",
            "`included_prs`",
            "`changed_files`",
            "`diff_summary`",
            "Do not stop",
            "INPUTS REQUIRED",
            "verdict: REJECT",
            "AIMBA_RELEASE_APPROVAL:",
            "does not expand Owner I's authority",
        ):
            self.assertIn(phrase, content)

        for phrase in (
            "单轮自动发布列车模式覆盖条款",
            "单轮、无状态的自动发布列车评审",
            "`release_sha`",
            "`included_prs`",
            "`changed_files`",
            "`diff_summary`",
            "不得停机等待人工补件",
            "INPUTS REQUIRED",
            "verdict: REJECT",
            "AIMBA_RELEASE_APPROVAL:",
            "不扩大 Owner I 的权限",
        ):
            self.assertIn(phrase, content)

        self.assertLess(len(content.splitlines()), 1000)

    @staticmethod
    def _git(
        repo: Path,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            raise AssertionError(
                f"git {' '.join(args)} failed: {result.stderr}"
            )
        return result

    def _commit_inventory(self, repo: Path, payload: str | None) -> str:
        inventory_path = repo / ra.REQUIRED_CONTEXTS_REPO_PATH
        if payload is None:
            inventory_path.unlink(missing_ok=True)
        else:
            inventory_path.parent.mkdir(parents=True, exist_ok=True)
            inventory_path.write_text(payload, encoding="utf-8")

        self._git(repo, "add", "-A")
        self._git(
            repo,
            "-c",
            "user.name=Prompt Regression Test",
            "-c",
            "user.email=prompt-regression@example.invalid",
            "commit",
            "-m",
            "inventory fixture",
        )
        return self._git(repo, "rev-parse", "HEAD").stdout.strip()

    def test_issue_2819_temporary_repo_fallback_and_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo = Path(temp_dir)
            self._git(repo, "init")
            (repo / "README.md").write_text("fixture\n", encoding="utf-8")
            self._git(repo, "add", "README.md")
            self._git(
                repo,
                "-c",
                "user.name=Prompt Regression Test",
                "-c",
                "user.email=prompt-regression@example.invalid",
                "commit",
                "-m",
                "initial fixture",
            )

            # Missing inventory at the trusted ref is the fallback case.
            missing_ref = self._git(repo, "rev-parse", "HEAD").stdout.strip()
            self.assertEqual(
                ra._load_required_status_checks(repo, trusted_ref=missing_ref),
                EXPECTED_REQUIRED_CONTEXTS,
            )

            # A single active inventory without effective_from is valid.
            no_effective_from_inventory = {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_until": None,
                        "contexts": list(EXPECTED_REQUIRED_CONTEXTS),
                    }
                ],
            }
            no_date_ref = self._commit_inventory(
                repo,
                json.dumps(no_effective_from_inventory),
            )
            self.assertEqual(
                ra._load_required_status_checks(repo, trusted_ref=no_date_ref),
                EXPECTED_REQUIRED_CONTEXTS,
            )

            malformed_ref = self._commit_inventory(repo, "{not valid json")
            with self.assertRaises(ValueError):
                ra._load_required_status_checks(repo, trusted_ref=malformed_ref)

            empty_inventory = {
                "schema_version": "1",
                "inventories": [
                    {
                        "effective_from": "2026-12-04T00:00:00Z",
                        "effective_until": None,
                        "contexts": [],
                    }
                ],
            }
            empty_ref = self._commit_inventory(
                repo,
                json.dumps(empty_inventory),
            )
            with self.assertRaises(ValueError):
                ra._load_required_status_checks(repo, trusted_ref=empty_ref)

        # Legacy callers that omit all new keyword-only parameters remain valid.
        legacy_prompt = ra.build_owner_review_prompt(
            REPO_ROOT,
            "D",
            self.config,
            release_branch="release-staging/2026-12-05",
            release_sha=SHA,
            pr_numbers=[2819],
            changed_files=["scripts/ci/release_approval.py"],
            diff_summary="Legacy caller compatibility check.",
        )
        self.assertIn("Included PRs", legacy_prompt)
        self.assertIn("Main Required Status Checks", legacy_prompt)


if __name__ == "__main__":
    unittest.main()


class TestAmbiguousRequiredContextInventory(unittest.TestCase):
    def test_multiple_active_inventories_without_effective_from_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = root / "scripts" / "ci" / "config"
            cfg.mkdir(parents=True)
            (cfg / "main-required-contexts.json").write_text(
                json.dumps({
                    "schema_version": "1",
                    "inventories": [
                        {"effective_from": "2026-12-01T00:00:00Z", "effective_until": None, "contexts": ["a"]},
                        {"effective_until": None, "contexts": ["b"]},
                    ],
                }),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Ambiguous active required-context inventories"):
                ra._load_required_status_checks(root)


class TestStrictRequiredContextInventoryAndPrClassification(unittest.TestCase):
    def _write_inventory(self, root: Path, inventories: list[object]) -> None:
        path = root / ra.REQUIRED_CONTEXTS_REPO_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"schema_version": "1", "inventories": inventories}),
            encoding="utf-8",
        )

    def test_non_dict_inventory_member_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._write_inventory(
                root,
                [
                    {
                        "effective_until": None,
                        "contexts": ["required-check"],
                    },
                    "malformed inventory entry",
                ],
            )
            with self.assertRaisesRegex(ValueError, "only objects"):
                ra._load_required_status_checks(root)

    def test_invalid_effective_from_timestamp_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._write_inventory(
                root,
                [
                    {
                        "effective_from": "not-an-iso-timestamp",
                        "effective_until": None,
                        "contexts": ["required-check"],
                    }
                ],
            )
            with self.assertRaisesRegex(ValueError, "effective_from"):
                ra._load_required_status_checks(root)

    def test_active_inventories_use_parsed_utc_timestamp_order(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._write_inventory(
                root,
                [
                    {
                        # Lexically later, but actually 22:00 UTC.
                        "effective_from": "2026-12-01T00:00:00+02:00",
                        "effective_until": None,
                        "contexts": ["older-by-instant"],
                    },
                    {
                        # Lexically earlier, but actually 23:30 UTC.
                        "effective_from": "2026-11-30T23:30:00Z",
                        "effective_until": None,
                        "contexts": ["newer-by-instant"],
                    },
                ],
            )
            self.assertEqual(
                ra._load_required_status_checks(root),
                ("newer-by-instant",),
            )

    def test_classification_prs_must_belong_to_pr_numbers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            config = {
                "owners": {
                    "D": {
                        "prompt_path": "owner.md",
                        "role": "Module Owner",
                    }
                },
                "chief_owner": "A",
            }
            (root / "owner.md").write_text("Owner baseline", encoding="utf-8")
            common = {
                "release_branch": "release/2026-12-06",
                "release_sha": "a" * 40,
                "pr_numbers": [2819, 2820],
                "changed_files": ["scripts/ci/example.py"],
                "diff_summary": "test",
                "required_status_checks": ["required-check"],
            }
            for override in (
                {"integrated_prs": [2821]},
                {"candidate_prs": ["#2821"]},
            ):
                with self.subTest(override=override):
                    with self.assertRaisesRegex(ValueError, "absent from pr_numbers"):
                        ra.build_owner_review_prompt(
                            root, "D", config, **common, **override
                        )
