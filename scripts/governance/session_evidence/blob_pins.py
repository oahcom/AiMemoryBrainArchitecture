"""Fail-closed verification of Git blob identities declared in manifests.

Parser-observed scalar spans are internal metadata. Their coordinates are
half-open Python-str character offsets into the original UTF-8 source text.
They are deliberately not part of the public BlobPin contract.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from typing import Callable, Optional

try:
    from ._blob_pins_core import (
        _COMMIT_RE,
        _EXPLICIT_BINDINGS,
        _SHA1_RE,
        _SHA256_RE,
        BlobPin,
        BlobPinDiagnostic,
        BlobPinError,
        BlobPinErrorReason,
        _LocatedInt,
        _LocatedStr,
        _PinRecord,
        _flow_quoted_end,
        _flow_skip_space,
        _is_sequence_line,
        _parse_block_scalar,
        _parse_flow_collection,
        _parse_flow_key,
        _parse_flow_mapping,
        _parse_flow_node,
        _parse_flow_sequence,
        _parse_mapping,
        _parse_node,
        _parse_plain_scalar,
        _parse_sequence,
        _parse_yaml_subset,
        _prepare_lines,
        _scalar,
        _split_mapping_pair,
        _strip_comment,
    )
except ImportError:
    _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    if _SCRIPT_DIR not in sys.path:
        sys.path.insert(0, _SCRIPT_DIR)
    from _blob_pins_core import (  # type: ignore[no-redef]
        _COMMIT_RE,
        _EXPLICIT_BINDINGS,
        _SHA1_RE,
        _SHA256_RE,
        BlobPin,
        BlobPinDiagnostic,
        BlobPinError,
        BlobPinErrorReason,
        _LocatedInt,
        _LocatedStr,
        _PinRecord,
        _flow_quoted_end,
        _flow_skip_space,
        _is_sequence_line,
        _parse_block_scalar,
        _parse_flow_collection,
        _parse_flow_key,
        _parse_flow_mapping,
        _parse_flow_node,
        _parse_flow_sequence,
        _parse_mapping,
        _parse_node,
        _parse_plain_scalar,
        _parse_sequence,
        _parse_yaml_subset,
        _prepare_lines,
        _scalar,
        _split_mapping_pair,
        _strip_comment,
    )

__all__ = [
    "BlobPin",
    "BlobPinDiagnostic",
    "BlobPinError",
    "BlobPinErrorReason",
    "_COMMIT_RE",
    "_EXPLICIT_BINDINGS",
    "_LocatedInt",
    "_LocatedStr",
    "_PinRecord",
    "_SHA1_RE",
    "_SHA256_RE",
    "_collect_pin_records",
    "_digest_binding",
    "_enumerate_pin_records",
    "_flow_quoted_end",
    "_flow_skip_space",
    "_git_blob_sha1",
    "_is_sequence_line",
    "_location",
    "_normalise_path",
    "_parse_block_scalar",
    "_parse_flow_collection",
    "_parse_flow_key",
    "_parse_flow_mapping",
    "_parse_flow_node",
    "_parse_flow_sequence",
    "_parse_mapping",
    "_parse_node",
    "_parse_plain_scalar",
    "_parse_sequence",
    "_parse_source_list_item",
    "_parse_yaml_subset",
    "_prepare_lines",
    "_scalar",
    "_source_list_digest_span",
    "_split_mapping_pair",
    "_strip_comment",
    "_valid_digest",
    "_validate_tree_entry",
    "enumerate_blob_pins",
    "enumerate_blob_pins_with_errors",
    "verify_blob_pins",
]


def _digest_binding(key: str):
    explicit = _EXPLICIT_BINDINGS.get(key)
    if explicit is not None:
        return explicit
    if key.endswith("_blob"):
        return key[:-5], "sha1"
    if key.endswith("_sha256"):
        return key[:-7] + "_file", "sha256"
    return None


def _valid_digest(value, algorithm):
    if not isinstance(value, str):
        return False
    if algorithm == "sha1":
        return _SHA1_RE.fullmatch(value) is not None
    if algorithm == "sha256":
        return _SHA256_RE.fullmatch(value) is not None
    return False


def _normalise_path(value, location):
    if not isinstance(value, str) or not value:
        raise BlobPinError(
            f"{location}: declared pin path must be a non-empty string"
        )
    if value != value.strip():
        raise BlobPinError(
            f"{location}: pin path contains surrounding whitespace"
        )
    if "\\" in value:
        raise BlobPinError(
            f"{location}: pin path must use POSIX separators"
        )
    if value.startswith("/") or value.endswith("/"):
        raise BlobPinError(
            f"{location}: pin path must be repository-relative"
        )
    components = value.split("/")
    if any(component in ("", ".", "..") for component in components):
        raise BlobPinError(
            f"{location}: non-canonical pin path {value!r}"
        )
    return value


def _location(parent, key):
    return f"$.{key}" if parent == "$" else f"{parent}.{key}"


def _source_list_digest_span(value):
    """Return the source span of only the SHA child token in path: SHA."""
    if not isinstance(value, _LocatedStr):
        return None, None
    if value.start is None or value.end is None:
        return None, None

    # The supported list scalar is deliberately restricted to a direct
    # literal representation. Escaped/decoded representations cannot be
    # mapped back to child-token offsets without a character map.
    token_start = value.start
    token_end = value.end
    raw = str(value)

    if token_end - token_start < len(raw):
        return None, None

    colon = raw.find(":")
    if colon < 0 or raw.count(":") != 1:
        return None, None

    digest_start = colon + 1
    while digest_start < len(raw) and raw[digest_start].isspace():
        digest_start += 1
    digest_end = len(raw.rstrip())

    if raw[digest_start:digest_end] != raw[digest_start:digest_end].strip():
        return None, None
    if not _SHA1_RE.fullmatch(raw[digest_start:digest_end]):
        return None, None

    # Quoted scalars include their outer quote in start/end. Require the
    # literal source representation to match the decoded value exactly.
    # This rejects escaped or doubled-quote source forms conservatively.
    return token_start + (1 if token_start < token_end else 0) + digest_start, (
        token_start + (1 if token_start < token_end else 0) + digest_end
    )


def _parse_source_list_item(value, location, source_commit):
    if not isinstance(value, str):
        raise BlobPinError(
            f"{location}: expected 'path: 40-hex-Git-blob-SHA'"
        )
    if not isinstance(source_commit, str) or not source_commit:
        raise BlobPinError(f"{location}: no sibling d_source_commit")
    if not _COMMIT_RE.fullmatch(source_commit):
        raise BlobPinError(f"{location}: invalid sibling d_source_commit")
    if value.count(":") != 1:
        raise BlobPinError(
            f"{location}: expected 'path: 40-hex-Git-blob-SHA'"
        )

    path_text, digest_text = value.split(":", 1)
    path_text = path_text.strip()
    digest_text = digest_text.strip()
    if not _SHA1_RE.fullmatch(digest_text):
        raise BlobPinError(
            f"{location}: expected 'path: 40-hex-Git-blob-SHA'"
        )

    path = _normalise_path(path_text, location)
    start, end = _source_list_digest_span(value)
    return _PinRecord(
        BlobPin(
            path=path,
            digest=digest_text.lower(),
            algorithm="sha1",
            location=location,
            source_commit=source_commit,
            line=getattr(value, "line", None),
        ),
        start,
        end,
    )


def _collect_pin_records(document):
    records = []
    errors = []

    sentinel_values = {
        "NOT_VERIFIED",
        "NOT_CAPTURED_IN_THIS_REGISTRATION_READ",
        "NOT_RECORDED",
        "NOT_AVAILABLE",
        "NOT_APPLICABLE",
    }

    def record_error(location, reason, exc):
        errors.append(
            BlobPinDiagnostic(location, reason, str(exc))
        )

    def visit(value, location="$", inherited_commit=None):
        if isinstance(value, list):
            for index, item in enumerate(value):
                item_location = f"{location}[{index}]"
                if location.endswith(".d_source_blobs"):
                    try:
                        records.append(
                            _parse_source_list_item(
                                item, item_location, inherited_commit
                            )
                        )
                    except BlobPinError as exc:
                        reason = (
                            BlobPinErrorReason.MISSING_SOURCE_COMMIT
                            if "no sibling d_source_commit" in str(exc)
                            else BlobPinErrorReason.INVALID_SOURCE_LIST_ITEM
                        )
                        record_error(item_location, reason, exc)
                else:
                    visit(item, item_location, inherited_commit)
            return

        if not isinstance(value, dict):
            return

        local_commit = value.get("d_source_commit", inherited_commit)

        for key in value:
            binding = _digest_binding(key)
            if binding is None:
                continue

            digest = value[key]

            # Explicit absence sentinels are not digest declarations.
            # This check must precede sibling-path lookup.
            if isinstance(digest, str) and digest in sentinel_values:
                continue

            path_key, algorithm = binding
            key_location = _location(location, key)
            path_location = _location(location, path_key)

            # A non-scalar value is ordinary structured metadata unless
            # its corresponding sibling path explicitly establishes that
            # the author intended a path/digest binding.
            if not isinstance(digest, str):
                if path_key not in value:
                    continue

                exc = BlobPinError(
                    f"{key_location}: invalid digest type; "
                    "expected a scalar string"
                )
                record_error(
                    key_location,
                    BlobPinErrorReason.INVALID_DIGEST,
                    exc,
                )
                continue

            try:
                if path_key not in value:
                    raise BlobPinError(
                        f"{key_location}: no sibling path {path_key!r}"
                    )

                path = _normalise_path(value[path_key], path_location)

                if not _valid_digest(digest, algorithm):
                    expected = (
                        "40 hexadecimal Git blob SHA-1 characters"
                        if algorithm == "sha1"
                        else "64 hexadecimal SHA-256 characters"
                    )
                    raise BlobPinError(
                        f"{key_location}: invalid digest; expected {expected}"
                    )

                records.append(
                    _PinRecord(
                        BlobPin(
                            path=path,
                            digest=digest.lower(),
                            algorithm=algorithm,
                            location=key_location,
                            source_commit=local_commit,
                            line=getattr(digest, "line", None),
                        ),
                        getattr(digest, "start", None),
                        getattr(digest, "end", None),
                    )
                )

            except BlobPinError as exc:
                message = str(exc)

                if "no sibling path" in message:
                    reason = BlobPinErrorReason.MISSING_SIBLING_PATH
                elif "invalid digest" in message:
                    reason = BlobPinErrorReason.INVALID_DIGEST
                else:
                    reason = BlobPinErrorReason.INVALID_PATH

                record_error(key_location, reason, exc)

        for key, child in value.items():
            if key == "d_source_commit":
                continue

            child_location = _location(location, key)
            child_commit = (
                local_commit if key == "d_source_blobs" else None
            )
            visit(child, child_location, child_commit)

    visit(document)
    return records, errors


def _enumerate_pin_records(source):
    try:
        document = _parse_yaml_subset(source)
    except BlobPinError as exc:
        return [], [
            BlobPinDiagnostic(
                "$", BlobPinErrorReason.YAML_PARSE, str(exc)
            )
        ]
    return _collect_pin_records(document)


def enumerate_blob_pins(source: str) -> list[BlobPin]:
    """Legacy fail-fast pin enumeration."""
    document = _parse_yaml_subset(source)
    records, errors = _collect_pin_records(document)
    if errors:
        raise BlobPinError(errors[0].message)
    return [record.pin for record in records]


def enumerate_blob_pins_with_errors(
    source: str,
) -> tuple[list[BlobPin], list[BlobPinDiagnostic]]:
    """Return every complete pin and all independently detectable errors."""
    records, errors = _enumerate_pin_records(source)
    return [record.pin for record in records], errors


def _validate_tree_entry(path, tree_index, location):
    item = tree_index.get(path)
    if item is None:
        raise BlobPinError(
            f"{location}: path '{path}' is missing from the required commit tree"
        )
    if not isinstance(item, dict):
        raise BlobPinError(
            f"{location}: path '{path}' has an invalid tree entry"
        )
    if item.get("type") != "blob":
        raise BlobPinError(f"{location}: path '{path}' is not a blob")
    if item.get("mode") not in ("100644", "100755"):
        raise BlobPinError(
            f"{location}: path '{path}' is not a regular file"
        )
    if not isinstance(item.get("size"), int) or item["size"] <= 0:
        raise BlobPinError(
            f"{location}: path '{path}' has an invalid or empty blob size"
        )
    tree_sha = item.get("sha")
    if not isinstance(tree_sha, str) or not _SHA1_RE.fullmatch(tree_sha):
        raise BlobPinError(
            f"{location}: path '{path}' has an invalid tree blob SHA"
        )
    return item


def _git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(
        b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw
    ).hexdigest()


def verify_blob_pins(
    source: str,
    tree_index: dict,
    read_blob: Callable[[str, str], bytes],
    source_tree_resolver: Optional[Callable[[str], dict]] = None,
) -> list[BlobPin]:
    """Verify declared pins against original committed blob bytes."""
    pins = enumerate_blob_pins(source)
    source_tree_cache = {}
    byte_cache = {}
    verified = []

    for pin in pins:
        selected_tree = tree_index
        if pin.source_commit is not None:
            commit = pin.source_commit.lower()
            if not _COMMIT_RE.fullmatch(commit):
                raise BlobPinError(
                    f"{pin.location}: invalid historical source commit"
                )
            if source_tree_resolver is None:
                raise BlobPinError(
                    f"{pin.location}: historical source commit "
                    f"{commit} cannot be resolved"
                )
            if commit not in source_tree_cache:
                resolved_tree = source_tree_resolver(commit)
                if not isinstance(resolved_tree, dict):
                    raise BlobPinError(
                        f"{pin.location}: historical source tree "
                        f"{commit} is invalid"
                    )
                source_tree_cache[commit] = resolved_tree
            selected_tree = source_tree_cache[commit]

        entry = _validate_tree_entry(
            pin.path, selected_tree, pin.location
        )
        tree_sha = entry["sha"].lower()
        cache_key = (tree_sha, pin.path)
        if cache_key not in byte_cache:
            raw = read_blob(tree_sha, pin.path)
            if not isinstance(raw, bytes):
                raise BlobPinError(
                    f"{pin.location}: blob reader did not return bytes"
                )
            byte_cache[cache_key] = raw

        raw = byte_cache[cache_key]
        actual_git_sha = _git_blob_sha1(raw)
        if pin.algorithm == "sha1" and pin.digest != tree_sha:
            raise BlobPinError(
                f"{pin.location}: expected {pin.digest}, actual {tree_sha}"
            )
        if actual_git_sha != tree_sha:
            raise BlobPinError(
                f"{pin.location}: committed-byte Git SHA mismatch; "
                f"expected {tree_sha}, actual {actual_git_sha}"
            )
        if pin.algorithm == "sha256":
            actual_sha256 = hashlib.sha256(raw).hexdigest()
            if pin.digest != actual_sha256:
                raise BlobPinError(
                    f"{pin.location}: SHA-256 mismatch; "
                    f"expected {pin.digest}, actual {actual_sha256}"
                )
        verified.append(pin)

    return verified
