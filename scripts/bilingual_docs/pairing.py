"""Prompt library and normative/mirror bilingual pairing checks."""

from __future__ import annotations

import re

from pathlib import Path

from .baseline import _has_any_chinese
from .declarations import (
    check_counterpart_requirement,
    valid_link_only_repair,
    valid_side_by_side_catch_up,
)

from ._facade import get_attr

def check_prompt_library() -> list[str]:
    """Validate the canonical global/Owner prompt library structure and metadata."""
    errors: list[str] = []
    prompt_root = get_attr("ROOT") / "prompts"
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
        rel = path.relative_to(get_attr("ROOT")).as_posix()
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


def side_by_side_partner(source: str) -> str | None:
    """Conventional side-by-side counterpart, accepted in every normative root."""
    if source.endswith(".en.md"):
        stem = source[: -len(".en.md")]
        for cand in (stem + ".zh-CN.md", stem + ".md"):
            if cand != source and (get_attr("ROOT") / cand).is_file():
                return cand
    elif source.endswith(".zh-CN.md"):
        stem = source[: -len(".zh-CN.md")]
        for cand in (stem + ".en.md", stem + ".md"):
            if cand != source and (get_attr("ROOT") / cand).is_file():
                return cand
    elif source.endswith(".md"):
        stem = source[: -len(".md")]
        for cand in (stem + ".en.md", stem + ".zh-CN.md"):
            if cand != source and (get_attr("ROOT") / cand).is_file():
                return cand
    return None


def mirror_partner(source: str) -> str | None:
    """docs/en or root mirror counterpart for a 14-ai-development path."""
    if source.startswith("14-ai-development/"):
        en = "docs/en/" + source
        if (get_attr("ROOT") / en).is_file():
            return en
    if source.startswith("docs/en/14-ai-development/"):
        rest = source[len("docs/en/") :]
        if (get_attr("ROOT") / rest).is_file():
            return rest
        zh = "docs/zh-CN/" + rest
        if (get_attr("ROOT") / zh).is_file():
            return zh
    if source.startswith("docs/zh-CN/14-ai-development/"):
        rest = source[len("docs/zh-CN/") :]
        if (get_attr("ROOT") / rest).is_file():
            return rest
        en = "docs/en/" + rest
        if (get_attr("ROOT") / en).is_file():
            return en
    return None


def counterpart_14(source: str) -> str | None:
    """The single counterpart path for a 14-ai-development source, or None."""
    return side_by_side_partner(source) or mirror_partner(source)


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
        reason = get_attr("check_link_only_repair")(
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
        if source in get_attr("EMBEDDED_BILINGUAL_SOURCES"):
            continue
        if source.startswith(get_attr("PAIR_EXEMPT_PREFIXES")):
            continue
        if source.startswith("14-ai-development/"):
            if Path(source).suffix.lower() not in get_attr("PAIR_ENFORCED_SUFFIXES"):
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


