#!/usr/bin/env python3
"""Policy inheritance, prompt-library, mirror, and normative pairing checks."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from bilingual_config import (
    EMBEDDED_BILINGUAL_SOURCES,
    EXEMPT_SUFFIXES,
    NORMATIVE_ROOTS,
    PAIR_ENFORCED_SUFFIXES,
    PAIR_EXEMPT_PREFIXES,
    PARTIAL_SIDE_BY_SIDE_PAIRS,
    ROOT,
    counterpart_14,
    mirror_partner,
    outside_root_markdown_paths,
    side_by_side_partner,
)
from bilingual_pairing import (
    check_counterpart_requirement,
    check_link_only_repair,
    valid_link_only_repair,
    valid_side_by_side_catch_up,
)

_FACADE = None


def _set_facade(mod) -> None:
    global _FACADE
    _FACADE = mod


def _g(name: str, default):
    return getattr(_FACADE, name, default) if _FACADE is not None else default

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


def check_prompt_library() -> list[str]:
    """Validate the canonical global/Owner prompt library structure and metadata."""
    errors: list[str] = []
    prompt_root = _g("ROOT", ROOT) / "prompts"
    required = [
        prompt_root / "README.md",
        prompt_root / "global-project-developer.md",
        prompt_root / "global-architecture-reviewer.md",
        prompt_root / "global-bilingual-documentation.md",
    ]
    for owner in "ABCDEFGHI":
        owner_dir = prompt_root / owner
        required.extend(
            owner_dir / name
            for name in (
                "owner-charter.md",
                "phase-3-remediation.md",
                "technology-review.md",
            )
        )

    seen_ids: dict[str, str] = {}
    for path in required:
        rel = path.relative_to(_g("ROOT", ROOT)).as_posix()
        if not path.is_file():
            errors.append(f"Required prompt library file is missing: {rel}")
            continue
        content = path.read_text(encoding="utf-8").strip()
        if len(content) < 250:
            errors.append(f"Required prompt library file is empty or incomplete: {rel}")
            continue

        prompt_id_match = re.search(
            r"^(?:- )?(?:Prompt ID|Library ID):\s*([A-Za-z0-9._-]+)\s*$",
            content,
            re.MULTILINE,
        )
        version_match = re.search(
            r"^(?:- )?Version:\s*([^\r\n]+)$", content, re.MULTILINE
        )
        status_match = re.search(
            r"^(?:- )?Status:\s*(.+)$", content, re.MULTILINE
        )
        if not prompt_id_match:
            errors.append(f"Prompt ID / Library ID metadata missing: {rel}")
        else:
            prompt_id = prompt_id_match.group(1)
            if prompt_id in seen_ids:
                errors.append(
                    f"Duplicate prompt identifier {prompt_id}: "
                    f"{seen_ids[prompt_id]} and {rel}"
                )
            seen_ids[prompt_id] = rel
        if not version_match:
            errors.append(f"Version metadata missing: {rel}")
        if not status_match:
            errors.append(f"Status metadata missing: {rel}")

    # Owner-specific prompts must remain inside their matching Owner directory.
    for owner in "ABCDEFGHI":
        charter = prompt_root / owner / "owner-charter.md"
        if charter.is_file():
            content = charter.read_text(encoding="utf-8")
            if not re.search(rf"Owner:\s*{owner}\b", content):
                errors.append(
                    f"Owner charter does not declare its directory Owner {owner}: "
                    f"prompts/{owner}/owner-charter.md"
                )

    return errors



def check_mirror_pairing(changed, statuses, exception):
    # type: (set[str], dict[str, str], bool) -> list[str]
    """A docs/en or docs/zh-CN change must update both sides in the same PR."""
    errors = []
    for path in sorted(changed):
        if path.startswith("docs/en/14-ai-development/"):
            counterpart = counterpart_14(path)
            if counterpart is None:
                if not exception:
                    errors.append(
                        f"{path} changed but no counterpart is resolvable "
                        "(root source or docs/zh-CN mirror); pair it or use "
                        "a documented BILINGUAL-EXCEPTION"
                    )
                continue
            errors.extend(check_counterpart_requirement(path, [counterpart], changed, statuses, exception))
        elif path.startswith("docs/zh-CN/14-ai-development/"):
            counterpart = counterpart_14(path)
            if counterpart is None:
                if not exception:
                    errors.append(
                        f"{path} changed but no counterpart is resolvable "
                        "(root source or docs/en mirror); pair it or use "
                        "a documented BILINGUAL-EXCEPTION"
                    )
                continue
            if counterpart not in changed and not exception:
                errors.append(f"{path} changed without paired change {counterpart}")
        elif path.startswith("docs/en/"):
            counterpart = "docs/zh-CN/" + path[len("docs/en/"):]
            errors.extend(check_counterpart_requirement(
                path, [counterpart], changed, statuses, exception
            ))
        elif path.startswith("docs/zh-CN/"):
            counterpart = "docs/en/" + path[len("docs/zh-CN/"):]
            errors.extend(check_counterpart_requirement(
                path, [counterpart], changed, statuses, exception
            ))
    return errors


def check_normative_pairing(
    normative_changes,
    changed,
    statuses,
    complete,
    exception,
    catch_up_declarations=None,
    link_repair_declarations=None,
):
    # type: (
    #     list[str], set[str], dict[str, str], bool, bool,
    #     dict[str, str] | None, dict[str, list[str]] | None
    # ) -> list[str]
    """Normative changes need paired counterparts (or an explicit exemption)."""
    errors = []

    link_repair_declarations = link_repair_declarations or {}

    valid_link_repairs = set()

    # Validate every declaration, including declarations for sources
    # that are not normative changes in this PR.
    for source, counterparts in link_repair_declarations.items():
        reason = check_link_only_repair(
            source,
            counterparts,
            changed,
            statuses,
        )

        if reason is None:
            valid_link_repairs.add(source)
        else:
            errors.append(
                f"{source} has an invalid BILINGUAL-LINK-REPAIR "
                f"declaration: {reason}"
            )

    if not (normative_changes and complete):
        return errors
    for source in normative_changes:
        # A verified link-only repair does not change bilingual content.
        # It therefore needs no paired mirror edits.
        if source in valid_link_repairs:
            continue
        if source in _g("EMBEDDED_BILINGUAL_SOURCES", EMBEDDED_BILINGUAL_SOURCES):
            continue
        if source.startswith(PAIR_EXEMPT_PREFIXES):
            continue
        if source.startswith("14-ai-development/"):
            if Path(source).suffix.lower() not in PAIR_ENFORCED_SUFFIXES:
                continue
            partner = counterpart_14(source)
            if partner is None:
                errors.append(
                    f"{source} has no resolvable bilingual counterpart "
                    "(side-by-side .en.md/.zh-CN.md or docs/en mirror); "
                    "pair it, register it in EMBEDDED_BILINGUAL_SOURCES, "
                    "or use a documented BILINGUAL-EXCEPTION"
                )
                continue
            errors.extend(
                check_counterpart_requirement(
                    source, [partner], changed, statuses, exception,
                    catch_up_declaration=(catch_up_declarations or {}).get(source),
                )
            )
            continue
        partner = side_by_side_partner(source)
        if partner is not None:
            errors.extend(
                check_counterpart_requirement(
                    source, [partner], changed, statuses, exception,
                    catch_up_declaration=(catch_up_declarations or {}).get(source),
                )
            )
            continue

        en = f"docs/en/{source}"
        zh = f"docs/zh-CN/{source}"
        errors.extend(check_counterpart_requirement(source, [en, zh], changed, statuses, exception))
    return errors
