"""Top-level check runner, summary writer, and CLI entrypoint.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import hashlib
import os
import sys

from .checks import (
    check_01_pr_fields_and_issue_references,
    check_02_pr_declaration_and_references,
    check_03_issue_policy_declarations,
    check_04_head_tree_evidence_paths,
    check_06_all_references_individually,
    check_09_manifest_and_evidence_entries,
    check_11_prompt_snapshot_hashes,
    check_12_blob_pin_integrity,
)
from .context_loader import (
    _changed_paths_for_manifest,
    _check_manifest_entries,
    _load_context,
    _load_merge_group_contexts,
    _manifest_path_from_pr,
)
from .field_parsing import _explicit_no_related_issue_declaration, _extract_field, _parse_status
from .github_client import _BLOB_BYTES_CACHE, _BLOB_CACHE, _TREE_CACHE
from .github_queries import gh_api
from .models import IncompleteValidationError, ValidationContext, ValidationError, facade_attr
from .manifest_evidence import parse_pr_issue_table
from .reference_parsing import _COMMIT_REFERENCE_CACHE, _parse_issue_declaration, _parse_reference_lines, _path_references, parse_utc_timestamp

def _member_fingerprint(ctx: ValidationContext) -> dict:
    """Identify the exact member bytes and head this verdict was made on."""
    head = ctx.pr.get("head")
    head_sha = head.get("sha") if isinstance(head, dict) else None
    return {
        "number": ctx.pr_number,
        "head_sha": head_sha if isinstance(head_sha, str) else "unknown",
        "body_sha256": hashlib.sha256(ctx.body.encode("utf-8")).hexdigest(),
    }

def _run_merge_group_checks(
    contexts: list[ValidationContext],
) -> tuple[str, list[dict]]:
    results = []
    saw_violation = False
    saw_incomplete = False

    for ctx in contexts:
        record = _member_fingerprint(ctx)
        try:
            facade_attr("_run_checks", _run_checks)(ctx)
            results.append(
                {
                    **record,
                    "status": "PRESENT",
                    "detail": "session evidence valid",
                }
            )
        except IncompleteValidationError as exc:
            saw_incomplete = True
            results.append(
                {
                    **record,
                    "status": "INCOMPLETE",
                    "detail": str(exc),
                }
            )
        except ValidationError as exc:
            saw_violation = True
            results.append(
                {
                    **record,
                    "status": "VIOLATION",
                    "detail": str(exc),
                }
            )
        except Exception as exc:
            saw_incomplete = True
            results.append(
                {
                    **record,
                    "status": "INCOMPLETE",
                    "detail": (
                        f"unexpected validation error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }
            )

    # An incomplete member prevents a complete candidate verdict, even if
    # another member has already produced a confirmed violation.
    if saw_incomplete:
        return "AI-SESSION-EVIDENCE: INCOMPLETE", results
    if saw_violation:
        return "AI-SESSION-EVIDENCE: VIOLATION", results
    return "AI-SESSION-EVIDENCE: PRESENT", results


def _write_merge_group_summary(
    verdict: str,
    results: list[dict],
) -> None:
    if verdict not in {
        "AI-SESSION-EVIDENCE: PRESENT",
        "AI-SESSION-EVIDENCE: VIOLATION",
        "AI-SESSION-EVIDENCE: INCOMPLETE",
    }:
        raise ValueError(f"invalid merge-group verdict: {verdict!r}")

    lines = [verdict]
    for result in results:
        lines.append(
            f"PR #{result['number']}: {result['status']}: "
            f"head={result.get('head_sha', 'unknown')} "
            f"body_sha256={result.get('body_sha256', 'unknown')}: "
            f"{result['detail']}"
        )

    # Always emit the complete member detail to stdout.
    for line in lines:
        print(line)

    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return

    try:
        with open(path, "a", encoding="utf-8") as stream:
            for line in lines:
                stream.write(line + "\n")
    except OSError:
        # Do not swallow the failure: main() must return INCOMPLETE/2.
        raise


SUMMARY_SCOPE_NOTE = (
    "Scope: a PRESENT verdict proves only that the declared files exist in "
    "the head tree and that their bytes are unchanged; it does not prove "
    "that the evidence is authentic, complete, or produced by the model it "
    "claims."
)


def _write_summary(verdict: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return

    try:
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(verdict + "\n")
            # Only PRESENT needs the boundary spelled out; the workflow
            # greps for lines starting with the verdict prefix, so this
            # note deliberately does not.
            if verdict.startswith("AI-SESSION-EVIDENCE: PRESENT"):
                stream.write(SUMMARY_SCOPE_NOTE + "\n")
    except OSError as exc:
        print(
            f"MISSING: cannot write GITHUB_STEP_SUMMARY: {exc}"
        )


def _historical_not_applicable(
    ctx: ValidationContext,
) -> bool:
    if not ctx.issues:
        return False

    for issue in ctx.issues.values():
        if not issue.is_historical:
            return False

        if _parse_issue_declaration(
            issue.body,
            issue.number,
        ) is not None:
            return False

    return True


def _validate_reference_scopes(
    ctx: ValidationContext,
    pr_paths: list[str],
    mapping: dict[int, tuple[str, list[str]]],
) -> None:
    """Validate duplicates separately for PR scope and each Issue row.

    A path may legally occur once in the PR declaration and once in one
    or more Issue rows. Reuse across scopes is not a duplicate.
    """
    check_06_all_references_individually(
        ctx,
        pr_paths,
    )

    for _, row_paths in mapping.values():
        check_06_all_references_individually(
            ctx,
            row_paths,
        )


def _not_applicable_verdict(ctx: ValidationContext) -> str:
    number = min(ctx.issues)
    return (
        "AI-SESSION-EVIDENCE: NOT_APPLICABLE "
        f"(linked issue #{number} predates "
        f"{os.environ['AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC']})"
    )


def _run_checks(ctx: ValidationContext) -> str:
    # Issue #1026: check_01 enforces the PR-body declaration, so the
    # historical guard below used to be unreachable for a PR that
    # declares nothing. The guard must never run against an empty map,
    # because it would then return False and the gate would validate
    # nothing (the #1003 fail-open).
    #
    # Anti-fail-open precondition: the body declares Issues and
    # ctx.issues is empty, so the resolution dropped what the body
    # declared. #1076 deleted the previous check here because it
    # compared parse_related_issues(ctx.body) against ctx.issues and
    # both sides came from the identical pr["body"] string, making the
    # condition X != X. This one compares a fact the body carries
    # against a fact _load_context resolved, so it can fire. A field
    # that is absent or blank is left to check_01, which rejects it as
    # a declaration error rather than a resolution error.
    related_field = _extract_field(ctx.body, "Related issue(s)")

    if related_field and related_field.strip() and not ctx.issues and not _explicit_no_related_issue_declaration(ctx.body):
        raise ValidationError(
            "Internal error: declared Related issue(s) were not "
            "resolved before validation"
        )

    # The declaration is required unconditionally. The #1026 ceiling used
    # to exempt a PR opened before the effective time whose Issues were
    # all historical and whose body carried neither field -- silence read
    # as "no AI work". That is a fail-open hole: #1275, #1266 and #1220
    # passed while declaring nothing, so the requirement was opt-in by
    # omission. It is closed here rather than in _parse_status, which
    # already raises on a missing field; the hole was this early return.
    # A body that declares NO with N/A references still passes.

    related = check_01_pr_fields_and_issue_references(ctx)
    pr_status, pr_paths = check_02_pr_declaration_and_references(ctx)

    work_item_id = _extract_field(ctx.body, "Work Item ID")
    if (
        work_item_id is not None
        and work_item_id.strip().upper() == "NONE"
        and not related
    ):
        raise ValidationError(
            "Work Item ID NONE requires at least one related Issue"
        )

    mapping = parse_pr_issue_table(
        ctx.body,
        ctx.repo,
    )

    if set(mapping) != set(related):
        missing = sorted(set(related) - set(mapping))
        extra = sorted(set(mapping) - set(related))
        raise ValidationError(
            "PR mapping Issue set mismatch: "
            f"missing={missing}, extra={extra}"
        )

    check_03_issue_policy_declarations(
        ctx,
        mapping,
    )

    # Historical undeclared Issues are not evidence of NO. The PR's
    # declaration is checked independently and remains in its own scope.
    if _historical_not_applicable(ctx):
        if pr_status == "YES":
            check_04_head_tree_evidence_paths(
                ctx,
                pr_paths,
            )
            _validate_reference_scopes(
                ctx,
                pr_paths,
                mapping,
            )

            manifest_path = _manifest_path_from_pr(
                ctx.body
            )
            # pr_status is YES here, and NONE with AI-assisted work YES is
            # rejected by _manifest_path_from_pr, so a path always comes back.
            _check_manifest_entries(
                ctx,
                manifest_path,
                mapping,
                pr_paths,
            )

        return _not_applicable_verdict(ctx)

    # File existence/type checks may operate over the concatenated
    # references because they do not impose cross-scope uniqueness.
    all_paths = list(pr_paths)
    for _, row_paths in mapping.values():
        all_paths.extend(row_paths)

    check_04_head_tree_evidence_paths(
        ctx,
        all_paths,
    )

    # Uniqueness is enforced independently in the PR declaration and
    # each Issue row, never across these separate declaration scopes.
    _validate_reference_scopes(
        ctx,
        pr_paths,
        mapping,
    )


    manifest_path = _manifest_path_from_pr(
        ctx.body
    )

    if manifest_path is None:
        # The PR declares AI-assisted work NO with N/A references, which
        # check_01 has already enforced, so there is no evidence reference
        # and no session_evidence entry to validate. Nothing to read.
        return (
            "AI-SESSION-EVIDENCE: PRESENT "
            "(no Work Item declared; manifest and session-evidence entry "
            "checks not applicable)"
        )

    _check_manifest_entries(
        ctx,
        manifest_path,
        mapping,
        pr_paths,
    )

    return "AI-SESSION-EVIDENCE: PRESENT"


def main(argv: list[str] | None = None) -> int:
    del argv

    _TREE_CACHE.clear()
    _BLOB_CACHE.clear()
    _BLOB_BYTES_CACHE.clear()
    _COMMIT_REFERENCE_CACHE.clear()

    if os.environ.get("GITHUB_EVENT_NAME") == "merge_group":
        try:
            contexts, _, _ = _load_merge_group_contexts()
            verdict, results = _run_merge_group_checks(contexts)

            try:
                _write_merge_group_summary(verdict, results)
            except OSError as exc:
                print(
                    "AI-SESSION-EVIDENCE: INCOMPLETE",
                    file=sys.stdout,
                )
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: {exc}",
                    file=sys.stderr,
                )
                return 2

            if verdict == "AI-SESSION-EVIDENCE: PRESENT":
                return 0
            if verdict == "AI-SESSION-EVIDENCE: VIOLATION":
                return 1
            return 2

        except IncompleteValidationError as exc:
            verdict = "AI-SESSION-EVIDENCE: INCOMPLETE"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "INCOMPLETE",
                    "detail": str(exc),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
            return 2

        except ValidationError as exc:
            verdict = "AI-SESSION-EVIDENCE: VIOLATION"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "VIOLATION",
                    "detail": str(exc),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
                return 2
            return 1

        except Exception as exc:
            verdict = "AI-SESSION-EVIDENCE: INCOMPLETE"
            results = [
                {
                    "number": os.environ.get("PR_NUMBER", "unknown"),
                    "status": "INCOMPLETE",
                    "detail": (
                        f"unexpected validation error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                }
            ]
            try:
                _write_merge_group_summary(verdict, results)
            except OSError as summary_exc:
                print(
                    f"INCOMPLETE: cannot write GITHUB_STEP_SUMMARY: "
                    f"{summary_exc}",
                    file=sys.stderr,
                )
            return 2

    # Single-PR path: preserve the established output and exit semantics.
    try:
        ctx = _load_context()
        verdict = facade_attr("_run_checks", _run_checks)(ctx)
        print(verdict)
        _write_summary(verdict)
        return 0

    except IncompleteValidationError as exc:
        message = str(exc)
        print(f"INCOMPLETE: {message}")
        _write_summary("AI-SESSION-EVIDENCE: INCOMPLETE")
        return 2

    except ValidationError as exc:
        message = str(exc)
        print(f"MISSING: {message}")
        _write_summary("AI-SESSION-EVIDENCE: MISSING")
        return 1

    except Exception as exc:
        message = (
            f"unexpected validation error: "
            f"{type(exc).__name__}: {exc}"
        )
        print(f"INCOMPLETE: {message}")
        _write_summary("AI-SESSION-EVIDENCE: INCOMPLETE")
        return 2
