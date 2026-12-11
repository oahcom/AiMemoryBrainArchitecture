"""PR declaration parsing, catch-up, link-only repair, and policy inheritance checks."""
from __future__ import annotations

import os
import re
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path

from .git_history import _blob_at, _text_at, changed_paths, changed_status

from ._facade import get_attr

CATCH_UP_DECLARATION_RE = re.compile(
    r"^BILINGUAL-CATCH-UP:\s+"
    r"source=(\S+)\s+"
    r"counterpart=(\S+)\s*$"
)


LINK_REPAIR_DECLARATION_RE = re.compile(
    r"^BILINGUAL-LINK-REPAIR:\s+"
    r"source=(\S+)\s+"
    r"counterparts=(\S+)\s*$"
)


def parse_link_repair_declarations(
    body: str,
) -> tuple[dict[str, list[str]], list[str]]:
    """Parse explicit canonical-document link-only repair declarations."""
    declarations: dict[str, list[str]] = {}
    errors: list[str] = []

    for line_number, line in enumerate(body.splitlines(), start=1):
        if not line.startswith("BILINGUAL-LINK-REPAIR:"):
            continue

        match = LINK_REPAIR_DECLARATION_RE.fullmatch(line)
        if match is None:
            errors.append(
                f"Malformed BILINGUAL-LINK-REPAIR declaration at PR-body "
                f"line {line_number}"
            )
            continue

        source, counterparts_field = match.groups()

        if source in declarations:
            errors.append(
                f"Duplicate BILINGUAL-LINK-REPAIR declaration for {source}"
            )
            continue

        counterparts = counterparts_field.split(",")

        if (
            not counterparts
            or any(not path for path in counterparts)
            or len(counterparts) != len(set(counterparts))
        ):
            errors.append(
                f"Malformed BILINGUAL-LINK-REPAIR counterpart list for "
                f"{source}"
            )
            continue

        declarations[source] = counterparts

    return declarations, errors


def parse_catch_up_declarations(
    body: str,
) -> tuple[dict[str, str], list[str]]:
    """Parse explicit one-sided translation catch-up declarations."""
    declarations: dict[str, str] = {}
    errors: list[str] = []

    for line_number, line in enumerate(body.splitlines(), start=1):
        if not line.startswith("BILINGUAL-CATCH-UP:"):
            continue

        match = CATCH_UP_DECLARATION_RE.fullmatch(line)
        if match is None:
            errors.append(
                f"Malformed BILINGUAL-CATCH-UP declaration at PR-body "
                f"line {line_number}"
            )
            continue

        source, counterpart = match.groups()
        if source in declarations:
            errors.append(
                f"Duplicate BILINGUAL-CATCH-UP declaration for {source}"
            )
            continue

        declarations[source] = counterpart

    return declarations, errors



def check_side_by_side_catch_up(
    source: str,
    counterpart: str,
    changed: set[str],
    statuses: dict[str, str],
) -> str | None:
    """Return None when the catch-up is verifiable, else the failure reason.

    The declared version is not trusted and is not supplied by the author:
    both blobs are read from the object database, so a rebase cannot leave a
    stale declaration behind and a PR cannot edit both sides and call it a
    catch-up.
    """
    if not (source.endswith(".zh-CN.md") or source.endswith(".en.md")):
        return "source is not a translation file (.zh-CN.md or .en.md)"

    if source not in changed:
        return "source is not changed in this PR"

    if statuses.get(source) == "D":
        return "source is deleted in this PR"

    if counterpart in changed:
        return "counterpart is also changed in this PR"

    if get_attr("side_by_side_partner")(source) != counterpart:
        return "declared counterpart does not match side-by-side partner"

    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        return "BASE_SHA and HEAD_SHA must both be set"

    base_blob = _blob_at(base, counterpart)
    if base_blob is None:
        return "counterpart does not exist at PR base"

    head_blob = _blob_at(head, counterpart)
    if head_blob is None:
        return "counterpart does not exist at PR HEAD"

    if base_blob != head_blob:
        return "counterpart blob changed between PR base and HEAD"

    return None


def valid_side_by_side_catch_up(
    source: str,
    counterpart: str,
    changed: set[str],
    statuses: dict[str, str],
) -> bool:
    """Boolean view of check_side_by_side_catch_up for callers and tests."""
    return check_side_by_side_catch_up(source, counterpart, changed, statuses) is None


MARKDOWN_LINK_TARGET_RE = re.compile(
    r"(\]\()(<[^>\r\n]*>|[^\s)]+)"
)



def _normalised_link_repair_lines(body: str) -> list[str]:
    """Remove only inline Markdown link targets, preserving all other text."""
    return [
        MARKDOWN_LINK_TARGET_RE.sub(r"\1<LINK-TARGET>", line)
        for line in body.splitlines()
    ]


