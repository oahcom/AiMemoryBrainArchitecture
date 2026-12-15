#!/usr/bin/env python3
"""Helper module split from check_repository_hygiene.py."""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from traceability_helpers import (
    check_work_item_index_membership, manifest_identity_is_valid,
)


def _hygiene_mod():
    for name in ("check_repository_hygiene", "ci.check_repository_hygiene", "__main__"):
        mod = sys.modules.get(name)
        if mod is not None and hasattr(mod, "run_git"):
            return mod
    import ci.check_repository_hygiene as mod
    return mod


def run_git(args, *, cwd=None):
    return _hygiene_mod().run_git(args, cwd=cwd)


def error(message):
    return _hygiene_mod().error(message)


def tree_paths(root, commit):
    return _hygiene_mod().tree_paths(root, commit)


def resolve_commit(root, sha, label):
    return _hygiene_mod().resolve_commit(root, sha, label)

WORK_ITEMS_DIR = "14-ai-development/work-items"
WORK_ITEMS_INDEX = "14-ai-development/work-items/INDEX.md"
MANIFEST_SCHEMA_REGISTRY = (
    "14-ai-development/work-items/manifest-schema-registry.yaml"
)
SCHEMA_REGISTRY_VERSION = "1"
SCHEMA_REGISTRY_DISPOSITION = "EXCLUDED_FROM_MANIFEST_CONSISTENCY_GATE"
SCHEMA_REGISTRY_FIELDS = frozenset(
    {"path", "record_type", "disposition", "rationale"}
)
LOCAL_LINK_RE = re.compile(r"\]\(([^)#?\s]+)")
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)

def work_item_directories(head_paths):
    """Names of the directories directly under work-items/, from the tree."""
    names = set()
    for path in head_paths:
        if not path.startswith(WORK_ITEMS_DIR + "/"):
            continue
        name, sep, _ = path[len(WORK_ITEMS_DIR) + 1:].partition("/")
        if sep and name:
            names.add(name)
    return names

def index_entry_directories(text):
    """First path segment of every repository-relative link in a table row.

    Only a table row registers: a line whose first non-space character is `|`,
    after HTML comment spans are removed and outside a fenced code block. A
    link in prose, in an `<!-- -->` comment or in a fence is not a registry
    entry and registers nothing. Before this rule any link anywhere in the
    file counted, so a row commented out kept the check green while the row
    was gone from the table (#944).

    What this deliberately does NOT verify: that the row is in the work-item
    registry table, or that any cell in it says something true. A row in the
    file's other, unrelated table counts the same, and cell contents are not
    read at all. Two ceilings are accepted rather than handled: an `<!--` with
    no `-->` removes nothing, so the text after it is still read, and an
    unbalanced fence inverts the in-fence test for the rest of the file.
    """
    names = set()
    in_fence = False
    # A comment span is removed before lines are read, so a commented-out row
    # is not a row. Newlines inside the span are kept, so removing a comment
    # cannot splice the lines on either side into one.
    uncommented = COMMENT_RE.sub(
        lambda match: "\n" * match.group(0).count("\n"), text
    )
    for line in uncommented.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or not line.lstrip().startswith("|"):
            continue
        for target in LOCAL_LINK_RE.findall(line):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            name, sep, _ = target.partition("/")
            if sep and name not in {".", ".."}:
                names.add(name)
    return names


def _manifest_identity_is_valid(text, aid):
    """Compatibility facade for the shared minimum registration predicate."""
    return manifest_identity_is_valid(text, aid)


def check_index_membership(root, commit, head_paths):
    """Thin CLI adapter for the shared Work Item membership policy."""
    return check_work_item_index_membership(
        root, commit, head_paths, run_git, _hygiene_mod().CHECK_VERSION,
        WORK_ITEMS_DIR, WORK_ITEMS_INDEX, index_entry_directories,
    )

def _mapping_scalar(lines, key, indent):
    """Return a scalar only when key is a direct child at the exact indent."""
    pattern = re.compile(
        rf"^{{0}}{re.escape(key)}\s*:\s*(.*?)\s*$".format(" " * indent)
    )

    for line in lines:
        match = pattern.match(line)
        if match:
            return _strip_yaml_scalar(match.group(1))

    return None


def _strip_yaml_scalar(value):
    """Strip a simple YAML comment and matching scalar quotes."""
    value = value.strip()

    if not value:
        return None

    if value.startswith("'") and value.endswith("'") and len(value) >= 2:
        return value[1:-1]

    if value.startswith('"') and value.endswith('"') and len(value) >= 2:
        return value[1:-1]

    # Comments are only recognized when preceded by whitespace.
    value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
    return value or None


