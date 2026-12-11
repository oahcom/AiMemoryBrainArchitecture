"""Fail-closed YAML subset metadata parser and text helpers."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from governance_registry import ParseError, parse_yaml_subset  # noqa: E402
from .constants import (  # noqa: E402
    GOVERNED_ENTRY,
    KEY_RE,
    SCOPE_PREDICATES,
    SEQ_MAPPING_RE,
)

# --------------------------------------------------------------------------
# Strict YAML-subset reader
# --------------------------------------------------------------------------

def _strip_comment(line: str, lineno: int = 0) -> str:
    """Remove a trailing ' # comment', honouring quotes and backslash escapes."""
    out: list[str] = []
    quote = None
    i = 0
    while i < len(line):
        ch = line[i]
        if quote == '"':
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
            i += 1
            continue
        if quote == "'":
            out.append(ch)
            if ch == "'":
                if i + 1 < len(line) and line[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (not out or out[-1] in " \t"):
            break
        out.append(ch)
        i += 1
    if quote:
        raise ParseError(f"line {lineno}: unterminated {quote} quote")
    return "".join(out).rstrip()


def _scalar(text: str, lineno: int):
    text = text.strip()
    if text in ("", "null", "NaN"):
        return None
    if text == "[]":
        return []
    if text == "{}":
        return {}
    if text in ("true", "True"):
        return True
    if text in ("false", "False"):
        return False
    first = text[0]
    if first in "[{&*!|>%@`,?":
        raise ParseError(
            f"line {lineno}: unsupported YAML construct starting with {first!r} "
            f"in {text!r} (see module docstring for the accepted subset)"
        )
    if first == '"':
        if len(text) < 2 or text[-1] != '"':
            raise ParseError(f"line {lineno}: unterminated double-quoted scalar")
        try:
            return json.loads(text)
        except ValueError:
            raise ParseError(f"line {lineno}: invalid escape in {text!r}")
    if first == "'":
        if len(text) < 2 or text[-1] != "'":
            raise ParseError(f"line {lineno}: unterminated single-quoted scalar")
        inner = text[1:-1]
        i = 0
        while i < len(inner):
            if inner[i] == "'":
                if i + 1 < len(inner) and inner[i + 1] == "'":
                    i += 2
                    continue
                raise ParseError(
                    f"line {lineno}: unescaped ' inside single-quoted scalar; "
                    f"write '' for a literal quote: {text!r}"
                )
            i += 1
        return inner.replace("''", "'")
    return text


def _tokens(lines: list[str], offset: int) -> list[tuple[int, int, str]]:
    """(lineno, indent, content) for every non-blank, non-comment line."""
    out: list[tuple[int, int, str]] = []
    for index, raw in enumerate(lines):
        lineno = offset + index
        if "\t" in raw:
            raise ParseError(f"line {lineno}: tab character (use spaces)")
        text = _strip_comment(raw, lineno)
        if not text.strip():
            continue
        indent = len(text) - len(text.lstrip(" "))
        out.append((lineno, indent, text[indent:]))
    return out


def _parse_map(tokens, pos: int, indent: int):
    mapping: dict = {}
    while pos < len(tokens):
        lineno, ind, text = tokens[pos]
        if ind < indent:
            break
        if ind > indent:
            raise ParseError(
                f"line {lineno}: unexpected indentation {ind}, expected {indent}"
            )
        if text.startswith("- ") or text == "-":
            raise ParseError(
                f"line {lineno}: sequence item inside a mapping block"
            )
        if ":" not in text:
            raise ParseError(
                f"line {lineno}: neither 'key: value' nor '- item': {text!r}"
            )
        key, _, rest = text.partition(":")
        if rest and not rest.startswith(" "):
            raise ParseError(
                f"line {lineno}: mapping ':' must be followed by a space: {text!r}"
            )
        key, rest = key.strip(), rest.strip()
        if key[:1] in ('"', "'"):
            # A quoted key, so a real name the bare form cannot spell -- a
            # top-level directory like `.github` -- is still expressible. The
            # registry has to name what is on disk; renaming the directory to
            # fit the parser would be the tail wagging the dog.
            key = _scalar(key, lineno)
            if not isinstance(key, str) or not key:
                raise ParseError(f"line {lineno}: quoted key is not a string")
        elif not KEY_RE.match(key):
            raise ParseError(f"line {lineno}: invalid key {key!r}")
        if key in mapping:
            raise ParseError(f"line {lineno}: duplicate key {key!r}")
        pos += 1
        if rest:
            mapping[key] = _scalar(rest, lineno)
        elif pos < len(tokens) and tokens[pos][1] > indent:
            mapping[key], pos = _parse_block(tokens, pos, tokens[pos][1])
        else:
            mapping[key] = None
    return mapping, pos


def _parse_seq(tokens, pos: int, indent: int):
    items: list = []
    while pos < len(tokens):
        lineno, ind, text = tokens[pos]
        if ind < indent:
            break
        if ind > indent:
            raise ParseError(
                f"line {lineno}: unexpected indentation inside a sequence"
            )
        if not (text.startswith("- ") or text == "-"):
            raise ParseError(
                f"line {lineno}: mapping entry inside a sequence block"
            )
        body = text[1:].strip()
        if not body:
            raise ParseError(f"line {lineno}: empty sequence item")
        if body.startswith("- "):
            raise ParseError(f"line {lineno}: nested sequences are not supported")
        if not body.startswith(("'", '"')) and SEQ_MAPPING_RE.match(body):
            # Support one flat mapping per sequence item. Nested mappings and
            # nested sequences remain deliberately outside this YAML subset.
            item = {}
            key, _, raw_rest = body.partition(":")
            key, rest = key.strip(), raw_rest.strip()
            if not KEY_RE.match(key):
                raise ParseError(f"line {lineno}: invalid sequence mapping key {key!r}")
            if rest and not raw_rest.startswith(" "):
                raise ParseError(f"line {lineno}: mapping ':' must be followed by a space: {body!r}")
            item[key] = _scalar(rest, lineno) if rest else None
            pos += 1
            child_indent = indent + 2
            while pos < len(tokens) and tokens[pos][1] == child_indent:
                child_line, _, child_text = tokens[pos]
                if child_text.startswith("- ") or child_text == "-" or ":" not in child_text:
                    raise ParseError(
                        f"line {child_line}: sequence mapping entries must be flat 'key: value' pairs"
                    )
                child_key, _, child_raw_rest = child_text.partition(":")
                child_key, child_rest = child_key.strip(), child_raw_rest.strip()
                if not KEY_RE.match(child_key):
                    raise ParseError(f"line {child_line}: invalid sequence mapping key {child_key!r}")
                if child_key in item:
                    raise ParseError(f"line {child_line}: duplicate key {child_key!r}")
                if child_rest and not child_raw_rest.startswith(" "):
                    raise ParseError(
                        f"line {child_line}: mapping ':' must be followed by a space: {child_text!r}"
                    )
                item[child_key] = _scalar(child_rest, child_line) if child_rest else None
                pos += 1
            if pos < len(tokens) and tokens[pos][1] > indent and tokens[pos][1] != child_indent:
                raise ParseError(
                    f"line {tokens[pos][0]}: nested mappings inside sequence items are not supported"
                )
            items.append(item)
            continue
        items.append(_scalar(body, lineno))
        pos += 1
    return items, pos


def _parse_block(tokens, pos: int, indent: int):
    if pos >= len(tokens):
        raise ParseError("unexpected end of block")
    text = tokens[pos][2]
    if text.startswith("- ") or text == "-":
        return _parse_seq(tokens, pos, indent)
    return _parse_map(tokens, pos, indent)



def read_metadata(text: str) -> dict | None:
    """Return the parsed document_metadata mapping, or None when absent.

    Raises ParseError for anything that is not in the declared subset.
    """
    lines = _lf(text).split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    closing = next(
        (i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")),
        None,
    )
    if closing is None:
        raise ParseError("frontmatter opened with '---' but never closed")
    block = lines[1:closing]

    starts = [
        i for i, line in enumerate(block)
        if line.lstrip().startswith(GOVERNED_ENTRY + ":")
    ]
    if not starts:
        return None
    if len(starts) > 1:
        raise ParseError(f"duplicate {GOVERNED_ENTRY} block")
    start = starts[0]
    if block[start] != block[start].lstrip():
        raise ParseError(f"{GOVERNED_ENTRY} must start at column 0")
    if block[start].split(":", 1)[1].strip():
        raise ParseError(f"{GOVERNED_ENTRY} must be a mapping block, not a scalar")

    tokens = _tokens(block[start + 1:], offset=start + 2)
    if not tokens:
        raise ParseError(f"{GOVERNED_ENTRY} block is empty")
    if tokens[0][1] == 0:
        raise ParseError(f"first key of {GOVERNED_ENTRY} must be indented")
    meta, pos = _parse_block(tokens, 0, tokens[0][1])
    if pos != len(tokens):
        lineno = tokens[pos][0]
        raise ParseError(f"line {lineno}: unparsed input remains after the block")
    if not isinstance(meta, dict):
        raise ParseError(f"{GOVERNED_ENTRY} must be a mapping")
    return meta


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def dig(data, *path, default=None):
    cur = data
    for key in path:
        if not isinstance(cur, dict) or key not in cur:
            return default
        cur = cur[key]
    return cur


def unknown_keys(node, allowed: set[str], where: str) -> list[str]:
    if not isinstance(node, dict):
        return [f"DM-01 {where} must be a mapping, got {type(node).__name__}"]
    return [
        f"DM-02 {where}.{key}: unknown key (allowed: {', '.join(sorted(allowed))})"
        for key in node
        if key not in allowed
    ]


def walk_paths(node, segments: list[str], path: str = ""):
    """Yield the dotted path of every occurrence of a full key path.

    `walk_keys()` matches one segment anywhere in the tree, which is right for
    "this key must not appear at all" and wrong for "this *path* must not
    appear". DM-08 states paths, so it needs this.
    """
    if not segments:
        return
    head, rest = segments[0], segments[1:]
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if key == head:
                if not rest:
                    yield here
                else:
                    yield from walk_paths(value, rest, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_paths(value, segments, f"{path}[{index}]")


def walk_keys(node, name: str, path: str = ""):
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            if key == name:
                yield here
            yield from walk_keys(value, name, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_keys(value, name, f"{path}[{index}]")


def rel_path(value, where: str, errors: list[str]) -> str | None:
    """Normalise a repository-relative path, or reject it.

    `str(value).lstrip("./")` is not "strip a leading ./": lstrip takes a
    character set, so "../../00-governance/a.md" collapses to
    "00-governance/a.md" and an illegal reference becomes a legal-looking one.
    Anything that leaves the repository, is absolute, or carries a traversal
    segment is a DM-01 error rather than a silently rewritten string.
    """
    if not isinstance(value, str):
        errors.append(
            f"DM-01 {where} must be a string path, got {type(value).__name__}"
        )
        return None
    raw = value
    if "\x00" in raw:
        errors.append(f"DM-01 {where} contains a NUL byte")
        return None
    if "\\" in raw:
        errors.append(f"DM-01 {where} uses a backslash separator: {raw!r}")
        return None
    if raw.startswith("/") or (len(raw) > 1 and raw[1] == ":"):
        errors.append(f"DM-01 {where} must be repository-relative, got absolute {raw!r}")
        return None
    cleaned = raw.removeprefix("./") if raw.startswith("./") else raw
    if cleaned != raw and cleaned.startswith("./"):
        # "././x" and "./././x" are not paths this repository writes.
        errors.append(f"DM-01 {where} has a repeated ./ prefix: {raw!r}")
        return None
    parts = cleaned.split("/")
    if any(part in ("", ".", "..") for part in parts):
        errors.append(f"DM-01 {where} is not a normalised relative path: {raw!r}")
        return None
    return cleaned

def _lf(text: str) -> str:
    """CRLF and CR become LF; nothing else is a line break.

    `str.splitlines()` also breaks on U+2028, U+2029, U+000B, U+000C, U+001C..
    U+001E and U+0085. Using it for the body hash would mean
    "alpha\u2028beta" and "alpha\nbeta" hash identically — two different
    documents carrying one approval. The policy authorises exactly one
    equivalence (CRLF/CR -> LF), so exactly one is applied.
    """
    return text.replace("\r\n", "\n").replace("\r", "\n")

def body_text(text: str) -> str:
    """Document body without its own frontmatter.

    An approval binds to document content, not to the governance metadata.
    """
    lines = _lf(text).split("\n")
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                return "\n".join(lines[i + 1:])
    return text


def body_hash(text: str) -> str:
    """Hash of the document body under the declared equivalence.

    Declared, not incidental: line endings are normalised to LF because
    checkouts differ (core.autocrlf) and would otherwise break every approval;
    trailing spaces/tabs per line are ignored; leading and trailing blank lines
    are ignored. Everything else is compared byte-for-byte, including leading
    spaces on a non-blank line.
    """
    unified = _lf(body_text(text))
    lines = [line.rstrip(" \t") for line in unified.split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def _enum(errors, value, allowed, label, rule="DM-02"):
    if value is None:
        return
    if not isinstance(value, str):
        # A list or mapping here would raise TypeError on set membership.
        errors.append(
            f"DM-01 {label} must be a scalar, got {type(value).__name__}"
        )
        return
    if value not in allowed:
        errors.append(f"{rule} {label} not in enumeration: {value!r}")

