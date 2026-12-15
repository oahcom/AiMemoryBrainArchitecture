#!/usr/bin/env python3
"""Fail-closed validator for Layer-12 verification-evidence-envelope.schema.yaml.

Enforces Draft 2020-12 JSON Schema validation plus the five normative
cross-field invariants (CFI-01..CFI-05) declared in x-cross-field-invariants:
  - CFI-01: Every statement.subject[*].digest.gitCommit == layer12_evidence.subject_commit_sha
  - CFI-02: acceptance_envelope.subject_commit_sha == layer12_evidence.subject_commit_sha
  - CFI-03: case_counts.executed == passed + failed and total == executed + skipped
  - CFI-04: case_counts.executed == execution_metrics.executed_test_count and
            case_counts.skipped == execution_metrics.skipped_test_count
  - CFI-05: When axis_2_execution_integrity == PASS, passed == executed == total >= 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCHEMA_PATH = REPO_ROOT / "00-governance" / "schemas" / "verification-evidence-envelope.schema.yaml"


def load_schema(schema_path: Path = DEFAULT_SCHEMA_PATH) -> dict[str, Any]:
    with schema_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Schema at {schema_path} must be a YAML mapping")
    Draft202012Validator.check_schema(data)
    return data


def validate_cross_field_invariants(instance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    statement = instance.get("statement")
    if not isinstance(statement, dict):
        return errors
    predicate = statement.get("predicate")
    if not isinstance(predicate, dict):
        return errors
    l12 = predicate.get("layer12_evidence")
    if not isinstance(l12, dict):
        return errors

    l12_sha = l12.get("subject_commit_sha")
    subjects = statement.get("subject")
    if isinstance(subjects, list) and isinstance(l12_sha, str):
        for idx, subj in enumerate(subjects):
            if not isinstance(subj, dict):
                continue
            digest = subj.get("digest")
            if isinstance(digest, dict):
                subj_sha = digest.get("gitCommit")
                if subj_sha != l12_sha:
                    errors.append(
                        f"CFI-01: statement.subject[{idx}].digest.gitCommit ({subj_sha!r}) "
                        f"!= layer12_evidence.subject_commit_sha ({l12_sha!r})"
                    )

    acc = l12.get("acceptance_envelope")
    if isinstance(acc, dict):
        acc_sha = acc.get("subject_commit_sha")
        if isinstance(l12_sha, str) and acc_sha != l12_sha:
            errors.append(
                f"CFI-02: acceptance_envelope.subject_commit_sha ({acc_sha!r}) "
                f"!= layer12_evidence.subject_commit_sha ({l12_sha!r})"
            )

        counts = acc.get("case_counts")
        if isinstance(counts, dict):
            total = counts.get("total")
            executed = counts.get("executed")
            passed = counts.get("passed")
            failed = counts.get("failed")
            skipped = counts.get("skipped")
            if all(isinstance(v, int) and not isinstance(v, bool) for v in (total, executed, passed, failed, skipped)):
                if executed != passed + failed:
                    errors.append(
                        f"CFI-03: case_counts.executed ({executed}) != passed ({passed}) + failed ({failed})"
                    )
                if total != executed + skipped:
                    errors.append(
                        f"CFI-03: case_counts.total ({total}) != executed ({executed}) + skipped ({skipped})"
                    )

                metrics = l12.get("execution_metrics")
                if isinstance(metrics, dict):
                    m_exec = metrics.get("executed_test_count")
                    m_skip = metrics.get("skipped_test_count")
                    if m_exec != executed:
                        errors.append(
                            f"CFI-04: case_counts.executed ({executed}) != execution_metrics.executed_test_count ({m_exec})"
                        )
                    if m_skip != skipped:
                        errors.append(
                            f"CFI-04: case_counts.skipped ({skipped}) != execution_metrics.skipped_test_count ({m_skip})"
                        )

                axis_verdicts = l12.get("axis_verdicts")
                if isinstance(axis_verdicts, dict) and axis_verdicts.get("axis_2_execution_integrity") == "PASS":
                    if not (passed == executed == total and total >= 1):
                        errors.append(
                            f"CFI-05: PASS requires passed ({passed}) == executed ({executed}) == total ({total}) >= 1"
                        )

    return errors


def validate_envelope(instance: dict[str, Any], schema_path: Path = DEFAULT_SCHEMA_PATH) -> list[str]:
    schema = load_schema(schema_path)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = [
        f"SCHEMA({'.'.join(str(p) for p in err.path) or '$'}): {err.message}"
        for err in sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
    ]
    errors.extend(validate_cross_field_invariants(instance))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Layer-12 verification evidence envelope.")
    parser.add_argument("envelope_path", type=Path, help="Path to JSON/YAML evidence envelope")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH, help="Path to schema YAML")
    args = parser.parse_args(argv)
    with args.envelope_path.open("r", encoding="utf-8") as fh:
        instance = yaml.safe_load(fh)
    if not isinstance(instance, dict):
        print("INVALID: envelope root must be a mapping", file=sys.stderr)
        return 1
    errors = validate_envelope(instance, args.schema)
    if errors:
        for err in errors:
            print(f"INVALID: {err}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "VALID", "envelope": str(args.envelope_path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
