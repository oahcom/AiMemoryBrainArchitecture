#!/usr/bin/env python3
"""Enforce machine-checkable Work Item documentation links.

All inputs are read from Git objects. The working tree is never consulted
for manifest contents or documentation-path existence.

Rules (Issue #266 acceptance criterion 4, "Work Items link relevant documents"):

  C1_DOC_PATH_EXISTS              declared path exists in the candidate tree
  C2_RELATIONSHIP_ENUM            relationship is one of the seven schema values
  C3_DOC_EXTERNAL_TO_WORK_ITEMS   (a) no cross-ticket reference into
                                      work-items/; (b) at least one declared
                                      document lives outside work-items/
  C4_BILINGUAL_PAIR_DECLARED      an existing language sibling is declared too

The gate is a ratchet. Every manifest that is unchanged relative to the
baseline commit is grandfathered, counted, and never failed. A manifest is
enforced in full when it is new, when its blob cannot be parsed on either
side, or when its parsed `documentation` subtree differs from the baseline
blob. A manifest whose only change is outside `documentation` -- an
`implementation.status` migration, for example -- stays grandfathered, so
this gate never forces documentation work that the change did not touch.
`--all` switches to diagnostic mode.

CI passes the pull request's own base commit as `--baseline`, so a change is
enforced only for the manifests whose documentation it touches; the default
is BASELINE_COMMIT, the origin/main commit this gate was measured against.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys
from typing import Any

import yaml
from yaml.constructor import ConstructorError


ROOT = Path(__file__).resolve().parents[2]
WORK_ITEMS_PREFIX = "14-ai-development/work-items/"
MANIFEST_SUFFIX = "/manifest.yaml"
WORK_ITEMS_INDEX = "14-ai-development/work-items/INDEX.md"

# Ratchet anchor: the origin/main commit this gate was authored against.
# It grandfathers the 174 manifests present at that commit, including their
# current documentation defects (measured there: --all reports 127 findings —
# 6 C2, 114 C3, 7 C4, 0 C1).
# CI passes the pull request's own base commit, so a change is only ever
# enforced for the manifests it touches. Re-anchor only by re-measuring
# against a newer origin/main, never to make a candidate pass.
BASELINE_COMMIT = "21830a5c7d05afe50511826338d9f5fae2423c5b"

RELATIONSHIPS = frozenset({
    "normative",
    "design",
    "implementation",
    "evidence",
    "reference",
    "code",
    "schema",
})

RULE_ORDER = {
    "C1_DOC_PATH_EXISTS": 1,
    "C2_RELATIONSHIP_ENUM": 2,
    "C3_DOC_EXTERNAL_TO_WORK_ITEMS": 3,
    "C4_BILINGUAL_PAIR_DECLARED": 4,
    "C5_INDEX_PROMPT_PLACEHOLDER": 5,
}

PROMPT_PLACEHOLDER_RE = re.compile(r"__PROMPT_[A-Za-z0-9_]+__")
AID_ID_RE = re.compile(r"\bAID-\d{4}-\d+\b")


class ConfigurationError(RuntimeError):
    """The gate cannot reliably evaluate its inputs."""


class GitCommandError(RuntimeError):
    """A Git command failed."""


class GitOutputDecodeError(RuntimeError):
    """Git returned output that was not valid UTF-8."""


class UniqueKeyLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _mapping(loader: UniqueKeyLoader, node: Any, deep: bool = False) -> dict:
    loader.flatten_mapping(node)
    result: dict = {}

    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)

        try:
            duplicate = key in result
        except TypeError as exc:
            raise ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                "unhashable mapping key",
                key_node.start_mark,
            ) from exc

        if duplicate:
            raise ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"duplicate key {key!r}",
                key_node.start_mark,
            )

        result[key] = loader.construct_object(value_node, deep=deep)

    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _mapping,
)


def run_git_utf8(args: list[str], root: Path) -> str:
    """Run Git and decode stdout using strict UTF-8."""
    try:
        result = subprocess.run(
            args, cwd=root, capture_output=True, text=False, check=False,
        )
    except OSError as exc:
        raise GitCommandError(
            f"cannot execute {' '.join(args)}: {exc}"
        ) from exc

    try:
        stdout = result.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise GitOutputDecodeError(
            f"Git stdout is not valid UTF-8: {' '.join(args)}, "
            f"offset={exc.start}"
        ) from exc

    stderr = result.stderr.decode("utf-8", errors="replace")

    if result.returncode != 0:
        raise GitCommandError(
            f"git command failed (exit {result.returncode}): "
            f"{' '.join(args)}: {stderr.strip()}"
        )

    return stdout


def git_resolve_tree(root: Path, revision: str) -> str:
    output = run_git_utf8(
        ["git", "rev-parse", "--verify", f"{revision}^{{tree}}"], root,
    )
    tree = output.strip()

    if not tree:
        raise ConfigurationError(
            f"revision did not resolve to a Git tree: {revision}"
        )

    return tree


def git_tree_paths(root: Path, tree: str) -> set[str]:
    output = run_git_utf8(
        ["git", "ls-tree", "-r", "-z", "--name-only", tree], root,
    )
    return {path for path in output.split("\0") if path}


def git_show(root: Path, tree: str, path: str) -> str:
    return run_git_utf8(["git", "show", f"{tree}:{path}"], root)


def git_changed_paths(root: Path, baseline: str, tree: str) -> set[str]:
    """Paths that differ between the baseline and the candidate tree."""
    output = run_git_utf8(
        [
            "git", "diff", "--name-only", "--no-renames", "-z",
            baseline, tree, "--", WORK_ITEMS_PREFIX,
        ],
        root,
    )
    return {path for path in output.split("\0") if path}


def discover_manifest_paths(tree_paths: set[str]) -> list[str]:
    return sorted(
        path for path in tree_paths
        if path.startswith(WORK_ITEMS_PREFIX) and path.endswith(MANIFEST_SUFFIX)
    )


def parse_manifest(content: str, path: str) -> dict:
    """Parse a manifest. Content defects are findings; only YAML faults raise."""
    try:
        data = yaml.load(content, Loader=UniqueKeyLoader)
    except (yaml.YAMLError, UnicodeError) as exc:
        raise ConfigurationError(
            f"cannot parse manifest {path}: {' '.join(str(exc).split())}"
        ) from exc

    if not isinstance(data, dict):
        raise ConfigurationError(f"manifest root must be a mapping: {path}")

    return data

def documentation_is_unchanged(
    root: Path,
    baseline_tree: str,
    baseline_paths: set[str],
    candidate_tree: str,
    path: str,
) -> bool:
    """True only when both blobs parse and their documentation subtrees match.

    A path with no baseline counterpart (new or renamed manifest) and a blob
    that cannot be parsed on either side are never evidence that the
    documentation is unchanged. Both are treated as changed so the manifest
    keeps the full C1-C4 enforcement it would have had before this function
    existed. The comparison is on the parsed `documentation` value, so a
    quoting or block-style rewrite that preserves the semantics does not
    re-open documentation enforcement.
    """
    if path not in baseline_paths:
        return False

    try:
        before = parse_manifest(git_show(root, baseline_tree, path), path)
        after = parse_manifest(git_show(root, candidate_tree, path), path)
    except (ConfigurationError, GitCommandError):
        return False

    return before.get("documentation") == after.get("documentation")


def safe_repository_path(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False

    if "\\" in value or "\x00" in value:
        return False

    parsed = PurePosixPath(value)

    if parsed.is_absolute():
        return False

    if any(part in {"", ".", ".."} for part in value.split("/")):
        return False

    return parsed.as_posix() == value


def is_allowed_work_items_reference(path: str, manifest_path: str) -> bool:
    """The manifest's own directory and the registry index are not links out."""
    if path == WORK_ITEMS_INDEX:
        return True

    own_directory = manifest_path.rsplit("/", 1)[0] + "/"

    return path.startswith(own_directory)