def _implementation_mapping(lines):
    """Return direct scalar children of the top-level implementation mapping."""
    implementation_indent = 0
    implementation_line = None

    for index, line in enumerate(lines):
        if re.match(r"^implementation\s*:\s*(?:#.*)?$", line):
            implementation_line = index
            break

    if implementation_line is None:
        return None

    block = []
    for line in lines[implementation_line + 1:]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        indent = len(line) - len(line.lstrip(" "))
        if indent <= implementation_indent:
            break

        block.append((indent, line))

    if not block:
        return {}

    # Direct children use the minimum indentation in this mapping.
    child_indent = min(indent for indent, _ in block)

    direct_lines = [
        line[child_indent:]
        for indent, line in block
        if indent == child_indent
    ]

    return {
        "status": _mapping_scalar(direct_lines, "status", 0),
        "pull_request": _mapping_scalar(direct_lines, "pull_request", 0),
        "merge_commit_sha": _mapping_scalar(
            direct_lines, "merge_commit_sha", 0
        ),
    }


def _top_level_manifest_scalar(lines, key):
    """Read a scalar from a top-level YAML mapping key only."""
    return _mapping_scalar(lines, key, 0)


def load_manifest_schema_registry(root, commit):
    """Return {path: record_type} of records explicitly excluded from the gate.

    Exact pairs only. A record_type on its own excludes nothing: otherwise a
    future manifest could opt out of the gate simply by declaring a type, and
    the registry would become a naming convention rather than a decision.
    Wildcards, directory-level exemptions and filename prefixes are not
    implemented, for the same reason.

    The registry is read from the same committed tree as the manifests, so a
    working-copy edit cannot widen the exclusion set.

    A missing or malformed registry is an error, not an empty registry. "No
    policy declared" and "policy unreadable" must not produce the same output:
    only one of them means the gate legitimately has nothing to exclude.
    """
    try:
        raw = run_git(
            ["-C", root, "show", f"{commit}:{MANIFEST_SCHEMA_REGISTRY}"]
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"cannot read '{MANIFEST_SCHEMA_REGISTRY}': {exc}"
        ) from exc

    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}' is not valid UTF-8"
        ) from exc

    version = None
    entries = []
    current = None
    in_records = False
    dash_indent = None

    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue

        where = f"'{MANIFEST_SCHEMA_REGISTRY}' line {lineno}"

        if not line[0].isspace():
            key, _, value = line.partition(":")
            key = key.strip()
            value = value.strip()
            current = None
            if key == "schema_registry_version":
                version = _strip_yaml_scalar(value)
                in_records = False
                continue
            if key == "excluded_records":
                if value:
                    raise RuntimeError(
                        f"{where}: 'excluded_records' must be a block "
                        "sequence, not an inline value"
                    )
                in_records = True
                continue
            raise RuntimeError(
                f"{where}: unexpected top-level key '{key}'"
            )

        if not in_records:
            raise RuntimeError(
                f"{where}: indented content outside 'excluded_records'"
            )

        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if stripped.startswith("- "):
            dash_indent = indent
            current = {}
            entries.append(current)
            stripped = stripped[2:].strip()
            if not stripped:
                continue
        elif current is None or dash_indent is None or indent <= dash_indent:
            raise RuntimeError(
                f"{where}: entry field is not indented under a list item"
            )

        key, _, value = stripped.partition(":")
        key = key.strip()
        if key not in SCHEMA_REGISTRY_FIELDS:
            raise RuntimeError(f"{where}: unexpected entry field '{key}'")
        if key in current:
            raise RuntimeError(f"{where}: duplicate entry field '{key}'")
        current[key] = _strip_yaml_scalar(value)

    if version != SCHEMA_REGISTRY_VERSION:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}': schema_registry_version must be "
            f"'{SCHEMA_REGISTRY_VERSION}', found {version!r}"
        )

    if not in_records:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}': 'excluded_records' is missing"
        )

    exclusions = {}
    for entry in entries:
        path = entry.get("path")
        record_type = entry.get("record_type")
        disposition = entry.get("disposition")

        if not path or not record_type or not disposition:
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': every entry needs path, "
                "record_type and disposition"
            )

        if disposition != SCHEMA_REGISTRY_DISPOSITION:
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' has disposition "
                f"'{disposition}', which this gate does not implement"
            )

        if not _hygiene_mod().WORK_ITEM_MANIFEST_RE.fullmatch(path):
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is not a path this "
                "gate inspects, so excluding it would have no effect"
            )

        if path in exclusions:
            if exclusions[path] == record_type:
                raise RuntimeError(
                    f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is registered "
                    "twice with the same record_type"
                )
            raise RuntimeError(
                f"'{MANIFEST_SCHEMA_REGISTRY}': '{path}' is registered with "
                f"two different record_type values ('{exclusions[path]}' and "
                f"'{record_type}'); a record has one type"
            )

        exclusions[path] = record_type

    return exclusions


