#!/usr/bin/env python3
"""Shared fail-closed failure-set comparison primitive.

Exit codes:
  0: no newly introduced failures
  1: one or more newly introduced failures
  2: comparison is incomplete or failure identities are ambiguous
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass
from typing import Any, Callable, Iterable


@dataclass(frozen=True, order=True)
class FailureKey:
    checker: str
    violation_type: str
    subject: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return {
            "checker": self.checker,
            "violation_type": self.violation_type,
            "subject": list(self.subject),
        }


@dataclass(frozen=True)
class Failure:
    key: FailureKey
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key.as_dict(),
            "evidence": self.evidence,
        }


class FailureSetError(Exception):
    """A trustworthy failure-set comparison cannot be established."""


def make_failure_key(
    checker: str,
    violation_type: str,
    *subject: str,
) -> FailureKey:
    if not checker or not violation_type or not subject:
        raise FailureSetError("failure identity is incomplete")

    if any(not isinstance(item, str) or not item.strip() for item in subject):
        raise FailureSetError("failure subject contains an invalid component")

    return FailureKey(
        checker=checker,
        violation_type=violation_type,
        subject=tuple(subject),
    )


def _index(
    failures: Iterable[Failure],
    label: str,
) -> dict[FailureKey, Failure]:
    indexed: dict[FailureKey, Failure] = {}
    counts: Counter[FailureKey] = Counter()

    try:
        for failure in failures:
            if not isinstance(failure, Failure):
                raise FailureSetError(
                    f"{label}: expected structured Failure instances"
                )
            if not isinstance(failure.key, FailureKey):
                raise FailureSetError(f"{label}: invalid failure key")
            counts[failure.key] += 1
            indexed[failure.key] = failure
    except FailureSetError:
        raise
    except Exception as exc:
        raise FailureSetError(
            f"{label}: failure enumeration failed: {exc}"
        ) from exc

    duplicates = sorted(
        key for key, count in counts.items() if count != 1
    )
    if duplicates:
        raise FailureSetError(
            f"{label}: duplicate failure identities: "
            + json.dumps(
                [item.as_dict() for item in duplicates],
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    return indexed


def compare_failure_sets(
    base_failures: Iterable[Failure],
    candidate_failures: Iterable[Failure],
    *,
    key: Callable[[Failure], FailureKey] | None = None,
) -> list[Failure]:
    """Return candidate failures absent from base.

    Duplicate identities and invalid inputs fail closed.
    Evidence and line numbers are deliberately excluded from identity.
    """
    base = _index(base_failures, "base")
    candidate = _index(candidate_failures, "candidate")

    if key is not None:
        for label, values in (
            ("base", base.values()),
            ("candidate", candidate.values()),
        ):
            for failure in values:
                try:
                    computed = key(failure)
                except Exception as exc:
                    raise FailureSetError(
                        f"{label}: failure key construction failed: {exc}"
                    ) from exc
                if computed != failure.key:
                    raise FailureSetError(
                        f"{label}: supplied key disagrees with failure identity"
                    )

    return [
        candidate[item]
        for item in sorted(set(candidate) - set(base))
    ]


def compare(
    base_failures: Iterable[Failure],
    candidate_failures: Iterable[Failure],
) -> int:
    try:
        new = compare_failure_sets(base_failures, candidate_failures)
    except FailureSetError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2

    for failure in new:
        print(
            "NEW: "
            + json.dumps(
                failure.to_dict(),
                ensure_ascii=False,
                sort_keys=True,
            )
        )

    if new:
        print(f"DIFF_FAIL: new_failures={len(new)}")
        return 1

    print("DIFF_PASS: new_failures=0")
    return 0


def _self_check() -> int:
    a = Failure(
        make_failure_key(
            "manifest-blob-pins", "PATH_MISSING",
            "14-ai-development/work-items/AID-1/manifest.yaml",
            "root_blob", "README.md",
        ),
        {"line": 10},
    )
    moved = Failure(
        a.key,
        {"line": 99},
    )
    b = Failure(
        make_failure_key(
            "manifest-blob-pins", "PATH_MISSING",
            "14-ai-development/work-items/AID-2/manifest.yaml",
            "root_blob", "README.md",
        ),
        {"line": 20},
    )

    assert compare_failure_sets([a], [moved]) == []
    assert compare_failure_sets([a], []) == []
    assert compare_failure_sets([], [b]) == [b]

    try:
        compare_failure_sets([a, a], [a])
    except FailureSetError:
        pass
    else:
        raise AssertionError("duplicate keys must fail closed")

    print("failure_set_diff self-check: PASS")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        return _self_check()

    parser.error("use --self-check")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
