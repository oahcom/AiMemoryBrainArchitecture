#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Adversarial regression tests for the BMCP message_type parity checker.

Every fixture is built in a throwaway copy of the authoritative inputs;
the repository's own schema/crates files are never touched.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKER = REPO_ROOT / "scripts" / "check_bmcp_message_type_parity.py"

SCHEMA_RELATIVE = Path(
    "08-bmcp-protocol/schemas/"
    "bmcp.coc-jf10-unified-1.2.17.schema.json"
)

LIB_RELATIVE = Path(
    "crates/bmcp-protocol/src/lib.rs"
)

SPECS_RELATIVE = Path(
    "crates/bmcp-protocol/src/unified_1_2_17_specs.rs"
)

CONFORMANCE_RELATIVE = Path(
    "crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs"
)


def load_checker_module():
    spec = importlib.util.spec_from_file_location(
        "check_bmcp_message_type_parity_under_test",
        CHECKER,
    )

    if spec is None or spec.loader is None:
        raise AssertionError(f"Cannot import {CHECKER}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHECKER_MODULE = load_checker_module()


def find_rust_function_body(
    source: str,
    function_name: str,
) -> tuple[int, int]:
    header = re.search(
        r"(?:#\s*\[\s*test\s*\]\s*)?"
        r"(?:#\s*\[[^\]]+\]\s*)*"
        r"(?:pub\s+)?fn\s+"
        + re.escape(function_name)
        + r"\s*\([^)]*\)\s*\{",
        source,
        re.S,
    )

    if header is None:
        raise AssertionError(
            f"Cannot locate function {function_name}"
        )

    opening = source.find("{", header.start(), header.end())
    _, end = CHECKER_MODULE.Checker.block_body(source, opening)
    return opening, end


def find_first_branch_spec(source: str) -> tuple[int, int]:
    code = CHECKER_MODULE.Checker.strip_rust_comments(source)

    branches = re.search(
        r"\bpub\s+static\s+BRANCHES\s*:\s*&\[BranchSpec\]\s*=\s*&\[",
        code,
        re.S,
    )

    if branches is None:
        raise AssertionError("pub static BRANCHES declaration not found")

    entry = re.search(r"\bBranchSpec\s*\{", code[branches.end():])

    if entry is None:
        raise AssertionError("no BranchSpec entry found inside BRANCHES")

    start = branches.end() + entry.start()
    opening = branches.end() + entry.end() - 1

    _, end = CHECKER_MODULE.Checker.block_body(code, opening)
    return start, end


class AdversarialParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_directory = tempfile.mkdtemp(
            prefix="bmcp-parity-adversarial-"
        )
        self.root = Path(self.temp_directory)

        shutil.copytree(
            REPO_ROOT / "08-bmcp-protocol" / "schemas",
            self.root / "08-bmcp-protocol" / "schemas",
        )

        shutil.copytree(
            REPO_ROOT / "crates" / "bmcp-protocol",
            self.root / "crates" / "bmcp-protocol",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.temp_directory, ignore_errors=True)

    def read_copy(self, relative: Path) -> str:
        return (self.root / relative).read_text(encoding="utf-8-sig")

    def write_copy(self, relative: Path, content: str) -> None:
        (self.root / relative).write_text(content, encoding="utf-8")

    def run_checker(self) -> tuple[int, dict]:
        completed = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                str(CHECKER),
                "--repo-root",
                str(self.root),
                "--json",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

        try:
            result = json.loads(completed.stdout)
        except json.JSONDecodeError as exc:
            self.fail(
                "Checker did not emit valid JSON.\n"
                f"stdout={completed.stdout!r}\n"
                f"stderr={completed.stderr!r}\n"
                f"error={exc}"
            )

        self.assertEqual(
            completed.returncode,
            result["exit_code"],
            msg=(
                "Process exit code and JSON exit_code disagree.\n"
                f"stderr={completed.stderr}"
            ),
        )

        return completed.returncode, result

    def diagnostic_codes(self, result: dict) -> list[str]:
        return [item["code"] for item in result["diagnostics"]]

    def assert_diagnostic(self, result: dict, code: str) -> None:
        self.assertIn(code, self.diagnostic_codes(result))

    def dispatch_regex(self) -> re.Pattern:
        return re.compile(
            r"(pub\s+const\s+UNIFIED_1_2_17_MESSAGE_TYPES"
            r"\s*:\s*&\[&str\]\s*=\s*&\[)(.*?)\]\s*;",
            re.S,
        )

    def test_truth_source_baseline_passes(self) -> None:
        code, result = self.run_checker()

        self.assertEqual(code, 0)
        self.assertEqual(
            (len(result["S"]), len(result["D"]), len(result["B"])),
            (11, 11, 11),
        )

    def test_commented_out_dispatch_entry_is_not_counted(self) -> None:
        source = self.read_copy(LIB_RELATIVE)
        signature = self.dispatch_regex().search(source)

        self.assertIsNotNone(signature)
        body = signature.group(2)

        first = re.search(r'"[^"]+"\s*,?', body)
        self.assertIsNotNone(first)

        changed_body = (
            body[:first.start()]
            + "// "
            + body[first.start():]
        )

        changed = (
            source[:signature.start(2)]
            + changed_body
            + source[signature.end(2):]
        )

        self.write_copy(LIB_RELATIVE, changed)

        code, result = self.run_checker()

        self.assertEqual(code, 1)
        self.assert_diagnostic(result, "MISSING_IMPL")
        self.assertEqual(len(result["D"]), 10)

    def test_cfg_test_dispatch_decoy_is_ignored(self) -> None:
        source = self.read_copy(LIB_RELATIVE)

        decoy = (
            "#[cfg(test)]\n"
            "mod tests {\n"
            "    pub const UNIFIED_1_2_17_MESSAGE_TYPES: &[&str] = "
            '&["BOGUS"];\n'
            "}\n\n"
        )

        self.write_copy(LIB_RELATIVE, decoy + source)

        code, result = self.run_checker()

        # The decoy lives in a test scope, so the untouched production
        # declaration stays authoritative and the baseline still passes.
        self.assertEqual(code, 0)
        self.assertNotIn("BOGUS", result["D"])
        self.assertEqual(len(result["D"]), 11)

    def test_cfg_test_only_declaration_is_indeterminate(self) -> None:
        source = self.read_copy(LIB_RELATIVE)
        signature = self.dispatch_regex().search(source)

        self.assertIsNotNone(signature)

        declaration = source[signature.start():signature.end()]

        changed = (
            "#[cfg(test)]\nmod tests {\n"
            + declaration
            + "\n}\n\n"
            + source[:signature.start()]
            + source[signature.end():]
        )

        self.write_copy(LIB_RELATIVE, changed)

        code, result = self.run_checker()

        # No production declaration remains, so the input can no longer
        # be interpreted. This must never silently PASS.
        self.assertEqual(code, 2)
        self.assert_diagnostic(result, "INDETERMINATE")

    def test_block_commented_branch_spec_is_not_counted(self) -> None:
        source = self.read_copy(SPECS_RELATIVE)
        start, end = find_first_branch_spec(source)

        changed = (
            source[:start]
            + "/*"
            + source[start:end]
            + "*/"
            + source[end:]
        )

        self.write_copy(SPECS_RELATIVE, changed)

        code, result = self.run_checker()

        self.assertEqual(code, 1)
        self.assert_diagnostic(result, "MISSING_VALIDATOR_BRANCH")
        self.assertEqual(len(result["B"]), 10)

    def test_indirect_schema_message_type_is_indeterminate(self) -> None:
        path = self.root / SCHEMA_RELATIVE
        document = json.loads(path.read_text(encoding="utf-8-sig"))

        document["oneOf"][0]["allOf"][1]["properties"]["message_type"] = {
            "$ref": "#/$defs/messageType"
        }

        path.write_text(
            json.dumps(document, indent=2),
            encoding="utf-8",
        )

        code, result = self.run_checker()

        self.assertEqual(code, 2)
        self.assertEqual(result["exit_code"], 2)

    def test_duplicate_dispatch_message_type_fails(self) -> None:
        source = self.read_copy(LIB_RELATIVE)
        signature = self.dispatch_regex().search(source)

        self.assertIsNotNone(signature)

        first = re.search(r'"[^"]+"', signature.group(2))
        self.assertIsNotNone(first)

        changed_body = (
            signature.group(2)
            + "\n    "
            + first.group(0)
            + ","
        )

        changed = (
            source[:signature.start(2)]
            + changed_body
            + source[signature.end(2):]
        )

        self.write_copy(LIB_RELATIVE, changed)

        code, result = self.run_checker()

        self.assertEqual(code, 1)
        self.assert_diagnostic(result, "DUPLICATE_MESSAGE_TYPES")

    def test_empty_required_conformance_test_is_indeterminate(self) -> None:
        source = self.read_copy(CONFORMANCE_RELATIVE)
        function_name = (
            "generated_table_matches_schema_for_all_branches"
        )

        opening, closing = find_rust_function_body(
            source,
            function_name,
        )

        changed = (
            source[:opening + 1]
            + "\n"
            + source[closing - 1:]
        )

        self.write_copy(CONFORMANCE_RELATIVE, changed)

        code, result = self.run_checker()

        self.assertEqual(code, 2)
        self.assert_diagnostic(
            result,
            "CONFORMANCE_TEST_UNRECOGNIZABLE",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