def check_work_item_manifest_consistency(root, commit, head_paths):
    """Check internal lifecycle consistency in committed work-item manifests.

    This is deliberately a static, repository-local check. It does not verify
    that a PR exists, that a SHA exists in Git, or that a SHA is reachable
    from a target branch.

    Reading is scoped, not global: the top-level `status` is taken only from
    an unindented key, and `status` / `pull_request` / `merge_commit_sha` are
    taken only from direct children of the top-level `implementation` mapping.
    A first-match-wins scan over the whole file would let a nested cell such
    as `status: "FROZEN"` impersonate the lifecycle status; two manifests in
    this repository have exactly that shape.

    Each manifest lands in exactly one of three buckets. `in_scope` items are
    checked. `excluded_by_record_type` items match a registered path and
    record_type pair exactly, and are a different record type living at a
    manifest path, not a manifest with missing fields. `unrecognized` items
    are neither, and are reported by path: not a pass, just not read.

    What this deliberately does NOT check, and why: a full SHA in
    `implementation.merge_commit_sha` is not by itself evidence that
    `implementation.status` must be MERGED. From the manifest alone the same
    pair of fields cannot distinguish an implementation merge from a merged
    registration or measurement package, and at least one work item records
    the latter under `implementation.merge_commit_sha` with an Owner-
    authorised revision entry behind it. Rejecting NOT_STARTED solely because
    a SHA is present would therefore reject a recorded fact, so that rule is
    withdrawn rather than narrowed. A replacement needs an independently
    established field contract, not a stronger guess.
    """
    manifest_paths = sorted(
        path for path in head_paths
        if _hygiene_mod().WORK_ITEM_MANIFEST_RE.fullmatch(path)
    )

    exclusions = load_manifest_schema_registry(root, commit)

    stale = sorted(set(exclusions) - set(manifest_paths))
    if stale:
        raise RuntimeError(
            f"'{MANIFEST_SCHEMA_REGISTRY}' excludes "
            f"{len(stale)} path(s) absent from this commit: "
            + ", ".join(stale)
        )

    violations = []
    in_scope = 0
    excluded = 0
    unrecognized = []

    for path in manifest_paths:
        try:
            raw = run_git(["-C", root, "show", f"{commit}:{path}"])
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                f"'{path}' is not valid UTF-8"
            ) from exc
        except RuntimeError as exc:
            raise RuntimeError(
                f"cannot read '{path}': {exc}"
            ) from exc

        lines = text.splitlines()

        record_type = _top_level_manifest_scalar(lines, "record_type")
        registered = exclusions.get(path)
        if registered is not None and registered == record_type:
            excluded += 1
            continue

        top_status = _top_level_manifest_scalar(lines, "status")
        implementation = _implementation_mapping(lines) or {}
        implementation_status = implementation.get("status")
        implementation_pull_request = implementation.get("pull_request")
        implementation_merge_commit_sha = implementation.get(
            "merge_commit_sha"
        )

        if top_status is None and implementation_status is None:
            unrecognized.append(path)
            continue

        in_scope += 1

        # R20-01: either PR_OPEN lifecycle field requires a positive,
        # unquoted YAML integer in implementation.pull_request.
        if (
            top_status == "PR_OPEN"
            or implementation_status == "PR_OPEN"
        ):
            if (
                implementation_pull_request is None
                or not re.fullmatch(
                    r"[1-9][0-9]*", implementation_pull_request
                )
            ):
                violations.append(
                    "manifest consistency violation: "
                    f"'{path}': PR_OPEN requires pull_request to be "
                    "a positive integer"
                )

        # R20-02: NOT_MERGED cannot coexist with a lifecycle state that
        # asserts implementation has already merged or been verified.
        if implementation_merge_commit_sha == "NOT_MERGED":
            if (
                top_status in {"MERGED", "VERIFIED"}
                or implementation_status == "MERGED"
            ):
                violations.append(
                    "manifest consistency violation: "
                    f"'{path}': merge_commit_sha is NOT_MERGED while "
                    "the lifecycle status asserts merged implementation"
                )

        # R20-03 is withdrawn, not narrowed. See the docstring: a full SHA
        # in implementation.merge_commit_sha does not prove that
        # implementation.status must be MERGED, and this check must not
        # reject NOT_STARTED on the strength of that field alone.

    if len(manifest_paths) != in_scope + excluded + len(unrecognized):
        raise RuntimeError(
            "manifest consistency accounting is broken: "
            f"{len(manifest_paths)} manifests but "
            f"in_scope={in_scope} excluded={excluded} "
            f"unrecognized={len(unrecognized)}"
        )

    print(
        "Work-item manifest consistency "
        f"version={_hygiene_mod().CHECK_VERSION} "
        f"manifests={len(manifest_paths)} "
        f"in_scope={in_scope} "
        f"excluded_by_record_type={excluded} "
        f"unrecognized={len(unrecognized)} "
        f"violations={len(violations)}"
    )

    for path in unrecognized:
        print(
            "Work-item manifest consistency unrecognized shape: "
            f"{path}",
            file=sys.stderr,
        )

    return violations
