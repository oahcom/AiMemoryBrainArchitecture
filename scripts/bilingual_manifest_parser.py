#!/usr/bin/env python3
"""PR-body declaration parser for scripts/check_bilingual_docs.py.

Parses line-anchored BILINGUAL-MANIFEST: COMPLETE and BILINGUAL-EXCEPTION:
APPROVED declarations outside Markdown code blocks and HTML comments.
"""
from __future__ import annotations

from datetime import date
import re

_COMPLETE_MANIFEST_LINES = frozenset({
    "BILINGUAL-MANIFEST: COMPLETE",
    "- Manifest: BILINGUAL-MANIFEST: COMPLETE",
})
_APPROVED_EXCEPTION_LINES = frozenset({
    "BILINGUAL-EXCEPTION: APPROVED",
    "- Manifest: BILINGUAL-EXCEPTION: APPROVED",
})
_REQUIRED_MANIFEST_ATTRIBUTION_LABELS = (
    "Semantic parity reviewed by:",
    "Pairs covered:",
)
_MANIFEST_PLACEHOLDER_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:TBD|TODO|PENDING|N/A|NONE|PLACEHOLDER|UNVERIFIED|WIP|FIXME)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_MANIFEST_UNREVIEWED_PHRASE_RE = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:no[\s\-_]+one|noone|nobody|not[\s\-_]+reviewed|unreviewed"
    r"|not[\s\-_]+assigned|unassigned|not[\s\-_]+applicable"
    r"|not[\s\-_]+checked|not[\s\-_]+verified|not[\s\-_]+yet[\s\-_]+reviewed"
    r"|not[\s\-_]+performed|not[\s\-_]+completed|skipped|尚未审查|未核验)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_MANIFEST_PLACEHOLDER_ZH_TOKENS = (
    "待定",
    "待审",
    "待评审",
    "待复核",
    "待核验",
    "待确认",
    "待补充",
    "待补齐",
    "待填写",
    "待核实",
    "待完善",
    "待补全",
    "未审",
    "未评审",
    "未确定",
    "未复核",
    "未确认",
    "未填写",
    "未核实",
    "未经审查",
    "未经评审",
    "占位",
    "无人",
    "暂无",
    "尚未审查",
    "尚未评审",
    "尚未复核",
    "未核验",
)
_MANIFEST_ANGLE_TEMPLATE_RE = re.compile(r"<[A-Za-z0-9_\u4e00-\u9fff][^>]*>")
_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
_BLOCKQUOTE_PREFIX_RE = re.compile(r"^[ ]{0,3}>[ ]?")
_LIST_MARKER_PREFIX_RE = re.compile(r"^[ ]{0,3}(?:[-+*]|\d{1,9}[.)])[ \t]+")
_HTML_COMMENT_RE = re.compile(r"<!--(?:.*?-->|.*$)", re.DOTALL)
_RAW_HTML_BLOCK_OPEN_RE = re.compile(
    r"^<(pre|script|style|textarea)(?=[\s>]|$)",
    re.IGNORECASE,
)
_PAIRS_COVERED_ALL_RE = re.compile(r"^all pairs(?: in this pr)?$", re.IGNORECASE)
_PAIRS_COVERED_SPLIT_RE = re.compile(r"\s*(?:<->|↔|;|,)\s*")
_PAIRS_COVERED_ITEM_RE = re.compile(
    r"^(?P<path>(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.[A-Za-z0-9]+)(?:\s*\([^)]+\))?$"
)
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_EXCEPTION_FIELD_LABELS: tuple[tuple[str, frozenset[str]], ...] = (
    ("Exception Owner", frozenset({"Exception Owner"})),
    (
        "Authoritative language/version",
        frozenset({"Authoritative language/version"}),
    ),
    ("Missing counterpart path", frozenset({"Missing counterpart path"})),
    ("Exact source revision", frozenset({"Exact source revision"})),
    (
        "Due date",
        frozenset({
            "Due date",
            "Due date (YYYY-MM-DD)",
            "Due date (YYYY-MM-DD, <=14 days)",
            "Due date (YYYY-MM-DD, max 14 days)",
        }),
    ),
    ("Tracking Issue/PR", frozenset({"Tracking Issue/PR"})),
    (
        "Approval evidence",
        frozenset({
            "Approval evidence",
            "Approval evidence (link/comment)",
            "Approval evidence (PR comment/link)",
        }),
    ),
)


def _leading_indent_columns(line: str) -> int:
    """Compute CommonMark leading indentation width with 4-column tab stops."""
    columns = 0
    for ch in line:
        if ch == " ":
            columns += 1
        elif ch == "\t":
            columns += 4 - (columns % 4)
        else:
            break
    return columns