def check_link_only_repair(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
) -> str | None:
    """Verify a canonical-document link-only repair using Git objects.

    The declaration is untrusted. Both the source content and every
    counterpart are independently verified against BASE_SHA and HEAD_SHA.
    """
    # This exception is exclusively for root canonical Markdown documents.
    if (
        source.startswith(("docs/", "14-ai-development/"))
        or not source.endswith(".md")
    ):
        return "source is not a root canonical Markdown document"

    if source not in changed:
        return "source is not changed in this PR"

    if statuses.get(source) == "D":
        return "source is deleted in this PR"

    expected = [
        f"docs/en/{source}",
        f"docs/zh-CN/{source}",
    ]

    if len(counterparts) != len(expected) or set(counterparts) != set(expected):
        return (
            "declared counterparts do not exactly match the required "
            "English and Chinese mirrors"
        )

    if not expected:
        return "source has no required bilingual counterparts"

    for counterpart in expected:
        if counterpart in changed:
            return f"counterpart is changed in this PR: {counterpart}"

        base_blob = _blob_at(
            os.environ.get("BASE_SHA", ""),
            counterpart,
        )
        head_blob = _blob_at(
            os.environ.get("HEAD_SHA", ""),
            counterpart,
        )

        if base_blob is None:
            return f"counterpart does not exist at PR base: {counterpart}"

        if head_blob is None:
            return f"counterpart does not exist at PR HEAD: {counterpart}"

        if base_blob != head_blob:
            return (
                f"counterpart blob changed between PR base and HEAD: "
                f"{counterpart}"
            )

    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")

    if not base or not head:
        return "BASE_SHA and HEAD_SHA must both be set"

    base_blob = _blob_at(base, source)
    head_blob = _blob_at(head, source)

    if base_blob is None:
        return "source does not exist at PR base"

    if head_blob is None:
        return "source does not exist at PR HEAD"

    base_text = _text_at(base, source)
    head_text = _text_at(head, source)

    if base_text is None or head_text is None:
        return "source contents cannot be read from Git object database"

    base_lines = _normalised_link_repair_lines(base_text)
    head_lines = _normalised_link_repair_lines(head_text)

    if len(base_lines) != len(head_lines):
        return "source line count changed outside a link-only repair"

    if base_lines != head_lines:
        return (
            "source contains changes outside Markdown link targets; "
            "normalised line sequences differ"
        )

    return None


def valid_link_only_repair(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
) -> bool:
    """Boolean view of check_link_only_repair for callers and tests."""
    return (
        check_link_only_repair(
            source,
            counterparts,
            changed,
            statuses,
        )
        is None
    )


def check_counterpart_requirement(
    source: str,
    counterparts: list[str],
    changed: set[str],
    statuses: dict[str, str],
    exception: bool,
    catch_up_declaration: str | None = None,
) -> list[str]:
    """Require paired edits, with a verified side-by-side translation catch-up."""
    if exception:
        return []

    required = [source, *counterparts]

    if any(path not in changed for path in required):
        catch_up_failure = "no catch-up declaration"

        if len(counterparts) == 1 and catch_up_declaration is not None:
            if catch_up_declaration != counterparts[0]:
                catch_up_failure = (
                    "declared counterpart does not match side-by-side partner"
                )
            else:
                reason = check_side_by_side_catch_up(
                    source,
                    counterparts[0],
                    changed,
                    statuses,
                )
                if reason is None:
                    # The changed translation side is required; the verified
                    # counterpart is unchanged and identical at base and HEAD.
                    required = [source]
                    catch_up_failure = None
                else:
                    catch_up_failure = reason

        if catch_up_failure is not None:
            if catch_up_declaration is None:
                return [
                    f"{source} requires all counterparts changed in this PR: "
                    + ", ".join(required)
                ]
            return [
                f"{source} has an invalid BILINGUAL-CATCH-UP declaration: "
                + catch_up_failure
            ]
    deleted = [path for path in required if statuses.get(path) == "D"]
    if deleted and len(deleted) != len(required):
        return [
            f"{source} has an unpaired deletion; all related paths must move together or remain present"
        ]
    # Complete removals are not balanced by counting unrelated additions.
    # The independent root-departure check rejects normative-source deletion
    # and renames leaving get_attr("NORMATIVE_ROOTS"); mirror-only pairs remain unaffected.
    if len(deleted) == len(required):
        return []
    return [
        f"Counterpart file must exist for {source}: {path}"
        for path in required if not (get_attr("ROOT") / path).is_file()
    ]


def _is_normative_root_path(path: str) -> bool:
    parts = Path(path).parts
    return len(parts) >= 2 and parts[0] in get_attr("NORMATIVE_ROOTS")


