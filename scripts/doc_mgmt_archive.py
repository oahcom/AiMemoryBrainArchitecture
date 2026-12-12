"""DM-14 historical-archive membership and content-freeze validation."""

from __future__ import annotations

import re
from fnmatch import fnmatchcase
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable

_MACHINE_APPROVERS = frozenset({
    "architecture governance",
    "user-principal-delegated",
    "user-authorized operator (delegated by account owner)",
})
_DECISION_STATUS_BASE_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: Approved\Z")
_DECISION_STATUS_HEAD_RE = re.compile(r"^(?P<indent>[ \t]*)decision_status: (?:Under-Review|Draft)\Z")

# Closed, provenance-preserving exemption strictly for deleting the two
# historical-archive markdown files introduced solely on release/2026-12-12 by
# ejected PR #3940 (commit 88607ad7c0adfec6c39dd7469d90a0118942f87e, never
# promoted to main, superseded by PR #4036). Each entry is pinned to exact
# (repo-relative path, merge_base Git blob SHA) and applies strictly to Git
# status "D" (deletion of a 100644 blob) without relaxing DM-14 for any other
# path, status, or content.
_EJECTED_PR_ARCHIVE_DELETIONS: MappingProxyType[str, str] = MappingProxyType(
    {
        "14-ai-development/work-items/AID-2027-1006/prompt-v1.md": "ef0a4c05ac645ac7994d625a0b1d8b4c1143e120",
        "14-ai-development/work-items/AID-2027-1006/session-evidence.md": "477cad00ac3d46780824cca60dea4abae72e3fa4",
    }
)


def _validate_archive_predicate(
    node: dict[str, Any],
    where: str,
    *,
    scope_fields: set[str] | frozenset[str],
    count_claim_re: re.Pattern[str],
    scope_predicates: dict[str, dict[int, dict[str, Any]]],
    historical_archive_scope: str,
    scope_baseline_fn: Callable[[dict[str, Any]], tuple[str, Any] | None],
) -> tuple[list[Any], list[str]]:
    errors: list[str] = []
    for key in sorted(node):
        if key not in scope_fields:
            errors.append(f"DM-14 {where}: unknown key {key!r} (allowed: {', '.join(sorted(scope_fields))})")

    recorded = scope_baseline_fn(node)
    baseline_kind, baseline_value = (None, None)
    if recorded is None:
        errors.append(f"DM-14 {where} must declare a valid predicate/version `baseline`, got {node.get('baseline')!r}")
    else:
        baseline_kind, baseline_value = recorded
        if baseline_kind != "predicate":
            errors.append(f"DM-14 {where} baseline must be a predicate mapping, not an enumerated path list")

    include = node.get("include")
    exclude = [] if node.get("exclude") is None else node.get("exclude")
    if not isinstance(include, list) or not include:
        errors.append(f"DM-14 {where} must declare a non-empty `include` sequence")
        include = []
    if not isinstance(exclude, list):
        errors.append(f"DM-14 {where} `exclude` must be a sequence")
        exclude = []

    patterns = [str(p) for p in list(include) + list(exclude)]
    if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
        errors.append(f"DM-14 {where} patterns must be repository-relative POSIX globs: {patterns}")
    if any(str(p).startswith(("docs/en/", "docs/zh-CN/")) for p in include):
        errors.append(f"DM-14 {where} include must not name a bilingual mirror; mirrors stay governed and uncategorized")

    for field in ("reason", "reason_zh"):
        prose = str(node.get(field) or "").strip()
        if not prose:
            errors.append(f"DM-14 {where} has no {field}")
        said = count_claim_re.findall(prose)
        if said:
            errors.append(
                f"DM-14 {where} {field} restates a document count {said}; "
                "a scope declares no count, so the prose cannot disagree with one"
            )

    implementation, predicate, version = None, None, None
    if baseline_kind == "predicate":
        predicate, version = baseline_value.get("predicate"), baseline_value.get("version")
        definition = scope_predicates.get(predicate)
        if definition is None:
            errors.append(f"DM-14 {where} declares unknown predicate {predicate!r}")
        else:
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version {predicate!r}@{version}; "
                    "update the gate implementation before adopting this version"
                )
        if predicate != historical_archive_scope:
            errors.append(f"DM-14 {where} predicate identifier is not the registered historical-archive predicate")

    if implementation is not None:
        if list(include) != list(implementation["include"]):
            errors.append(f"DM-14 {where} include differs from predicate {predicate}@{version}")
        if list(exclude) != list(implementation["exclude"]):
            errors.append(f"DM-14 {where} exclude differs from predicate {predicate}@{version}")

    return exclude, errors


