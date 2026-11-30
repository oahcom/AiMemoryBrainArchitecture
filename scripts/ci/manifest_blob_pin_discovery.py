"""Shape-based discovery of blob-pin candidates in YAML manifests."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator


HEX40 = re.compile(r"[0-9a-f]{40}", re.I)
HEX64 = re.compile(r"[0-9a-f]{64}", re.I)

SENTINELS = frozenset({
    "NOT_VERIFIED",
    "NOT_RECORDED",
    "PENDING",
    "NOT_APPLICABLE",
})

CATEGORIES = (
    "mapping_hex",
    "list_scalar_hex",
    "sentinel",
)

_PATH_ESCAPES = {
    "\\": "\\\\",
    ".": "\\.",
    "[": "\\[",
    "]": "\\]",
}


@dataclass(frozen=True)
class Candidate:
    manifest: str
    field: str
    value: str
    kind: str
    category: str


def structural_path(parts: tuple[str | int, ...]) -> str:
    """Encode mapping keys and list indexes without structural collisions."""
    result = ""
    for part in parts:
        if isinstance(part, int):
            if part < 0:
                raise ValueError(
                    f"negative structural list index: {part}"
                )
            result += f"[{part}]"
            continue

        if not isinstance(part, str):
            raise TypeError(
                "unsupported structural mapping key type: "
                f"{type(part).__name__}"
            )

        escaped = "".join(
            _PATH_ESCAPES.get(char, char)
            for char in part
        )
        if result:
            result += "."
        result += escaped

    return result


def iter_scalars(
    node: object,
    parts: tuple[str | int, ...] = (),
) -> Iterator[tuple[tuple[str | int, ...], str]]:
    """Recursively yield scalar leaves with their structural paths."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield from iter_scalars(value, parts + (str(key),))
    elif isinstance(node, (list, tuple)):
        for index, value in enumerate(node):
            yield from iter_scalars(value, parts + (index,))
    else:
        yield parts, str(node)


def iter_document_scalars(
    text: str,
) -> Iterator[tuple[tuple[str | int, ...], str, str]]:
    """Yield YAML scalar occurrences using compose nodes, preserving text."""
    import yaml
    from yaml.nodes import MappingNode, SequenceNode, ScalarNode

    root = yaml.compose(text)
    if root is None:
        return

    def walk(node, parts):
        if isinstance(node, MappingNode):
            for key_node, value_node in node.value:
                if isinstance(key_node, ScalarNode):
                    key = key_node.value
                else:
                    key = str(key_node.value)
                yield from walk(value_node, parts + (key,))
        elif isinstance(node, SequenceNode):
            for index, child in enumerate(node.value):
                yield from walk(child, parts + (index,))
        elif isinstance(node, ScalarNode):
            yield parts, node.value, node.tag

    yield from walk(root, ())


def _hex_kind(value: str) -> str | None:
    if HEX40.fullmatch(value):
        return "hex40"
    if HEX64.fullmatch(value):
        return "hex64"
    return None


def _category(parts: tuple[str | int, ...]) -> str:
    if parts and isinstance(parts[-1], int):
        return "list_scalar_hex"
    return "mapping_hex"


def discover_candidates(
    document: object,
    manifest_path: str,
    base_document: object | None = None,
    raw_text: str | None = None,
) -> list[Candidate]:
    """Discover every qualifying scalar occurrence without value deduplication."""
    if raw_text is not None:
        current = (
            (parts, value)
            for parts, value, _tag in iter_document_scalars(raw_text)
        )
    else:
        current = iter_scalars(document)

    base_hex: dict[tuple[str | int, ...], str] = {}
    if base_document is not None:
        for parts, value in iter_scalars(base_document):
            kind = _hex_kind(value)
            if kind is not None:
                base_hex[parts] = kind

    candidates = []

    for parts, value in current:
        field = structural_path(parts)
        kind = _hex_kind(value)

        if kind is not None:
            candidates.append(Candidate(
                manifest=manifest_path,
                field=field,
                value=value,
                kind=kind,
                category=_category(parts),
            ))
        elif value in SENTINELS and parts in base_hex:
            candidates.append(Candidate(
                manifest=manifest_path,
                field=field,
                value=value,
                kind="sentinel",
                category="sentinel",
            ))

    return candidates


def count_categories(candidates: list[Candidate]) -> dict[str, int]:
    """Count discovered occurrences by category, including zero counts."""
    counts = {category: 0 for category in CATEGORIES}
    for candidate in candidates:
        if candidate.category in counts:
            counts[candidate.category] += 1
    return counts
