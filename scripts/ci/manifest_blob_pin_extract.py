"""Manifest pin extraction helpers."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path, PurePosixPath
from typing import Any

from manifest_blob_pin_types import (
    ABSENT_DECLARATION_SENTINELS,
    BLOB_SHA256_KEY,
    HEX64,
    HISTORICAL_PROMPT_ALGORITHMS,
    MANIFEST_ROOT,
    Git,
    Incomplete,
    Pin,
    PinCollection,
    PolicyFinding,
)

def as_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def absent_declaration(value: Any) -> bool:
    """True when a declaration names the manifest's "not available" sentinel."""
    return isinstance(value, str) and value.strip().upper() in (
        ABSENT_DECLARATION_SENTINELS
    )


def pointer_token(key: Any) -> str:
    return str(key).replace("~", "~0").replace("/", "~1")


def walk_declarations(
    node: Any,
    pointer: str = "",
    *,
    manifest_path: str,
    git: Git,
    commit: str,
):
    """Yield blob_sha256 declarations, excluding only valid absent-prompt sentinels."""
    stack = [(pointer, node)]
    while stack:
        ptr, current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                child = f"{ptr}/{pointer_token(key)}"
                if isinstance(key, str) and BLOB_SHA256_KEY.match(key):
                    if not (
                        key == "executed_prompt_sha256"
                        and is_absent_prompt_snapshot_sentinel(
                            manifest_path, current, git, commit
                        )
                    ):
                        yield child, key, value, current
                stack.append((child, value))
        elif isinstance(current, list):
            for index, value in enumerate(current):
                stack.append((f"{ptr}/{index}", value))


def bind_blob_sha256_path(container: dict, field: str) -> tuple[str | None, str | None]:
    """Find the path bound to a blob_sha256 declaration in its own mapping only."""
    match = BLOB_SHA256_KEY.match(field)
    if not match:
        return None, None

    base = match.group("base").rstrip("_")
    names = [f"{base}_path", f"{base}_file"] if base else []

    for name in names + ["path", "file"]:
        value = container.get(name)
        if nonempty(value):
            return name, value.strip()

    # A bare base key ("root" for "root_blob_sha256") counts only when its
    # value reads as a path, so a description string cannot be mistaken for one.
    value = container.get(base) if base else None
    if nonempty(value) and (
        "/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value)
    ):
        return base, value.strip()

    return None, None


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def is_absent_prompt_snapshot_sentinel(
    manifest_path: str,
    container: Any,
    git: Git,
    commit: str,
) -> bool:
    """Recognize only the exact historical AID-2026-261 absent-prompt sentinel."""
    if not (
        manifest_path
        == "14-ai-development/work-items/AID-2026-261/manifest.yaml"
        and isinstance(container, dict)
        and container.get("executed_prompt_snapshot_file")
        == "14-ai-development/work-items/AID-2026-261/prompt-v1.md"
        and container.get("executed_prompt_sha256") == "0" * 64
        and type(container.get("executed_prompt_bytes")) is int
        and container.get("executed_prompt_bytes") == 0
    ):
        return False

    snapshot_path = container["executed_prompt_snapshot_file"]

    # The exception represents an absent path, not an empty real file.
    return not git.has_path(commit, snapshot_path)