PUSH_DECLARATION_NOT_APPLICABLE = (
    "NOT_APPLICABLE (push event): BILINGUAL-MANIFEST and BILINGUAL-EXCEPTION are "
    "pull-request body declarations and a push payload carries no body to read. "
    "The required pull_request run judges them; the structural checks below still "
    "run, so an unpaired or unregistered change still fails."
)

PUSH_DECLARATION_NOTICE = (
    "::notice::push event: PR body manifest requirement is not applicable; pairing checks still enforced"
)


def declaration_applicable() -> bool:
    """False only for a push, the one event that cannot carry a PR body.

    Every other event, and every unset or unknown event name, keeps the
    fail-closed path: an absent declaration is an error, not a skip.
    """
    return os.environ.get("GITHUB_EVENT_NAME", "").strip() != "push"


def manifest_status(body: str) -> tuple[bool, bool]:
    """Return (COMPLETE manifest declared, fully documented exception approved).

    A push event has no PR body, so a push caller passes "": both values are
    false, and main() reports the declaration check as NOT_APPLICABLE for that
    event instead of reading that absence as an error.
    """
    complete = "BILINGUAL-MANIFEST: COMPLETE" in body
    return complete, approved_exception(body)


def declaration_errors(
    changed: set[str],
    complete: bool,
    exception: bool,
) -> list[str]:
    """Report changes whose required PR-body declaration is absent.

    Strict by construction: with no COMPLETE manifest and no approved exception,
    a documentation or normative source change fails. main() decides whether the
    event can carry a body at all; a push cannot, so that event reports
    NOT_APPLICABLE instead of calling this.
    """
    errors: list[str] = []

    bilingual_doc_changes = any(
        path.startswith("docs/en/") or path.startswith("docs/zh-CN/")
        or path in {"docs/README.md", "docs/translation-status.md"}
        for path in changed
    )
    if bilingual_doc_changes and not complete and not exception:
        errors.append(
            "Bilingual guide/spec files changed but PR body lacks the explicit "
            "COMPLETE manifest status or a fully documented approved exception."
        )

    normative_changes = normative_markdown_changes(changed)
    if normative_changes and not complete and not exception:
        errors.append(
            "Normative source files changed but PR body lacks "
            "'BILINGUAL-MANIFEST: COMPLETE' or a fully documented "
            "'BILINGUAL-EXCEPTION: APPROVED': "
            + ", ".join(normative_changes)
        )

    return errors


def normative_markdown_changes(changed: set[str]) -> list[str]:
    """Normative Markdown sources in this change whose pairing is enforced."""
    normative_changes: list[str] = []
    for path in sorted(changed):
        parts = Path(path).parts
        if len(parts) >= 2 and parts[0] in get_attr("NORMATIVE_ROOTS"):
            if Path(path).suffix.lower() in get_attr("EXEMPT_SUFFIXES"):
                continue
            if path.startswith(get_attr("PAIR_EXEMPT_PREFIXES")):
                continue
            if Path(path).suffix.lower() == ".md":
                normative_changes.append(path)
    return normative_changes


def check_normative_root_departures(exception: bool) -> list[str]:
    """Reject normative-source deletions and renames leaving get_attr("NORMATIVE_ROOTS")."""
    if exception:
        return []
    base = os.environ.get("BASE_SHA", "")
    head = os.environ.get("HEAD_SHA", "")
    if not base or not head:
        raise RuntimeError("BASE_SHA and HEAD_SHA are required")
    raw = subprocess.check_output(
        ["git", "diff", "--name-status", "-M", f"{base}...{head}"],
        cwd=get_attr("ROOT"),
        encoding=get_attr("GIT_TEXT_ENCODING"),
        errors="replace",
    )
    errors: list[str] = []
    for line in raw.splitlines():
        fields = line.split("\t")
        if len(fields) == 2 and fields[0] == "D":
            old_path = fields[1]
            if _is_normative_root_path(old_path):
                errors.append(
                    f"Normative source left NORMATIVE_ROOTS by deletion: {old_path}; "
                    "use BILINGUAL-EXCEPTION: APPROVED"
                )
        elif len(fields) == 3 and fields[0].startswith("R"):
            old_path, new_path = fields[1], fields[2]
            if _is_normative_root_path(old_path) and not _is_normative_root_path(new_path):
                errors.append(
                    f"Normative source moved outside NORMATIVE_ROOTS: "
                    f"{old_path} -> {new_path}; use BILINGUAL-EXCEPTION: APPROVED"
                )
        elif len(fields) != 2 or fields[0] not in {"A", "M"}:
            if not (len(fields) == 3 and fields[0].startswith("R")):
                raise RuntimeError(f"Unexpected name-status record: {line!r}")
    return errors


