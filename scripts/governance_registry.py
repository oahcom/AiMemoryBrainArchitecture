"""Shared governance registry parser and cross-platform Markdown tree scanner."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
import re

__all__ = [
    "MAX_NESTING_DEPTH",
    "ParseError",
    "REGISTRY_CANDIDATES",
    "collect_governed",
    "governed_prefixes",
    "parse_yaml_subset",
    "scan_markdown_tree",
]

MAX_NESTING_DEPTH = 12
REGISTRY_CANDIDATES: tuple[Path, ...] = (
    Path("00-governance/document-scope-registry.yaml"),
    Path("docs/governance_registry.yaml"),
    Path("docs/governance/scope_registry.yaml"),
    Path("governance_registry.yaml"),
)

_DOUBLE_QUOTE_ESCAPES: dict[str, str] = {
    '"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t",
}
_HEX4_RE = re.compile(r"^[0-9a-fA-F]{4}$")


class ParseError(Exception):
    """Raised on any restricted YAML subset or governance registry violation."""


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if ch == '"':
            in_double = True
        elif ch == "'":
            in_single = True
        elif ch == "#":
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def _unescape_double_quoted(raw: str) -> str:
    out: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        i += 1
        if i >= n:
            raise ParseError("Unterminated escape sequence in double-quoted string")
        esc = raw[i]
        if esc in _DOUBLE_QUOTE_ESCAPES:
            out.append(_DOUBLE_QUOTE_ESCAPES[esc])
            i += 1
        elif esc == "u":
            hex_part = raw[i + 1 : i + 5]
            if not _HEX4_RE.match(hex_part):
                raise ParseError(f"Invalid unicode escape \\u{hex_part!r}")
            out.append(chr(int(hex_part, 16)))
            i += 5
        else:
            raise ParseError(f"Illegal escape sequence: \\{esc}")
    return "".join(out)


def _scalar(raw: str) -> str | bool | None:
    text = raw.strip()
    if not text:
        return None
    if "\t" in text:
        raise ParseError("Tab character is not allowed in scalar")
    if text.startswith('"'):
        if len(text) < 2 or not text.endswith('"'):
            raise ParseError(f"Unterminated double-quoted string: {text!r}")
        return _unescape_double_quoted(text[1:-1])
    if text.startswith("'"):
        if len(text) < 2 or not text.endswith("'"):
            raise ParseError(f"Unterminated single-quoted string: {text!r}")
        inner = text[1:-1]
        idx = 0
        out: list[str] = []
        while idx < len(inner):
            if inner[idx] == "'":
                if idx + 1 < len(inner) and inner[idx + 1] == "'":
                    out.append("'")
                    idx += 2
                    continue
                raise ParseError(f"Unescaped single quote in string: {text!r}")
            out.append(inner[idx])
            idx += 1
        return "".join(out)
    if text in ("true", "True", "TRUE"):
        return True
    if text in ("false", "False", "FALSE"):
        return False
    if text in ("null", "Null", "NULL", "~"):
        return None
    if text == "[]":
        return []
    if text == "{}":
        return {}
    return text


def _split_key_value(content: str, lineno: int) -> tuple[str, str | None]:
    in_single = False
    in_double = False
    escaped = False
    colon_idx = -1
    for idx, ch in enumerate(content):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if ch == '"':
            in_double = True
        elif ch == "'":
            in_single = True
        elif ch == ":":
            if idx + 1 == len(content) or content[idx + 1] == " ":
                colon_idx = idx
                break
    if colon_idx <= 0:
        raise ParseError(f"Line {lineno}: expected 'key: value' mapping entry, got {content!r}")
    raw_key = content[:colon_idx].strip()
    if not raw_key:
        raise ParseError(f"Line {lineno}: empty mapping key")
    key_val = _scalar(raw_key)
    if not isinstance(key_val, str) or not key_val:
        raise ParseError(f"Line {lineno}: mapping key must be a non-empty string, got {key_val!r}")
    rest = content[colon_idx + 1 :].strip()
    return key_val, (rest if rest != "" else None)


def _tokens(text: str) -> list[tuple[int, int, str]]:
    if not isinstance(text, str):
        raise ParseError("YAML input must be a string")
    tokens: list[tuple[int, int, str]] = []
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        if "\t" in raw_line:
            raise ParseError(f"Line {lineno}: tab characters are forbidden")
        cleaned = _strip_comment(raw_line)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        if indent % 2 != 0:
            raise ParseError(f"Line {lineno}: odd indentation ({indent} spaces) is invalid")
        tokens.append((lineno, indent, cleaned[indent:]))
    return tokens


def _parse_map(tokens: list[tuple[int, int, str]], index: int, indent: int, depth: int) -> tuple[dict[str, object], int]:
    if depth > MAX_NESTING_DEPTH:
        raise ParseError(f"Maximum nesting depth ({MAX_NESTING_DEPTH}) exceeded")
    mapping: dict[str, object] = {}
    n = len(tokens)
    while index < n:
        lineno, tok_indent, content = tokens[index]
        if tok_indent < indent:
            break
        if tok_indent > indent:
            raise ParseError(f"Line {lineno}: unexpected indentation ({tok_indent} > {indent})")
        if content == "-" or content.startswith("- "):
            raise ParseError(f"Line {lineno}: unexpected sequence item inside mapping")
        key, raw_val = _split_key_value(content, lineno)
        if key in mapping:
            raise ParseError(f"Line {lineno}: duplicate key {key!r}")
        index += 1
        if raw_val is not None:
            mapping[key] = _scalar(raw_val)
        elif index < n and tokens[index][1] > indent:
            value, index = _parse_block(tokens, index, tokens[index][1], depth + 1)
            mapping[key] = value
        else:
            mapping[key] = None
    return mapping, index


def _parse_seq(tokens: list[tuple[int, int, str]], index: int, indent: int, depth: int) -> tuple[list[object], int]:
    if depth > MAX_NESTING_DEPTH:
        raise ParseError(f"Maximum nesting depth ({MAX_NESTING_DEPTH}) exceeded")
    seq: list[object] = []
    n = len(tokens)
    while index < n:
        lineno, tok_indent, content = tokens[index]
        if tok_indent < indent:
            break
        if tok_indent > indent:
            raise ParseError(f"Line {lineno}: unexpected indentation ({tok_indent} > {indent})")
        if not (content == "-" or content.startswith("- ")):
            raise ParseError(f"Line {lineno}: expected sequence item '-', got {content!r}")
        item_body = content[1:].lstrip(" ") if len(content) > 1 else ""
        index += 1
        if not item_body:
            if index < n and tokens[index][1] > indent:
                child_val, index = _parse_block(tokens, index, tokens[index][1], depth + 1)
                seq.append(child_val)
            else:
                seq.append(None)
            continue
        is_inline_map = False
        in_single = False
        in_double = False
        escaped = False
        for idx, ch in enumerate(item_body):
            if escaped:
                escaped = False
                continue
            if in_double:
                if ch == "\\":
                    escaped = True
                elif ch == '"':
                    in_double = False
                continue
            if in_single:
                if ch == "'":
                    in_single = False
                continue
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == ":" and (idx + 1 == len(item_body) or item_body[idx + 1] == " "):
                is_inline_map = True
                break
        if not is_inline_map:
            if index < n and tokens[index][1] > indent:
                raise ParseError(f"Line {tokens[index][0]}: unexpected indentation after scalar sequence item")
            seq.append(_scalar(item_body))
            continue
        if depth + 1 > MAX_NESTING_DEPTH:
            raise ParseError(f"Maximum nesting depth ({MAX_NESTING_DEPTH}) exceeded")
        obj: dict[str, object] = {}
        first_key, first_raw = _split_key_value(item_body, lineno)
        if first_raw is not None:
            obj[first_key] = _scalar(first_raw)
        elif index < n and tokens[index][1] > indent + 2:
            obj[first_key], index = _parse_block(tokens, index, tokens[index][1], depth + 2)
        else:
            obj[first_key] = None
        expected_cont_indent = indent + 2
        if index < n and tokens[index][1] > indent:
            if tokens[index][1] != expected_cont_indent:
                raise ParseError(f"Line {tokens[index][0]}: invalid object sequence continuation indent")
            extra_map, index = _parse_map(tokens, index, expected_cont_indent, depth + 1)
            for k, v in extra_map.items():
                if k in obj:
                    raise ParseError(f"Line {lineno}: duplicate key {k!r} in sequence object")
                obj[k] = v
        seq.append(obj)
    return seq, index


def _parse_block(tokens: list[tuple[int, int, str]], index: int, indent: int, depth: int) -> tuple[object, int]:
    if depth > MAX_NESTING_DEPTH:
        raise ParseError(f"Maximum nesting depth ({MAX_NESTING_DEPTH}) exceeded")
    if index >= len(tokens):
        raise ParseError("Unexpected end of YAML input")
    _, tok_indent, content = tokens[index]
    if tok_indent != indent:
        raise ParseError(f"Line {tokens[index][0]}: indentation mismatch ({tok_indent} != {indent})")
    if content == "-" or content.startswith("- "):
        return _parse_seq(tokens, index, indent, depth)
    return _parse_map(tokens, index, indent, depth)


def parse_yaml_subset(text: str) -> dict[str, object]:
    tokens = _tokens(text)
    if not tokens:
        raise ParseError("top level must be a mapping")
    lineno, first_indent, first_content = tokens[0]
    if first_indent != 0:
        raise ParseError(f"Line {lineno}: top-level must start at indent 0")
    if first_content == "-" or first_content.startswith("- "):
        raise ParseError("top level must be a mapping")
    result, next_index = _parse_map(tokens, 0, 0, depth=1)
    if next_index != len(tokens):
        raise ParseError(f"Line {tokens[next_index][0]}: trailing unparsed content")
    if not isinstance(result, dict):
        raise ParseError("top level must be a mapping")
    return result


def _resolve_root(root: Path | None) -> Path:
    base = Path(__file__).resolve().parent.parent if root is None else Path(root)
    return base.resolve()


def _load_registry(root: Path) -> dict[str, object]:
    for rel in REGISTRY_CANDIDATES:
        candidate = root / rel
        if candidate.is_symlink():
            raise ParseError(f"Registry path must not be a symlink: {candidate}")
        if candidate.is_file():
            try:
                content = candidate.read_text(encoding="utf-8")
            except OSError as exc:
                raise ParseError(f"Failed to read registry {candidate}: {exc}") from exc
            return parse_yaml_subset(content)
    raise ParseError("Governance registry file not found")


def _validate_rel_prefix(raw: object, field_name: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ParseError(f"{field_name} entries must be non-empty strings, got {raw!r}")
    if "\\" in raw:
        raise ParseError(f"{field_name} entry must use '/' separators: {raw!r}")
    p = Path(raw)
    if p.is_absolute() or ".." in p.parts:
        raise ParseError(f"{field_name} entry escapes repository root: {raw!r}")
    normalized = "/".join(part for part in p.parts if part not in ("", "."))
    if not normalized:
        raise ParseError(f"{field_name} entry resolves to empty path: {raw!r}")
    return normalized


def _extract_str_list(data: dict[str, object], key: str, required: bool = False) -> list[str]:
    if key not in data:
        if required:
            raise ParseError(f"Missing required registry key: {key!r}")
        return []
    val = data[key]
    if val is None and not required:
        return []
    if not isinstance(val, list):
        raise ParseError(f"Registry key {key!r} must be a sequence, got {type(val).__name__}")
    return [_validate_rel_prefix(item, key) for item in val]


def governed_prefixes(root: Path | None = None) -> tuple[str, ...]:
    resolved_root = _resolve_root(root)
    registry = _load_registry(resolved_root)
    prefixes = _extract_str_list(registry, "governed_prefixes", required=True)
    if not prefixes:
        raise ParseError("Registry 'governed_prefixes' must not be empty")
    return tuple(prefixes)


def _assert_within_root_no_symlink(root: Path, target: Path) -> Path:
    try:
        rel = target.relative_to(root)
    except ValueError:
        try:
            rel = target.resolve(strict=False).relative_to(root)
        except ValueError as exc:
            raise ParseError(f"Path escapes repository root: {target}") from exc
    cur = root
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ParseError(f"Symlink is forbidden in governed tree: {cur}")
    try:
        target.resolve(strict=False).relative_to(root)
    except ValueError as exc:
        raise ParseError(f"Resolved path escapes repository root: {target}") from exc
    return rel


def scan_markdown_tree(root: Path, prefixes: Sequence[str]) -> list[Path]:
    if root.is_symlink():
        raise ParseError(f"Repository root must not be a symlink: {root}")
    resolved_root = root.resolve()
    collected: dict[str, Path] = {}
    for raw_prefix in prefixes:
        norm_prefix = _validate_rel_prefix(raw_prefix, "prefix")
        base_target = resolved_root / norm_prefix
        _assert_within_root_no_symlink(resolved_root, base_target)
        if not base_target.exists():
            continue
        if base_target.is_file():
            if base_target.suffix.lower() == ".md":
                rel = _assert_within_root_no_symlink(resolved_root, base_target)
                key = rel.as_posix().casefold()
                if key in collected and collected[key] != base_target:
                    raise ParseError(f"Case-insensitive path collision: {collected[key]} vs {base_target}")
                collected[key] = base_target
            continue
        if not base_target.is_dir():
            raise ParseError(f"Unsupported non-file/non-dir path: {base_target}")
        stack: list[Path] = [base_target]
        while stack:
            current_dir = stack.pop()
            if current_dir.is_symlink():
                raise ParseError(f"Symlink directory is forbidden: {current_dir}")
            for entry in sorted(current_dir.iterdir(), key=lambda p: p.name):
                if entry.is_symlink():
                    raise ParseError(f"Symlink is forbidden in governed tree: {entry}")
                rel = _assert_within_root_no_symlink(resolved_root, entry)
                if entry.is_dir():
                    stack.append(entry)
                elif entry.is_file() and entry.suffix.lower() == ".md":
                    key = rel.as_posix().casefold()
                    if key in collected and collected[key] != entry:
                        raise ParseError(f"Case-insensitive path collision: {collected[key]} vs {entry}")
                    collected[key] = entry
    return sorted(collected.values(), key=lambda p: p.relative_to(resolved_root).as_posix())


def collect_governed(root: Path | None = None) -> tuple[list[Path], list[Path]]:
    resolved_root = _resolve_root(root)
    registry = _load_registry(resolved_root)
    gov_prefixes = _extract_str_list(registry, "governed_prefixes", required=True)
    if not gov_prefixes:
        raise ParseError("Registry 'governed_prefixes' must not be empty")
    exc_prefixes = _extract_str_list(registry, "excluded_prefixes", required=False)
    exc_explicit = _extract_str_list(registry, "excluded_files", required=False)
    governed_files = scan_markdown_tree(resolved_root, gov_prefixes)
    excluded_files = scan_markdown_tree(resolved_root, [*exc_prefixes, *exc_explicit])
    gov_keys = {p.relative_to(resolved_root).as_posix().casefold(): p for p in governed_files}
    exc_keys = {p.relative_to(resolved_root).as_posix().casefold(): p for p in excluded_files}
    overlap = sorted(set(gov_keys) & set(exc_keys))
    if overlap:
        raise ParseError("governed_files and excluded_files must be disjoint")
    return governed_files, excluded_files
