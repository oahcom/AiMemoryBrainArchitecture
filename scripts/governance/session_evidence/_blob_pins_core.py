"""Core types, constants, and YAML subset parser for Git blob pin verification.

Parser-observed scalar spans are internal metadata. Their coordinates are
half-open Python-str character offsets into the original UTF-8 source text.
They are deliberately not part of the public BlobPin contract.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class BlobPinError(ValueError):
    """Raised when a declared blob pin cannot be verified."""


class BlobPinErrorReason(str, Enum):
    YAML_PARSE = "yaml_parse"
    MISSING_SIBLING_PATH = "missing_sibling_path"
    INVALID_PATH = "invalid_path"
    INVALID_DIGEST = "invalid_digest"
    INVALID_SOURCE_COMMIT = "invalid_source_commit"
    MISSING_SOURCE_COMMIT = "missing_source_commit"
    INVALID_SOURCE_LIST_ITEM = "invalid_source_list_item"
    DUPLICATE_OR_INVALID_STRUCTURE = "duplicate_or_invalid_structure"


@dataclass(frozen=True)
class BlobPinDiagnostic:
    location: str
    reason: BlobPinErrorReason
    message: str


class _LocatedStr(str):
    """A scalar carrying its parser-observed line and source character span."""

    def __new__(
        cls,
        value: str,
        line: Optional[int] = None,
        start: Optional[int] = None,
        end: Optional[int] = None,
    ):
        instance = super().__new__(cls, value)
        instance.line = line
        instance.start = start
        instance.end = end
        return instance


class _LocatedInt(int):
    """An integer scalar carrying its source span for *_bytes reanchoring."""

    def __new__(
        cls,
        value: int,
        line: Optional[int] = None,
        start: Optional[int] = None,
        end: Optional[int] = None,
    ):
        instance = super().__new__(cls, value)
        instance.line = line
        instance.start = start
        instance.end = end
        return instance


@dataclass(frozen=True)
class BlobPin:
    """One fully bound blob identity declaration."""

    path: str
    digest: str
    algorithm: str
    location: str
    source_commit: Optional[str] = None
    line: Optional[int] = None


@dataclass(frozen=True)
class _PinRecord:
    """Private pin metadata; never exposed through BlobPin."""

    pin: BlobPin
    start: Optional[int]
    end: Optional[int]


_EXPLICIT_BINDINGS = {
    "root_blob": ("root", "sha1"),
    "blob": ("path", "sha1"),
    "en_mirror_blob": ("en_mirror", "sha1"),
    "zh_cn_mirror_blob": ("zh_cn_mirror", "sha1"),
    "reconstructed_root_blob": ("root", "sha1"),
    "evidence_blob": ("evidence_file", "sha1"),
    "prompt_sha256": ("prompt_file", "sha256"),
    "executed_prompt_sha256": (
        "executed_prompt_snapshot_file",
        "sha256",
    ),
}

_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")
_SHA1_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _strip_comment(value: str) -> str:
    """Remove a YAML comment while preserving quoted # characters."""
    quote = None
    escaped = False

    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if quote == '"' and char == "\\":
            escaped = True
            continue
        if quote is not None:
            if char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "#" and (
            index == 0 or value[index - 1].isspace()
        ):
            return value[:index].rstrip()

    return value.rstrip()


def _split_mapping_pair(value: str) -> tuple[str, str, int]:
    """Return key, stripped value, and value's character offset in value."""
    quote = None
    escaped = False

    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if quote == '"' and char == "\\":
            escaped = True
            continue
        if quote is not None:
            if char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
            continue
        if char == ":" and (
            index + 1 == len(value) or value[index + 1].isspace()
        ):
            key = value[:index].strip()
            raw_value_start = index + 1
            while (
                raw_value_start < len(value)
                and value[raw_value_start].isspace()
            ):
                raw_value_start += 1
            raw_end = len(value.rstrip())
            remainder = value[raw_value_start:raw_end]

            if not key:
                raise BlobPinError("empty YAML mapping key")

            return key, remainder, raw_value_start

    raise BlobPinError(f"expected YAML mapping pair, got {value!r}")


def _flow_skip_space(text: str, index: int) -> int:
    while index < len(text) and text[index].isspace():
        index += 1
    return index


def _flow_quoted_end(text: str, index: int) -> int:
    """Return the index just past a single- or double-quoted token."""
    quote = text[index]
    cursor = index + 1

    while cursor < len(text):
        char = text[cursor]
        if quote == '"':
            if char == "\\":
                cursor += 2
                continue
            if char == '"':
                return cursor + 1
        else:
            if char == "'":
                if text[cursor + 1:cursor + 2] == "'":
                    cursor += 2
                    continue
                return cursor + 1
        cursor += 1

    raise BlobPinError(
        f"unterminated quoted scalar in flow collection: {text!r}"
    )


