"""Fail-closed integrity validation for --from-audit-cache payloads."""
from __future__ import annotations

PRIMARY = (
    "NO_TRACE",
    "DIGEST_UNPINNED",
    "DIGEST_MISMATCH",
    "COMMIT_UNREACHABLE",
    "TRACEABLE",
)
PROMPT_DIMENSIONS = (
    "PINNED_OK",
    "HEAD_MATCH",
    "UNPINNED_MISMATCH",
    "ABSENT",
)
COMMIT_DIMENSIONS = ("REACHABLE", "UNREACHABLE", "ABSENT")
FINDINGS = (
    "digest_absent",
    "digest_not_verified",
    "digest_unpinned",
    "digest_head_mismatch",
    "digest_pinned_mismatch",
    "commit_absent",
    "commit_pending",
    "commit_unresolvable",
    "commit_unreachable",
    "commit_unexpected_for_lifecycle",
)

_PRIMARY_SET = frozenset(PRIMARY)
_PROMPT_SET = frozenset(PROMPT_DIMENSIONS)
_COMMIT_SET = frozenset(COMMIT_DIMENSIONS)
_FINDINGS_SET = frozenset(FINDINGS)


def _is_non_neg_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate_manifest_row(idx: int, row: object, seen_manifests: set[str]) -> None:
    if not isinstance(row, dict):
        raise RuntimeError(f"invalid audit-cache manifest entry at index {idx}")

    manifest_path = row.get("manifest")
    if not isinstance(manifest_path, str) or not manifest_path.strip():
        raise RuntimeError(f"invalid audit-cache manifest path at index {idx}")
    if manifest_path in seen_manifests:
        raise RuntimeError(f"duplicate audit-cache manifest entry: {manifest_path}")
    seen_manifests.add(manifest_path)

    work_item_id = row.get("work_item_id")
    if not isinstance(work_item_id, str) or not work_item_id.strip():
        raise RuntimeError(f"invalid audit-cache work_item_id at index {idx}")

    primary_status = row.get("primary_status")
    if not isinstance(primary_status, str) or primary_status not in _PRIMARY_SET:
        raise RuntimeError(
            f"invalid audit-cache primary_status at index {idx}: {primary_status!r}"
        )

    prompt_dim = row.get("prompt_dimension")
    if not isinstance(prompt_dim, str) or prompt_dim not in _PROMPT_SET:
        raise RuntimeError(
            f"invalid audit-cache prompt_dimension at index {idx}: {prompt_dim!r}"
        )

    commit_dim = row.get("commit_dimension")
    if not isinstance(commit_dim, str) or commit_dim not in _COMMIT_SET:
        raise RuntimeError(
            f"invalid audit-cache commit_dimension at index {idx}: {commit_dim!r}"
        )

    findings = row.get("findings")
    if not isinstance(findings, list) or any(
        not isinstance(item, str) or item not in _FINDINGS_SET for item in findings
    ):
        raise RuntimeError(f"invalid audit-cache findings at index {idx}")

    if not isinstance(row.get("initial_registration_eligible"), bool):
        raise RuntimeError(
            f"invalid audit-cache initial_registration_eligible at index {idx}"
        )


def validate_audit_cache_summary(
    summary: object,
    *,
    expected_manifest_paths: list[str] | None = None,
) -> None:
    """Validate audit-cache summary structure, rows, and aggregate counts."""
    if not isinstance(summary, dict):
        raise RuntimeError("invalid audit-cache summary payload")

    manifest_count = summary.get("manifest_count")
    manifests = summary.get("manifests")
    primary_status = summary.get("primary_status")
    matrix = summary.get("matrix")
    findings = summary.get("findings")

    if (
        not _is_non_neg_int(manifest_count)
        or not isinstance(manifests, list)
        or not isinstance(primary_status, dict)
        or not isinstance(matrix, dict)
        or not isinstance(findings, dict)
    ):
        raise RuntimeError("invalid audit-cache summary payload")

    if manifest_count != len(manifests):
        raise RuntimeError(
            f"audit-cache manifest_count ({manifest_count}) != len(manifests) ({len(manifests)})"
        )

    seen_manifests: set[str] = set()
    expected_primary = {status: 0 for status in PRIMARY}
    expected_matrix = {
        prompt: {commit: 0 for commit in COMMIT_DIMENSIONS}
        for prompt in PROMPT_DIMENSIONS
    }
    expected_findings = {finding: 0 for finding in FINDINGS}

    for idx, row in enumerate(manifests):
        _validate_manifest_row(idx, row, seen_manifests)
        expected_primary[row["primary_status"]] += 1
        expected_matrix[row["prompt_dimension"]][row["commit_dimension"]] += 1
        for finding in row["findings"]:
            expected_findings[finding] += 1

    if expected_manifest_paths is not None and seen_manifests != set(expected_manifest_paths):
        raise RuntimeError("audit-cache manifests do not match repository manifest set")

    if set(primary_status.keys()) != _PRIMARY_SET or any(
        not _is_non_neg_int(primary_status[k]) or primary_status[k] != expected_primary[k]
        for k in PRIMARY
    ):
        raise RuntimeError("audit-cache primary_status counts do not match manifests")

    if set(matrix.keys()) != _PROMPT_SET:
        raise RuntimeError("audit-cache matrix keys do not match expected dimensions")
    for prompt in PROMPT_DIMENSIONS:
        row_dict = matrix[prompt]
        if (
            not isinstance(row_dict, dict)
            or set(row_dict.keys()) != _COMMIT_SET
            or any(
                not _is_non_neg_int(row_dict[c]) or row_dict[c] != expected_matrix[prompt][c]
                for c in COMMIT_DIMENSIONS
            )
        ):
            raise RuntimeError("audit-cache matrix counts do not match manifests")

    if set(findings.keys()) != _FINDINGS_SET or any(
        not _is_non_neg_int(findings[k]) or findings[k] != expected_findings[k]
        for k in FINDINGS
    ):
        raise RuntimeError("audit-cache findings counts do not match manifests")