def historical_archive_members(
    root: Path,
    targets: list[Path] | None,
    *,
    categorized_key: str,
    historical_archive_scope: str,
    scope_fields: set[str] | frozenset[str],
    count_claim_re: re.Pattern[str],
    scope_predicates: dict[str, dict[int, dict[str, Any]]],
    registry_fn: Callable[[Path], Any],
    scope_baseline_fn: Callable[[dict[str, Any]], tuple[str, Any] | None],
    collect_governed_fn: Callable[[Path], tuple[list[Path], Any]],
    historical_archive_path_fn: Callable[[str], bool],
) -> tuple[set[str], list[str]]:
    """Return validated historical-archive members for the DM-01 decision."""
    where = f"{categorized_key} {historical_archive_scope!r}"
    try:
        loaded = registry_fn(root)
    except SystemExit as exc:
        return set(), [f"DM-14 cannot validate {where}: {exc}"]
    if not isinstance(loaded, dict):
        return set(), [f"DM-14 scope registry must be a mapping to validate {where}"]

    scopes = loaded.get(categorized_key)
    if scopes is None:
        return set(), []
    if not isinstance(scopes, dict):
        return set(), [f"DM-14 {categorized_key} must be a mapping to validate {where}"]

    node = scopes.get(historical_archive_scope)
    if node is None:
        return set(), []
    if not isinstance(node, dict):
        return set(), [f"DM-14 {where} must be a mapping"]

    exclude, errors = _validate_archive_predicate(
        node,
        where,
        scope_fields=scope_fields,
        count_claim_re=count_claim_re,
        scope_predicates=scope_predicates,
        historical_archive_scope=historical_archive_scope,
        scope_baseline_fn=scope_baseline_fn,
    )
    if errors:
        return set(), errors

    if targets is None:
        targets, _ = collect_governed_fn(root)

    members: set[str] = set()
    for path in targets:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if (
            path.is_file()
            and historical_archive_path_fn(rel)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
            and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        ):
            members.add(rel)
    return members, []


def _git_tree_mode(
    root: Path, rev: str, rel: str, git_fn: Callable[..., str | None]
) -> str | None:
    """Return the exact Git tree entry mode (e.g. '100644') for rev:rel."""
    entry = git_fn(root, "ls-tree", "-z", rev, "--", rel, nul=True)
    if not entry:
        return None
    record = entry.split("\0", 1)[0]
    parts = record.split(" ", 2)
    return parts[0] if len(parts) >= 3 and parts[0] else None


def is_machine_approval_retirement(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    schema_file: str,
    git_fn: Callable[..., str | None],
    check_document_fn: Callable[[Path, str, Path | None], tuple[list[str], dict | None]],
) -> bool:
    """Allow retiring a machine-stamped Approved status on an already-classified
    historical-archive document when tree mode and every other byte/line ending
    in the file are identical."""
    base_mode = _git_tree_mode(root, merge_base, rel, git_fn)
    head_mode = _git_tree_mode(root, "HEAD", rel, git_fn)
    if base_mode is None or head_mode is None or base_mode != head_mode:
        return False

    base_text = git_fn(root, "show", f"{merge_base}:{rel}", raw=True)
    head_text = git_fn(root, "show", f"HEAD:{rel}", raw=True)
    if base_text is None or head_text is None:
        return False

    schema_root = root if (root / schema_file).is_file() else None
    base_errors, base_meta = check_document_fn(root / rel, base_text, schema_root)
    head_errors, head_meta = check_document_fn(root / rel, head_text, schema_root)
    if base_meta is None or head_meta is None or base_errors or head_errors:
        return False

    base_app = base_meta.get("lifecycle", {}).get("approval", {})
    head_app = head_meta.get("lifecycle", {}).get("approval", {})
    if (
        base_app.get("decision_status") != "Approved"
        or str(base_app.get("approver") or "").strip().lower() not in _MACHINE_APPROVERS
        or head_app.get("decision_status") not in ("Under-Review", "Draft")
    ):
        return False

    # Compare raw lines without normalizing CRLF/CR to LF so line-ending
    # mutations anywhere in the frozen document fail closed.
    base_lines = base_text.split("\n")
    head_lines = head_text.split("\n")
    if len(base_lines) != len(head_lines):
        return False
    diffs = [(b, h) for b, h in zip(base_lines, head_lines) if b != h]
    if len(diffs) != 1:
        return False

    base_line, head_line = diffs[0]
    base_has_cr, head_has_cr = base_line.endswith("\r"), head_line.endswith("\r")
    if base_has_cr != head_has_cr:
        return False
    if base_has_cr:
        base_line, head_line = base_line[:-1], head_line[:-1]

    base_match = _DECISION_STATUS_BASE_RE.fullmatch(base_line)
    head_match = _DECISION_STATUS_HEAD_RE.fullmatch(head_line)
    return (
        base_match is not None
        and head_match is not None
        and base_match.group("indent") == head_match.group("indent")
    )


