"""GOV-DOC-002 metadata implementation."""

from __future__ import annotations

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


def _kind_ok(value, kind: str) -> bool:
    if kind == "string":
        # bool is not a string here: YAML `true` parses to bool, and accepting
        # it as a string is how `evidence_reference: [true]` slipped through.
        return isinstance(value, str)
    if kind == "nullable-string":
        return value is None or isinstance(value, str)
    if kind == "mapping":
        return isinstance(value, dict)
    if kind == "nullable-mapping":
        return value is None or isinstance(value, dict)
    if kind == "sequence":
        return isinstance(value, list)
    if kind == "boolean":
        return isinstance(value, bool)
    raise AssertionError(f"unreachable kind {kind!r}")