def _parse_flow_node(
    text: str,
    index: int,
    line: Optional[int] = None,
    base_offset: int = 0,
):
    """Parse one flow node and propagate its absolute source character base."""
    index = _flow_skip_space(text, index)

    if index >= len(text):
        raise BlobPinError(f"truncated YAML flow collection: {text!r}")

    char = text[index]

    if char == "[":
        return _parse_flow_sequence(text, index, line, base_offset)
    if char == "{":
        return _parse_flow_mapping(text, index, line, base_offset)

    if char in ("'", '"'):
        end = _flow_quoted_end(text, index)
        return (
            _scalar(
                text[index:end],
                line,
                base_offset + index,
                base_offset + end,
            ),
            end,
        )

    start = index
    while index < len(text):
        char = text[index]
        if char in ",]}":
            break
        if char in "[{":
            raise BlobPinError(f"invalid YAML flow scalar: {text!r}")
        index += 1

    raw_end = index
    while raw_end > start and text[raw_end - 1].isspace():
        raw_end -= 1
    while start < raw_end and text[start].isspace():
        start += 1

    raw = text[start:raw_end]
    if not raw:
        raise BlobPinError(f"empty YAML flow scalar: {text!r}")

    return (
        _scalar(
            raw,
            line,
            base_offset + start,
            base_offset + raw_end,
        ),
        index,
    )


def _parse_flow_sequence(
    text: str,
    index: int,
    line=None,
    base_offset: int = 0,
):
    result = []
    index += 1

    while True:
        index = _flow_skip_space(text, index)
        if index >= len(text):
            raise BlobPinError(
                f"unterminated YAML flow sequence: {text!r}"
            )
        if text[index] == "]":
            return result, index + 1

        item, index = _parse_flow_node(
            text, index, line, base_offset
        )
        result.append(item)
        index = _flow_skip_space(text, index)

        if index >= len(text):
            raise BlobPinError(
                f"unterminated YAML flow sequence: {text!r}"
            )
        if text[index] == ",":
            index += 1
            continue
        if text[index] == "]":
            return result, index + 1
        raise BlobPinError(
            f"invalid YAML flow sequence separator: {text!r}"
        )


def _parse_flow_mapping(
    text: str,
    index: int,
    line=None,
    base_offset: int = 0,
):
    result = {}
    index += 1

    while True:
        index = _flow_skip_space(text, index)
        if index >= len(text):
            raise BlobPinError(
                f"unterminated YAML flow mapping: {text!r}"
            )
        if text[index] == "}":
            return result, index + 1

        key, index = _parse_flow_key(
            text, index, line, base_offset
        )
        index = _flow_skip_space(text, index)
        value, index = _parse_flow_node(
            text, index, line, base_offset
        )

        if key in result:
            raise BlobPinError(
                f"duplicate key in YAML flow mapping: {key!r}"
            )
        result[key] = value
        index = _flow_skip_space(text, index)

        if index >= len(text):
            raise BlobPinError(
                f"unterminated YAML flow mapping: {text!r}"
            )
        if text[index] == ",":
            index += 1
            continue
        if text[index] == "}":
            return result, index + 1
        raise BlobPinError(
            f"invalid YAML flow mapping separator: {text!r}"
        )


def _parse_flow_key(
    text: str,
    index: int,
    line=None,
    base_offset: int = 0,
):
    index = _flow_skip_space(text, index)
    if index >= len(text):
        raise BlobPinError(
            f"unterminated YAML flow mapping: {text!r}"
        )

    if text[index] in ("'", '"'):
        end = _flow_quoted_end(text, index)
        key = _scalar(
            text[index:end],
            line,
            base_offset + index,
            base_offset + end,
        )
        index = _flow_skip_space(text, end)
        if index >= len(text) or text[index] != ":":
            raise BlobPinError(
                f"expected ':' in YAML flow mapping: {text!r}"
            )
        return key, index + 1

    start = index
    while index < len(text) and text[index] not in ":,{}[]":
        index += 1
    if index >= len(text) or text[index] != ":":
        raise BlobPinError(
            f"expected ':' in YAML flow mapping: {text!r}"
        )

    key_end = index
    while key_end > start and text[key_end - 1].isspace():
        key_end -= 1
    while start < key_end and text[start].isspace():
        start += 1
    key = text[start:key_end]

    if not key:
        raise BlobPinError(
            f"empty YAML flow mapping key: {text!r}"
        )
    return key, index + 1


