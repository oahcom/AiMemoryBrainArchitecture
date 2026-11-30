#!/usr/bin/env python3
"""T-09 tests: the INDEX Prompt cell must match the manifest declaration.

No network, no third-party packages, no git: `base_commit_sha` is omitted so
T-06 stays a warning and the only errors in play are the ones under test.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from check_traceability import run_index_check

AID = "AID-2026-999"
SHA_A = "a" * 64
SHA_B = "b" * 64
BYTES_A = 1234
BYTES_B = 4321


class IndexPromptParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work_items = self.root / "14-ai-development/work-items"
        self.work_items.mkdir(parents=True)
        (self.work_items / AID).mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_manifest(self, body: str = "") -> None:
        (self.work_items / AID / "manifest.yaml").write_text(
            "work_item_id: {}\n{}".format(AID, body), encoding="utf-8"
        )

    def write_index(self, prompt_cell: str, trailing_pipe: bool = True) -> None:
        row = (
            "| [{}]({}/manifest.yaml) | Example | NOT_RECORDED | "
            "NOT_RECORDED | VERIFIED | {} | | | |".format(
                AID, AID, prompt_cell
            )
        )
        if not trailing_pipe:
            row = row[:-1]
        (self.work_items / "INDEX.md").write_text(
            "| Work Item ID | Title | Owner | Class/Risk | Status | Prompt | "
            "Implementation | Review | Acceptance |\n"
            "|---|---|---|---|---|---|---|---|---|\n" + row + "\n",
            encoding="utf-8",
        )

    def append_index_row(self, prompt_cell: str) -> None:
        index = self.work_items / "INDEX.md"
        with index.open("a", encoding="utf-8") as handle:
            handle.write(
                "| [{}]({}/manifest.yaml) | Second | NOT_RECORDED | "
                "NOT_RECORDED | VERIFIED | {} | | | |\n".format(
                    AID, AID, prompt_cell
                )
            )

    def write_baseline(self, entries: list) -> None:
        path = self.root / "scripts/ci/baselines/t09-index-prompt.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "# ledger\n" + "".join(line + "\n" for line in entries),
            encoding="utf-8",
        )

    def check(self) -> tuple:
        output = io.StringIO()
        code = run_index_check(self.root, output)
        return code, output.getvalue()

    def assert_t09(self, code: int, text: str, needle: str) -> None:
        self.assertEqual(code, 1, text)
        self.assertIn(needle, text)

    def test_matching_prompt_bytes_and_sha_pass(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )

        code, text = self.check()

        self.assertEqual(code, 0, text)
        self.assertNotIn("T-09 " + AID, text)

    def test_prompt_bytes_mismatch_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_B, SHA_A)
        )

        self.assert_t09(*self.check(), "T-09 {} BYTES_MISMATCH".format(AID))

    def test_prompt_sha256_mismatch_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_B)
        )

        self.assert_t09(*self.check(), "T-09 {} SHA_MISMATCH".format(AID))

    def test_missing_index_digest_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index("`prompt-v1.md`; {} bytes".format(BYTES_A))

        self.assert_t09(*self.check(), "T-09 {} SHA_MISSING".format(AID))

    def test_missing_index_bytes_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index("`prompt-v1.md`; SHA-256 `{}`".format(SHA_A))

        self.assert_t09(*self.check(), "T-09 {} BYTES_MISSING".format(AID))

    def test_duplicate_digest_in_prompt_cell_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "SHA-256 `{}`; superseded `{}`; {} bytes".format(
                SHA_A, SHA_B, BYTES_A
            )
        )

        self.assert_t09(*self.check(), "T-09 {} CONFLICT".format(AID))

    def test_sha_only_manifest_is_not_comparable(self) -> None:
        self.write_manifest("prompt_sha256: {}\n".format(SHA_A))
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )

        code, text = self.check()

        self.assertEqual(code, 0, text)
        self.assertIn("1 not comparable", text)
        self.assertNotIn("T-09 " + AID, text)

    def test_bytes_only_manifest_prompt_pair_fails(self) -> None:
        self.write_manifest("prompt_bytes: {}\n".format(BYTES_A))
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )

        code, text = self.check()

        self.assert_t09(
            code,
            text,
            "T-09 {} INCOMPLETE".format(AID),
        )
        self.assertIn("manifest declares only prompt_bytes", text)

    def test_manifest_placeholder_and_index_placeholder_are_not_comparable(
        self,
    ) -> None:
        self.write_manifest("prompt_sha256: PENDING\nprompt_bytes: PENDING\n")
        self.write_index("PENDING")

        code, text = self.check()

        self.assertEqual(code, 0, text)
        self.assertIn("1 not comparable", text)

    def test_index_concrete_digest_without_manifest_declaration_fails(
        self,
    ) -> None:
        self.write_manifest("")
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )

        self.assert_t09(*self.check(), "T-09 {} UNDECLARED".format(AID))

    def test_nested_session_digest_does_not_replace_top_level_declaration(
        self,
    ) -> None:
        self.write_manifest(
            "session_evidence:\n"
            "  - executed_prompt_sha256: {}\n".format(SHA_B)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_B)
        )

        code, text = self.check()

        self.assertEqual(code, 1, text)
        self.assertIn("T-09 {} UNDECLARED".format(AID), text)

    def test_row_without_trailing_pipe_is_parsed(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A),
            trailing_pipe=False,
        )

        code, text = self.check()

        self.assertEqual(code, 0, text)
        self.assertNotIn("T-09 " + AID, text)

    def test_duplicate_index_rows_remain_t04_errors(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )
        self.append_index_row(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_B, SHA_B)
        )

        code, text = self.check()

        self.assertEqual(code, 1, text)
        self.assertIn("T-04 duplicate INDEX entry {}".format(AID), text)
        # T-09 must not pick one of the two rows and call it a pass.
        self.assertNotIn("T-09 {} PASS".format(AID), text)

    def test_baselined_finding_is_not_fatal(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_B, SHA_A)
        )
        self.write_baseline(["{} BYTES_MISMATCH".format(AID)])

        code, text = self.check()

        self.assertEqual(code, 0, text)
        self.assertIn("T-09 BASELINED {} BYTES_MISMATCH".format(AID), text)

    def test_stale_baseline_entry_fails(self) -> None:
        self.write_manifest(
            "prompt_sha256: {}\nprompt_bytes: {}\n".format(SHA_A, BYTES_A)
        )
        self.write_index(
            "`prompt-v1.md`; {} bytes; SHA-256 `{}`".format(BYTES_A, SHA_A)
        )
        self.write_baseline(["{} SHA_MISMATCH".format(AID)])

        code, text = self.check()

        self.assertEqual(code, 1, text)
        self.assertIn("stale baseline entry", text)


if __name__ == "__main__":
    unittest.main()
