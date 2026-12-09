"""GOV-DOC-002 parser implementation."""

from __future__ import annotations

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
