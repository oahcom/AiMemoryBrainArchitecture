"""Scope registry, categorized scopes, historical archives, and changed paths."""

from __future__ import annotations

import json
import re
import hashlib
from fnmatch import fnmatchcase
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from doc_mgmt_archive import (  # noqa: E402
    historical_archive_change_errors as _archive_change_errors,
    historical_archive_members as _archive_members,
    is_machine_approval_retirement as _archive_is_machine_approval_retirement,
)
from ._facade import get_attr  # noqa: E402
from .collection import _count, backlog_counts, collect_governed, inside_repo, registry  # noqa: E402
from .constants import (  # noqa: E402
    CATEGORIZED_KEY,
    COUNT_CLAIM_RE,
    EXCLUSION_KINDS,
    GENERATED_WORK_ITEM_INDEX,
    HISTORICAL_ARCHIVE_EXCLUDE,
    HISTORICAL_ARCHIVE_INCLUDE,
    HISTORICAL_ARCHIVE_SCOPE,
    HISTORICAL_ARCHIVE_VERSION,
    PROMPT_SNAPSHOT_SCOPE,
    REGISTRY_VERSION,
    SCHEMA_FILE,
    SCOPE_FIELDS,
    SCOPE_ID_RE,
    SCOPE_PREDICATES,
    SCOPE_REGISTRY,
    STRUCTURAL_EXCEPTIONS,
    STEWARD_BASELINE,
    _BASELINE_HEAD,
    _BASELINE_ITEM,
)
from .schema_check import as_map, check_document  # noqa: E402
from .yaml_parser import ParseError, parse_yaml_subset, rel_path, unknown_keys  # noqa: E402