def _parse_flow_collection(
    value: str,
    line=None,
    start: Optional[int] = None,
):
    """Parse a flow collection with recursive absolute-offset propagation."""
    if start is None:
        raise BlobPinError(
            "flow collection source offset is unavailable"
        )

    node, index = _parse_flow_node(value, 0, line, start)
    if _flow_skip_space(value, index) != len(value):
        raise BlobPinError(
            f"trailing content after YAML flow collection: {value!r}"
        )
    if not isinstance(node, (list, dict)):
        raise BlobPinError(
            f"expected YAML flow collection, got {value!r}"
        )
    return node


def _scalar(
    value: str,
    line=None,
    start: Optional[int] = None,
    end: Optional[int] = None,
):
    """Parse a scalar while retaining its exact source token span."""
    leading = len(value) - len(value.lstrip())
    stripped = value.strip()
    if start is not None:
        start += leading
    if end is None and start is not None:
        end = start + len(stripped)

    if not stripped:
        return _LocatedStr("", line, start, end)
    if stripped in ("null", "Null", "NULL", "~"):
        return None
    if stripped in ("true", "True", "TRUE"):
        return True
    if stripped in ("false", "False", "FALSE"):
        return False

    if stripped.startswith('"'):
        if len(stripped) < 2 or not stripped.endswith('"'):
            raise BlobPinError(
                f"unterminated double-quoted scalar: {stripped!r}"
            )
        inner = stripped[1:-1]
        result = []
        index = 0
        escapes = {
            '"': '"',
            "\\": "\\",
            "n": "\n",
            "r": "\r",
            "t": "\t",
            "0": "\0",
        }
        while index < len(inner):
            char = inner[index]
            if char == "\\":
                if index + 1 >= len(inner):
                    raise BlobPinError(
                        "quoted scalar ends with an incomplete escape"
                    )
                following = inner[index + 1]
                result.append(escapes.get(following, following))
                index += 2
            else:
                result.append(char)
                index += 1
        return _LocatedStr("".join(result), line, start, end)

    if stripped.startswith("'"):
        if len(stripped) < 2 or not stripped.endswith("'"):
            raise BlobPinError(
                f"unterminated single-quoted scalar: {stripped!r}"
            )
        return _LocatedStr(
            stripped[1:-1].replace("''", "'"),
            line,
            start,
            end,
        )

    if stripped.startswith(("[", "{")):
        return _parse_flow_collection(stripped, line, start)

    if re.fullmatch(r"-?[0-9]+", stripped):
        try:
            return _LocatedInt(int(stripped), line, start, end)
        except ValueError:
            pass

    return _LocatedStr(stripped, line, start, end)


def _prepare_lines(source: str):
    """Return (indent, content, line, absolute content start) records."""
    if not isinstance(source, str):
        raise BlobPinError("manifest input must be UTF-8 text")

    result = []
    cursor = 0

    for line_number, original_with_ending in enumerate(
        source.splitlines(keepends=True),
        start=1,
    ):
        original = original_with_ending.rstrip("\r\n")
        leading = len(original) - len(original.lstrip(" "))
        if "\t" in original[:leading]:
            raise BlobPinError(
                f"line {line_number}: tabs are not allowed for indentation"
            )

        stripped = original[leading:]
        content = _strip_comment(stripped)
        if content:
            result.append(
                (leading, content, line_number, cursor + leading)
            )

        cursor += len(original_with_ending)

    # splitlines() returns no record for an empty source and handles a final
    # unterminated line. This explicit fallback is unnecessary for offsets,
    # but keeps the parser's empty-document behavior deterministic.
    return result


def _is_sequence_line(content: str) -> bool:
    return content == "-" or content.startswith("- ")


def _parse_block_scalar(
    lines,
    index: int,
    parent_indent: int,
    folded: bool,
):
    collected = []
    while index < len(lines):
        indent, content, _line, _start = lines[index]
        if indent <= parent_indent:
            break
        collected.append(" " * (indent - parent_indent - 1) + content)
        index += 1
    return (" " if folded else "\n").join(collected), index


def _parse_plain_scalar(lines, index, parent_indent, value):
    """Fold indented continuation lines into a YAML plain scalar."""
    parts = [value]

    while index < len(lines):
        current_indent, content, _line_number, _content_start = lines[index]
        if current_indent <= parent_indent:
            break

        parts.append(content.strip())
        index += 1

    return " ".join(parts), index


