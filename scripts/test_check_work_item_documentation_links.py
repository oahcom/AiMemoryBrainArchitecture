#!/usr/bin/env python3
"""Black-box tests for check_work_item_documentation_links.py.

Every case builds a real throwaway Git repository, because the checker reads
its inputs from Git objects and must not be satisfiable by working-tree state.
Each assertion is on the subprocess exit code.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CHECKER = (
    Path(__file__).resolve().parent
    / "ci"
    / "check_work_item_documentation_links.py"
)

WORK_ITEMS = "14-ai-development/work-items"
MANIFEST = f"{WORK_ITEMS}/AID-TEST/manifest.yaml"

VALID_DOCUMENT = "14-ai-development/design/test-design.md"
SELF_DOCUMENT = f"{WORK_ITEMS}/AID-TEST/evidence.md"
CROSS_TICKET_DOCUMENT = f"{WORK_ITEMS}/AID-OTHER/evidence.md"

BASE_MANIFEST = """\
work_item_id: AID-TEST
title: Test Work Item
documentation:
  - path: 14-ai-development/design/test-design.md
    relationship: design
"""


def manifest_with(documentation: str) -> str:
    return (
        "work_item_id: AID-TEST\n"
        "title: Test Work Item\n"
        "documentation:\n"
        + documentation
    )


def yaml_entry(path: str, relationship: str = "design") -> str:
    return (
        f"  - path: {path}\n"
        f"    relationship: {relationship}\n"
    )


class GitFixture:
    """A real temporary Git repository containing committed test objects."""

    def __init__(self, directory: Path):
        self.root = directory
        self.env = os.environ.copy()
        self.env.update({
            "GIT_AUTHOR_NAME": "Documentation Gate Tests",
            "GIT_AUTHOR_EMAIL": "gate-tests@example.invalid",
            "GIT_COMMITTER_NAME": "Documentation Gate Tests",
            "GIT_COMMITTER_EMAIL": "gate-tests@example.invalid",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
        })

        self.git("init", "-q")
        self.git("config", "user.name", "Documentation Gate Tests")
        self.git("config", "user.email", "gate-tests@example.invalid")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            check=False,
        )

        if result.returncode:
            raise AssertionError(
                f"Git failed: {args}\n"
                f"stdout={result.stdout}\n"
                f"stderr={result.stderr}"
            )

        return result.stdout.strip()

    def write(self, path: str, content: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "--all")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def invoke(
        self,
        baseline: str,
        *,
        tree: str = "HEAD",
        extra: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(CHECKER),
                "--root",
                str(self.root),
                "--tree",
                tree,
                "--baseline",
                baseline,
                *extra,
            ],
            cwd=self.root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            check=False,
        )


class DocumentationLinkGateTests(unittest.TestCase):

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="work-item-doc-links-")
        self.root = Path(self.temp.name)
        self.repo = GitFixture(self.root)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def add_valid_baseline(self) -> str:
        self.repo.write(MANIFEST, BASE_MANIFEST)
        self.repo.write(VALID_DOCUMENT, "# Test design\n")
        return self.repo.commit("baseline")

    def run_candidate(
        self,
        baseline: str,
        documentation: str,
        *,
        additional_files: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess:
        self.repo.write(MANIFEST, manifest_with(documentation))

        for path, content in (additional_files or {}).items():
            self.repo.write(path, content)

        self.repo.commit("candidate")

        return self.repo.invoke(baseline)

    def assert_exit(
        self,
        result: subprocess.CompletedProcess,
        expected: int,
    ) -> None:
        self.assertEqual(
            result.returncode,
            expected,
            msg=(
                f"expected exit={expected}, got={result.returncode}\n"
                f"stdout:\n{result.stdout}\n"
                f"stderr:\n{result.stderr}"
            ),
        )

    # -- C1 ---------------------------------------------------------------

    def test_c1_missing_path_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.run_candidate(
            baseline,
            yaml_entry("14-ai-development/design/does-not-exist.md"),
        )

        self.assert_exit(result, 1)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)

    def test_c1_path_escaping_repository_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.run_candidate(
            baseline,
            yaml_entry("../outside.md") + yaml_entry(VALID_DOCUMENT),
        )

        self.assert_exit(result, 1)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)

    # -- C2 ---------------------------------------------------------------

    def test_c2_invalid_relationship_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.run_candidate(
            baseline,
            yaml_entry(VALID_DOCUMENT, "links"),
        )

        self.assert_exit(result, 1)
        self.assertIn("C2_RELATIONSHIP_ENUM", result.stdout)

    # -- C3 ---------------------------------------------------------------

    def test_c3a_cross_ticket_reference_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.run_candidate(
            baseline,
            yaml_entry(VALID_DOCUMENT)
            + yaml_entry(CROSS_TICKET_DOCUMENT),
            additional_files={
                CROSS_TICKET_DOCUMENT: "# Other ticket evidence\n",
            },
        )

        self.assert_exit(result, 1)
        self.assertIn("C3_DOC_EXTERNAL_TO_WORK_ITEMS", result.stdout)
        self.assertIn("cross-ticket", result.stdout)

    def test_c3b_only_self_record_entries_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.run_candidate(
            baseline,
            yaml_entry(SELF_DOCUMENT),
            additional_files={
                SELF_DOCUMENT: "# Own evidence\n",
            },
        )

        self.assert_exit(result, 1)
        self.assertIn(
            "no document declared outside work-items/", result.stdout,
        )

    def test_c3b_manifest_without_documentation_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        self.repo.write(
            MANIFEST,
            "work_item_id: AID-TEST\ntitle: Test Work Item\n",
        )
        self.repo.commit("manifest loses documentation")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C3_DOC_EXTERNAL_TO_WORK_ITEMS", result.stdout)

    # -- C4 ---------------------------------------------------------------

    def test_c4_undeclared_bilingual_sibling_exits_one(self) -> None:
        baseline = self.add_valid_baseline()

        english = "14-ai-development/design/example.en.md"
        chinese = "14-ai-development/design/example.zh-CN.md"

        result = self.run_candidate(
            baseline,
            yaml_entry(english),
            additional_files={
                english: "# English\n",
                chinese: "# Chinese\n",
            },
        )

        self.assert_exit(result, 1)
        self.assertIn("C4_BILINGUAL_PAIR_DECLARED", result.stdout)
        self.assertIn(chinese, result.stdout)

    def test_c4_declared_pair_exits_zero(self) -> None:
        baseline = self.add_valid_baseline()

        english = "14-ai-development/design/example.en.md"
        chinese = "14-ai-development/design/example.zh-CN.md"

        result = self.run_candidate(
            baseline,
            yaml_entry(english) + yaml_entry(chinese),
            additional_files={
                english: "# English\n",
                chinese: "# Chinese\n",
            },
        )

        self.assert_exit(result, 0)
        self.assertIn("violations=0", result.stdout)

    # -- ratchet ----------------------------------------------------------

    def test_unchanged_grandfathered_manifest_exits_zero(self) -> None:
        # All four defects are present in the baseline blob.
        self.repo.write(
            MANIFEST,
            manifest_with(
                yaml_entry("14-ai-development/design/missing.md", "links")
                + yaml_entry(CROSS_TICKET_DOCUMENT)
                + yaml_entry(SELF_DOCUMENT)
                + yaml_entry("14-ai-development/design/example.en.md")
            ),
        )
        self.repo.write(CROSS_TICKET_DOCUMENT, "# Other ticket evidence\n")
        self.repo.write(SELF_DOCUMENT, "# Own evidence\n")
        self.repo.write("14-ai-development/design/example.en.md", "# English\n")
        self.repo.write("14-ai-development/design/example.zh-CN.md", "# Chinese\n")

        baseline = self.repo.commit("defective grandfathered baseline")

        self.repo.write("unrelated.txt", "Unrelated change\n")
        self.repo.commit("unrelated candidate change")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 0)
        self.assertIn("grandfathered=1", result.stdout)
        self.assertIn("enforced=0", result.stdout)

    def test_modified_manifest_is_enforced(self) -> None:
        self.repo.write(MANIFEST, manifest_with(yaml_entry(VALID_DOCUMENT)))
        self.repo.write(VALID_DOCUMENT, "# Design\n")
        baseline = self.repo.commit("valid baseline")

        self.repo.write(
            MANIFEST,
            manifest_with(yaml_entry("14-ai-development/design/missing.md")),
        )
        self.repo.commit("modify manifest with defect")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)
        self.assertIn("enforced=1", result.stdout)
        self.assertIn("grandfathered=0", result.stdout)

    def test_new_manifest_is_enforced(self) -> None:
        self.repo.write(VALID_DOCUMENT, "# Design\n")
        baseline = self.repo.commit("baseline without work item")

        self.repo.write(
            MANIFEST,
            manifest_with(yaml_entry("14-ai-development/design/absent.md")),
        )
        self.repo.commit("add defective work item")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("enforced=1", result.stdout)

    def add_defective_baseline(self) -> str:
        """Baseline whose only documentation entry is a C3 defect."""
        self.repo.write(MANIFEST, manifest_with(yaml_entry(SELF_DOCUMENT)))
        self.repo.write(SELF_DOCUMENT, "# Own evidence\n")
        return self.repo.commit("defective baseline")

    def test_non_documentation_change_is_not_enforced(self) -> None:
        baseline = self.add_defective_baseline()

        self.repo.write(
            MANIFEST,
            manifest_with(yaml_entry(SELF_DOCUMENT))
            + "implementation:\n  status: IMPLEMENTED\n",
        )
        self.repo.commit("status-only change")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 0)
        self.assertIn("enforced=0", result.stdout)
        self.assertIn("grandfathered=1", result.stdout)
        self.assertIn("violations=0", result.stdout)

    def test_documentation_change_is_still_enforced(self) -> None:
        baseline = self.add_defective_baseline()

        self.repo.write(
            MANIFEST,
            manifest_with(
                yaml_entry(SELF_DOCUMENT)
                + yaml_entry("14-ai-development/design/missing.md")
            )
            + "implementation:\n  status: IMPLEMENTED\n",
        )
        self.repo.commit("documentation and status change")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)
        self.assertIn("enforced=1", result.stdout)
        self.assertIn("grandfathered=0", result.stdout)

    def test_equivalent_documentation_reformat_is_not_enforced(self) -> None:
        baseline = self.add_defective_baseline()

        self.repo.write(
            MANIFEST,
            "work_item_id: AID-TEST\n"
            "title: Test Work Item\n"
            'documentation: [{path: "' + SELF_DOCUMENT
            + '", relationship: design}]\n',
        )
        self.repo.commit("same documentation, different style")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 0)
        self.assertIn("enforced=0", result.stdout)

    def test_unparseable_baseline_manifest_is_enforced(self) -> None:
        self.repo.write(
            MANIFEST,
            "work_item_id: AID-TEST\n"
            "title: Test\n"
            "documentation:\n"
            "  - path: 14-ai-development/design/a.md\n"
            "    path: 14-ai-development/design/b.md\n",
        )
        baseline = self.repo.commit("unparseable baseline")

        self.repo.write(MANIFEST, manifest_with(yaml_entry(SELF_DOCUMENT)))
        self.repo.write(SELF_DOCUMENT, "# Own evidence\n")
        self.repo.commit("readable manifest that keeps the C3 defect")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C3_DOC_EXTERNAL_TO_WORK_ITEMS", result.stdout)
        self.assertIn("enforced=1", result.stdout)

    def test_renamed_manifest_is_enforced(self) -> None:
        baseline = self.add_defective_baseline()

        renamed = f"{WORK_ITEMS}/AID-RENAMED/manifest.yaml"
        self.repo.write(renamed, manifest_with(yaml_entry(SELF_DOCUMENT)))
        self.repo.git("rm", "-q", MANIFEST)
        self.repo.commit("rename manifest")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C3_DOC_EXTERNAL_TO_WORK_ITEMS", result.stdout)
        self.assertIn("enforced=1", result.stdout)

    def test_deleted_manifest_is_not_enforced(self) -> None:
        baseline = self.add_defective_baseline()

        self.repo.git("rm", "-q", MANIFEST)
        self.repo.commit("delete manifest")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 0)
        self.assertIn("enforced=0", result.stdout)
        self.assertIn("grandfathered=0", result.stdout)

    # -- fail-closed configuration ---------------------------------------

    def test_unresolvable_baseline_exits_two(self) -> None:
        self.add_valid_baseline()

        result = self.repo.invoke("definitely-not-a-real-git-commit")

        self.assert_exit(result, 2)
        self.assertIn("ERROR:", result.stderr)

    def test_unresolvable_candidate_tree_exits_two(self) -> None:
        baseline = self.add_valid_baseline()

        result = self.repo.invoke(
            baseline, tree="definitely-not-a-real-git-tree",
        )

        self.assert_exit(result, 2)
        self.assertIn("ERROR:", result.stderr)

    def test_duplicate_yaml_keys_exit_two(self) -> None:
        baseline = self.add_valid_baseline()

        self.repo.write(
            MANIFEST,
            """\