def check_scope_registry(root: Path) -> list[str]:
    """Prove the scan set is the declared set, and that nothing was left out.

    The accounting identity in main() only proves no file was dropped *inside*
    the scan. It is silent about a top-level directory the scan never entered:
    add `15-new-architecture/` with a policy document in it, and
    classified + unclassified == governed still holds while the gate reports a
    clean tree. This function closes that hole by requiring every top-level
    directory to be either governed or excluded with a reason, and by requiring
    the declared governed list to equal the enforced one.

    Three independent comparisons, so no single edit can satisfy it by accident:
      registry.governed  ==  get_attr('NORMATIVE_ROOTS')   (declared == enforced)
      on-disk dirs       ==  governed + excluded (nothing unaccounted for)
      docs/en, docs/zh-CN  governed            (mirrors are always in scope)
    """
    errors: list[str] = []
    path = root / SCOPE_REGISTRY
    try:
        registry = parse_yaml_subset(path.read_text(encoding="utf-8"))
    except (OSError, ParseError) as exc:
        return [f"DM-14 cannot read scope registry {SCOPE_REGISTRY}: {exc}"]

    # A published version that nothing compares is decoration. If the registry
    # is written for another generation, its `backlog:`/`excluded:` semantics
    # may differ, and reading it as current would be a silent misreading.
    declared_registry_version = registry.get("registry_version")
    if str(declared_registry_version) != REGISTRY_VERSION:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} declares registry_version "
            f"{declared_registry_version!r} but this gate implements "
            f"{REGISTRY_VERSION!r}"
        )

    declared = registry.get("governed")
    if not isinstance(declared, list) or not declared:
        errors.append(f"DM-14 {SCOPE_REGISTRY} must declare a non-empty governed list")
        declared = []
    declared = [str(x).strip("/") for x in declared]

    excluded = registry.get("excluded")
    if excluded is None:
        excluded = {}
    if not isinstance(excluded, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} excluded must be a mapping")
        excluded = {}

    backlog = registry.get("backlog")
    if backlog is None:
        backlog = {}
    if not isinstance(backlog, dict):
        errors.append(f"DM-14 {SCOPE_REGISTRY} backlog must be a mapping")
        backlog = {}

    for name, node in backlog.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 backlog {name!r} must be a mapping with a count")
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None:
            errors.append(
                f"DM-14 backlog {name!r} must declare `documents` as a "
                f"non-negative integer, got {node.get('documents')!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 backlog {name!r} has no reason_zh (GOV-DOC-001)")
        # The count is a machine field; the prose explains, it does not count.
        # Requiring the two to agree would still leave two numbers to keep in
        # step, so the prose is simply not allowed to state one.
        for field in ("reason", "reason_zh"):
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 backlog {name!r} {field} restates a document count "
                    f"{said}; `documents:` is the only place a count may be "
                    f"stated, so the prose cannot drift from it"
                )

    for name, node in excluded.items():
        if not isinstance(node, dict):
            errors.append(f"DM-14 excluded {name!r} must be a mapping with a reason")
            continue
        kind = node.get("kind")
        if kind not in EXCLUSION_KINDS:
            errors.append(
                f"DM-14 excluded {name!r} must declare kind one of "
                f"{sorted(EXCLUSION_KINDS)}, got {kind!r}"
            )
        if not str(node.get("reason") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason")
        if not str(node.get("reason_zh") or "").strip():
            errors.append(f"DM-14 excluded {name!r} has no reason_zh (GOV-DOC-001)")

    overlap = sorted((set(declared) | set(backlog)) & set(excluded))
    if overlap:
        errors.append(f"DM-14 {overlap} are both governed-or-backlog and excluded")
    both = sorted(set(declared) & set(backlog))
    if both:
        errors.append(f"DM-14 {both} are both governed and backlog; pick one")

    # (1) declared == enforced
    enforced = set(get_attr('NORMATIVE_ROOTS')) - {"docs/en", "docs/zh-CN"}
    if set(declared) != enforced:
        only_declared = sorted(set(declared) - enforced)
        only_enforced = sorted(enforced - set(declared))
        errors.append(
            f"DM-14 scope registry and NORMATIVE_ROOTS disagree; "
            f"declared-only {only_declared}, enforced-only {only_enforced}"
        )

    # (2) every top-level directory is accounted for
    #
    # Hidden directories are included. Excluding them meant `.new-architecture/`
    # was not on disk as far as this check was concerned: not governed, not
    # excluded, not reported, not scanned. A dot is not an exemption.
    #
    # Two structural exceptions, and they are structural rather than declared:
    # `.git` is the version-control store and `target/` is Rust build output.
    # Both exist in some working copies and not others, so a registry entry
    # would assert something about a machine instead of about the repository --
    # a fresh clone would then fail for naming a directory it does not have.
    accounted = set(declared) | set(backlog) | set(excluded) | {"docs/en", "docs/zh-CN"}
    # `Path.is_dir()` follows links, so a symlink to a directory satisfied both
    # "is a directory" and "is a symlink" and was subtracted from the unknown
    # list twice: once as accounted, once as a link. It then also satisfied the
    # `missing` check below, which asks whether every *declared* directory
    # exists -- so pointing `docs` at /tmp/elsewhere made a registry entry true
    # that was false. Enumeration is by `is_dir() and not is_symlink()`: a link
    # is never a directory, for either purpose.
    links = sorted(p.name for p in root.iterdir() if p.is_symlink())
    if links:
        errors.append(
            f"DM-14 symbolic links at the repository root are not governed roots: {links}. "
            f"A symlink makes the governed set depend on a target outside the repository"
        )
    on_disk = {
        p.name for p in root.iterdir()
        if p.is_dir() and not p.is_symlink()
    } - STRUCTURAL_EXCEPTIONS
    unknown = sorted(on_disk - accounted)
    if unknown:
        errors.append(
            f"DM-14 top-level directories not accounted for: {unknown}. "
            f"Add each to {SCOPE_REGISTRY} as governed or excluded-with-reason"
        )
    missing = sorted((set(declared) | set(backlog) | set(excluded)) - on_disk)
    if missing:
        errors.append(
            f"DM-14 {SCOPE_REGISTRY} names directories that do not exist: {missing}"
        )

    # (3) the bilingual mirrors are always governed
    for mirror in ("docs/en", "docs/zh-CN"):
        # `is_dir()` follows links, so a symlinked mirror looked present while
        # the scanner refused to descend into it: the registry would assert the
        # mirror exists and the run would classify nothing from it.
        target = root / mirror
        if target.is_symlink():
            errors.append(
                f"DM-14 bilingual mirror directory {mirror} is a symbolic link; "
                f"a mirror must be real content of this repository"
            )
        elif not target.is_dir():
            errors.append(f"DM-14 bilingual mirror directory {mirror} is missing")

    # (4) individually governed files must exist and sit in an excluded dir:
    # otherwise get_attr('GOVERNED_FILES') is dead weight or a hidden scope expansion.
    registry_files = registry.get("governed_files")
    if registry_files is None:
        registry_files = []
    if not isinstance(registry_files, list):
        errors.append(f"DM-14 {SCOPE_REGISTRY} governed_files must be a sequence")
        registry_files = []
    registry_files = [str(x).lstrip("/") for x in registry_files]
    if set(registry_files) != set(get_attr('GOVERNED_FILES')):
        errors.append(
            f"DM-14 governed_files disagrees with the gate; "
            f"registry-only {sorted(set(registry_files) - set(get_attr('GOVERNED_FILES')))}, "
            f"gate-only {sorted(set(get_attr('GOVERNED_FILES')) - set(registry_files))}"
        )

    # (5) a declared backlog count must equal the count on disk. Without this,
    # `documents: 27` is a sentence rather than a claim: the number could drift
    # as files are added or migrated and nobody would notice. With it, the
    # registry either states the truth or the gate fails.
    actual, walk_problems = backlog_counts(root)
    errors += walk_problems
    for name, node in backlog.items():
        if not isinstance(node, dict):
            continue
        declared_count = _count(node.get("documents"))
        if declared_count is None or name not in actual:
            continue
        if declared_count != actual[name]:
            errors.append(
                f"DM-14 backlog {name!r} declares {declared_count} documents "
                f"but {actual[name]} are on disk; update the registry"
            )

    for rel in get_attr('GOVERNED_FILES'):
        # The same containment test the scanner uses. `is_file()` follows
        # symlinks, so a symlinked entry passed the registry while the scanner
        # skipped it: the declared set and the scanned set disagreed, which is
        # exactly what this function exists to prevent. A parent-directory link
        # is caught too, because containment is proven on the resolved path.
        if not inside_repo(root, rel):
            errors.append(
                f"DM-14 governed file {rel} is not a regular file inside the "
                f"repository (missing, a symlink, or reached through one)"
            )
            continue
        top = rel.split("/")[0]
        if top in declared:
            errors.append(
                f"DM-14 governed file {rel} is already covered by root {top}; "
                f"drop the individual entry"
            )
        elif top not in excluded and top not in backlog:
            errors.append(
                f"DM-14 governed file {rel} sits in {top}, which is neither "
                f"governed, backlog nor excluded: declare the directory's status first"
            )

    return errors


def categorized_scopes(root: Path) -> dict[str, dict]:
    """The registered classification scopes, or {} when none are declared.

    A malformed registry yields {} instead of stopping the run, for the reason
    `backlog_roots()` gives: this is called before the registry's own check has
    reported the parse failure, and raising here would replace that diagnostic
    with an exit that names no rule.
    """
    try:
        node = registry(root).get(CATEGORIZED_KEY)
    except SystemExit:
        return {}
    return node if isinstance(node, dict) else {}


def scope_baseline(node: dict):
    """Return a legacy path list or a versioned predicate mapping."""
    value = node.get("baseline")

    if isinstance(value, list) and all(
        isinstance(item, str) for item in value
    ):
        return ("paths", value)

    if isinstance(value, dict):
        predicate = value.get("predicate")
        version = value.get("version")
        if (
            isinstance(predicate, str)
            and isinstance(version, str)
        ):
            return ("predicate", {
                "predicate": predicate,
                "version": version,
            })

    return None


def check_categorized_scopes(
    root: Path,
    unclassified: list[str],
    archive_validation: tuple[set[str], list[str]] | None = None,
) -> tuple[dict[str, list[str]], list[str]]:
    """Attribute unclassified documents to registered scopes, and verify it.

    Returns (scope -> matched paths, errors). Matching is restricted to files
    that are already governed and lack metadata, so a scope can never shrink the
    governed set, never claim a classified document, and never claim a bilingual
    mirror: mirrors stay governed (DM-14) and stay uncategorized, which is what
    keeps 89 mirror documents visible as debt rather than filed away.

    Legacy scopes are compared set-for-set against the `baseline` list, never as
    a count. `historical-archive` instead declares a versioned predicate: the
    registry names the rule, the gate implements it, and the declared
    include/exclude must agree with that implementation. Membership is then the
    result of applying the predicate to the current tree, so a new work-item
    directory neither stales the baseline nor needs a re-pin. The predicate does
    not relax the content freeze -- that is checked against the Git diff.
    When main() supplies archive_validation, the historical-archive predicate
    has already been fully validated before the DM-01 pass. This function then
    reuses its member set and does not repeat predicate validation errors.
    """
    errors: list[str] = []
    scopes = categorized_scopes(root)
    if not scopes:
        if (
            any((root / rel).is_file() for rel in PROMPT_SNAPSHOT_PINNED_BLOBS)
            or (root / "14-ai-development/prompts").is_dir()
        ):
            errors.append(
                f"DM-14 {CATEGORIZED_KEY} {PROMPT_SNAPSHOT_SCOPE!r} is missing from "
                f"{SCOPE_REGISTRY} while pinned prompt snapshots are present"
            )
        return {}, errors
    matched: dict[str, list[str]] = {}
    owner: dict[str, str] = {}
    for name, node in sorted(scopes.items()):
        where = f"{CATEGORIZED_KEY} {name!r}"
        if (
            name == HISTORICAL_ARCHIVE_SCOPE
            and archive_validation is not None
        ):
            # main() already validated the complete predicate declaration
            # before DM-01. Reuse that exact membership result here, while
            # preserving the cross-scope ownership check.
            archive_members, _archive_errors = archive_validation
            hits = sorted(
                rel for rel in unclassified if rel in archive_members
            )
            for rel in hits:
                if rel.startswith(("docs/en/", "docs/zh-CN/")):
                    errors.append(
                        f"DM-14 {where} matched the bilingual mirror {rel}; "
                        f"mirrors are never categorized"
                    )
                elif rel in owner:
                    errors.append(
                        f"DM-14 {rel} is claimed by both "
                        f"{owner[rel]!r} and {name!r}"
                    )
                else:
                    owner[rel] = name
            matched[name] = hits
            continue
        if not isinstance(node, dict):
            errors.append(f"DM-14 {where} must be a mapping with a count")
            continue
        for key in sorted(node):
            if key not in SCOPE_FIELDS:
                errors.append(
                    f"DM-14 {where}: unknown key {key!r} (allowed: "
                    f"{', '.join(sorted(SCOPE_FIELDS))})"
                )
        recorded = scope_baseline(node)
        if recorded is None:
            errors.append(
                f"DM-14 {where} must declare a valid `baseline` (a path list "
                f"or a predicate/version mapping), got {node.get('baseline')!r}"
            )
        include = node.get("include")
        exclude = node.get("exclude")
        if exclude is None:
            exclude = []
        if not isinstance(include, list) or not include:
            errors.append(f"DM-14 {where} must declare a non-empty `include` sequence")
            continue
        if not isinstance(exclude, list):
            errors.append(f"DM-14 {where} `exclude` must be a sequence")
            continue
        patterns = [str(p) for p in list(include) + list(exclude)]
        if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
            errors.append(
                f"DM-14 {where} patterns must be repository-relative POSIX "
                f"globs: {patterns}"
            )
            continue
        if any(str(p).startswith(("docs/en/", "docs/zh-CN/")) for p in include):
            errors.append(
                f"DM-14 {where} include must not name a bilingual mirror; "
                f"mirrors stay governed and uncategorized"
            )
            continue
        for field in ("reason", "reason_zh"):
            if not str(node.get(field) or "").strip():
                errors.append(f"DM-14 {where} has no {field}")
            said = COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                errors.append(
                    f"DM-14 {where} {field} restates a document count {said}; "
                    f"a scope declares no count, so the prose cannot disagree "
                    f"with one"
                )
        hits = sorted(
            rel for rel in unclassified
            if any(fnmatchcase(rel, str(p)) for p in include)
            and not any(fnmatchcase(rel, str(p)) for p in exclude)
        )
        for rel in hits:
            if rel.startswith(("docs/en/", "docs/zh-CN/")):
                errors.append(
                    f"DM-14 {where} matched the bilingual mirror {rel}; "
                    f"mirrors are never categorized"
                )
            elif rel in owner:
                errors.append(
                    f"DM-14 {rel} is claimed by both {owner[rel]!r} and {name!r}"
                )
            else:
                owner[rel] = name
        matched[name] = hits
        if recorded is None:
            continue
        baseline_kind, baseline_value = recorded
        if name == HISTORICAL_ARCHIVE_SCOPE:
            if baseline_kind != "predicate":
                errors.append(
                    f"DM-14 {where} baseline must be a predicate mapping, "
                    f"not an enumerated path list"
                )
                continue
            predicate = baseline_value["predicate"]
            version = baseline_value["version"]
            definition = SCOPE_PREDICATES.get(predicate)
            if definition is None:
                errors.append(
                    f"DM-14 {where} declares unknown predicate {predicate!r}"
                )
                continue
            implementation = definition.get(version)
            if implementation is None:
                errors.append(
                    f"DM-14 {where} declares unsupported predicate version "
                    f"{predicate!r}@{version}; update the gate implementation "
                    f"before adopting this version"
                )
                continue
            if predicate != HISTORICAL_ARCHIVE_SCOPE:
                errors.append(
                    f"DM-14 {where} predicate identifier is not the registered "
                    f"historical-archive predicate"
                )
                continue
            if list(include) != list(implementation["include"]):
                errors.append(
                    f"DM-14 {where} include differs from predicate "
                    f"{predicate}@{version}"
                )
            if list(exclude) != list(implementation["exclude"]):
                errors.append(
                    f"DM-14 {where} exclude differs from predicate "
                    f"{predicate}@{version}"
                )
            # No member-list comparison here: membership is the result of
            # applying the verified predicate to the current tree, so a new
            # record enters the scope without editing this registry.
            continue
        # All other scopes preserve the v5 path-list contract.
        if baseline_kind != "paths":
            errors.append(f"DM-14 {where} must use a path-list baseline")
            continue
        paths = baseline_value
        if len(paths) != len(set(paths)):
            errors.append(f"DM-14 {where} baseline pins the same path twice")
        added = sorted(set(hits) - set(paths))
        gone = sorted(set(paths) - set(hits))
        if added or gone:
            # Both halves are spelled out. "4 documents appeared" is not a
            # finding anyone can act on; the names are the finding.
            errors.append(
                f"DM-14 {where} baseline is stale: {len(added)} document(s) "
                f"now match ({', '.join(added) or 'none'}); {len(gone)} pinned "
                f"path(s) no longer match ({', '.join(gone) or 'none'}). "
                f"Re-pin the membership in this change with `--pin`."
            )
    return matched, errors




def pin_categorized_scopes(root: Path, matched: dict[str, list[str]]) -> int:
    """Rewrite each measured scope's pinned membership (DM-14).

    Surgical and line based: the registry is a commented document, so the
    `baseline:` block of a measured scope is replaced where it lives and every
    other byte -- comments, reasons, the other scopes -- is left alone. Returns
    how many scopes were rewritten.
    """
    path = root / SCOPE_REGISTRY
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    try:
        head = next(
            index for index, line in enumerate(lines)
            if line.rstrip() == f"{CATEGORIZED_KEY}:"
        )
    except StopIteration:
        return 0
    end = next(
        (
            index for index in range(head + 1, len(lines))
            if lines[index] and not lines[index].startswith((" ", "#"))
        ),
        len(lines),
    )
    headers = [
        (index, lines[index].strip()[:-1])
        for index in range(head + 1, end)
        if re.fullmatch(r"  [A-Za-z0-9_-]+:\s*", lines[index])
    ]
    rewritten = 0
    for index, name in reversed(headers):
        if name not in matched:
            continue
        stop = next(
            (other for other, _ in headers if other > index), end
        )
        # A predicate baseline names a rule, not a measured set. There is no
        # disk measurement that can produce it, so --pin leaves it untouched
        # instead of overwriting the declaration with a path list.
        predicate_baseline = next(
            (
                candidate.strip()
                for candidate in lines[index + 2:stop]
                if candidate.strip()
            ),
            "",
        )
        if (
            any(line.rstrip() == "    baseline:" for line in lines[index + 1:stop])
            and predicate_baseline.startswith("predicate:")
        ):
            continue
        kept: list[str] = []
        skipping = False
        for line in lines[index + 1:stop]:
            if _BASELINE_HEAD.match(line):
                skipping = True
                continue
            if skipping and _BASELINE_ITEM.match(line):
                continue
            skipping = False
            kept.append(line)
        block = ["    baseline:"] + [
            f'      - "{rel}"' for rel in sorted(matched[name])
        ]
        if kept and kept[0].strip():
            block.append("")
        lines[index + 1:stop] = block + kept
        rewritten += 1
    if rewritten:
        path.write_text(
            "\n".join(lines) + ("\n" if text.endswith("\n") else ""),
            encoding="utf-8",
            newline="",
        )
    return rewritten


def historical_archive_path(rel: str) -> bool:
    """Whether a repository-relative path belongs to historical-archive v1.

    Membership is a path predicate, not a snapshot of the current directory.
    New work-item directories and their evidence therefore enter the scope
    without requiring a registry rewrite.
    """
    return (
        rel.endswith(".md")
        and not rel.startswith(("docs/en/", "docs/zh-CN/"))
        and any(
            fnmatchcase(rel, pattern)
            for pattern in HISTORICAL_ARCHIVE_INCLUDE
        )
    )


PROMPT_SNAPSHOT_PINNED_BLOBS: dict[str, str] = {
    "14-ai-development/prompts/global/chatgpt-session-contract-v1.md": "9ffc3f1fefbd62db28fe542a64af44e3f8e80b57",
    "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md": "21b9e37c026279208d155bd6a8fd72d7eb0db46f",
    "14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md": "5ca2b6c52c35bce9d1c5f6fcf2d92b5f7e196141",
    "14-ai-development/prompts/global/independent-reviewer-session-v1.md": "f2d155214f02fcc6c0e7106f7bd3cfff44b14979",
    "14-ai-development/prompts/owners/2026-11-22-d4-publication-authority-adapter.md": "6e1d56ef6b977afa594b98d4f96b880777ae7947",
    "14-ai-development/prompts/owners/A/owner-session-v1.md": "4ad1b2f2bab848a25bbb489ccb12a3e7f1e99998",
    "14-ai-development/prompts/owners/B/owner-session-v1.md": "fd811e97c7d8389cd6671961aa51ec7bc1beecad",
    "14-ai-development/prompts/owners/B/owner-session-v2.md": "134f4c8c667b79990c984749a45bc5aea0d32a28",
    "14-ai-development/prompts/owners/C/owner-session-v1.md": "25cc79e6776f5838eac5c7d283af706bf8e136cd",
    "14-ai-development/prompts/owners/D/owner-session-v1.md": "eff5d177c41d1924f5ae2d1ca4bacd9ef6814d25",
    "14-ai-development/prompts/owners/D/owner-session-v2.md": "7005788694b4f89513c62a5d58adcfa74b6c14ec",
    "14-ai-development/prompts/owners/E/owner-session-v1.md": "d66deeb1f766f82ac4460cabb0363bda42898880",
    "14-ai-development/prompts/owners/F/owner-session-v1.md": "ecd326073102f9e3cccb51eb0bea183d8c242c7b",
    "14-ai-development/prompts/owners/G/owner-session-v1.md": "0a2b34eabf05bcd7a263628c96f9f16c1cd046ce",
    "14-ai-development/prompts/owners/H/owner-session-v1.md": "e072846a821f1378365142fd54c15e9b75bdd030",
    "14-ai-development/prompts/owners/I/owner-session-v1.md": "719430adf9d27691272c05a5ae57fae900529461",
    "14-ai-development/prompts/owners/I/owner-session-v2.md": "abf8551e37580f1e18a8f956ba453d88918a87b2",
}


def _git_blob_sha(path: Path) -> str:
    raw = path.read_bytes()
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


_PROD_REPO_ROOT = Path(__file__).resolve().parents[2]


def _base_has_pinned_snapshots(
    root: Path, pins: dict[str, str], base_ref: str | None,
) -> bool:
    if not base_ref or not pins:
        return False
    out = get_attr("git")(root, "ls-tree", "-r", "--name-only", base_ref, "--", *sorted(pins))
    return bool(out and out.strip())


def _check_present_pinned_blobs(
    root: Path, pins: dict[str, str], *, require_all: bool = False,
) -> list[str]:
    """Verify pinned prompt snapshots exist (no symlinks) and match authoritative blob SHAs."""
    errors: list[str] = []
    for rel, expected_blob in sorted(pins.items()):
        path = root / rel
        if path.is_symlink():
            errors.append(f"DM-01 prompt-snapshot symlink rejected: {rel}")
            continue
        if not path.is_file() or not inside_repo(root, rel):
            if require_all:
                errors.append(f"DM-01 prompt-snapshot missing pinned file: {rel} (expected blob {expected_blob})")
            continue
        actual_blob = _git_blob_sha(path)
        if actual_blob != expected_blob:
            errors.append(f"DM-01 prompt-snapshot content tamper: {rel} (expected blob {expected_blob}, got {actual_blob})")
    return errors


def prompt_snapshot_members(
    root: Path,
    targets: list[Path] | None = None,
    *,
    pinned_blobs: dict[str, str] | None = None,
    base_ref: str | None = None,
) -> tuple[set[str], list[str]]:
    """Return validated prompt-snapshot.baseline members and fail-closed errors."""
    pins = PROMPT_SNAPSHOT_PINNED_BLOBS if pinned_blobs is None else pinned_blobs
    present_pinned = [rel for rel in sorted(pins) if (root / rel).is_file() or (root / rel).is_symlink()]
    has_prompts_dir = (root / "14-ai-development/prompts").is_dir()
    where = f"{CATEGORIZED_KEY} {PROMPT_SNAPSHOT_SCOPE!r}"

    def _fail_missing_or_invalid(detail: str, *, require_all: bool) -> tuple[set[str], list[str]]:
        pin_errs = _check_present_pinned_blobs(root, pins, require_all=require_all)
        return (set(), [f"DM-14 {where} {detail}", *pin_errs]) if require_all else (set(), pin_errs)

    base_require_all = bool(
        root.resolve() == _PROD_REPO_ROOT
        or _base_has_pinned_snapshots(root, pins, base_ref)
        or present_pinned
        or has_prompts_dir
    )
    try:
        loaded = registry(root)
    except SystemExit as exc:
        return _fail_missing_or_invalid(
            f"cannot validate registry: {exc}", require_all=base_require_all
        )
    if not isinstance(loaded, dict):
        return _fail_missing_or_invalid(
            "scope registry must be a mapping", require_all=base_require_all
        )
    scopes = loaded.get(CATEGORIZED_KEY)
    if not isinstance(scopes, dict):
        return _fail_missing_or_invalid(
            f"is missing from {SCOPE_REGISTRY}", require_all=base_require_all
        )
    node = scopes.get(PROMPT_SNAPSHOT_SCOPE)
    require_all = base_require_all or (PROMPT_SNAPSHOT_SCOPE in scopes)
    if not isinstance(node, dict):
        return _fail_missing_or_invalid(
            f"is missing from {SCOPE_REGISTRY}", require_all=require_all
        )
    pin_errors = _check_present_pinned_blobs(root, pins, require_all=require_all)
    if any(key not in SCOPE_FIELDS for key in node):
        return _fail_missing_or_invalid("contains unknown fields", require_all=require_all)
    recorded = scope_baseline(node)
    if recorded is None or recorded[0] != "paths":
        return _fail_missing_or_invalid("must declare a path list baseline", require_all=require_all)
    baseline_paths = recorded[1]
    if len(baseline_paths) != len(set(baseline_paths)):
        return _fail_missing_or_invalid("baseline contains duplicate paths", require_all=require_all)
    include = node.get("include")
    exclude = node.get("exclude")
    if exclude is None:
        exclude = []
    if not isinstance(include, list) or not include or not all(isinstance(p, str) for p in include):
        return _fail_missing_or_invalid("must declare a non-empty include list", require_all=require_all)
    if not isinstance(exclude, list) or not all(isinstance(p, str) for p in exclude):
        return _fail_missing_or_invalid("exclude must be a list of strings", require_all=require_all)
    patterns = list(include) + list(exclude)
    if any(p.startswith("/") or ".." in p.split("/") for p in patterns):
        return _fail_missing_or_invalid("patterns must be repository-relative POSIX globs", require_all=require_all)
    if any(p.startswith(("docs/en/", "docs/zh-CN/")) for p in include):
        return _fail_missing_or_invalid("include must not name bilingual mirrors", require_all=require_all)
    for field in ("reason", "reason_zh"):
        text_val = str(node.get(field) or "")
        if not text_val.strip() or COUNT_CLAIM_RE.findall(text_val):
            return _fail_missing_or_invalid(f"has invalid {field}", require_all=require_all)
    if targets is None:
        targets, _ = collect_governed(root)
    baseline_set = set(baseline_paths)
    if require_all:
        for rel in sorted(pins):
            if rel not in baseline_set:
                pin_errors.append(
                    f"DM-14 {where} missing authoritative pinned path in baseline: {rel}"
                )
    tampered_rels = {
        rel for rel in present_pinned
        if (root / rel).is_symlink() or not (root / rel).is_file()
        or (inside_repo(root, rel) and _git_blob_sha(root / rel) != pins[rel])
    }
    members: set[str] = set()
    for path in targets:
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            continue
        if (
            rel in baseline_set
            and path.is_file()
            and inside_repo(root, rel)
            and not rel.startswith(("docs/en/", "docs/zh-CN/"))
            and any(fnmatchcase(rel, p) for p in include)
            and not any(fnmatchcase(rel, p) for p in exclude)
        ):
            expected_blob = pins.get(rel)
            if not expected_blob:
                pin_errors.append(f"DM-01 prompt-snapshot missing pinned blob SHA: {rel}")
                continue
            if rel in tampered_rels:
                continue
            members.add(rel)
    return members, pin_errors


def historical_archive_members(
    root: Path, targets: list[Path] | None = None,
) -> tuple[set[str], list[str]]:
    """Return validated historical-archive members for the DM-01 decision."""
    return _archive_members(
        root,
        targets,
        categorized_key=CATEGORIZED_KEY,
        historical_archive_scope=HISTORICAL_ARCHIVE_SCOPE,
        scope_fields=SCOPE_FIELDS,
        count_claim_re=COUNT_CLAIM_RE,
        scope_predicates=SCOPE_PREDICATES,
        registry_fn=registry,
        scope_baseline_fn=scope_baseline,
        collect_governed_fn=collect_governed,
        historical_archive_path_fn=historical_archive_path,
    )


def _git_tree_mode(root: Path, rev: str, rel: str) -> str | None:
    entry = get_attr('git')(root, "ls-tree", "-z", rev, "--", rel, nul=True)
    if not entry:
        return None
    record = entry.split("\0", 1)[0]
    parts = record.split(" ", 2)
    return parts[0] if len(parts) >= 3 and parts[0] else None


def _is_machine_approval_retirement(root: Path, merge_base: str, rel: str) -> bool:
    """Allow retiring a machine-stamped Approved status on an already-classified
    historical-archive document when tree mode and every other byte are identical."""
    return _archive_is_machine_approval_retirement(
        root,
        merge_base,
        rel,
        schema_file=SCHEMA_FILE,
        git_fn=get_attr('git'),
        check_document_fn=check_document,
    )


def _is_metadata_only_repair(root: Path, merge_base: str, rel: str) -> bool:
    """Delegate DM-14 front-matter repair verification to the strict 4-invariant whitelist."""
    try:
        from dm14_metadata_repair import is_frontmatter_metadata_repair
    except ImportError:
        from scripts.dm14_metadata_repair import is_frontmatter_metadata_repair
    return is_frontmatter_metadata_repair(
        root,
        merge_base,
        rel,
        git_fn=get_attr('git'),
        check_document_fn=check_document,
        check_scope_and_relations_fn=get_attr('check_scope_and_relations'),
        schema_file=SCHEMA_FILE,
    )


def historical_archive_change_errors(root: Path, base_ref: str) -> list[str]:
    """DM-14 content integrity for historical-archive."""
    return _archive_change_errors(
        root,
        base_ref,
        generated_work_item_index=GENERATED_WORK_ITEM_INDEX,
        schema_file=SCHEMA_FILE,
        git_fn=get_attr('git'),
        historical_archive_path_fn=historical_archive_path,
        check_document_fn=check_document,
        check_scope_and_relations_fn=get_attr('check_scope_and_relations'),
    )


def changed_paths(root: Path, ref: str) -> tuple[set[str], set[str]]:
    """Two changed-path sets, answering two different questions.

    Returns `(all_changed, requirable)`. They are deliberately not one set:
    collapsing them conflated "the diff was empty" with "nothing in the diff
    needed classifying", so a deletion-only pull request -- a real increment --
    was reported NOT_APPLICABLE and failed CI on every such PR forever.

    `all_changed` is every path any diff status touched, plus untracked paths.
    It answers the emptiness test. If it is empty the increment genuinely did
    not happen (a same-HEAD ref) and no verdict is possible.

    `requirable` is the subset this gate can require metadata on: added,
    modified, renamed, type-changed and copied. Deletions are excluded from it
    because a removed file has nothing to classify -- but they stay in
    `all_changed`, so their presence still proves the increment ran.

    NUL-separated, so a filename containing spaces stays one path. Splitting on
    whitespace would let `00-governance/new policy.md` dodge the requirement.

    T (type change) is included: replacing a regular file with a symlink, or a
    symlink with a regular file, changes what the gate reads without changing
    the path. `--diff-filter=AMR` skipped exactly that, so the increment could
    report PASS while a governed path had become a link to somewhere else.
    Copies are included: with `diff.renames=copies` a new path can arrive as C,
    and a copied governed document is still a governed document.
    """
    # A ref must identify a commit, not a pathspec. Without this check,
    # `git diff <ref>` can interpret a directory such as "docs" as a path
    # filter after the three-dot diff fails, producing a false empty result.
    resolved = get_attr('git')(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    def names(*extra: str) -> set[str]:
        diff = get_attr('git')(
            root, "diff", "--name-only", "-z", *extra,
            f"{resolved}...HEAD", nul=True,
        )
        if diff is None:
            # Do not fall back to a two-dot diff: it answers a different
            # question, and a wrong answer about the changed set is worse
            # than no answer.
            raise ValueError(
                f"cannot compute {resolved}...HEAD; refusing a semantically different diff"
            )
        return {p for p in diff.split("\0") if p}

    # Every status, including D: this is the emptiness test.
    all_changed = names()
    # Only the statuses that leave a file in place to classify.
    requirable = names("--diff-filter=AMRTC")
    untracked = get_attr('git')(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    new_untracked = {p for p in untracked.split("\0") if p}
    # An untracked path is an addition: it counts in both sets.
    all_changed.update(new_untracked)
    requirable.update(new_untracked)
    return all_changed, requirable


def added_paths(root: Path, ref: str) -> set[str]:
    """Paths introduced by this increment (including copies and untracked files)."""
    resolved = get_attr('git')(
        root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
    )
    if resolved is None:
        raise ValueError(f"{ref!r} does not resolve to a commit")
    diff = get_attr('git')(
        root, "diff", "--name-only", "-z", "--diff-filter=AC",
        f"{resolved}...HEAD", nul=True,
    )
    if diff is None:
        raise ValueError(f"cannot compute added paths for {resolved}...HEAD")
    added = {p for p in diff.split("\0") if p}
    untracked = get_attr('git')(
        root, "ls-files", "-z", "--others", "--exclude-standard", nul=True
    )
    if untracked is None:
        raise ValueError("cannot enumerate untracked paths")
    added.update(p for p in untracked.split("\0") if p)
    return added



def steward_baseline_errors(root: Path, missing: list[str]) -> list[str]:
    """DM-15b: the committed census must match the measured missing set.

    Compared on every run. The earlier revision compared only when the recorded
    `pin` equalled `HEAD^1`, which is true for the refresh commit and for
    nothing else: at any later commit a drifted census was accepted without a
    word. It had drifted -- the committed file recorded 566 steward-less
    classified documents while the tree held 529, a 37-path divergence that no
    run reported (issue #266 AC3). A census that is verified only at the moment
    it is written records what the writer saw; it does not gate anything.

    `pin` stays in the file as provenance and is not a comparison key.
    """
    path = root / STEWARD_BASELINE
    if not path.is_file():
        return []  # Bootstrap commit: the first Actions census creates this file.
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"DM-15b cannot read steward adoption baseline: {exc}"]
    recorded = baseline.get("missing") if isinstance(baseline, dict) else None
    if not isinstance(recorded, list) or any(not isinstance(item, str) for item in recorded):
        return ["DM-15b baseline missing must be a string array"]
    if sorted(recorded) != sorted(missing):
        added = sorted(set(missing) - set(recorded))
        fixed = sorted(set(recorded) - set(missing))
        drift = []
        if added:
            drift.append(
                f"{len(added)} path(s) newly missing a steward, e.g. "
                + ", ".join(added[:3])
            )
        if fixed:
            drift.append(
                f"{len(fixed)} recorded path(s) now carry one, e.g. "
                + ", ".join(fixed[:3])
            )
        return [
            "DM-15b steward adoption baseline is stale: "
            f"recorded {len(recorded)} missing path(s), measured {len(missing)}; "
            + "; ".join(drift)
            + ". Refresh it in this change with "
            "`python scripts/check_document_management.py --list-missing --json`."
        ]
    return []
