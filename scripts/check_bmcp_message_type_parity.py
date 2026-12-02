#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Read-only BMCP 1.2.17 schema-to-dispatch parity checker.

Exit codes:
    0: PASS - all supported parity checks succeed.
    1: FAIL - successfully parsed inputs contain deterministic drift.
    2: INDETERMINATE - an input or structure cannot be reliably interpreted.

The checker uses only Python's standard library and performs no writes,
network access, code generation, or Cargo invocation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


PHASE1_PROTOCOL_BASELINE = "1.2.17"
RUST_WIRE_SCHEMA_VERSION = "1.3.0"

SCHEMA_FILENAME = (
    "bmcp.coc-jf10-unified-1.2.17.schema.json"
)

SCHEMA_RELATIVE_PATH = (
    Path("08-bmcp-protocol")
    / "schemas"
    / SCHEMA_FILENAME
)

LIB_RELATIVE_PATH = (
    Path("crates")
    / "bmcp-protocol"
    / "src"
    / "lib.rs"
)

SPECS_RELATIVE_PATH = (
    Path("crates")
    / "bmcp-protocol"
    / "src"
    / "unified_1_2_17_specs.rs"
)

CONFORMANCE_RELATIVE_PATH = (
    Path("crates")
    / "bmcp-protocol"
    / "tests"
    / "unified_1_2_17_conformance.rs"
)

DRIFT_RELATIVE_PATH = (
    Path("crates")
    / "bmcp-protocol"
    / "tests"
    / "unified_1_2_17_schema_drift.rs"
)

FORWARD_RELATIVE_PATH = (
    Path("08-bmcp-protocol")
    / "schema-parity-forward-declarations.json"
)

DISPATCH_SIGNATURE = re.compile(
    r"pub\s+const\s+UNIFIED_1_2_17_MESSAGE_TYPES"
    r"\s*:\s*&\[&str\]\s*=\s*&\[(.*?)\]\s*;",
    re.S,
)

RUST_STRING = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"')

BRANCHES_SIGNATURE = re.compile(
    r"pub\s+static\s+BRANCHES\s*:\s*&\[BranchSpec\]\s*=\s*&\[",
    re.S,
)

BRANCH_MESSAGE_TYPE = re.compile(
    r'\bmessage_type\s*:\s*"([^"\\]*(?:\\.[^"\\]*)*)"'
)

GENERATED_MARKER = re.compile(
    r"@generated\s+by\s+crates/bmcp-protocol/tools/gen_branch_specs\.py"
)

TEST_NAMES = (
    "generated_table_matches_schema_for_all_branches",
    "minimum_schema_fixtures_validate_and_report_all_conditionals",
    "discriminator_only_payload_fails_on_first_envelope_requirement",
    "deleting_payload_digest_fails_for_every_branch",
    "deleting_each_required_field_fails_for_every_branch",
)

DRIFT_TEST_NAMES = (
    "embedded_schema_matches_source_schema",
    "message_type_constant_matches_generated_branch_table",
)

RUST_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

EXIT_SEMANTICS = {
    "0": "PASS: all Phase 1 parity and structural checks succeeded.",
    "1": (
        "FAIL: inputs were parsed successfully, but deterministic "
        "differences were found."
    ),
    "2": (
        "INDETERMINATE: an input is missing, malformed, unsupported, "
        "or cannot be reliably interpreted."
    ),
}


class IndeterminateError(Exception):
    """Raised when an input cannot be reliably interpreted."""


