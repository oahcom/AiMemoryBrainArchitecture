"""Fail-closed validation for --from-audit-cache payloads."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable


def _is_non_negative_int(value: object) -> bool:
    return type(value) is int and value >= 0


def _validate_summary_aggregates(
    summary: dict,
    primary_values: tuple[str, ...],
    prompt_dimensions: tuple[str, ...],
    commit_dimensions: tuple[str, ...],
    finding_values: tuple[str, ...],
) -> None:
    primary_status = summary.get("primary_status")
    if (
        not isinstance(primary_status, dict)
        or set(primary_status.keys()) != set(primary_values)
        or not all(_is_non_negative_int(v) for v in primary_status.values())
    ):
        raise RuntimeError("invalid --from-audit-cache primary_status aggregate")

    matrix = summary.get("matrix")
    if not isinstance(matrix, dict) or set(matrix.keys()) != set(prompt_dimensions):
        raise RuntimeError("invalid --from-audit-cache matrix aggregate")
    commit_key_set = set(commit_dimensions)
    for row in matrix.values():
        if (
            not isinstance(row, dict)
            or set(row.keys()) != commit_key_set
            or not all(_is_non_negative_int(v) for v in row.values())
        ):
            raise RuntimeError("invalid --from-audit-cache matrix aggregate")

    findings = summary.get("findings")
    if (
        not isinstance(findings, dict)
        or set(findings.keys()) != set(finding_values)
        or not all(_is_non_negative_int(v) for v in findings.values())
    ):
        raise RuntimeError("invalid --from-audit-cache findings aggregate")


def _validate_manifest_rows(
    manifests: list,
    primary_values: tuple[str, ...],
    prompt_dimensions: tuple[str, ...],
    commit_dimensions: tuple[str, ...],
    finding_values: tuple[str, ...],
) -> None:
    primary_set = set(primary_values)
    prompt_set = set(prompt_dimensions)
    commit_set = set(commit_dimensions)
    finding_set = set(finding_values)
    seen_manifests: set[str] = set()

    for idx, row in enumerate(manifests):
        if not isinstance(row, dict):
            raise RuntimeError(f"invalid --from-audit-cache manifest[{idx}] entry")

        manifest_path = row.get("manifest")
        if (
            not isinstance(manifest_path, str)
            or not manifest_path.startswith("14-ai-development/work-items/")
            or not manifest_path.endswith("/manifest.yaml")
        ):
            raise RuntimeError(f"invalid --from-audit-cache manifest[{idx}].manifest")
        if manifest_path in seen_manifests:
            raise RuntimeError(
                f"duplicate --from-audit-cache manifest path: {manifest_path}"
            )
        seen_manifests.add(manifest_path)

        work_item_id = row.get("work_item_id")
        if not isinstance(work_item_id, str) or not work_item_id.strip():
            raise RuntimeError(f"invalid --from-audit-cache manifest[{idx}].work_item_id")

        if row.get("primary_status") not in primary_set or not isinstance(
            row.get("primary_status"), str
        ):
            raise RuntimeError(
                f"invalid --from-audit-cache manifest[{idx}].primary_status"
            )

        if row.get("prompt_dimension") not in prompt_set or not isinstance(
            row.get("prompt_dimension"), str
        ):
            raise RuntimeError(
                f"invalid --from-audit-cache manifest[{idx}].prompt_dimension"
            )

        if row.get("commit_dimension") not in commit_set or not isinstance(
            row.get("commit_dimension"), str
        ):
            raise RuntimeError(
                f"invalid --from-audit-cache manifest[{idx}].commit_dimension"
            )

        row_findings = row.get("findings")
        if (
            not isinstance(row_findings, list)
            or not all(isinstance(item, str) and item in finding_set for item in row_findings)
            or len(row_findings) != len(set(row_findings))
        ):
            raise RuntimeError(f"invalid --from-audit-cache manifest[{idx}].findings")

        if type(row.get("initial_registration_eligible")) is not bool:
            raise RuntimeError(
                f"invalid --from-audit-cache manifest[{idx}].initial_registration_eligible"
            )


def load_and_validate_audit_cache(
    cache_path: Path,
    root: Path,
    commit: str,
    base: str,
    *,
    resolve_commit_fn: Callable[[Path, object], str | None],
    manifest_paths_fn: Callable[[Path, str], list[str]],
    summarize_fn: Callable[[list[dict]], dict],
    primary_values: tuple[str, ...],
    prompt_dimensions: tuple[str, ...],
    commit_dimensions: tuple[str, ...],
    finding_values: tuple[str, ...],
) -> dict:
    if not cache_path.is_file():
        raise RuntimeError("required --from-audit-cache file is missing")

    cached = json.loads(cache_path.read_text(encoding="utf-8"))
    if (
        not isinstance(cached, dict)
        or type(cached.get("schema_version")) is not int
        or cached.get("schema_version") != 1
    ):
        raise RuntimeError("invalid audit-cache schema_version")

    cached_commit = resolve_commit_fn(root, cached.get("commit"))
    cached_base = resolve_commit_fn(root, cached.get("base"))
    if cached_commit != commit or cached_base != base:
        raise RuntimeError("--from-audit-cache commit/base does not match")

    summary = cached.get("summary")
    if not isinstance(summary, dict):
        raise RuntimeError("invalid audit-cache summary payload")

    manifest_count = summary.get("manifest_count")
    manifests = summary.get("manifests")
    if not _is_non_negative_int(manifest_count) or not isinstance(manifests, list):
        raise RuntimeError("invalid audit-cache summary payload")

    if manifest_count != len(manifests):
        raise RuntimeError(
            f"--from-audit-cache manifest_count ({manifest_count}) "
            f"does not match len(manifests) ({len(manifests)})"
        )

    _validate_summary_aggregates(
        summary,
        primary_values,
        prompt_dimensions,
        commit_dimensions,
        finding_values,
    )
    _validate_manifest_rows(
        manifests,
        primary_values,
        prompt_dimensions,
        commit_dimensions,
        finding_values,
    )

    expected_paths = manifest_paths_fn(root, commit)
    actual_paths = sorted(row["manifest"] for row in manifests)
    if actual_paths != expected_paths:
        raise RuntimeError(
            f"--from-audit-cache manifests ({len(actual_paths)}) "
            f"do not match repository manifests ({len(expected_paths)})"
        )

    expected_summary = summarize_fn(manifests)
    if summary["primary_status"] != expected_summary["primary_status"]:
        raise RuntimeError("--from-audit-cache primary_status does not match manifests")
    if summary["matrix"] != expected_summary["matrix"]:
        raise RuntimeError("--from-audit-cache matrix does not match manifests")
    if summary["findings"] != expected_summary["findings"]:
        raise RuntimeError("--from-audit-cache findings does not match manifests")

    return summary