def _is_ejected_pr_archive_deletion(
    root: Path,
    merge_base: str,
    rel: str,
    *,
    git_fn: Callable[..., str | None],
) -> bool:
    expected_blob = _EJECTED_PR_ARCHIVE_DELETIONS.get(rel)
    if expected_blob is None:
        return False
    out = git_fn(root, "ls-tree", merge_base, "--", rel)
    if not out:
        return False
    lines = [line for line in out.splitlines() if line.strip()]
    if len(lines) != 1:
        return False
    parts = lines[0].split(None, 3)
    return (
        len(parts) == 4
        and parts[0] == "100644"
        and parts[1] == "blob"
        and parts[2] == expected_blob
        and parts[3] == rel
    )


def historical_archive_change_errors(
    root: Path,
    base_ref: str,
    *,
    generated_work_item_index: str,
    schema_file: str,
    git_fn: Callable[..., str | None],
    historical_archive_path_fn: Callable[[str], bool],
    check_document_fn: Callable[[Path, str, Path | None], tuple[list[str], dict | None]],
    check_scope_and_relations_fn: Callable[[Path, dict[str, dict]], list[str]] | None = None,
) -> list[str]:
    """DM-14 content integrity for historical-archive."""
    base = git_fn(root, "rev-parse", "--verify", "--end-of-options", f"{base_ref}^{{commit}}")
    if base is None:
        raise ValueError(f"cannot resolve historical-archive base {base_ref!r}")
    merge_base = git_fn(root, "merge-base", base, "HEAD")
    if merge_base is None:
        raise ValueError(f"cannot compute merge-base for historical-archive: {base_ref}")
    raw = git_fn(root, "diff", "--name-status", "-z", "-M", f"{merge_base}...HEAD", nul=True)
    if raw is None:
        raise ValueError("cannot compute historical-archive content diff; refusing an unverifiable freeze check")

    fields = raw.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    errors: list[str] = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if status.startswith(("R", "C")):
            if index + 1 >= len(fields):
                raise ValueError("malformed NUL-delimited historical-archive rename diff")
            old_path, new_path = fields[index:index + 2]
            index += 2
            if status.startswith("R") and historical_archive_path_fn(old_path):
                errors.append(f"DM-14 historical-archive content is frozen: {old_path} was renamed to {new_path}")
            continue
        if index >= len(fields):
            raise ValueError("malformed NUL-delimited historical-archive diff")
        rel = fields[index]
        index += 1
        if status.startswith(("M", "D", "T")):
            if rel == generated_work_item_index and status.startswith("M"):
                continue
            if historical_archive_path_fn(rel):
                if status == "D" and _is_ejected_pr_archive_deletion(
                    root,
                    merge_base,
                    rel,
                    git_fn=git_fn,
                ):
                    continue
                if status.startswith("M") and is_machine_approval_retirement(
                    root,
                    merge_base,
                    rel,
                    schema_file=schema_file,
                    git_fn=git_fn,
                    check_document_fn=check_document_fn,
                ):
                    continue
                if status.startswith("M") and check_scope_and_relations_fn is not None:
                    try:
                        from dm14_metadata_repair import is_frontmatter_metadata_repair
                    except ImportError:
                        from scripts.dm14_metadata_repair import is_frontmatter_metadata_repair
                    if is_frontmatter_metadata_repair(
                        root,
                        merge_base,
                        rel,
                        git_fn=git_fn,
                        check_document_fn=check_document_fn,
                        check_scope_and_relations_fn=check_scope_and_relations_fn,
                        schema_file=schema_file,
                    ):
                        continue
                errors.append(f"DM-14 historical-archive content is frozen: {rel} has Git status {status}")
    return errors