def approved_exception(body: str) -> bool:
    if "BILINGUAL-EXCEPTION: APPROVED" not in body:
        return False
    labels = (
        "Exception Owner:", "Authoritative language/version:",
        "Missing counterpart path:", "Exact source revision:",
        "Due date (YYYY-MM-DD", "Tracking Issue/PR:",
        "Approval evidence",
    )
    values: dict[str, str] = {}
    lines = body.splitlines()
    for label in labels:
        value = ""
        for line in lines:
            if line.strip().startswith("- " + label):
                value = line.split(":", 1)[1].strip() if ":" in line else ""
                break
        values[label] = value
    if not all(values.values()):
        return False
    if any(value.upper() in {"TBD", "TODO", "N/A", "PENDING"} for value in values.values()):
        return False
    due = values["Due date (YYYY-MM-DD"][:10]
    try:
        date.fromisoformat(due)
    except ValueError:
        return False
    return True


def check_policy_inheritance(body: str, changed: set[str]) -> list[str]:
    """Validate declaration syntax and consistency, not remote authority."""
    errors: list[str] = []
    marker = "POLICY-INHERITANCE-DECLARATION"
    fields = (
        "Policy ID",
        "Inherited Version",
        "Authoritative Repository",
        "Approved Source Commit",
        "Policy Blob SHA",
        "Inheritance State",
    )
    lines = body.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == marker]

    # This checks parseability and internal consistency only. It does not
    # resolve the authoritative repository remotely. Reviewers or a later CI
    # step must independently recompute the actual policy blob SHA.
    if not starts:
        if any(p.startswith("00-governance/") for p in changed):
            errors.append(
                "POLICY-INHERITANCE-DECLARATION missing for 00-governance changes."
            )
        return errors

    if len(starts) != 1:
        errors.append(
            "PR body must contain exactly one POLICY-INHERITANCE-DECLARATION block."
        )
        return errors

    values: dict[str, str] = {}
    for line in lines[starts[0] + 1:]:
        stripped = line.strip()
        if stripped == "===END":
            break
        if stripped.startswith("- ") and ":" in stripped:
            label, value = stripped[2:].split(":", 1)
            label, value = label.strip(), value.strip()
            if label in fields:
                if label in values:
                    errors.append(
                        f"POLICY-INHERITANCE-DECLARATION duplicate field: {label}."
                    )
                values[label] = value

    for field in fields:
        if field not in values:
            errors.append(
                f"POLICY-INHERITANCE-DECLARATION missing required field: {field}."
            )

    state = values.get("Inheritance State", "")
    if state not in {"PENDING", "INHERITED", "NOT_APPLICABLE"}:
        errors.append(
            "Inheritance State must be PENDING, INHERITED, or NOT_APPLICABLE."
        )

    if values.get("Policy ID") != "GOV-DOC-001":
        errors.append("Policy ID must equal GOV-DOC-001.")

    evidence_fields = (
        "Inherited Version",
        "Authoritative Repository",
        "Approved Source Commit",
        "Policy Blob SHA",
    )
    placeholders = {"TBD", "TODO", "N/A", "PENDING"}

    if state == "PENDING":
        for field in evidence_fields:
            if values.get(field) != "NOT_RECORDED":
                errors.append(
                    f"{field} must be explicitly NOT_RECORDED when Inheritance State is PENDING."
                )

    elif state == "NOT_APPLICABLE":
        for field in evidence_fields:
            if values.get(field, "").upper() in {"TBD", "TODO", "N/A"}:
                errors.append(
                    f"{field} must not be TBD, TODO, or N/A when Inheritance State is NOT_APPLICABLE."
                )
        if not values.get("Authoritative Repository", "").strip():
            errors.append(
                "Authoritative Repository must be non-empty when Inheritance State is NOT_APPLICABLE."
            )

    elif state == "INHERITED":
        for field in evidence_fields:
            value = values.get(field, "")
            if not value or value.upper() in placeholders:
                errors.append(
                    f"{field} must not be empty or a placeholder when Inheritance State is INHERITED."
                )

        for field in ("Approved Source Commit", "Policy Blob SHA"):
            if not re.fullmatch(r"[0-9a-fA-F]{40}", values.get(field, "")):
                errors.append(
                    f"{field} must be a 40-character hexadecimal SHA when Inheritance State is INHERITED."
                )

        commit = values.get("Approved Source Commit", "").lower()
        blob = values.get("Policy Blob SHA", "").lower()
        if re.fullmatch(r"[0-9a-f]{40}", commit) and blob == commit:
            errors.append(
                "Policy Blob SHA must differ from Approved Source Commit."
            )

    return errors


