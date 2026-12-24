#!/usr/bin/env python3
"""Stdlib-only contract tests for scripts/ci/work_item_claim_records.py."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "ci" / "work_item_claim_records.py"
DEFAULT_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
SAMPLE_SHA = "a" * 40


def _build_stdlib_yaml_shim() -> types.ModuleType:
    """Build a minimal stdlib-only YAML shim for Python -S environments."""
    yaml_mod = types.ModuleType("yaml")

    class YAMLError(Exception):
        """Stdlib fallback exception matching yaml.YAMLError."""

    def _strip_comment(line: str) -> str:
        in_single = False
        in_double = False
        escaped = False
        for idx, ch in enumerate(line):
            if escaped:
                escaped = False
                continue
            if ch == "\\" and in_double:
                escaped = True
                continue
            if ch == "'" and not in_double:
                in_single = not in_single
            elif ch == '"' and not in_single:
                in_double = not in_double
            elif ch == "#" and not in_single and not in_double:
                if idx == 0 or line[idx - 1].isspace():
                    return line[:idx].rstrip()
        if in_single or in_double:
            raise YAMLError("unterminated quoted string")
        return line.rstrip()

    def _parse_scalar(raw: str) -> object:
        text = raw.strip()
        if text in ("", "null", "Null", "NULL", "~"):
            return None
        if text in ("true", "True", "TRUE"):
            return True
        if text in ("false", "False", "FALSE"):
            return False
        if text == "{}":
            return {}
        if text == "[]":
            return []
        if text.startswith('"'):
            if len(text) < 2 or not text.endswith('"'):
                raise YAMLError(f"unterminated double-quoted scalar: {text!r}")
            try:
                return json.loads(text)
            except json.JSONDecodeError as exc:
                raise YAMLError(str(exc)) from exc
        if text.startswith("'"):
            if len(text) < 2 or not text.endswith("'"):
                raise YAMLError(f"unterminated single-quoted scalar: {text!r}")
            return text[1:-1].replace("''", "'")
        if text.startswith("[") or text.startswith("{"):
            try:
                return json.loads(text)
            except json.JSONDecodeError as exc:
                raise YAMLError(str(exc)) from exc
        try:
            return int(text)
        except ValueError:
            return text

    def _parse_block(lines: list[tuple[int, str]], index: int, indent: int) -> tuple[object, int]:
        if index >= len(lines):
            return None, index
        cur_indent, cur_text = lines[index]
        if cur_indent < indent:
            return None, index
        if cur_text == "-" or cur_text.startswith("- "):
            items: list[object] = []
            while index < len(lines):
                line_indent, text = lines[index]
                if line_indent < cur_indent:
                    break
                if line_indent > cur_indent or not (text == "-" or text.startswith("- ")):
                    raise YAMLError(f"invalid sequence indentation near: {text!r}")
                rest = text[1:].strip()
                index += 1
                if rest:
                    items.append(_parse_scalar(rest))
                elif index < len(lines) and lines[index][0] > cur_indent:
                    child, index = _parse_block(lines, index, lines[index][0])
                    items.append(child)
                else:
                    items.append(None)
            return items, index

        if ":" not in cur_text:
            if len(lines) == 1:
                return _parse_scalar(cur_text), index + 1
            raise YAMLError(f"expected mapping entry near: {cur_text!r}")

        mapping: dict[str, object] = {}
        while index < len(lines):
            line_indent, text = lines[index]
            if line_indent < cur_indent:
                break
            if line_indent > cur_indent:
                raise YAMLError(f"unexpected indentation near: {text!r}")
            if ":" not in text:
                raise YAMLError(f"missing ':' in mapping line: {text!r}")
            key_raw, val_raw = text.split(":", 1)
            key = key_raw.strip()
            if not key:
                raise YAMLError(f"empty mapping key in line: {text!r}")
            if (key.startswith('"') and key.endswith('"')) or (
                key.startswith("'") and key.endswith("'")
            ):
                key = str(_parse_scalar(key))
            val_text = val_raw.strip()
            index += 1
            if val_text:
                mapping[key] = _parse_scalar(val_text)
            elif index < len(lines) and lines[index][0] > cur_indent:
                child, index = _parse_block(lines, index, lines[index][0])
                mapping[key] = child
            else:
                mapping[key] = None
        return mapping, index

    def safe_load(stream: object) -> object:
        if stream is None:
            return None
        if isinstance(stream, bytes):
            text = stream.decode("utf-8")
        elif isinstance(stream, str):
            text = stream
        else:
            raise YAMLError(f"unsupported stream type: {type(stream).__name__}")
        prepared: list[tuple[int, str]] = []
        for raw_line in text.splitlines():
            if "\t" in raw_line[: len(raw_line) - len(raw_line.lstrip(" \t"))]:
                raise YAMLError("tab indentation is not permitted in YAML")
            cleaned = _strip_comment(raw_line)
            if not cleaned.strip():
                continue
            indent = len(cleaned) - len(cleaned.lstrip(" "))
            prepared.append((indent, cleaned.strip()))
        if not prepared:
            return None
        if len(prepared) == 1 and prepared[0][1] in ("{}", "[]"):
            return _parse_scalar(prepared[0][1])
        value, next_index = _parse_block(prepared, 0, prepared[0][0])
        if next_index != len(prepared):
            raise YAMLError(f"unexpected trailing YAML content at: {prepared[next_index][1]!r}")
        return value

    yaml_mod.YAMLError = YAMLError  # type: ignore[attr-defined]
    yaml_mod.safe_load = safe_load  # type: ignore[attr-defined]
    return yaml_mod


def _load_module() -> types.ModuleType:
    """Load scripts/ci/work_item_claim_records.py with stdlib fallback under -S."""
    inserted_shim = False
    if "yaml" not in sys.modules and importlib.util.find_spec("yaml") is None:
        sys.modules["yaml"] = _build_stdlib_yaml_shim()
        inserted_shim = True
    try:
        spec = importlib.util.spec_from_file_location(
            "work_item_claim_records_under_test",
            SCRIPT_PATH,
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if inserted_shim:
            sys.modules.pop("yaml", None)


MOD = _load_module()


def _proc(returncode: int = 0, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=["git", "show"],
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


class TestPrimaryRecordContracts(unittest.TestCase):
    """Verify primary record loading, formatting, and fail-closed boundaries."""

    def test_reads_valid_primary_record_without_touching_legacy_path(self) -> None:
        calls: list[tuple[str, ...]] = []
        payload = (
            "schema_version: 1\n"
            "work_item_id: AID-2028-020\n"
            "status: CLAIMED\n"
            "claim:\n"
            "  principal: oahcom0831-design\n"
            "  source_branch: test/ci-work-item-claim-records-20261224\n"
            "  issue_number: 4809\n"
        )

        def fake_git(*args: str) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return _proc(0, stdout=payload)

        record, reason = MOD.read_record(
            SAMPLE_SHA,
            "AID-2028-020",
            try_git_fn=fake_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertEqual(reason, "")
        self.assertIsInstance(record, dict)
        assert record is not None
        self.assertEqual(record["schema_version"], 1)
        self.assertEqual(record["work_item_id"], "AID-2028-020")
        self.assertEqual(record["status"], "CLAIMED")
        self.assertEqual(
            record["claim"]["source_branch"],
            "test/ci-work-item-claim-records-20261224",
        )
        self.assertEqual(
            calls,
            [("show", f"{SAMPLE_SHA}:scripts/ci/aid-claims/records/AID-2028-020.yaml")],
        )

    def test_accepts_empty_mapping_and_custom_record_path_template(self) -> None:
        calls: list[tuple[str, ...]] = []

        def fake_git(*args: str) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return _proc(0, stdout="{}\n")

        record, reason = MOD.read_record(
            "deadbeef",
            "AID-2028-777",
            try_git_fn=fake_git,
            record_path_template="custom/dir/{work_item_id}.yml",
        )
        self.assertEqual((record, reason), ({}, ""))
        self.assertEqual(calls, [("show", "deadbeef:custom/dir/AID-2028-777.yml")])

    def test_keyword_only_signature_and_template_key_contract(self) -> None:
        with self.assertRaises(TypeError):
            MOD.read_record(SAMPLE_SHA, "AID-2028-020", lambda *a: None, DEFAULT_TEMPLATE)

        with self.assertRaises(KeyError):
            MOD.read_record(
                SAMPLE_SHA,
                "AID-2028-020",
                try_git_fn=lambda *a: _proc(0, stdout="{}"),
                record_path_template="records/{unknown_placeholder}.yaml",
            )

    def test_primary_yaml_error_fails_closed_without_legacy_fallback(self) -> None:
        calls: list[tuple[str, ...]] = []

        def fake_git(*args: str) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return _proc(0, stdout='work_item_id: "unterminated\n')

        record, reason = MOD.read_record(
            SAMPLE_SHA,
            "AID-2028-020",
            try_git_fn=fake_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertIsNone(record)
        self.assertIn(
            f"scripts/ci/aid-claims/records/AID-2028-020.yaml at {SAMPLE_SHA} is not valid YAML:",
            reason,
        )
        self.assertEqual(len(calls), 1)

    def test_primary_non_mapping_yaml_fails_closed_without_legacy_fallback(self) -> None:
        non_mappings = [
            ("empty", ""),
            ("null", "null\n"),
            ("sequence", "- AID-2028-020\n- CLAIMED\n"),
            ("scalar_str", "just-a-string\n"),
            ("scalar_int", "42\n"),
            ("scalar_bool", "true\n"),
        ]
        for label, stdout in non_mappings:
            with self.subTest(case=label):
                calls: list[tuple[str, ...]] = []

                def fake_git(*args: str, _stdout: str = stdout) -> subprocess.CompletedProcess[str]:
                    calls.append(args)
                    return _proc(0, stdout=_stdout)

                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=fake_git,
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertIsNone(record)
                self.assertEqual(
                    reason,
                    f"scripts/ci/aid-claims/records/AID-2028-020.yaml at {SAMPLE_SHA} is not a mapping",
                )
                self.assertEqual(len(calls), 1)

    def test_non_yaml_error_from_loader_propagates(self) -> None:
        with mock.patch.object(MOD.yaml, "safe_load", side_effect=RuntimeError("boom")):
            with self.assertRaisesRegex(RuntimeError, "boom"):
                MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=lambda *a: _proc(0, stdout="k: v\n"),
                    record_path_template=DEFAULT_TEMPLATE,
                )


class TestLegacyClaimFallbackContracts(unittest.TestCase):
    """Verify read-only legacy claim.yaml compatibility and fail-closed checks."""

    def test_legacy_fallback_triggers_on_none_or_nonzero_and_normalizes(self) -> None:
        legacy_yaml = (
            "work_item_id: AID-2028-020\n"
            "status: CLAIMED\n"
            "branch: \"  feature/legacy-branch  \"\n"
            "extra_legacy_field: ignored\n"
        )
        for primary_result in (None, _proc(128, stderr="path not found"), _proc(1)):
            with self.subTest(primary_result=primary_result):
                calls: list[tuple[str, ...]] = []

                def fake_git(
                    *args: str,
                    _first: subprocess.CompletedProcess[str] | None = primary_result,
                ) -> subprocess.CompletedProcess[str] | None:
                    calls.append(args)
                    if len(calls) == 1:
                        return _first
                    return _proc(0, stdout=legacy_yaml)

                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=fake_git,
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertEqual(reason, "")
                self.assertEqual(
                    record,
                    {
                        "work_item_id": "AID-2028-020",
                        "status": "CLAIMED",
                        "claim": {"source_branch": "feature/legacy-branch"},
                    },
                )
                self.assertEqual(
                    calls,
                    [
                        ("show", f"{SAMPLE_SHA}:scripts/ci/aid-claims/records/AID-2028-020.yaml"),
                        ("show", f"{SAMPLE_SHA}:claim.yaml"),
                    ],
                )

    def test_legacy_missing_status_normalizes_to_none(self) -> None:
        responses = [
            _proc(128),
            _proc(0, stdout="work_item_id: AID-2028-020\nbranch: feat/no-status\n"),
        ]
        record, reason = MOD.read_record(
            SAMPLE_SHA,
            "AID-2028-020",
            try_git_fn=lambda *a: responses.pop(0),
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertEqual(reason, "")
        self.assertEqual(
            record,
            {
                "work_item_id": "AID-2028-020",
                "status": None,
                "claim": {"source_branch": "feat/no-status"},
            },
        )

    def test_both_primary_and_legacy_missing_reports_primary_path_violation(self) -> None:
        combos = [
            (None, None),
            (None, _proc(128)),
            (_proc(128), None),
            (_proc(1), _proc(128)),
        ]
        for first, second in combos:
            with self.subTest(first=first, second=second):
                queue = [first, second]
                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=lambda *a, q=queue: q.pop(0),
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertIsNone(record)
                self.assertEqual(
                    reason,
                    f"claim ref {SAMPLE_SHA} carries no readable scripts/ci/aid-claims/records/AID-2028-020.yaml",
                )

    def test_legacy_invalid_yaml_fails_closed(self) -> None:
        queue = [_proc(128), _proc(0, stdout='branch: "unclosed\n')]
        record, reason = MOD.read_record(
            SAMPLE_SHA,
            "AID-2028-020",
            try_git_fn=lambda *a: queue.pop(0),
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertIsNone(record)
        self.assertIn(f"claim.yaml at {SAMPLE_SHA} is not valid YAML:", reason)

    def test_legacy_non_mapping_fails_closed(self) -> None:
        for stdout in ("", "null\n", "- a\n- b\n", "scalar\n", "123\n"):
            with self.subTest(stdout=stdout):
                queue = [_proc(128), _proc(0, stdout=stdout)]
                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=lambda *a, q=queue: q.pop(0),
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertIsNone(record)
                self.assertEqual(reason, f"claim.yaml at {SAMPLE_SHA} is not a mapping")

    def test_legacy_work_item_id_mismatch_fails_closed(self) -> None:
        cases = [
            ("missing_id", "branch: main\n", None),
            ("different_id", "work_item_id: AID-2028-999\nbranch: main\n", "AID-2028-999"),
            ("padded_id", 'work_item_id: " AID-2028-020 "\nbranch: main\n', " AID-2028-020 "),
            ("int_id", "work_item_id: 2028\nbranch: main\n", 2028),
        ]
        for label, stdout, expected_declared in cases:
            with self.subTest(case=label):
                queue = [_proc(128), _proc(0, stdout=stdout)]
                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=lambda *a, q=queue: q.pop(0),
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertIsNone(record)
                self.assertEqual(
                    reason,
                    f"claim.yaml at {SAMPLE_SHA} declares work_item_id "
                    f"{expected_declared!r}, expected 'AID-2028-020'",
                )

    def test_legacy_invalid_or_blank_branch_fails_closed(self) -> None:
        invalid_branch_payloads = [
            ("missing_branch", "work_item_id: AID-2028-020\nstatus: CLAIMED\n"),
            ("null_branch", "work_item_id: AID-2028-020\nbranch: null\n"),
            ("empty_branch", 'work_item_id: AID-2028-020\nbranch: ""\n'),
            ("whitespace_branch", 'work_item_id: AID-2028-020\nbranch: "   "\n'),
            ("int_branch", "work_item_id: AID-2028-020\nbranch: 42\n"),
            ("bool_branch", "work_item_id: AID-2028-020\nbranch: true\n"),
            ("list_branch", "work_item_id: AID-2028-020\nbranch:\n  - main\n"),
            ("dict_branch", "work_item_id: AID-2028-020\nbranch:\n  name: main\n"),
        ]
        for label, stdout in invalid_branch_payloads:
            with self.subTest(case=label):
                queue = [_proc(128), _proc(0, stdout=stdout)]
                record, reason = MOD.read_record(
                    SAMPLE_SHA,
                    "AID-2028-020",
                    try_git_fn=lambda *a, q=queue: q.pop(0),
                    record_path_template=DEFAULT_TEMPLATE,
                )
                self.assertIsNone(record)
                self.assertEqual(
                    reason,
                    f"claim.yaml at {SAMPLE_SHA} has no readable root-level branch",
                )

    def test_legacy_validation_checks_work_item_id_before_branch(self) -> None:
        queue = [_proc(128), _proc(0, stdout="work_item_id: AID-2028-999\n")]
        record, reason = MOD.read_record(
            SAMPLE_SHA,
            "AID-2028-020",
            try_git_fn=lambda *a: queue.pop(0),
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertIsNone(record)
        self.assertIn("declares work_item_id 'AID-2028-999', expected 'AID-2028-020'", reason)


class TestRealGitIntegrationContracts(unittest.TestCase):
    """Verify read_record against a real temporary Git repository."""

    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir.cleanup)
        self.repo = Path(self._tmpdir.name)
        self.git_env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "Contract Test",
            "GIT_AUTHOR_EMAIL": "contract-test@example.com",
            "GIT_COMMITTER_NAME": "Contract Test",
            "GIT_COMMITTER_EMAIL": "contract-test@example.com",
        }
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True, env=self.git_env)

    def _try_git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
            env=self.git_env,
        )

    def _commit_files(self, files: dict[str, str], message: str) -> str:
        for rel_path, content in files.items():
            target = self.repo / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.repo, check=True, env=self.git_env)
        subprocess.run(
            ["git", "commit", "-q", "-m", message],
            cwd=self.repo,
            check=True,
            env=self.git_env,
        )
        return self._try_git("rev-parse", "HEAD").stdout.strip()

    def test_real_git_primary_legacy_missing_and_no_bypass_on_corrupt_primary(self) -> None:
        sha_empty = self._commit_files({"README.md": "init\n"}, "empty commit")
        rec_missing, reason_missing = MOD.read_record(
            sha_empty,
            "AID-2028-901",
            try_git_fn=self._try_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertIsNone(rec_missing)
        self.assertEqual(
            reason_missing,
            f"claim ref {sha_empty} carries no readable scripts/ci/aid-claims/records/AID-2028-901.yaml",
        )

        sha_legacy = self._commit_files(
            {
                "claim.yaml": (
                    "work_item_id: AID-2028-901\n"
                    "status: CLAIMED\n"
                    "branch: \"  feat/from-git-legacy  \"\n"
                )
            },
            "add legacy claim.yaml",
        )
        rec_legacy, reason_legacy = MOD.read_record(
            sha_legacy,
            "AID-2028-901",
            try_git_fn=self._try_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertEqual(reason_legacy, "")
        self.assertEqual(
            rec_legacy,
            {
                "work_item_id": "AID-2028-901",
                "status": "CLAIMED",
                "claim": {"source_branch": "feat/from-git-legacy"},
            },
        )

        # Corrupt primary record MUST fail closed even though valid claim.yaml exists.
        sha_corrupt_primary = self._commit_files(
            {"scripts/ci/aid-claims/records/AID-2028-901.yaml": 'bad: "unterminated\n'},
            "add corrupt primary record",
        )
        rec_corrupt, reason_corrupt = MOD.read_record(
            sha_corrupt_primary,
            "AID-2028-901",
            try_git_fn=self._try_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertIsNone(rec_corrupt)
        self.assertIn(
            f"scripts/ci/aid-claims/records/AID-2028-901.yaml at {sha_corrupt_primary} is not valid YAML:",
            reason_corrupt,
        )

        # Valid primary record takes precedence over legacy claim.yaml.
        sha_primary = self._commit_files(
            {
                "scripts/ci/aid-claims/records/AID-2028-901.yaml": (
                    "schema_version: 1\n"
                    "work_item_id: AID-2028-901\n"
                    "status: CLAIMED\n"
                    "claim:\n"
                    "  source_branch: feat/from-git-primary\n"
                )
            },
            "add valid primary record",
        )
        rec_primary, reason_primary = MOD.read_record(
            sha_primary,
            "AID-2028-901",
            try_git_fn=self._try_git,
            record_path_template=DEFAULT_TEMPLATE,
        )
        self.assertEqual(reason_primary, "")
        assert rec_primary is not None
        self.assertEqual(rec_primary["claim"]["source_branch"], "feat/from-git-primary")


if __name__ == "__main__":
    unittest.main()