work_item_id: AID-TEST
title: Test
documentation:
  - path: 14-ai-development/design/test-design.md
    path: 14-ai-development/design/other.md
    relationship: design
""",
        )
        self.repo.commit("duplicate YAML key")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 2)
        self.assertIn("ERROR:", result.stderr)

    # -- diagnostic mode --------------------------------------------------

    def test_all_diagnostic_mode_reports_but_exits_zero(self) -> None:
        self.repo.write(
            MANIFEST,
            manifest_with(yaml_entry("14-ai-development/design/missing.md")),
        )
        baseline = self.repo.commit("defective baseline")

        self.repo.write("unrelated.txt", "change\n")
        self.repo.commit("unrelated change")

        result = self.repo.invoke(baseline, extra=("--all",))

        self.assert_exit(result, 0)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)
        self.assertIn("grandfathered=1", result.stdout)

    def test_all_strict_mode_fails_on_grandfathered_violations(self) -> None:
        self.repo.write(
            MANIFEST,
            manifest_with(yaml_entry("14-ai-development/design/missing.md")),
        )
        baseline = self.repo.commit("defective baseline")

        self.repo.write("unrelated.txt", "change\n")
        self.repo.commit("unrelated change")

        result = self.repo.invoke(baseline, extra=("--all", "--strict"))

        self.assert_exit(result, 1)
        self.assertIn("C1_DOC_PATH_EXISTS", result.stdout)


    # -- Issue #1804: INDEX.md unresolved prompt placeholders ------------

    def test_index_unresolved_prompt_placeholders_are_rejected(self) -> None:
        baseline = self.add_valid_baseline()
        self.repo.write(
            "14-ai-development/work-items/INDEX.md",
            "| Work Item | Prompt |\n"
            "| --- | --- |\n"
            "| [AID-2026-385](AID-2026-385/manifest.yaml) | `__PROMPT_BYTES__` bytes |\n"
            "| [AID-2026-388](AID-2026-388/manifest.yaml) | `__PROMPT_SHA256__`, `__PROMPT_BYTES__` |\n",
        )
        self.repo.commit("add unresolved prompt placeholders to index")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C5_INDEX_PROMPT_PLACEHOLDER", result.stdout)
        self.assertIn("AID-2026-385", result.stdout)
        self.assertIn("__PROMPT_BYTES__", result.stdout)
        self.assertIn("AID-2026-388", result.stdout)
        self.assertIn("__PROMPT_SHA256__", result.stdout)
        self.assertIn("violations=3", result.stdout)

    def test_index_placeholder_in_baseline_is_not_grandfathered_and_fails_closed(
        self,
    ) -> None:
        self.repo.write(VALID_DOCUMENT, "# Design\n")
        self.repo.write(MANIFEST, manifest_with(yaml_entry(VALID_DOCUMENT)))
        legacy_rows = (
            "| [AID-2026-385](AID-2026-385/manifest.yaml) | `__PROMPT_BYTES__` |\n"
            "| [AID-2026-444](AID-2026-444/manifest.yaml) | `__PROMPT_BLOB_SHA__` |\n"
        )
        self.repo.write("14-ai-development/work-items/INDEX.md", legacy_rows)
        baseline = self.repo.commit("baseline with legacy unresolved index placeholders")

        # (a) Pre-existing unresolved placeholders must NOT be grandfathered under --baseline
        self.repo.write("unrelated.txt", "change\n")
        self.repo.commit("unrelated change")
        blocked_legacy = self.repo.invoke(baseline)
        self.assert_exit(blocked_legacy, 1)
        self.assertIn("C5_INDEX_PROMPT_PLACEHOLDER", blocked_legacy.stdout)
        self.assertIn("AID-2026-385", blocked_legacy.stdout)
        self.assertIn("__PROMPT_BYTES__", blocked_legacy.stdout)
        self.assertIn("AID-2026-444", blocked_legacy.stdout)
        self.assertIn("__PROMPT_BLOB_SHA__", blocked_legacy.stdout)
        self.assertIn("violations=2", blocked_legacy.stdout)

        # (b) Newly introduced placeholders are reported alongside existing ones
        self.repo.write(
            "14-ai-development/work-items/INDEX.md",
            legacy_rows
            + "| [AID-2026-999](AID-2026-999/manifest.yaml) | `__PROMPT_SHA256__` |\n",
        )
        self.repo.commit("introduce new index placeholder")
        rejected = self.repo.invoke(baseline)
        self.assert_exit(rejected, 1)
        self.assertIn("C5_INDEX_PROMPT_PLACEHOLDER", rejected.stdout)
        self.assertIn("AID-2026-999", rejected.stdout)
        self.assertIn("__PROMPT_SHA256__", rejected.stdout)
        self.assertIn("AID-2026-385", rejected.stdout)
        self.assertIn("AID-2026-444", rejected.stdout)
        self.assertIn("violations=3", rejected.stdout)

    def test_index_wrapped_and_non_prompt_placeholders_are_rejected(self) -> None:
        baseline = self.add_valid_baseline()
        self.repo.write(
            "14-ai-development/work-items/INDEX.md",
            "| Work Item | Prompt |\n"
            "| --- | --- |\n"
            "| [AID-2026-388](AID-2026-388/manifest.yaml) | SHA-256 `__9c6ef41a0e9ac1230f989638293bfb071c18f499b265e9c499a99067ae563306__`, `__5193__` bytes |\n"
            "| [AID-2026-399](AID-2026-399/manifest.yaml) | `__SHA256__`, `__prompt_bytes__`, `__init__` |\n",
        )
        self.repo.commit("add wrapped and non-prompt placeholders to index")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 1)
        self.assertIn("C5_INDEX_PROMPT_PLACEHOLDER", result.stdout)
        self.assertIn("AID-2026-388", result.stdout)
        self.assertIn("__9c6ef41a0e9ac1230f989638293bfb071c18f499b265e9c499a99067ae563306__", result.stdout)
        self.assertIn("__5193__", result.stdout)
        self.assertIn("__SHA256__", result.stdout)
        self.assertIn("__prompt_bytes__", result.stdout)
        self.assertNotIn("__init__", result.stdout)
        self.assertIn("violations=4", result.stdout)

    def test_index_resolved_prompt_metadata_passes(self) -> None:
        baseline = self.add_valid_baseline()
        self.repo.write(
            "14-ai-development/work-items/INDEX.md",
            "| [AID-2026-385](AID-2026-385/manifest.yaml) | SHA-256 `c93589fe20ef5de529c3e0b677d313c288576c9b897de924383d822ef0bbbd4d`, `5525` bytes (__important__ note) |\n",
        )
        self.repo.commit("resolved index prompt metadata")

        result = self.repo.invoke(baseline)

        self.assert_exit(result, 0)
        self.assertIn("violations=0", result.stdout)

if __name__ == "__main__":
    unittest.main()
