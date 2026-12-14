"""Markdown field and status parsing helpers for Session Evidence.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import re

from .models import ValidationError

FIELD_ALIASES = {
    "ai-assisted work": "ai-assisted work",
    "session evidence reference(s)": "session evidence reference(s)",
    "session evidence references": "session evidence reference(s)",
    # The short form names the same PR field, not a different evidence type.
    # The alias only widens the *label*; the value requirements (YES needs a
    # reference, NO needs N/A, every reference must resolve in the Head tree)
    # are unchanged.
    "session evidence": "session evidence reference(s)",
    "related issue(s)": "related issue(s)",
    "related issues": "related issue(s)",
    "owning issue": "related issue(s)",
    # The PR template shipped this spelling; it names the same field.
    "owning issue url": "related issue(s)",
}

# The labels the validator reads. A line carrying one of them starts a new
# field, so it ends the block of the field above it even without a heading:
# the PR template stacks its fields as consecutive "- Label: value" bullets.
FIELD_LABELS = frozenset(
    {
        "work item id",
        "related issue(s)",
        "ai-assisted work",
        "session evidence reference(s)",
        "related pr(s)",
        "session id / prompt id + version + sha-256",
        "accountable owner",
        "implementing session / author",
        "independent reviewer (github login)",
        "integration / acceptance authority",
        "pr-governance-001 status / 标准状态",
    }
)


# Aliases that name a field only in the inline "Label: value" form. A
# Markdown heading is also how a document names a *section*, and "Session
# evidence" is a natural section title. Treating that heading as the field
# would capture the section's prose as the reference list.
INLINE_ONLY_ALIASES = frozenset({"session evidence"})


# Guidance appended to PR-scope field errors. It names the exact labels the
# validator reads; it never supplies a value and never relaxes a check.
PR_FIELD_GUIDANCE = (
    "\nRequired PR fields:\n"
    "- Related issue(s)\n"
    "- AI-assisted work\n"
    "- Session evidence reference(s)"
)

PR_MAPPING_TABLE_GUIDANCE = (
    "\nRequired per-Issue mapping table:\n"
    "| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |\n"
    "| --- | --- | --- |\n"
    "| #NNN | YES or NO | path, or N/A |\n"
    "Exactly one row is required for each Related Issue."
)


from .heading_normalization import (
    EVIDENCE_HEADING_NUMBER_PREFIX_RE,
    REQUIRED_ROLE_HEADINGS,
    has_required_role_heading as _has_required_role_heading,
    normalise_evidence_heading as _normalise_evidence_heading,
    normalise_label as _normalise_label,
)
def _normalise_field_label(value: str) -> str | None:
    """Normalize a field label without accepting inline-code labels."""
    value = value.strip()
    if "`" in value:
        return None

    for marker in ("**", "__"):
        if value.startswith(marker) and value.endswith(marker):
            value = value[len(marker):-len(marker)].strip()
            break
        if value.startswith(marker) and not value.endswith(marker):
            value = value + marker
            value = value[len(marker):-len(marker)].strip()
            break

    normalised = _normalise_label(value)
    return FIELD_ALIASES.get(normalised, normalised)


def _normalise_field_label_before_colon(value: str) -> str:
    """Normalize a field label when its closing emphasis marker follows ':'.

    For example, '**AI-assisted work:** YES' has a label whose closing
    '**' is located immediately after the colon.
    """
    value = value.strip()

    if value.startswith("**") and not value.endswith("**"):
        value = value + "**"
    elif value.startswith("__") and not value.endswith("__"):
        value = value + "__"

    value = re.sub(r"^\*\*(.*?)\*\*$", r"\1", value)
    value = re.sub(r"^__(.*?)__$", r"\1", value)

    return _normalise_label(value)

def _is_field_boundary_line(line: str) -> bool:
    """Return whether a line syntactically resembles a known field label.

    Inline-code labels count as block boundaries so they cannot be
    swallowed by the preceding field, but they are not accepted as
    declarations by _extract_field.
    """
    stripped = line.strip()

    heading = re.fullmatch(
        r"#{1,6}\s+(.+?)\s*#*\s*",
        stripped,
    )
    if heading:
        candidate = heading.group(1).strip()
        candidate = candidate.replace("`", "")
        candidate = _normalise_field_label_before_colon(candidate)
        candidate = FIELD_ALIASES.get(candidate, candidate)
        return candidate in FIELD_LABELS

    match = re.match(
        r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
        stripped,
    )
    if not match:
        return False

    candidate = match.group(1).strip()

    # This is boundary detection only. Removing backticks here must not
    # make the line a valid declaration in _extract_field.
    candidate = candidate.replace("`", "")
    candidate = _normalise_field_label_before_colon(candidate)
    candidate = FIELD_ALIASES.get(candidate, candidate)

    return candidate in FIELD_LABELS
def _markdown_list_content_indent(
    lines: list[str],
    index: int,
) -> int | None:
    """Return the content indentation of the enclosing Markdown list item.

    Blank lines do not end a list item. A non-list, non-indented line does.
    The returned indentation includes the list marker and its following
    whitespace, so continuation lines retain their original indentation.
    """
    if index < 0 or index >= len(lines):
        return None

    current = lines[index]
    if not current.strip():
        return None

    current_indent = len(current) - len(current.lstrip(" "))
    if current_indent < 2:
        return None

    for previous_index in range(index - 1, -1, -1):
        previous = lines[previous_index]

        if not previous.strip():
            continue

        item = re.match(
            r"^( *)(?:[-+*]|\d+[.)])([ \t]+)",
            previous,
        )
        if item:
            marker_indent = len(item.group(1))
            marker_end = item.end()
            content_indent = marker_end

            if current_indent >= content_indent:
                return content_indent

            return None

        previous_indent = len(previous) - len(previous.lstrip(" "))

        # An indented line may itself be a continuation of the list item.
        if previous_indent >= 2:
            continue

        # A root-level non-list line ends the enclosing list context.
        return None

    return None
def _field_value_from_lines(
    lines: list[str],
    index: int,
    inline_value: str | None = None,
) -> str:
    """Resolve a field value from its inline text or its following block.

    Preserve the original indentation of nonblank continuation lines.
    Only leading and trailing blank lines are removed.
    """
    if inline_value is not None and inline_value.strip():
        return inline_value.strip()

    block: list[str] = []

    for following in lines[index + 1:]:
        stripped = following.strip()

        if re.fullmatch(r"#{1,6}\s+.*", stripped):
            break

        if stripped.startswith("|"):
            break

        if _is_field_boundary_line(following):
            break

        block.append(following)

    start = 0
    while start < len(block) and not block[start].strip():
        start += 1

    if start == len(block):
        return ""

    end = len(block)
    while end > start and not block[end - 1].strip():
        end -= 1

    return "\n".join(block[start:end])
def _field_lines_without_fenced_code(
    lines: list[str],
) -> list[str]:
    """Blank fenced code and root-level indented code without shifting lines.

    Fences may be nested in Markdown list items. Their indentation is
    interpreted relative to the enclosing list item's content indentation.
    List continuation lines are retained verbatim, including indentation.
    """
    result: list[str] = []
    fence_char: str | None = None
    fence_length = 0
    fence_base_indent = 0

    for index, line in enumerate(lines):
        if fence_char is not None:
            leading = len(line) - len(line.lstrip(" "))
            closing_indent = leading - fence_base_indent

            closing = (
                0 <= closing_indent <= 3
                and re.fullmatch(
                    rf"{re.escape(fence_char)}"
                    rf"{{{fence_length},}}[ \t]*",
                    line[leading:],
                )
                is not None
            )

            result.append("")

            if closing:
                fence_char = None
                fence_length = 0
                fence_base_indent = 0

            continue

        list_content_indent = _markdown_list_content_indent(
            lines,
            index,
        )

        leading = len(line) - len(line.lstrip(" "))
        base_indent = (
            list_content_indent
            if list_content_indent is not None
            else 0
        )
        relative_indent = leading - base_indent

        opening = None
        if 0 <= relative_indent <= 3:
            opening = re.match(
                r"(`{3,}|~{3,})(.*)$",
                line[leading:],
            )

        if opening:
            marker = opening.group(1)
            info = opening.group(2)

            # CommonMark does not allow backticks in a backtick-fence
            # info string.
            if marker[0] == "`" and "`" in info:
                result.append(line)
                continue

            fence_char = marker[0]
            fence_length = len(marker)
            fence_base_indent = base_indent
            result.append("")
            continue

        if not line.strip():
            result.append("")
            continue

        # Root-level indented code is excluded. Indented list continuation
        # text is not: preserve the original line, including its spaces.
        if leading >= 4 and list_content_indent is None:
            result.append("")
            continue

        result.append(line)

    return result
def _mask_inline_code_spans(line: str) -> str:
    """Mask same-line backtick-delimited spans without changing offsets."""
    pattern = re.compile(
        r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)"
    )
    return pattern.sub(
        lambda match: " " * (match.end() - match.start()),
        line,
    )
def _extract_field(body: str, label: str) -> str | None:
    """Read either a Markdown heading field or a Label: value field.

    Fenced code and inline-code spans cannot declare fields. The original
    lines are retained for value extraction so inline code in a value is
    not destroyed.
    """
    wanted_raw = _normalise_field_label_before_colon(label)
    wanted = FIELD_ALIASES.get(wanted_raw, wanted_raw)

    original_lines = body.splitlines()
    lines = _field_lines_without_fenced_code(original_lines)

    # Heading form: ## Label followed by its value.
    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)

        heading = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            scan_line.strip(),
        )
        if not heading:
            continue

        raw_label = _normalise_label(heading.group(1))
        heading_label = FIELD_ALIASES.get(raw_label, raw_label)
        if heading_label != wanted:
            continue

        if raw_label in INLINE_ONLY_ALIASES:
            # "## Session evidence" is a section title, not the field.
            continue

        return _field_value_from_lines(
            lines,
            index,
        )

    # Inline form: Label: value
    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)
        # Emphasis markers around the label are presentation too. Replace
        # each pair with two spaces so the offsets still index the original
        # line, while "- **Label:** value" matches as "- Label: value". The
        # value itself is read back from the original line, so emphasis
        # never leaks into a path or into the YES/NO enumeration check.
        match_line = re.sub(r"\*\*|__", "  ", scan_line)
        match = re.match(
            r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
            match_line,
        )
        if not match:
            continue

        label_text = match.group(1)

        # A label containing backticks is never a valid declaration.
        if "`" in label_text:
            continue

        found_raw = _normalise_field_label_before_colon(
            label_text
        )
        found = FIELD_ALIASES.get(found_raw, found_raw)

        if found != wanted:
            continue

        inline_value = line[match.start(2):match.end(2)]

        # In **Label:** value, the closing emphasis marker is on the
        # value side of the colon. It belongs to the label, not the value.
        if (
            label_text.strip().startswith("**")
            and not label_text.strip().endswith("**")
            and inline_value.startswith("**")
        ):
            inline_value = inline_value[2:].lstrip()

        elif (
            label_text.strip().startswith("__")
            and not label_text.strip().endswith("__")
            and inline_value.startswith("__")
        ):
            inline_value = inline_value[2:].lstrip()

        return _field_value_from_lines(
            lines,
            index,
            inline_value,
        )

    return None
def _related_issue_field_counts(
    body: str,
) -> tuple[int, int, bool]:
    """Count canonical and aliased Related Issue fields and detect NONE.

    Scan every field instead of relying on _extract_field(), which returns
    only the first matching field. This prevents a second or aliased field
    from turning an ambiguous declaration into an accepted NONE.
    """
    canonical_count = 0
    total_count = 0
    contains_none = False
    lines = _field_lines_without_fenced_code(body.splitlines())

    for index, line in enumerate(lines):
        scan_line = _mask_inline_code_spans(line)
        heading = re.fullmatch(
            r"#{1,6}\s+(.+?)\s*#*\s*",
            scan_line.strip(),
        )

        if heading:
            # Headings must use the canonical label; aliases are counted
            # separately so they cannot authorize a NONE declaration.
            label = _normalise_label(heading.group(1))
            inline_value = None
        else:
            match = re.match(
                r"^\s*([^:]+?)\s*:\s*(.*?)\s*$",
                scan_line,
            )
            if not match:
                continue

            label = _normalise_field_label_before_colon(
                match.group(1)
            )
            inline_value = line[match.start(2):match.end(2)]

        if FIELD_ALIASES.get(label, label) != "related issue(s)":
            continue

        total_count += 1
        if label == "related issue(s)":
            canonical_count += 1

        value = _field_value_from_lines(
            lines,
            index,
            inline_value,
        )
        visible_value = "\n".join(
            _mask_inline_code_spans(item)
            for item in value.splitlines()
        )
        if re.search(r"\bNONE\b", visible_value, flags=re.IGNORECASE):
            contains_none = True

    return canonical_count, total_count, contains_none


def _explicit_no_related_issue_declaration(body: str) -> bool:
    """Accept only one canonical Related issue(s): NONE declaration."""
    canonical_count, total_count, contains_none = (
        _related_issue_field_counts(body)
    )

    if not contains_none:
        return False

    field = _extract_field(body, "Related issue(s)")
    if field is None or field.strip() != "NONE":
        raise ValidationError(
            "PR description: malformed no-related-Issue declaration; "
            "use the exact value NONE"
        )

    if canonical_count != 1 or total_count != 1:
        raise ValidationError(
            "PR description: NONE requires exactly one canonical "
            "Related issue(s) field and no aliases or duplicates"
        )

    return True


def _parse_status(value: str | None, location: str) -> str:
    if value is None:
        raise ValidationError(
            f"{location}: missing AI-assisted work declaration"
            + (PR_FIELD_GUIDANCE if location == "PR" else "")
        )

    result = value.strip().upper()
    if result not in ("YES", "NO"):
        raise ValidationError(
            f"{location}: AI-assisted work must be YES or NO"
        )
    return result