def _strip_container_prefixes(line: str) -> tuple[str, int, int]:
    """Strip leading CommonMark blockquote and list-item container markers.

    Returns (remaining_text, blockquote_depth, list_indent_columns).
    """
    rest = line
    blockquote_depth = 0
    list_indent = 0
    while _leading_indent_columns(rest) < 4:
        bq_match = _BLOCKQUOTE_PREFIX_RE.match(rest)
        if bq_match:
            blockquote_depth += 1
            rest = rest[bq_match.end():]
            continue
        list_match = _LIST_MARKER_PREFIX_RE.match(rest)
        if list_match:
            list_indent += len(list_match.group(0).expandtabs(4))
            rest = rest[list_match.end():]
            continue
        break
    return rest, blockquote_depth, list_indent


def _iter_non_fenced_lines(body: str) -> list[str]:
    """Return visible lines outside Markdown code blocks and HTML comments.

    Strips fenced code blocks (``` / ~~~, including those nested inside
    CommonMark list items or blockquotes), CommonMark 4-space/tab indented code
    blocks, and both closed (<!-- ... -->) and unclosed (<!-- ... EOF) HTML
    comments fail-closed.
    """
    non_fenced: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    fence_blockquote_depth = 0
    fence_list_indent = 0
    for line in body.splitlines():
        if fence_char is None:
            if _leading_indent_columns(line) >= 4:
                continue
            candidate, bq_depth, list_indent = _strip_container_prefixes(line)
            if _leading_indent_columns(candidate) < 4:
                content_after_indent = candidate.lstrip(" ")
                match = _FENCE_OPEN_RE.match(content_after_indent)
                if match:
                    marker = match.group(1)
                    info_string = content_after_indent[len(marker):]
                    if marker[0] == "~" or "`" not in info_string:
                        fence_char = marker[0]
                        fence_len = len(marker)
                        fence_blockquote_depth = bq_depth
                        fence_list_indent = list_indent
                        continue
            non_fenced.append(line)
        else:
            candidate = line
            matched_bq = 0
            for _ in range(fence_blockquote_depth):
                bq_match = _BLOCKQUOTE_PREFIX_RE.match(candidate)
                if not bq_match:
                    break
                candidate = candidate[bq_match.end():]
                matched_bq += 1
            if matched_bq < fence_blockquote_depth:
                continue
            indent = _leading_indent_columns(candidate)
            if indent < fence_list_indent or indent >= fence_list_indent + 4:
                continue
            stripped_closing = candidate.lstrip(" ").rstrip(" \t")
            if (
                stripped_closing
                and all(ch == fence_char for ch in stripped_closing)
                and len(stripped_closing) >= fence_len
            ):
                fence_char = None
                fence_len = 0
                fence_blockquote_depth = 0
                fence_list_indent = 0
    cleaned = _HTML_COMMENT_RE.sub("", "\n".join(non_fenced))
    return _strip_raw_html_blocks(cleaned.splitlines())


def _strip_raw_html_blocks(lines: list[str]) -> list[str]:
    """Strip CommonMark type-1 raw HTML blocks (<pre>, <script>, <style>, <textarea>).

    Unclosed raw HTML blocks are consumed fail-closed through EOF.
    """
    visible: list[str] = []
    raw_html_tag: str | None = None
    for line in lines:
        if raw_html_tag is None:
            candidate, _, _ = _strip_container_prefixes(line)
            if _leading_indent_columns(candidate) < 4:
                content_after_indent = candidate.lstrip(" ")
                match = _RAW_HTML_BLOCK_OPEN_RE.match(content_after_indent)
                if match:
                    tag = match.group(1).lower()
                    close_re = re.compile(rf"</{tag}\s*>", re.IGNORECASE)
                    if not close_re.search(content_after_indent):
                        raw_html_tag = tag
                    continue
            visible.append(line)
        else:
            close_re = re.compile(rf"</{raw_html_tag}\s*>", re.IGNORECASE)
            if close_re.search(line):
                raw_html_tag = None
    return visible


