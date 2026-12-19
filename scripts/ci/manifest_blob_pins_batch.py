"""Batched git cat-file --batch helpers for manifest blob pin verification."""

from __future__ import annotations

import subprocess
from typing import Any, Callable, Iterator

import yaml
_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(text: str):
    return yaml.load(text, Loader=_YAML_LOADER)


def fetch_manifest_blobs_for_revisions(
    git: Any,
    parent: str,
    commit: str,
    paths: list[str],
    *,
    hex40_re: Any,
    incomplete_cls: type[Exception],
    subprocess_mod: Any = subprocess,
) -> dict[tuple[str, str], bytes | None]:
    """Fetch all parent:path and commit:path blobs in a single cat-file --batch call."""
    if not paths:
        return {}
    resolved_parent = git.resolve_commit(parent, "history parent commit")
    resolved_commit = git.resolve_commit(commit, "history commit")
    specs: list[tuple[str, str, str]] = []
    for path in paths:
        specs.append((parent, path, f"{resolved_parent}:{path}"))
        specs.append((commit, path, f"{resolved_commit}:{path}"))

    payload = "".join(f"{spec}\n" for _, _, spec in specs).encode("utf-8")
    try:
        result = subprocess_mod.run(
            ["git", "cat-file", "--batch"],
            cwd=git.root,
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
    except OSError as exc:
        raise incomplete_cls(f"cannot execute git cat-file --batch: {exc}") from exc

    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise incomplete_cls(
            detail or f"git cat-file --batch failed ({result.returncode})"
        )

    out = result.stdout
    pos = 0
    total = len(out)
    blobs: dict[tuple[str, str], bytes | None] = {}

    for rev, path, spec in specs:
        nl = out.find(b"\n", pos)
        if nl == -1:
            raise incomplete_cls(
                f"malformed git cat-file --batch output: missing header for {spec}"
            )
        header_bytes = out[pos:nl]
        pos = nl + 1
        try:
            header = header_bytes.decode("utf-8", "strict")
        except UnicodeError as exc:
            raise incomplete_cls(
                f"malformed git cat-file --batch header for {spec}: {exc}"
            ) from exc

        if header == f"{spec} missing":
            if git.has_path(rev, path):
                raise incomplete_cls(
                    f"manifest path exists in tree but blob is missing for {spec}"
                )
            blobs[(rev, path)] = None
            continue

        parts = header.split()
        if len(parts) != 3:
            raise incomplete_cls(
                f"malformed git cat-file --batch header for {spec}: {header!r}"
            )
        sha, obj_type, size_text = parts
        if not hex40_re.fullmatch(sha) or not size_text.isdigit():
            raise incomplete_cls(
                f"malformed git cat-file --batch metadata for {spec}: {header!r}"
            )
        if obj_type != "blob":
            raise incomplete_cls(
                f"unexpected Git object type {obj_type!r} for {spec}"
            )
        size = int(size_text)
        end = pos + size
        if end + 1 > total or out[end : end + 1] != b"\n":
            raise incomplete_cls(
                f"truncated git cat-file --batch payload for {spec}"
            )
        blobs[(rev, path)] = out[pos:end]
        pos = end + 1

    if pos != total:
        raise incomplete_cls(
            f"unexpected trailing bytes ({total - pos}) in git cat-file --batch output"
        )
    return blobs


def parse_manifest_bytes_to_pin_map(
    git: Any,
    commit: str,
    manifest_path: str,
    raw: bytes,
    *,
    incomplete_cls: type[Exception],
    extract_manifest_pins_fn: Callable[..., list[Any]],
) -> dict[tuple[str, str, str, str, str], Any]:
    try:
        document = _load_yaml(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise incomplete_cls(
            f"cannot parse manifest {manifest_path} at {commit}: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise incomplete_cls(
            f"manifest {manifest_path} at {commit} is not a YAML mapping"
        )

    pins = extract_manifest_pins_fn(
        manifest_path,
        document,
        commit,
        allow_legacy_prompt_pairs=True,
        git=git,
    )
    result: dict[tuple[str, str, str, str, str], Any] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise incomplete_cls(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::"
                f"{pin.reference_mode}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def iter_changed_manifest_pin_maps(
    git: Any,
    parent: str,
    commit: str,
    *,
    incomplete_cls: type[Exception],
    pin_map_from_bytes_fn: Callable[..., dict[tuple[str, str, str, str, str], Any]],
) -> Iterator[tuple[str, dict[tuple[str, str, str, str, str], Any], dict[tuple[str, str, str, str, str], Any]]]:
    changed_paths = git.changed_manifest_paths(parent, commit)
    blobs = git.manifest_blobs_for_revisions(parent, commit, changed_paths)
    for manifest_path in changed_paths:
        before_raw = blobs.get((parent, manifest_path))
        after_raw = blobs.get((commit, manifest_path))
        if after_raw is None:
            raise incomplete_cls(
                f"missing manifest blob for {manifest_path} at {commit}"
            )
        if before_raw is None:
            if git.has_path(parent, manifest_path):
                raise incomplete_cls(
                    f"missing parent manifest blob for {manifest_path} at {parent}"
                )
            continue
        before = pin_map_from_bytes_fn(git, parent, manifest_path, before_raw)
        after = pin_map_from_bytes_fn(git, commit, manifest_path, after_raw)
        yield manifest_path, before, after