class Checker:
    def __init__(self, repo_root: Path, allow_forward: bool) -> None:
        self.repo_root = repo_root.resolve()
        self.allow_forward = allow_forward

        self.diagnostics: list[dict[str, str]] = []
        self.exit_code = 0

        self.schema_types: list[str] = []
        self.dispatch_types: list[str] = []
        self.branch_types: list[str] = []

        self.guards: list[dict[str, Any]] = []

        self.tests: dict[str, dict[str, Any]] = {}
        self.drift_tests: dict[str, bool] = {}

        self.classifications: list[dict[str, Any]] = []
        self.counts = {
            "PARITY": 0,
            "MISSING_IMPL": 0,
            "MISSING_TEST": 0,
            "EXTRA_IN_IMPL": 0,
        }

        self.schema_document: Any = None
        self.phase2_schema_present = False
        self.forward_result: dict[str, Any] | None = None

    def diagnose(
        self,
        severity: str,
        code: str,
        message: str,
    ) -> None:
        self.diagnostics.append(
            {
                "severity": severity,
                "code": code,
                "message": message,
            }
        )

        if severity == "ERROR":
            self.exit_code = 2
        elif severity == "FAIL" and self.exit_code == 0:
            self.exit_code = 1

    def read_text(self, relative_path: Path) -> str:
        path = self.repo_root / relative_path

        try:
            return path.read_text(encoding="utf-8-sig")
        except FileNotFoundError as exc:
            raise IndeterminateError(
                f"Required file does not exist: {relative_path}"
            ) from exc
        except OSError as exc:
            raise IndeterminateError(
                f"Cannot read {relative_path}: {exc}"
            ) from exc
        except UnicodeError as exc:
            raise IndeterminateError(
                f"Cannot decode {relative_path} as UTF-8: {exc}"
            ) from exc

    def read_json(self, relative_path: Path) -> Any:
        content = self.read_text(relative_path)

        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise IndeterminateError(
                f"Invalid JSON in {relative_path}: "
                f"line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ) from exc

    @staticmethod
    def validate_type(value: Any, location: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise IndeterminateError(
                f"{location}: expected a non-empty string."
            )

        return value

    @staticmethod
    def duplicate_values(values: list[str]) -> list[str]:
        counts = Counter(values)
        return [
            value
            for value, count in counts.items()
            if count > 1
        ]

    def extract_schema(self) -> None:
        document = self.read_json(SCHEMA_RELATIVE_PATH)

        if not isinstance(document, dict):
            raise IndeterminateError(
                "Unified schema root must be a JSON object."
            )

        one_of = document.get("oneOf")

        if not isinstance(one_of, list):
            raise IndeterminateError(
                "Unified schema oneOf must be an array."
            )

        if not one_of:
            raise IndeterminateError(
                "Unified schema oneOf must not be empty."
            )

        result: list[str] = []
        guards: list[dict[str, Any]] = []

        for index, branch in enumerate(one_of):
            location = f"/oneOf/{index}"

            if not isinstance(branch, dict):
                raise IndeterminateError(
                    f"{location}: branch must be an object."
                )

            all_of = branch.get("allOf")

            if not isinstance(all_of, list) or len(all_of) < 2:
                raise IndeterminateError(
                    f"{location}: allOf must contain index 1."
                )

            main = all_of[1]

            if not isinstance(main, dict):
                raise IndeterminateError(
                    f"{location}/allOf/1 must be an object."
                )

            properties = main.get("properties")

            if not isinstance(properties, dict):
                raise IndeterminateError(
                    f"{location}/allOf/1/properties must be an object."
                )

            message_type = properties.get("message_type")

            if not isinstance(message_type, dict):
                raise IndeterminateError(
                    f"{location}/allOf/1/properties/message_type "
                    "must be an object."
                )

            if "const" not in message_type:
                raise IndeterminateError(
                    f"{location}/allOf/1/properties/message_type/const "
                    "is missing."
                )

            result.append(
                self.validate_type(
                    message_type["const"],
                    f"{location}/allOf/1/properties/message_type/const",
                )
            )

            for all_of_index, condition in enumerate(all_of):
                if all_of_index == 1:
                    continue

                self.extract_guards(
                    condition,
                    branch_index=index,
                    path=f"{location}/allOf/{all_of_index}",
                    guards=guards,
                )

        self.schema_document = document
        self.schema_types = result
        self.guards = guards

        self.check_duplicates("S", result)

        if len(one_of) != len(result):
            raise IndeterminateError(
                "Schema branch extraction did not produce one "
                "main discriminator per oneOf branch."
            )

        for guard in guards:
            branch_index = guard["branch_index"]
            guard_value = guard["value"]
            main_value = result[branch_index]

            if guard_value != main_value:
                self.diagnose(
                    "FAIL",
                    "GUARD_DISCRIMINATOR_MISMATCH",
                    (
                        f"Condition guard at {guard['path']} declares "
                        f"{guard_value!r}, but branch {branch_index} "
                        f"declares {main_value!r}."
                    ),
                )

    def extract_guards(
        self,
        node: Any,
        branch_index: int,
        path: str,
        guards: list[dict[str, Any]],
    ) -> None:
        """
        Extract conditional discriminator constants without treating
        them as additional top-level oneOf branches.

        Only message_type.const inside a conditional subtree is relevant.
        """

        if isinstance(node, list):
            for index, child in enumerate(node):
                self.extract_guards(
                    child,
                    branch_index,
                    f"{path}/{index}",
                    guards,
                )
            return

        if not isinstance(node, dict):
            return

        if "if" in node:
            condition = node["if"]

            if not isinstance(condition, dict):
                raise IndeterminateError(
                    f"{path}/if must be an object."
                )

            self.extract_guard_message_type(
                condition,
                branch_index,
                f"{path}/if",
                guards,
            )

            self.extract_guards(
                condition,
                branch_index,
                f"{path}/if",
                guards,
            )

        for key, value in node.items():
            if key == "if":
                continue

            if isinstance(value, (dict, list)):
                self.extract_guards(
                    value,
                    branch_index,
                    f"{path}/{key}",
                    guards,
                )

    def extract_guard_message_type(
        self,
        node: dict[str, Any],
        branch_index: int,
        path: str,
        guards: list[dict[str, Any]],
    ) -> None:
        properties = node.get("properties")

        if not isinstance(properties, dict):
            return

        message_type = properties.get("message_type")

        if message_type is None:
            return

        if not isinstance(message_type, dict):
            raise IndeterminateError(
                f"{path}/properties/message_type must be an object."
            )

        if "const" in message_type:
            value = self.validate_type(
                message_type["const"],
                f"{path}/properties/message_type/const",
            )

            guards.append(
                {
                    "branch_index": branch_index,
                    "path": f"{path}/properties/message_type/const",
                    "value": value,
                }
            )

        elif "enum" in message_type:
            raise IndeterminateError(
                f"{path}: conditional message_type.enum is unsupported."
            )

    def extract_dispatch(self) -> None:
        content = self.read_text(LIB_RELATIVE_PATH)

        match = DISPATCH_SIGNATURE.search(content)

        if match is None:
            raise IndeterminateError(
                "Cannot identify "
                "pub const UNIFIED_1_2_17_MESSAGE_TYPES: &[&str]."
            )

        body = match.group(1)

        # Remove Rust line comments before parsing the string literals.
        body = re.sub(r"//[^\n]*", "", body)

        # Only string literals are accepted inside this fixed array.
        residual = RUST_STRING.sub("", body)
        residual = re.sub(r"[\s,]", "", residual)

        if residual:
            raise IndeterminateError(
                "Unsupported syntax inside UNIFIED_1_2_17_MESSAGE_TYPES: "
                f"{residual[:100]!r}"
            )

        self.dispatch_types = RUST_STRING.findall(match.group(1))

        for index, value in enumerate(self.dispatch_types):
            self.validate_type(value, f"D[{index}]")

        self.check_duplicates("D", self.dispatch_types)

    def extract_branches(self) -> None:
        content = self.read_text(SPECS_RELATIVE_PATH)

        signature = BRANCHES_SIGNATURE.search(content)

        if signature is None:
            raise IndeterminateError(
                "Cannot identify pub static BRANCHES: &[BranchSpec]."
            )

        if GENERATED_MARKER.search(content) is None:
            self.diagnose(
                "FAIL",
                "GENERATED_MARKER_MISSING",
                "Generated branch specification marker is missing.",
            )

        body_start = signature.end()
        body = self.extract_rust_array_body(
            content,
            body_start,
        )

        matches = list(BRANCH_MESSAGE_TYPE.finditer(body))

        if not matches:
            raise IndeterminateError(
                "BRANCHES contains no identifiable message_type fields."
            )

        values = [match.group(1) for match in matches]

        for index, value in enumerate(values):
            self.validate_type(value, f"B[{index}]")

        self.branch_types = values
        self.check_duplicates("B", values)

        # Ensure the extracted literals belong to BranchSpec entries,
        # rather than unrelated nested declarations.
        branch_spec_count = len(
            re.findall(r"\bBranchSpec\s*\{", body)
        )

        if branch_spec_count != len(values):
            raise IndeterminateError(
                "BRANCHES structure is unsupported: the number of "
                "BranchSpec entries does not match message_type fields."
            )

    @staticmethod
    def extract_rust_array_body(
        content: str,
        start: int,
    ) -> str:
        depth = 1
        in_string = False
        escaped = False
        in_line_comment = False
        in_block_comment = False

        index = start

        while index < len(content):
            char = content[index]
            next_char = (
                content[index + 1]
                if index + 1 < len(content)
                else ""
            )

            if in_line_comment:
                if char == "\n":
                    in_line_comment = False
                index += 1
                continue

            if in_block_comment:
                if char == "*" and next_char == "/":
                    in_block_comment = False
                    index += 2
                else:
                    index += 1
                continue

            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False

                index += 1
                continue

            if char == "/" and next_char == "/":
                in_line_comment = True
                index += 2
                continue

            if char == "/" and next_char == "*":
                in_block_comment = True
                index += 2
                continue

            if char == '"':
                in_string = True
                index += 1
                continue

            if char in ("{", "["):
                depth += 1
            elif char in ("}", "]"):
                depth -= 1

            if depth == 0:
                return content[start:index]

            index += 1

        raise IndeterminateError(
            "Unterminated BRANCHES Rust array."
        )

    @staticmethod
    def find_test_function(
        source: str,
        name: str,
    ) -> tuple[str, int] | None:
        pattern = re.compile(
            r"#\s*\[\s*test\s*\]\s*"
            r"(?:#\s*\[[^\]]+\]\s*)*"
            r"(?:pub\s+)?fn\s+"
            + re.escape(name)
            + r"\s*\([^)]*\)\s*\{",
            re.S,
        )

        match = pattern.search(source)

        if match is None:
            return None

        opening = source.find("{", match.start(), match.end())

        if opening < 0:
            return None

        depth = 1
        in_string = False
        escaped = False
        in_line_comment = False
        in_block_comment = False

        index = opening + 1

        while index < len(source):
            char = source[index]
            next_char = (
                source[index + 1]
                if index + 1 < len(source)
                else ""
            )

            if in_line_comment:
                if char == "\n":
                    in_line_comment = False
                index += 1
                continue

            if in_block_comment:
                if char == "*" and next_char == "/":
                    in_block_comment = False
                    index += 2
                else:
                    index += 1
                continue

            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False

                index += 1
                continue

            if char == "/" and next_char == "/":
                in_line_comment = True
                index += 2
                continue

            if char == "/" and next_char == "*":
                in_block_comment = True
                index += 2
                continue

            if char == '"':
                in_string = True
                index += 1
                continue

            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1

                if depth == 0:
                    return source[opening + 1:index], match.start()

            index += 1

        raise IndeterminateError(
            f"Unterminated Rust test function: {name}."
        )

    @staticmethod
    def remove_rust_comments(source: str) -> str:
        result: list[str] = []

        index = 0
        in_string = False
        escaped = False
        in_line_comment = False
        in_block_comment = False

        while index < len(source):
            char = source[index]
            next_char = (
                source[index + 1]
                if index + 1 < len(source)
                else ""
            )

            if in_line_comment:
                if char == "\n":
                    result.append("\n")
                    in_line_comment = False
                index += 1
                continue

            if in_block_comment:
                if char == "*" and next_char == "/":
                    in_block_comment = False
                    index += 2
                else:
                    index += 1
                continue

            if in_string:
                result.append(char)

                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False

                index += 1
                continue

            if char == "/" and next_char == "/":
                in_line_comment = True
                index += 2
                continue

            if char == "/" and next_char == "*":
                in_block_comment = True
                index += 2
                continue

            result.append(char)

            if char == '"':
                in_string = True

            index += 1

        return "".join(result)

    def inspect_conformance_test(
        self,
        name: str,
        body: str,
    ) -> dict[str, Any]:
        code = self.remove_rust_comments(body)

        # Identify actual schema oneOf traversal or the equivalent
        # generated BRANCHES traversal for the discriminator-only test.
        schema_iteration_match = re.search(
            r"\bfor\s+(\w+)\s+in\s+branches\s*\(\s*&?\s*schema\s*\)\s*\{",
            code,
        )

        generated_iteration_match = re.search(
            r"\bfor\s+(\w+)\s+in\s+specs::BRANCHES\s*\{",
            code,
        )

        schema_iterator = bool(
            re.search(
                r"\bbranches\s*\([^)]*\)\s*"
                r"\.\s*(?:iter|into_iter)\s*\(",
                code,
            )
        )

        direct_one_of_iteration = bool(
            re.search(
                r"\bfor\s+\w+\s+in\s+"
                r"(?:schema\s*\[\s*\"oneOf\"\s*\]"
                r"|schema\s*\.\s*get\s*\(\s*\"oneOf\")",
                code,
            )
        )

        # Keep the generated-table alternative narrowly scoped to the
        # discriminator-only test. The other four tests retain their
        # schema-branch traversal requirement.
        use_generated_branches = (
            name
            == "discriminator_only_payload_fails_on_first_envelope_requirement"
            and generated_iteration_match is not None
        )

        if use_generated_branches:
            iteration_match = generated_iteration_match
        else:
            iteration_match = schema_iteration_match

        iterates_schema = (
            iteration_match is not None
            or schema_iterator
            or direct_one_of_iteration
        )

        loop_variable = (
            iteration_match.group(1)
            if iteration_match is not None
            else None
        )

        # The discriminator must be obtained from the actual loop
        # variable, not from an unrelated branch or hardcoded type.
        if use_generated_branches and loop_variable is not None:
            escaped_variable = re.escape(loop_variable)

            reads_discriminator = bool(
                re.search(
                    rf"\bschema_message_type\s*\(\s*{escaped_variable}\s*\)",
                    code,
                )
                or re.search(
                    rf"\b{escaped_variable}\s*\.\s*message_type\b",
                    code,
                )
            )
        else:
            reads_discriminator = bool(
                re.search(
                    r"schema_message_type\s*\(\s*\w+\s*\)",
                    code
                )
                or re.search(
                    r"\[\s*\"allOf\"\s*\]\s*\[\s*1\s*\]",
                    code,
                )
            )

        hardcoded_unified_types = re.findall(
            r'"(?:COC_RECOVERY_CUTOFF_BATCH|'
            r'PARTICIPANT_SET_RECONCILIATION|'
            r'OWNER_LOCAL_PENDING_GATE|'
            r'OWNER_LOCAL_GATE_RELEASE|'
            r'RECOVERY_EPOCH_COMPLETED|'
            r'JF10_PREPARE_INTENT_REGISTERED|'
            r'JF10_PREPARED_PARTICIPANT_REGISTERED|'
            r'JF10_I_TERMINAL_DECISION_OBSERVED|'
            r'JF10_STORAGE_PARTICIPANT_RESOLVED|'
            r'JF10_BRIDGE_RECONCILIATION_RECORDED|'
            r'C_PROVIDER_OUTCOME_RECORDED)"',
            code,
        )

        # Assertions must be executable statements, not comments or strings.
        has_assertion = bool(
            re.search(
                r"\bassert(?:_eq|_ne)?\s*!?\s*\(",
                code,
            )
            or re.search(
                r"\b(?:panic|unwrap_or_else|expect)\s*!?\s*\(",
                code,
            )
        )

        # Require a non-empty loop body containing an assertion that
        # can fail. A bare assert!(true) is not sufficient.
        branch_assertion = False

        if iteration_match is not None:
            loop_body = self.extract_rust_array_body(
                code,
                iteration_match.end(),
            )

            loop_code = self.remove_rust_comments(loop_body)
            loop_code = loop_code.strip()

            meaningful_statements = bool(
                re.search(
                    r"\b(?:let|assert|error_for_missing|"
                    r"validate_unified_1_2_17_envelope|"
                    r"validate_unified_1_2_17_envelope_report|"
                    r"panic|unwrap_or_else|expect)\b",
                    loop_code,
                )
            )

            failing_assertion = bool(
                re.search(
                    r"\bassert(?:_eq|_ne)?\s*!?\s*\(",
                    loop_code,
                )
                or re.search(
                    r"\b(?:error_for_missing|"
                    r"validate_unified_1_2_17_envelope|"
                    r"validate_unified_1_2_17_envelope_report|"
                    r"panic|unwrap_or_else|expect)\s*!?\s*\(",
                    loop_code,
                )
            )

            # Reject an assertion whose only condition is literal true.
            assertion_only_true = bool(
                re.fullmatch(
                    r"\s*assert!\s*\(\s*true\s*\)\s*;?\s*",
                    loop_code,
                )
            )

            branch_assertion = (
                meaningful_statements
                and failing_assertion
                and not assertion_only_true
            )

        elif direct_one_of_iteration:
            branch_assertion = has_assertion

        # First test also needs to compare the generated table with
        # the schema branch collection.
        table_comparison = (
            name != "generated_table_matches_schema_for_all_branches"
            or (
                "specs::BRANCHES" in code
                and "schema_types" in code
                and "table_types" in code
            )
        )

        # Test-specific validation prevents accepting an unrelated
        # loop and assertion as proof of the required coverage.
        required_tokens = {
            "generated_table_matches_schema_for_all_branches": (
                "envelope_required",
                "branch_required",
                "declared",
                "envelope_consts",
                "enums",
                "conditionals",
            ),
            "minimum_schema_fixtures_validate_and_report_all_conditionals": (
                "minimal_object",
                "schema_conditions",
                "validate_unified_1_2_17_envelope_report",
            ),
            "discriminator_only_payload_fails_on_first_envelope_requirement": (
                "commonEnvelope",
                "required",
                "error_for_missing",
            ),
            "deleting_payload_digest_fails_for_every_branch": (
                "minimal_object",
                "payload_digest",
                "error_for_missing",
            ),
            "deleting_each_required_field_fails_for_every_branch": (
                "required_for",
                "error_for_missing",
            ),
        }

        tokens_present = all(
            token in code
            for token in required_tokens[name]
        )

        if name == "generated_table_matches_schema_for_all_branches":
            tokens_present = (
                tokens_present
                and "schema_message_type" in code
                and "BTreeSet" in code
            )

        if name == "minimum_schema_fixtures_validate_and_report_all_conditionals":
            tokens_present = (
                tokens_present
                and "schema_message_type" in code
            )

        if name in (
            "deleting_payload_digest_fails_for_every_branch",
            "deleting_each_required_field_fails_for_every_branch",
        ):
            tokens_present = (
                tokens_present
                and "schema_message_type" in code
            )

        checks = {
            "iterates_schema_oneOf": iterates_schema,
            "uses_schema_discriminator": reads_discriminator,
            "has_executable_assertion": has_assertion,
            "assertion_inside_branch_loop": branch_assertion,
            "no_hardcoded_unified_types": not hardcoded_unified_types,
            "uses_required_test_operations": tokens_present,
            "generated_table_comparison": table_comparison,
        }

        return {
            "present": True,
            "checks": checks,
            "valid": all(checks.values()),
        }

    def extract_tests(self) -> None:
        source = self.read_text(CONFORMANCE_RELATIVE_PATH)

        for name in TEST_NAMES:
            found = self.find_test_function(source, name)

            if found is None:
                self.tests[name] = {
                    "present": False,
                    "valid": False,
                    "checks": {},
                }

                self.diagnose(
                    "FAIL",
                    "CONFORMANCE_TEST_MISSING",
                    f"Required conformance test is missing: {name}.",
                )
                continue

            body, _ = found

            result = self.inspect_conformance_test(
                name,
                body,
            )

            self.tests[name] = result

            if not result["valid"]:
                failed_checks = [
                    key
                    for key, value in result["checks"].items()
                    if not value
                ]

                self.diagnose(
                    "ERROR",
                    "CONFORMANCE_TEST_UNRECOGNIZABLE",
                    (
                        f"Cannot statically confirm required coverage "
                        f"for {name}: {', '.join(failed_checks)}."
                    ),
                )

        if len(self.tests) != 5:
            raise IndeterminateError(
                "The required conformance test set is not exactly five."
            )

        if all(
            test["present"] and test["valid"]
            for test in self.tests.values()
        ):
            self.diagnose(
                "INFO",
                "CONFORMANCE_COVERAGE_RECOGNIZED",
                "All five required branch traversal tests are recognized.",
            )

    def extract_drift_tests(self) -> None:
        source = self.read_text(DRIFT_RELATIVE_PATH)

        for name in DRIFT_TEST_NAMES:
            found = self.find_test_function(source, name)

            self.drift_tests[name] = found is not None

            if found is None:
                self.diagnose(
                    "FAIL",
                    "DRIFT_TEST_MISSING",
                    f"Required schema drift test is missing: {name}.",
                )
                continue

            body, _ = found
            code = self.remove_rust_comments(body)

            if name == "embedded_schema_matches_source_schema":
                recognizable = (
                    "SCHEMA_JSON" in code
                    and "SOURCE_SCHEMA" in code
                    and "assert" in code
                )
            else:
                recognizable = (
                    "UNIFIED_1_2_17_MESSAGE_TYPES" in code
                    and "BRANCHES" in code
                    and "assert" in code
                )

            if not recognizable:
                self.diagnose(
                    "ERROR",
                    "DRIFT_TEST_UNRECOGNIZABLE",
                    (
                        f"Cannot statically recognize the required "
                        f"drift assertion in {name}."
                    ),
                )

    def check_embedded_schema(self) -> None:
        content = self.read_text(
            SPECS_RELATIVE_PATH
        )

        match = re.search(
            r'\bSCHEMA_JSON\s*:\s*&str\s*=\s*'
            r'r(?P<hashes>#+)"(?P<body>.*?)"(?P=hashes)\s*;',
            content,
            re.S,
        )

        if match is None:
            raise IndeterminateError(
                "Cannot identify embedded SCHEMA_JSON raw string "
                "in unified_1_2_17_specs.rs."
            )

        try:
            embedded = json.loads(match.group("body"))
        except json.JSONDecodeError as exc:
            raise IndeterminateError(
                "Embedded SCHEMA_JSON is not valid JSON: "
                f"line {exc.lineno}, column {exc.colno}: {exc.msg}"
            ) from exc

        if embedded != self.schema_document:
            self.diagnose(
                "FAIL",
                "EMBEDDED_SCHEMA_DRIFT",
                (
                    "Embedded SCHEMA_JSON is not structurally equal "
                    "to the source unified 1.2.17 schema."
                ),
            )
        else:
            self.diagnose(
                "INFO",
                "EMBEDDED_SCHEMA_MATCH",
                "Embedded SCHEMA_JSON equals the source schema structurally.",
            )

    def check_duplicates(
        self,
        label: str,
        values: list[str],
    ) -> None:
        duplicates = self.duplicate_values(values)

        if duplicates:
            self.diagnose(
                "FAIL",
                "DUPLICATE_MESSAGE_TYPES",
                (
                    f"{label} contains duplicate message_type values: "
                    f"{', '.join(duplicates)}."
                ),
            )

    def compare_sequences(self) -> None:
        s = self.schema_types
        d = self.dispatch_types
        b = self.branch_types

        schema_set = set(s)
        dispatch_set = set(d)
        branch_set = set(b)

        missing_impl = schema_set - dispatch_set
        extra_impl = dispatch_set - schema_set

        # A type is missing from the validator table if it exists
        # in either authoritative source but not in BRANCHES.
        missing_branch = (schema_set | dispatch_set) - branch_set

        missing_test = set()

        tests_valid = (
            len(self.tests) == 5
            and all(
                item.get("present") and item.get("valid")
                for item in self.tests.values()
            )
        )

        if not tests_valid:
            missing_test = schema_set

        # Additional branch-only entries are implementation extras.
        extra_branch = branch_set - schema_set

        if missing_branch:
            self.diagnose(
                "FAIL",
                "MISSING_VALIDATOR_BRANCH",
                (
                    "Types absent from BRANCHES: "
                    + ", ".join(sorted(missing_branch))
                ),
            )

        if extra_branch:
            self.diagnose(
                "FAIL",
                "EXTRA_VALIDATOR_BRANCH",
                (
                    "Types present in BRANCHES but absent from schema: "
                    + ", ".join(sorted(extra_branch))
                ),
            )

        if missing_impl:
            self.diagnose(
                "FAIL",
                "MISSING_IMPL",
                (
                    "Schema types missing from dispatch: "
                    + ", ".join(sorted(missing_impl))
                ),
            )

        if extra_impl:
            self.diagnose(
                "FAIL",
                "EXTRA_IN_IMPL",
                (
                    "Dispatch types absent from schema: "
                    + ", ".join(sorted(extra_impl))
                ),
            )

        same_order = s == d == b

        if not same_order:
            self.diagnose(
                "FAIL",
                "ORDER_DRIFT",
                "S, D, and B are not identical ordered sequences.",
            )

        if not missing_impl and not extra_impl and same_order:
            self.diagnose(
                "INFO",
                "TYPE_SEQUENCE_MATCH",
                "S, D, and B have identical values and ordering.",
            )

        all_types = list(dict.fromkeys(s + d + b))

        for message_type in all_types:
            if message_type in missing_impl:
                category = "MISSING_IMPL"
            elif message_type in extra_impl:
                category = "EXTRA_IN_IMPL"
            elif message_type in missing_test:
                category = "MISSING_TEST"
            else:
                category = "PARITY"

            # The classification vocabulary is deliberately closed.
            if category not in self.counts:
                raise IndeterminateError(
                    f"Unsupported classification: {category}"
                )

            self.classifications.append(
                {
                    "message_type": message_type,
                    "classification": category,
                    "schema": message_type in schema_set,
                    "dispatch": message_type in dispatch_set,
                    "branches": message_type in branch_set,
                    "conformance_covered": (
                        tests_valid and message_type in schema_set
                    ),
                }
            )

            self.counts[category] += 1

        # A validator branch missing from B is deterministic drift.
        # It is reported separately because the four classification
        # values are reserved for schema/dispatch/test differences.
        if missing_branch or extra_branch:
            for item in self.classifications:
                if (
                    item["message_type"] in missing_branch
                    or item["message_type"] in extra_branch
                ):
                    item["validator_drift"] = True

        self.same_order = same_order

    def check_phase2_presence(self) -> None:
        phase2_schema = (
            self.repo_root
            / "08-bmcp-protocol"
            / "schemas"
            / "bmcp.coc-jf10-unified-1.3.0.schema.json"
        )

        self.phase2_schema_present = phase2_schema.is_file()

    def check_forward_declarations(self) -> None:
        path = self.repo_root / FORWARD_RELATIVE_PATH

        if not path.is_file():
            raise IndeterminateError(
                "Forward declarations are enabled, but the file is missing: "
                f"{FORWARD_RELATIVE_PATH}"
            )

        declarations = self.read_json(FORWARD_RELATIVE_PATH)

        if not isinstance(declarations, dict):
            raise IndeterminateError(
                "Forward declaration root must be an object."
            )

        version = declarations.get("phase2_schema_version")
        types = declarations.get("phase2_message_types")

        if not isinstance(version, str) or not version.strip():
            raise IndeterminateError(
                "Forward declaration phase2_schema_version is invalid."
            )

        if not isinstance(types, list):
            raise IndeterminateError(
                "Forward declaration phase2_message_types must be an array."
            )

        results: list[dict[str, Any]] = []
        seen: set[str] = set()

        for index, declaration in enumerate(types):
            location = f"phase2_message_types[{index}]"

            if not isinstance(declaration, dict):
                raise IndeterminateError(
                    f"{location} must be an object."
                )

            message_type = self.validate_type(
                declaration.get("message_type"),
                f"{location}.message_type",
            )

            source_schema = declaration.get("source_schema")
            decision = declaration.get("decision_reference")
            status = declaration.get("status")

            if not isinstance(source_schema, str) or not source_schema:
                raise IndeterminateError(
                    f"{location}.source_schema is required."
                )

            if not isinstance(decision, str) or not decision.strip():
                raise IndeterminateError(
                    f"{location}.decision_reference is required."
                )

            if not isinstance(status, str) or not status.strip():
                raise IndeterminateError(
                    f"{location}.status is required."
                )

            if message_type in seen:
                self.diagnose(
                    "FAIL",
                    "FORWARD_DUPLICATE",
                    f"Duplicate forward declaration: {message_type}.",
                )

            seen.add(message_type)

            source_path = self.repo_root / "08-bmcp-protocol" / "schemas" / source_schema

            if not source_path.is_file():
                self.diagnose(
                    "FAIL",
                    "FORWARD_SCHEMA_MISSING",
                    (
                        f"Forward declaration {message_type} references "
                        f"missing schema {source_schema}."
                    ),
                )
                continue

            source_document = self.read_json(
                Path("08-bmcp-protocol") / "schemas" / source_schema
            )

            if not isinstance(source_document, dict):
                raise IndeterminateError(
                    f"Forward schema {source_schema} root is not an object."
                )

            found = self.find_schema_message_type(
                source_document,
                message_type,
            )

            if not found:
                self.diagnose(
                    "FAIL",
                    "FORWARD_SCHEMA_MISMATCH",
                    (
                        f"Declared type {message_type} cannot be found "
                        f"in source schema {source_schema}."
                    ),
                )

            if message_type in self.schema_types:
                self.diagnose(
                    "FAIL",
                    "FORWARD_OVERLAPS_PHASE1",
                    (
                        f"Forward declaration {message_type} overlaps "
                        "the Phase 1 baseline."
                    ),
                )

            results.append(
                {
                    "message_type": message_type,
                    "source_schema": source_schema,
                    "decision_reference": decision,
                    "status": status,
                    "schema_match": found,
                }
            )

        self.forward_result = {
            "phase2_schema_version": version,
            "declarations": results,
            "count": len(results),
        }

    @staticmethod
    def find_schema_message_type(
        document: Any,
        message_type: str,
    ) -> bool:
        """
        Search only discriminator declarations in schema structures.

        Both top-level branch discriminators and nested definitions are
        examined, but arbitrary strings elsewhere are not treated as
        message_type declarations.
        """

        if isinstance(document, list):
            return any(
                Checker.find_schema_message_type(item, message_type)
                for item in document
            )

        if not isinstance(document, dict):
            return False

        properties = document.get("properties")

        if isinstance(properties, dict):
            declaration = properties.get("message_type")

            if isinstance(declaration, dict):
                if declaration.get("const") == message_type:
                    return True

                enum = declaration.get("enum")

                if isinstance(enum, list) and message_type in enum:
                    return True

        return any(
            Checker.find_schema_message_type(value, message_type)
            for value in document.values()
            if isinstance(value, (dict, list))
        )

    def run(self) -> dict[str, Any]:
        try:
            self.extract_schema()
            self.extract_dispatch()
            self.extract_branches()
            self.extract_tests()
            self.extract_drift_tests()
            self.check_embedded_schema()
            self.compare_sequences()
            self.check_phase2_presence()

            if self.allow_forward:
                self.check_forward_declarations()

        except IndeterminateError as exc:
            self.diagnose(
                "ERROR",
                "INDETERMINATE",
                str(exc),
            )

        except (OSError, UnicodeError, ValueError, TypeError) as exc:
            self.diagnose(
                "ERROR",
                "UNSUPPORTED_STRUCTURE",
                f"Unexpected input or structure error: {exc}",
            )

        return self.result()

    def result(self) -> dict[str, Any]:
        return {
            "checker": "check_bmcp_message_type_parity",
            "phase1_protocol_baseline": PHASE1_PROTOCOL_BASELINE,
            "rust_wire_schema_version": RUST_WIRE_SCHEMA_VERSION,
            "phase1_schema_file": SCHEMA_FILENAME,
            "phase2_schema_present": self.phase2_schema_present,
            "allow_forward": self.allow_forward,
            "S": self.schema_types,
            "D": self.dispatch_types,
            "B": self.branch_types,
            "T": {
                "count": len(self.tests),
                "required_count": 5,
                "tests": self.tests,
                "drift_tests": self.drift_tests,
            },
            "guards": self.guards,
            "same_order": getattr(self, "same_order", False),
            "counts": self.counts,
            "classifications": self.classifications,
            "forward_declarations": self.forward_result,
            "exit_code": self.exit_code,
            "exit_semantics": EXIT_SEMANTICS,
            "diagnostics": self.diagnostics,
        }


def configure_stdout() -> None:
    """Prevent Windows console encoding failures."""

    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(
                encoding="utf-8",
                errors="backslashreplace",
            )
    except (OSError, ValueError):
        pass


def print_text_report(result: dict[str, Any]) -> None:
    print("BMCP 1.2.17 schema-to-dispatch parity")
    print("=" * 48)
    print()

    print(
        f"Phase 1 baseline: {result['phase1_protocol_baseline']}"
    )
    print(
        f"Rust wire schema version: "
        f"{result['rust_wire_schema_version']}"
    )
    print(
        f"Phase 1 schema: {result['phase1_schema_file']}"
    )
    print(
        f"Phase 2 schema present: "
        f"{result['phase2_schema_present']}"
    )
    print()

    print("Authoritative sequences")
    print("-" * 48)

    for name in ("S", "D", "B"):
        values = result[name]
        print(f"{name}: {len(values)}")

    print(
        f"T: {result['T']['count']}/"
        f"{result['T']['required_count']} required traversal tests"
    )

    print(
        f"Same ordering: "
        f"{'YES' if result['same_order'] else 'NO'}"
    )

    print()
    print("Classification counts")
    print("-" * 48)

    for name in (
        "PARITY",
        "MISSING_IMPL",
        "MISSING_TEST",
        "EXTRA_IN_IMPL",
    ):
        print(f"{name}: {result['counts'][name]}")

    print()
    print("Per-type classification")
    print("-" * 48)

    if not result["classifications"]:
        print("No type classifications available.")
    else:
        for item in result["classifications"]:
            extra = (
                " [VALIDATOR_DRIFT]"
                if item.get("validator_drift")
                else ""
            )

            print(
                f"{item['message_type']}: "
                f"{item['classification']}{extra}"
            )

    print()
    print("Conditional guards")
    print("-" * 48)

    if not result["guards"]:
        print("No conditional message_type guards found.")
    else:
        for guard in result["guards"]:
            print(
                f"{guard['path']}: {guard['value']} "
                f"(branch {guard['branch_index']})"
            )

    print()
    print("Diagnostics")
    print("-" * 48)

    if not result["diagnostics"]:
        print("No diagnostics.")
    else:
        for diagnostic in result["diagnostics"]:
            print(
                f"[{diagnostic['severity']}] "
                f"{diagnostic['code']}: "
                f"{diagnostic['message']}"
            )

    print()
    print("Exit code")
    print("-" * 48)

    print(f"{result['exit_code']}:")
    print(EXIT_SEMANTICS[str(result["exit_code"])])


def parse_arguments() -> argparse.Namespace:
    default_root = Path(__file__).resolve().parents[1]

    parser = argparse.ArgumentParser(
        description=(
            "Read-only BMCP 1.2.17 schema/dispatch/branch/test "
            "parity checker."
        )
    )

    parser.add_argument(
        "--repo-root",
        type=Path,
        default=default_root,
        help=(
            "Repository root. Defaults to the parent of the scripts "
            "directory containing this file."
        ),
    )

    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output structured JSON.",
    )

    parser.add_argument(
        "--allow-forward",
        action="store_true",
        help=(
            "Additionally validate the explicit Phase 2 forward "
            "declaration file."
        ),
    )

    return parser.parse_args()


def main() -> int:
    configure_stdout()

    args = parse_arguments()

    checker = Checker(
        repo_root=args.repo_root,
        allow_forward=args.allow_forward,
    )

    result = checker.run()

    if args.json_output:
        print(
            json.dumps(
                result,
                ensure_ascii=True,
                indent=2,
                sort_keys=False,
            )
        )
    else:
        print_text_report(result)

    return int(result["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