def _parse_mapping(lines, index, indent, initial=None):
    result = {} if initial is None else dict(initial)

    while index < len(lines):
        current_indent, content, line_number, content_start = lines[index]
        if current_indent < indent:
            break
        if current_indent > indent:
            raise BlobPinError(
                f"line {line_number}: unexpected mapping indentation"
            )
        if _is_sequence_line(content):
            break

        key, value_text, value_offset = _split_mapping_pair(content)
        if key in result:
            raise BlobPinError(
                f"line {line_number}: duplicate YAML key {key!r}"
            )

        value_start = content_start + value_offset
        index += 1

        if value_text in ("|", "|-", "|+", ">", ">-", ">+"):
            value, index = _parse_block_scalar(
                lines, index, indent, value_text.startswith(">")
            )
            result[key] = value
            continue

        if value_text:
            value_text, index = _parse_plain_scalar(
                lines, index, indent, value_text
            )
            result[key] = _scalar(
                value_text,
                line_number,
                value_start,
                value_start + len(content[value_offset:]),
            )
            continue

        if index < len(lines) and lines[index][0] > indent:
            result[key], index = _parse_node(
                lines, index, lines[index][0]
            )
        else:
            result[key] = {}

    return result, index


def _parse_sequence(lines, index, indent):
    result = []
    block_markers = ("|", "|-", "|+", ">", ">-", ">+")

    while index < len(lines):
        current_indent, content, line_number, content_start = lines[index]
        if current_indent < indent:
            break
        if current_indent != indent or not _is_sequence_line(content):
            break

        remainder_offset = 1
        while (
            remainder_offset < len(content)
            and content[remainder_offset].isspace()
        ):
            remainder_offset += 1
        remainder = content[remainder_offset:]
        remainder = remainder.rstrip()
        remainder_start = content_start + remainder_offset
        index += 1

        if not remainder:
            if index < len(lines) and lines[index][0] > indent:
                item, index = _parse_node(
                    lines, index, lines[index][0]
                )
                result.append(item)
            else:
                result.append(None)
            continue

        if remainder in block_markers:
            item, index = _parse_block_scalar(
                lines, index, indent, remainder.startswith(">")
            )
            result.append(item)
            continue

        if re.match(r"^[^'\"]+:(?:\s+|$)", remainder):
            key, value_text, value_offset = _split_mapping_pair(remainder)
            initial = {}
            value_start = remainder_start + value_offset

            if value_text in block_markers:
                initial[key], index = _parse_block_scalar(
                    lines,
                    index,
                    indent + 2,
                    value_text.startswith(">"),
                )
            elif value_text:
                value_text, index = _parse_plain_scalar(
                    lines, index, indent + 2, value_text
                )
                initial[key] = _scalar(
                    value_text,
                    line_number,
                    value_start,
                    value_start + len(remainder[value_offset:]),
                )
            elif (
                index < len(lines)
                and lines[index][0] > indent + 1
            ):
                initial[key], index = _parse_node(
                    lines, index, lines[index][0]
                )
            else:
                initial[key] = {}

            if index < len(lines) and lines[index][0] > indent:
                child_indent = lines[index][0]
                if _is_sequence_line(lines[index][1]):
                    raise BlobPinError(
                        f"line {line_number}: unexpected nested sequence "
                        "in mapping item"
                    )
                item, index = _parse_mapping(
                    lines, index, child_indent, initial
                )
            else:
                item = initial

            result.append(item)
            continue

        remainder, index = _parse_plain_scalar(
            lines, index, indent, remainder
        )
        result.append(
            _scalar(
                remainder,
                line_number,
                remainder_start,
                remainder_start + len(content[remainder_offset:]),
            )
        )

    return result, index


def _parse_node(lines, index, indent):
    if index >= len(lines):
        return {}, index
    current_indent, content, _line, _start = lines[index]
    if current_indent != indent:
        raise BlobPinError("invalid YAML indentation")
    if _is_sequence_line(content):
        return _parse_sequence(lines, index, indent)
    return _parse_mapping(lines, index, indent)


def _parse_yaml_subset(source: str):
    lines = _prepare_lines(source)
    if not lines:
        return {}
    if lines[0][0] != 0:
        raise BlobPinError("manifest root must start at indentation zero")
    document, index = _parse_node(lines, 0, 0)
    if index != len(lines):
        raise BlobPinError(
            f"line {lines[index][2]}: unconsumed YAML input"
        )
    if not isinstance(document, dict):
        raise BlobPinError("manifest root must be a mapping")
    return document