def validate_current_prompt_pair(
    container: Any,
    scope: str,
    digest_key: str = "prompt_sha256",
    bytes_key: str = "prompt_bytes",
    allow_digest_only: bool = False,
) -> None:
    """Reject one-sided, mixed, or empty current prompt declarations.

    A digest without a byte count is only legal where the historical
    top-level shape allows it, and then it must be a verifiable digest: an
    unverified digest-only declaration pins nothing and would silently pass.
    """
    if not isinstance(container, dict):
        return

    has_digest = digest_key in container
    has_bytes = bytes_key in container
    if not has_digest and not has_bytes:
        return

    def unverified(value: Any) -> bool:
        return isinstance(value, str) and value.strip().upper() == "NOT_VERIFIED"

    def empty(value: Any) -> bool:
        return value is None or (isinstance(value, str) and not value.strip())

    digest = container.get(digest_key)
    if has_bytes and not has_digest:
        raise Incomplete(f"{scope} declares {bytes_key} without {digest_key}")

    if has_digest and not has_bytes:
        if not allow_digest_only:
            raise Incomplete(
                f"{scope} declares {digest_key} without {bytes_key}"
            )
        if unverified(digest):
            raise Incomplete(
                f"{scope} declares an unverified digest-only {digest_key}: "
                "a digest-only declaration must be a verifiable SHA-256"
            )
        if empty(digest):
            raise Incomplete(f"{scope} declares an empty {digest_key}")
        return

    byte_count = container.get(bytes_key)
    if empty(digest) or empty(byte_count):
        raise Incomplete(
            f"{scope} declares an empty prompt pair ({digest_key}/{bytes_key})"
        )
    if unverified(digest) != unverified(byte_count):
        raise Incomplete(
            f"{scope} has a mixed verified/NOT_VERIFIED prompt pair "
            f"({digest_key}/{bytes_key})"
        )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
    reference_mode_issues: list[PolicyFinding] | None = None,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    *,
    git: Git,
) -> PinCollection:
    """Extract supported pins and apply the Owner Option C reference semantics.

    Policy findings are recorded once per related_evidence entry.
    Excluded and invalid pins remain in the returned collection.
    """
    pins: list[Pin] = []
    findings = (
        reference_mode_issues
        if reference_mode_issues is not None
        else []
    )

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
        reference_mode: str = "current",
        excluded: bool = False,
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        if declared == "NOT_VERIFIED":
            return

        normalized_path = path.strip() if isinstance(path, str) else ""

        if algorithm in {"sha256", "prompt-history-sha256"}:
            if not isinstance(declared, str):
                raise Incomplete(
                    f"invalid SHA-256 declaration for {field}: "
                    f"expected string, got {type(declared).__name__}"
                )
            declared_text = declared.strip()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            if isinstance(declared, bool):
                declared_text = repr(declared)
            elif isinstance(declared, int):
                declared_text = str(declared)
            elif isinstance(declared, str):
                # Preserve the literal declaration. The consumer accepts
                # only canonical ASCII decimal digits, so a quoted
                # "18377" is a byte count while "18_377" is not.
                declared_text = declared.strip()
            else:
                declared_text = repr(declared)
        else:
            declared_text = (
                declared.strip()
                if isinstance(declared, str)
                else repr(declared)
            )

        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str)
                    and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
                reference_mode=reference_mode,
                # A pin whose digest and path are both the absence sentinel
                # describes a record that never had a snapshot. It is counted
                # as excluded, never as measured, and never as INCOMPLETE.
                excluded=excluded
                or (
                    absent_declaration(declared_text)
                    and (
                        not normalized_path
                        or absent_declaration(normalized_path)
                    )
                ),
            )
        )

    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(
                f"index.{path_key}",
                document.get(path_key),
                document.get(digest_key),
            )

    for index, item in enumerate(
        document.get("gate_a_reconstruction", []) or []
    ):
        if not isinstance(item, dict) or (
            "reconstructed_root_blob" not in item
        ):
            continue

        source = item.get("source_commit") or item.get("commit")

        if not source and nonempty(item.get("note")):
            match = re.search(
                r"\bcommit\s+([0-9a-f]{40})\b",
                item["note"],
            )
            source = match.group(1) if match else None

        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    source_evidence = as_mapping(
        document.get("baseline_and_source_evidence")
    )
    authored_indexes = source_evidence.get(
        "authored_indexes",
        document.get("authored_indexes", []),
    )

    for index, item in enumerate(authored_indexes or []):
        if not isinstance(item, dict):
            continue

        for path_key, digest_key in (
            ("root", "root_blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"authored_indexes[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                    reference_mode="historical",
                )

    for index, item in enumerate(
        document.get("related_evidence", []) or []
    ):
        if not isinstance(item, dict):
            continue

        digest_keys = (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        )

        declared_pairs = [
            (path_key, digest_key)
            for path_key, digest_key in digest_keys
            if digest_key in item
        ]

        if not declared_pairs:
            continue

        mode_present = "reference_mode" in item
        mode_value = item.get("reference_mode")

        if not mode_present:
            if allow_missing_reference_mode:
                reference_mode = "current"
            else:
                findings.append(
                    PolicyFinding(
                        manifest=manifest_path,
                        field=f"related_evidence[{index}].reference_mode",
                        reason="missing reference_mode",
                    )
                )
                reference_mode = "invalid"

        elif mode_value not in ("historical", "current"):
            findings.append(
                PolicyFinding(
                    manifest=manifest_path,
                    field=f"related_evidence[{index}].reference_mode",
                    reason=f"invalid reference_mode {mode_value!r}",
                )
            )
            reference_mode = "invalid"

        else:
            reference_mode = mode_value

        for path_key, digest_key in declared_pairs:
            add(
                f"related_evidence[{index}].{path_key}",
                item.get(path_key),
                item.get(digest_key),
                reference_mode=reference_mode,
            )

    if "evidence_blob" in document:
        add(
            "evidence_file",
            document.get("evidence_file"),
            document.get("evidence_blob"),
        )

    if "d_source_blobs" in document:
        source = document.get("d_source_commit")
        entries = document.get("d_source_blobs")

        if isinstance(entries, list):
            for index, entry in enumerate(entries):
                if not isinstance(entry, str) or ":" not in entry:
                    add(
                        f"d_source_blobs[{index}]",
                        "",
                        repr(entry),
                        source,
                    )
                    continue

                name, digest = entry.rsplit(":", 1)

                add(
                    f"d_source_blobs[{index}]",
                    name.strip(),
                    digest.strip(),
                    source,
                )

    def prompt_file(document: dict) -> str:
        explicit = document.get("prompt_file")
        if "prompt_file" in document:
            if not isinstance(explicit, str) or not explicit.strip():
                raise Incomplete(
                    f"invalid prompt_file in {manifest_path}: "
                    "expected a non-empty string"
                )
            return explicit.strip()

        version = document.get("prompt_version")
        if not isinstance(version, str):
            raise Incomplete(
                f"cannot resolve current prompt path in {manifest_path}: "
                "prompt_file and prompt_version are both absent"
            )

        version = version.strip().lower()
        filenames = {
            "v1": "prompt-v1.md",
            "v2": "prompt-v2.md",
        }
        filename = filenames.get(version)
        if filename is None:
            raise Incomplete(
                f"unsupported prompt_version {version!r} "
                f"in {manifest_path}"
            )

        return str(PurePosixPath(manifest_path).parent / filename)

    def add_historical_prompt_pair(
        container: dict,
        scope: str,
        digest_key: str,
        bytes_key: str,
    ) -> None:
        """Check one historical digest/byte pair against the sibling v1 snapshot."""
        has_digest = digest_key in container
        has_bytes = bytes_key in container
        if not has_digest and not has_bytes:
            return

        if has_digest != has_bytes:
            raise Incomplete(
                f"historical prompt declaration must contain both "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )

        digest = container[digest_key]
        byte_count = container[bytes_key]
        digest_unverified = (
            isinstance(digest, str)
            and digest.strip().upper() == "NOT_VERIFIED"
        )
        bytes_unverified = (
            isinstance(byte_count, str)
            and byte_count.strip().upper() == "NOT_VERIFIED"
        )

        if digest_unverified and bytes_unverified:
            return
        if digest_unverified != bytes_unverified:
            raise Incomplete(
                f"historical prompt declaration has mixed verified state: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if digest is None or byte_count is None:
            raise Incomplete(
                f"historical prompt declaration has an empty pair: "
                f"{scope}.{digest_key} and {scope}.{bytes_key}"
            )
        if isinstance(digest, str) and not digest.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty digest: "
                f"{scope}.{digest_key}"
            )
        if isinstance(byte_count, str) and not byte_count.strip():
            raise Incomplete(
                f"historical prompt declaration has an empty byte count: "
                f"{scope}.{bytes_key}"
            )

        v1_path = str(
            PurePosixPath(prompt_file(container)).parent / "prompt-v1.md"
        )
        add(
            f"{scope}.{digest_key}",
            v1_path,
            digest,
            algorithm="prompt-history-sha256",
        )
        add(
            f"{scope}.{bytes_key}",
            v1_path,
            byte_count,
            algorithm="prompt-history-bytes",
        )

    if not allow_legacy_prompt_pairs:
        validate_current_prompt_pair(
            document,
            f"{manifest_path}: top-level current prompt",
            allow_digest_only=True,
        )

    # Legacy top-level current prompt declaration. This is intentionally
    # distinct from the nested `prompt` mapping used by the ledger model.
    if "prompt_sha256" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in document:
        add(
            "prompt.top_level.prompt_file",
            prompt_file(document),
            document.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            document,
            "prompt.top_level",
            digest_key,
            bytes_key,
        )

    prompt = as_mapping(document.get("prompt"))
    if not allow_legacy_prompt_pairs:
        validate_current_prompt_pair(
            prompt,
            f"{manifest_path}: nested current prompt",
            allow_digest_only=False,
        )
    if "prompt_sha256" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_sha256"),
            algorithm="sha256",
        )

    if "prompt_bytes" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_bytes"),
            algorithm="bytes",
        )

    for digest_key, bytes_key in (
        ("prompt_sha256_v1", "prompt_bytes_v1"),
        (
            "prompt_original_payload_sha256",
            "prompt_original_payload_bytes",
        ),
    ):
        add_historical_prompt_pair(
            prompt,
            "prompt",
            digest_key,
            bytes_key,
        )

    # Top-level executed-prompt snapshot declarations.
    # These are retained as excluded pins rather than treated as active
    # manifest blob pins.
    if not is_absent_prompt_snapshot_sentinel(
        manifest_path, document, git, default_commit
    ):
        if "executed_prompt_sha256" in document:
            add(
                "executed_prompt_snapshot_file",
                document.get("executed_prompt_snapshot_file"),
                document.get("executed_prompt_sha256"),
                algorithm="sha256",
                reference_mode="current",
            )

        if "executed_prompt_bytes" in document:
            add(
                "executed_prompt_snapshot_file",
                document.get("executed_prompt_snapshot_file"),
                document.get("executed_prompt_bytes"),
                algorithm="bytes",
                reference_mode="current",
            )

    for index, item in enumerate(
        document.get("session_evidence", []) or []
    ):
        if not isinstance(item, dict):
            continue

        field = (
            f"session_evidence[{index}]."
            "executed_prompt_snapshot_file"
        )
        path_key = "executed_prompt_snapshot_file"
        if is_absent_prompt_snapshot_sentinel(
            manifest_path, item, git, default_commit
        ):
            continue
        if not allow_legacy_prompt_pairs:
            validate_current_prompt_pair(
                item,
                f"{manifest_path}: session_evidence[{index}] "
                "executed_prompt_snapshot",
                digest_key="executed_prompt_sha256",
                bytes_key="executed_prompt_bytes",
                allow_digest_only=False,
            )
        if "executed_prompt_sha256" in item:
            add(
                field,
                item.get(path_key),
                item.get("executed_prompt_sha256"),
                algorithm="sha256",
                reference_mode="current",
            )

        if "executed_prompt_bytes" in item:
            add(
                field,
                item.get(path_key),
                item.get("executed_prompt_bytes"),
                algorithm="bytes",
                reference_mode="current",
            )

    return PinCollection(
        pins=pins,
        policy_findings=findings,
    )