def _is_placeholder_value(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return True
    if _MANIFEST_ANGLE_TEMPLATE_RE.search(stripped):
        return True
    if _MANIFEST_PLACEHOLDER_TOKEN_RE.search(stripped):
        return True
    if _MANIFEST_UNREVIEWED_PHRASE_RE.search(stripped):
        return True
    if any(token in stripped for token in _MANIFEST_PLACEHOLDER_ZH_TOKENS):
        return True
    return False


def _is_valid_repo_relative_paths(value: str) -> bool:
    stripped = value.strip()
    items = [item.strip() for item in _PAIRS_COVERED_SPLIT_RE.split(stripped) if item.strip()]
    if not items:
        return False
    for item in items:
        match = _PAIRS_COVERED_ITEM_RE.fullmatch(item)
        if match is None:
            return False
        segments = match.group("path").split("/")
        if any(seg in {".", ".."} for seg in segments):
            return False
    return True


def _is_valid_pairs_covered_value(value: str) -> bool:
    stripped = value.strip()
    if _PAIRS_COVERED_ALL_RE.fullmatch(stripped):
        return True
    return _is_valid_repo_relative_paths(stripped)


def parse_complete_manifest(body: str) -> tuple[bool, list[str]]:
    """Parse line-anchored BILINGUAL-MANIFEST: COMPLETE declarations.

    Rejects substring/prose mentions (e.g. negations or unfilled PR templates)
    and duplicate declarations, and ignores Markdown code blocks and HTML
    comments (including unclosed comments). Attribution lines are validated
    only when BILINGUAL-MANIFEST: COMPLETE is declared, so non-COMPLETE PRs
    using the default PR template are not blocked; when COMPLETE is declared,
    requires exactly one non-placeholder '- Semantic parity reviewed by:' line
    and one structurally valid '- Pairs covered:' line (fail-closed).
    """
    errors: list[str] = []
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _COMPLETE_MANIFEST_LINES]

    if not matches:
        return False, errors

    if len(matches) > 1:
        errors.append(
            "Duplicate 'BILINGUAL-MANIFEST: COMPLETE' declaration in PR body; "
            "at most one line-anchored declaration is allowed."
        )
        return False, errors

    attr_counts: dict[str, int] = {}
    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        prefix = f"- {label}"
        found = 0
        for line in lines:
            stripped = line.strip()
            if stripped.startswith(prefix):
                found += 1
                value = stripped.split(":", 1)[1].strip()
                if _is_placeholder_value(value):
                    errors.append(
                        f"Invalid '{label}' attribution in PR body: "
                        "must provide a concrete non-placeholder value."
                    )
                elif (
                    label == "Pairs covered:"
                    and not _is_valid_pairs_covered_value(value)
                ):
                    errors.append(
                        "Invalid 'Pairs covered:' attribution in PR body: "
                        "must specify concrete repository file path(s) or "
                        "'all pairs in this PR'."
                    )
        attr_counts[label] = found
        if found > 1:
            errors.append(
                f"Duplicate '- {label}' attribution in PR body; "
                "at most one value per attribution field is allowed."
            )

    for label in _REQUIRED_MANIFEST_ATTRIBUTION_LABELS:
        if attr_counts[label] == 0:
            errors.append(
                f"Missing required '- {label}' attribution in PR body for "
                "'BILINGUAL-MANIFEST: COMPLETE' declaration."
            )
    if not errors:
        return True, errors

    return False, errors


def approved_exception(body: str) -> bool:
    """Parse line-anchored BILINGUAL-EXCEPTION: APPROVED declarations.

    Requires exactly one visible line-anchored declaration and exactly one
    non-placeholder occurrence of each required exception field with exact
    canonical labels, strict ISO date, and safe repo-relative missing path.
    """
    lines = _iter_non_fenced_lines(body)
    matches = [line.strip() for line in lines if line.strip() in _APPROVED_EXCEPTION_LINES]
    if len(matches) != 1:
        return False
    label_to_field = {
        alias: canonical
        for canonical, aliases in _EXCEPTION_FIELD_LABELS
        for alias in aliases
    }
    counts: dict[str, int] = {canonical: 0 for canonical, _ in _EXCEPTION_FIELD_LABELS}
    values: dict[str, str] = {}
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("- ") or ":" not in stripped:
            continue
        raw_label, raw_value = stripped[2:].split(":", 1)
        canonical = label_to_field.get(raw_label.strip())
        if canonical is None:
            continue
        counts[canonical] += 1
        values[canonical] = raw_value.strip()
    if any(count != 1 for count in counts.values()):
        return False
    if any(_is_placeholder_value(value) for value in values.values()):
        return False
    if not _is_valid_repo_relative_paths(values["Missing counterpart path"]):
        return False
    due = values["Due date"]
    if _ISO_DATE_RE.fullmatch(due) is None:
        return False
    try:
        date.fromisoformat(due)
    except ValueError:
        return False
    return True


def manifest_status(body: str) -> tuple[bool, bool]:
    """Return (COMPLETE manifest declared, fully documented exception approved).

    A push event has no PR body, so a push caller passes "": both values are
    false, and main() reports the declaration check as NOT_APPLICABLE for that
    event instead of reading that absence as an error.
    """
    complete, _ = parse_complete_manifest(body)
    return complete, approved_exception(body)