def bilingual_siblings(path: str) -> set[str]:
    """Return language siblings implied by the declared Markdown path."""
    if not path.endswith(".md"):
        return set()

    if path.endswith(".en.md"):
        return {path[: -len(".en.md")] + ".zh-CN.md"}

    if path.endswith(".zh-CN.md"):
        return {path[: -len(".zh-CN.md")] + ".en.md"}

    stem = path[: -len(".md")]

    return {stem + ".en.md", stem + ".zh-CN.md"}


def finding(
    manifest_path: str,
    index: int,
    rule_id: str,
    pointer: str,
    message: str,
) -> dict[str, Any]:
    return {
        "path": manifest_path,
        "index": index,
        "rule_id": rule_id,
        "pointer": pointer,
        "message": message,
    }


def validate_manifest(
    manifest_path: str,
    data: dict,
    tree_paths: set[str],
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    documentation = data.get("documentation")

    if not isinstance(documentation, list):
        return [finding(
            manifest_path,
            -1,
            "C3_DOC_EXTERNAL_TO_WORK_ITEMS",
            "/documentation",
            "no document declared outside work-items/",
        )]

    declared_paths = {
        item["path"]
        for item in documentation
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }

    has_external_document = False

    for index, item in enumerate(documentation):
        if not isinstance(item, dict):
            findings.append(finding(
                manifest_path,
                index,
                "C1_DOC_PATH_EXISTS",
                f"/documentation/{index}/path",
                "documentation entry must be a mapping with path",
            ))
            continue

        path = item.get("path")
        relationship = item.get("relationship")
        path_valid = safe_repository_path(path)

        if not path_valid or path not in tree_paths:
            findings.append(finding(
                manifest_path,
                index,
                "C1_DOC_PATH_EXISTS",
                f"/documentation/{index}/path",
                f"invalid or missing Git-tree path: {path!r}",
            ))

        if not isinstance(relationship, str) or relationship not in RELATIONSHIPS:
            findings.append(finding(
                manifest_path,
                index,
                "C2_RELATIONSHIP_ENUM",
                f"/documentation/{index}/relationship",
                "relationship must be one of "
                f"{sorted(RELATIONSHIPS)}; got {relationship!r}",
            ))

        if path_valid:
            if path.startswith(WORK_ITEMS_PREFIX):
                if not is_allowed_work_items_reference(path, manifest_path):
                    findings.append(finding(
                        manifest_path,
                        index,
                        "C3_DOC_EXTERNAL_TO_WORK_ITEMS",
                        f"/documentation/{index}/path",
                        f"cross-ticket work-item reference: {path}",
                    ))
            else:
                has_external_document = True

            if path.endswith(".md"):
                for sibling in sorted(bilingual_siblings(path)):
                    if sibling in tree_paths and sibling not in declared_paths:
                        findings.append(finding(
                            manifest_path,
                            index,
                            "C4_BILINGUAL_PAIR_DECLARED",
                            f"/documentation/{index}/path",
                            "bilingual sibling exists but is undeclared: "
                            f"{sibling}",
                        ))

    if not has_external_document:
        findings.append(finding(
            manifest_path,
            -1,
            "C3_DOC_EXTERNAL_TO_WORK_ITEMS",
            "/documentation",
            "no document declared outside work-items/",
        ))

    return findings



def _index_placeholder_counts(index_content: str) -> Counter[tuple[str, str]]:
    counts: Counter[tuple[str, str]] = Counter()
    for line in index_content.splitlines():
        matches = PROMPT_PLACEHOLDER_RE.findall(line)
        if not matches:
            continue
        aid_match = AID_ID_RE.search(line)
        row_key = aid_match.group(0) if aid_match else line.strip()
        for placeholder in matches:
            counts[(row_key, placeholder)] += 1
    return counts


def validate_index_prompt_placeholders(
    index_content: str,
    baseline_index_content: str | None = None,
) -> list[dict[str, Any]]:
    """Reject unresolved __PROMPT_*__ placeholders in WORK_ITEMS_INDEX.

    When baseline_index_content is provided (ratchet mode), pre-existing legacy
    placeholder occurrences already present in the baseline are grandfathered
    while any newly introduced placeholder fails closed (Issue #1804).
    """
    remaining_baseline = (
        _index_placeholder_counts(baseline_index_content)
        if baseline_index_content is not None
        else Counter()
    )
    findings: list[dict[str, Any]] = []
    for line_no, line in enumerate(index_content.splitlines(), 1):
        matches = PROMPT_PLACEHOLDER_RE.findall(line)
        if not matches:
            continue
        aid_match = AID_ID_RE.search(line)
        row_key = aid_match.group(0) if aid_match else line.strip()
        aid_prefix = f"{aid_match.group(0)}: " if aid_match else ""
        for placeholder in matches:
            key = (row_key, placeholder)
            if remaining_baseline[key] > 0:
                remaining_baseline[key] -= 1
                continue
            findings.append(finding(
                WORK_ITEMS_INDEX,
                line_no,
                "C5_INDEX_PROMPT_PLACEHOLDER",
                f"/lines/{line_no}",
                f"{aid_prefix}unresolved prompt metadata placeholder: {placeholder}",
            ))
    return findings


def sort_findings(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        findings,
        key=lambda item: (
            item["path"],
            item["index"],
            RULE_ORDER[item["rule_id"]],
            item["pointer"],
            item["message"],
        ),
    )


def evaluate(
    root: Path,
    candidate_revision: str,
    baseline_revision: str,
    diagnostic_all: bool,
) -> dict[str, Any]:
    candidate_tree = git_resolve_tree(root, candidate_revision)
    baseline_tree = git_resolve_tree(root, baseline_revision)

    candidate_paths = git_tree_paths(root, candidate_tree)
    candidate_manifests = discover_manifest_paths(candidate_paths)

    baseline_paths = git_tree_paths(root, baseline_tree)

    changed = git_changed_paths(root, baseline_revision, candidate_tree)
    enforced = [
        path for path in candidate_manifests
        if path in changed
        and not documentation_is_unchanged(
            root, baseline_tree, baseline_paths, candidate_tree, path,
        )
    ]
    grandfathered = [
        path for path in candidate_manifests if path not in enforced
    ]

    evaluated_paths = candidate_manifests if diagnostic_all else enforced

    all_findings: list[dict[str, Any]] = []

    for path in evaluated_paths:
        data = parse_manifest(git_show(root, candidate_tree, path), path)
        all_findings.extend(
            validate_manifest(path, data, candidate_paths)
        )

    if WORK_ITEMS_INDEX in candidate_paths:
        index_content = git_show(root, candidate_tree, WORK_ITEMS_INDEX)
        baseline_index_content: str | None = None
        if not diagnostic_all and WORK_ITEMS_INDEX in baseline_paths:
            baseline_index_content = git_show(
                root, baseline_tree, WORK_ITEMS_INDEX
            )
        all_findings.extend(
            validate_index_prompt_placeholders(
                index_content,
                baseline_index_content=baseline_index_content,
            )
        )

    all_findings = sort_findings(all_findings)

    return {
        "tree": candidate_revision,
        "candidate_tree": candidate_tree,
        "baseline": baseline_revision,
        "baseline_tree": baseline_tree,
        "manifest_count": len(candidate_manifests),
        "enforced": len(enforced),
        "grandfathered": len(grandfathered),
        "enforced_paths": enforced,
        "grandfathered_paths": grandfathered,
        "violations": len(all_findings),
        "findings": all_findings,
        "diagnostic_all": diagnostic_all,
    }


def emit_text(report: dict[str, Any]) -> None:
    for item in report["findings"]:
        index = f"#{item['index']}" if item["index"] >= 0 else ""
        print(
            f"{item['rule_id']} {item['path']}{index} "
            f"[{item['pointer']}] {item['message']}"
        )


def summary_line(report: dict[str, Any]) -> str:
    return (
        f"enforced={report['enforced']} "
        f"grandfathered={report['grandfathered']} "
        f"violations={report['violations']} "
        f"baseline={report['baseline']}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check Work Item documentation links using Git-tree contents "
            "and a pinned manifest-modification ratchet."
        )
    )
    parser.add_argument(
        "--root", type=Path, default=ROOT,
        help="repository root (default: derived from this script)",
    )
    parser.add_argument(
        "--tree", default="HEAD",
        help="candidate Git tree-ish (default: HEAD)",
    )
    parser.add_argument(
        "--baseline", default=BASELINE_COMMIT,
        help="pinned baseline commit for the ratchet",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="diagnose every manifest instead of the enforced cohort",
    )
    parser.add_argument(
        "--strict", action="store_true",
        help="fail when --all finds any violation",
    )
    parser.add_argument(
        "--report", action="store_true",
        help="emit a JSON report to stdout",
    )
    parser.add_argument(
        "--list-enforced", action="store_true",
        help="list the enforced manifest paths",
    )

    args = parser.parse_args()

    try:
        report = evaluate(
            args.root.resolve(), args.tree, args.baseline, args.all,
        )
    except (
        ConfigurationError, GitCommandError, GitOutputDecodeError,
        OSError, ValueError,
    ) as exc:
        print(
            f"ERROR: documentation-link gate could not complete: {exc}",
            file=sys.stderr,
        )
        return 2

    if args.report:
        print(json.dumps(
            {key: report[key] for key in (
                "tree", "candidate_tree", "baseline", "baseline_tree",
                "manifest_count", "enforced", "grandfathered", "violations",
                "diagnostic_all", "enforced_paths", "grandfathered_paths",
                "findings",
            )},
            ensure_ascii=False, sort_keys=True, indent=2,
        ))
    else:
        if args.list_enforced:
            for path in report["enforced_paths"]:
                print(path)
        else:
            emit_text(report)
        print(summary_line(report))

    if args.all and not args.strict:
        return 0

    return 1 if report["violations"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
