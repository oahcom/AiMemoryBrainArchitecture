#!/usr/bin/env python3
"""Fail-closed validation of base commit pointers in Work Item manifests.

Exit status:
  0: no findings, or --baseline exactly matches the current finding set;
     EXTERNAL_REPOSITORY findings remain exit-neutral only when the
     object is absent from a complete local object database
  1: INVALID/POLICY findings, or a --baseline set mismatch
  2: the scan cannot be completed reliably (including unbaselined INCOMPLETE)

This checker validates commit identity and ancestry only. It deliberately does
not require the work-item directory or any other path to exist in the base
commit tree: base_commit_sha identifies a PR base, not the work-item carrier
tree. Blob/path binding is a separate contract.

An external-repository commit that is an ancestor in this repository is
INVALID and hard_fail (exit 1); a baseline cannot exempt it. An external
object absent from a complete object database remains exit-neutral. An
external object whose status cannot be established in an incomplete object
database is INCOMPLETE (exit 2).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any
from urllib.parse import urlsplit

try:
    import yaml
except ImportError:
    print("INCOMPLETE: PyYAML is required; install PyYAML==6.0.2", file=sys.stderr)
    raise SystemExit(2)


DEFAULT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_ROOT = "14-ai-development/work-items"

SELF_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
BASE_FIELD_HINT = re.compile(r"(?:base|commit|sha)", re.IGNORECASE)
GITHUB_REPOSITORY_URL = re.compile(
    r"(?:^|[/@:])github\.com[:/]([^/\s]+/[^/\s?#]+)",
    re.IGNORECASE,
)

# Exact leaf-name allowlist. Do not replace this with a loose suffix match:
# the manifest contains unrelated prose and provenance fields.
BASE_POINTER_FIELDS = {
    "base_commit_sha",
    "baseline_commit",
    "base_sha",
    "baseline_merge_commit_sha",
    "merge_base_commit_sha",
    "refreshed_base_commit",
    "base_commit",
    "merge_base_commit",
    "rebase_base_sha",
    "rebase_commit",
    "main_base_sha",
}

# This field is a tree identity, never a commit identity.
BASE_TREE_FIELD = "base_tree_sha"

# The governed nine-key review record is not a base-pointer declaration tree.
EXCLUDED_TOP_LEVEL_SUBTREES = {"review"}

# Explanatory fields are deliberately outside the pointer inventory.
EXCLUDED_SUFFIXES = ("_note", "_source")

BASELINE_PREFIXES = ("INVALID ", "POLICY ", "INCOMPLETE ")
RELEASE_BRANCH_PATTERN = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")

# Closed, provenance-preserving exemption for the 4 pre-squash release/2026-12-11
# base commits orphaned from main's ancestry when PR #3884 squash-merged
# release/2026-12-11 into main (Refs #3931). Historical manifests remain immutable;
# each entry is pinned to exact (manifest_rel_path, base_branch, base_commit_sha)
# so full, single-branch, and shallow checkouts of main/release-staging pass
# without weakening ancestry enforcement for any other work item, branch, or SHA.
_HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS: MappingProxyType[
    tuple[str, str, str], str
] = MappingProxyType(
    {
        (
            "14-ai-development/work-items/AID-2027-580/manifest.yaml",
            "release/2026-12-11",
            "4f7e20eb902256a2f4cf8e7c13f374b909daa3ff",
        ): "PR #3884 squash-merged release/2026-12-11 into main (PR #3549)",
        (
            "14-ai-development/work-items/AID-2027-866/manifest.yaml",
            "release/2026-12-11",
            "1f8951c616543f016acb9291eaf81462b4ef7876",
        ): "PR #3884 squash-merged release/2026-12-11 into main (PR #3834)",
        (
            "14-ai-development/work-items/AID-2027-922/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (PR #3863)",
        (
            "14-ai-development/work-items/AID-2027-927/manifest.yaml",
            "release/2026-12-11",
            "3fe59d5f1497615d27bf487f44c187a13d528e49",
        ): "PR #3884 squash-merged release/2026-12-11 into main (PR #3867)",
        # 20 pre-squash release/2026-12-10/11 manifests orphaned from main when
        # PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup, Refs #3931).
        (
            "14-ai-development/work-items/AID-2027-1002/manifest.yaml",
            "release/2026-12-10",
            "acf223d174a5894b200f029751b61f0e90e15177",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-1003/manifest.yaml",
            "release/2026-12-10",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-123/manifest.yaml",
            "release/2026-12-11",
            "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-127/manifest.yaml",
            "release/2026-12-10",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-130/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-136/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-146/manifest.yaml",
            "release/2026-12-11",
            "1f8951c616543f016acb9291eaf81462b4ef7876",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-326/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-415/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-517/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-559/manifest.yaml",
            "release/2026-12-11",
            "b469602acc90fcf0d2a78b3ac8b3c7c5539f08e2",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-601/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-631/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-803/manifest.yaml",
            "release/2026-12-10",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-851/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-909/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-933/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-978/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-981/manifest.yaml",
            "release/2026-12-10",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        (
            "14-ai-development/work-items/AID-2027-994/manifest.yaml",
            "release/2026-12-11",
            "88ec0983d2d39b085fe346dda07566c610d26a84",
        ): "PR #3884 squash-merged release/2026-12-11 into main (20-PR rollup)",
        # 3 release/2026-12-12 manifests whose base commits were rewritten when
        # split-promotion cherry-picked PRs #3928/#3989/#4018 onto main (Refs #3931).
        (
            "14-ai-development/work-items/AID-2027-1015/manifest.yaml",
            "release/2026-12-12",
            "c72d25639571977d978ce85e9683b10e2ee5b4bd",
        ): "release/2026-12-12 split-promotion cherry-pick onto main (PR #3928)",
        (
            "14-ai-development/work-items/AID-2027-1026/manifest.yaml",
            "release/2026-12-12",
            "f94672bc821368861de3e97bbacef293c9b67efd",
        ): "release/2026-12-12 split-promotion cherry-pick onto main (PR #3989)",
        (
            "14-ai-development/work-items/AID-2027-1139/manifest.yaml",
            "release/2026-12-12",
            "f94672bc821368861de3e97bbacef293c9b67efd",
        ): "release/2026-12-12 split-promotion cherry-pick onto main (PR #4018)",
    }
)


def is_exempt_historical_squashed_release_base(
    manifest: str,
    pointer: str,
    field: str,
    base_branch: str | None,
    sha: str,
) -> bool:
    """Return True only for exact pinned pre-squash release/2026-12-11 pointers."""
    if pointer != "/base_commit_sha" or field != "base_commit_sha":
        return False
    if not isinstance(base_branch, str) or not base_branch.strip():
        return False
    return (
        manifest,
        base_branch.strip(),
        sha,
    ) in _HISTORICAL_SQUASHED_RELEASE_BASE_COMMITS


def is_ancestor_of_declared_release_branch(
    git: Git,
    pointer: str,
    field: str,
    base_branch: str | None,
    sha: str,
) -> bool:
    """Return True when /base_commit_sha is an ancestor of its declared release/YYYY-MM-DD ref."""
    if pointer != "/base_commit_sha" or field != "base_commit_sha":
        return False
    if not isinstance(base_branch, str):
        return False
    branch = base_branch.strip()
    if not RELEASE_BRANCH_PATTERN.fullmatch(branch):
        return False
    resolver = getattr(git, "resolve_branch_ref", None)
    if resolver is None:
        return False
    branch_tip = resolver(branch)
    if branch_tip is None:
        return False
    return git.is_ancestor(sha, branch_tip) is True


@dataclass(frozen=True)
class Finding:
    line: str
    category: str

    @property
    def identity(self) -> str:
        return self.line


@dataclass
class Scan:
    manifests: int = 0
    recognized: int = 0
    declarations: int = 0
    excluded: int = 0
    valid: int = 0
    invalid: int = 0
    policy: int = 0
    incomplete: int = 0
    external: int = 0
    fatal: bool = False
    hard_fail: bool = False
    findings: list[Finding] | None = None
    external_findings: list[str] | None = None

    def __post_init__(self) -> None:
        if self.findings is None:
            self.findings = []
        if self.external_findings is None:
            self.external_findings = []

    def add(self, category: str, manifest: str, pointer: str, detail: str) -> None:
        line = f"{category} {manifest} :: {pointer} {detail}"
        self.findings.append(Finding(line=line, category=category))
        if category == "INVALID":
            self.invalid += 1
        elif category == "POLICY":
            self.policy += 1
        elif category == "INCOMPLETE":
            self.incomplete += 1

    def add_external(
        self,
        manifest: str,
        pointer: str,
        repository: str,
        sha: str,
    ) -> None:
        line = (
            f"EXTERNAL_REPOSITORY {manifest} :: {pointer} "
            f"repository={json_quote(repository)} sha={sha}"
        )
        self.external_findings.append(line)
        self.external += 1


class GitFailure(RuntimeError):
    """Git data required for the scan is unavailable."""


class Git:
    def __init__(self, root: Path):
        self.root = root

    def run(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        try:
            return subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise GitFailure(f"cannot execute git: {exc}") from exc

    def require(self, *args: str) -> bytes:
        result = self.run(*args)
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise GitFailure(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_target(self, value: str) -> str:
        if not isinstance(value, str) or not HEX40.fullmatch(value):
            raise GitFailure("--commit must be a full 40-character commit SHA")
        output = self.require(
            "rev-parse", "--verify", "--end-of-options", f"{value}^{{commit}}"
        )
        resolved = output.decode("ascii", "strict").strip()
        if not HEX40.fullmatch(resolved):
            raise GitFailure("--commit did not resolve to a full commit SHA")
        return resolved.lower()

    def is_shallow_or_partial(self) -> bool:
        shallow = self.require("rev-parse", "--is-shallow-repository")
        if shallow.decode("ascii", "strict").strip() == "true":
            return True

        partial = self.run("config", "--get", "extensions.partialClone")
        if partial.returncode == 0 and partial.stdout.strip():
            return True

        promisor = self.run(
            "config", "--get-regexp", r"^remote\..*\.promisor$"
        )
        if promisor.returncode == 0 and promisor.stdout.strip():
            return True

        return False

    def list_manifests(self, commit: str) -> list[str]:
        output = self.require(
            "ls-tree",
            "-r",
            "--name-only",
            "-z",
            commit,
            "--",
            MANIFEST_ROOT,
        )
        paths = [
            item.decode("utf-8", "strict")
            for item in output.split(b"\0")
            if item
        ]
        return sorted(
            path for path in paths
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )

    def read_blob(self, commit: str, path: str) -> bytes:
        return self.require("cat-file", "blob", f"{commit}:{path}")

    def object_type(self, sha: str) -> str | None:
        result = self.run("cat-file", "-t", sha)
        if result.returncode == 0:
            return result.stdout.decode("ascii", "strict").strip()
        return None

    def is_ancestor(self, ancestor: str, descendant: str) -> bool | None:
        result = self.run(
            "merge-base", "--is-ancestor", ancestor, descendant
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise GitFailure(
            detail or f"git merge-base --is-ancestor failed ({result.returncode})"
        )

    def resolve_branch_ref(self, branch: str) -> str | None:
        """Resolve origin/<branch> or local <branch> to a full commit SHA, or None if absent."""
        for ref in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}"):
            result = self.run(
                "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
            )
            if result.returncode == 0:
                resolved = result.stdout.decode("ascii", "strict").strip()
                if HEX40.fullmatch(resolved):
                    return resolved.lower()
        return None


def json_quote(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def normalize_repository(value: Any) -> str:
    """Return a normalized owner/repository identity.

    Strings are treated as repository identities. For mappings, name takes
    precedence and url is used only when name is unavailable.

    An absent, malformed, or unrecognizable repository declaration is treated
    as this repository. This deliberately fails closed: uncertainty must not
    silently exempt a pointer from validation against the local object database.
    """
    candidate: Any = value

    if isinstance(value, dict):
        candidate = value.get("name")
        if not isinstance(candidate, str) or not candidate.strip():
            candidate = value.get("url")

    if not isinstance(candidate, str) or not candidate.strip():
        return SELF_REPOSITORY

    candidate = candidate.strip()

    # Accept a plain owner/repository value.
    if (
        "/" in candidate
        and "://" not in candidate
        and "github.com" not in candidate.lower()
        and "@" not in candidate
    ):
        parts = candidate.strip("/").split("/")
        if len(parts) == 2 and all(parts):
            repository = parts[1].removesuffix(".git")
            return f"{parts[0]}/{repository}"

    # Accept GitHub HTTPS, SSH and git@ URL forms.
    match = GITHUB_REPOSITORY_URL.search(candidate)
    if match is not None:
        parts = match.group(1).strip("/").split("/")
        if len(parts) == 2 and all(parts):
            repository = parts[1].removesuffix(".git")
            return f"{parts[0]}/{repository}"

    # Also accept ordinary parsed GitHub URLs with a hostname.
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        parsed = None

    if parsed is not None and parsed.hostname:
        if parsed.hostname.lower() == "github.com":
            parts = parsed.path.strip("/").split("/")
            if len(parts) == 2 and all(parts):
                repository = parts[1].removesuffix(".git")
                return f"{parts[0]}/{repository}"

    return SELF_REPOSITORY


def is_self_repository(repository: str) -> bool:
    """Compare GitHub repository identities case-insensitively.

    Keep the original normalized spelling in `repository` for diagnostics.
    GitHub owner and repository names are case-insensitive identifiers.
    """
    return repository.casefold() == SELF_REPOSITORY.casefold()


def pointer_token(value: Any) -> str:
    return str(value).replace("~", "~0").replace("/", "~1")


def is_explanatory_field(name: str) -> bool:
    lowered = name.lower()
    return any(lowered.endswith(suffix) for suffix in EXCLUDED_SUFFIXES)


def looks_like_base_field(name: str) -> bool:
    lowered = name.lower()
    return (
        BASE_FIELD_HINT.search(lowered) is not None
        and ("base" in lowered)
        and (("sha" in lowered) or ("commit" in lowered))
    )


def walk_fields(
    node: Any,
    pointer: str = "",
):
    """Yield every mapping leaf that is a known or suspicious base field."""
    if isinstance(node, dict):
        for key, value in node.items():
            if pointer == "" and key in EXCLUDED_TOP_LEVEL_SUBTREES:
                continue
            token = pointer_token(key)
            child = f"{pointer}/{token}"
            if isinstance(key, str):
                if (
                    key in BASE_POINTER_FIELDS
                    or key == BASE_TREE_FIELD
                    or looks_like_base_field(key)
                ):
                    yield child, key, value
            yield from walk_fields(value, child)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_fields(value, f"{pointer}/{index}")


def parse_baseline(path: Path, root: Path) -> set[str]:
    if path.is_symlink():
        raise GitFailure(f"baseline must not be a symlink: {path}")

    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(root.resolve(strict=True))
        if not resolved.is_file():
            raise GitFailure(f"baseline is not a regular file: {path}")
        lines = resolved.read_text(encoding="utf-8").splitlines()
    except GitFailure:
        raise
    except (OSError, UnicodeError, ValueError) as exc:
        raise GitFailure(f"cannot read baseline {path}: {exc}") from exc

    entries: set[str] = set()
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith(BASELINE_PREFIXES) or " :: /" not in line:
            raise GitFailure(
                f"invalid baseline entry at line {number}: {line!r}"
            )
        if line in entries:
            raise GitFailure(
                f"duplicate baseline entry at line {number}: {line!r}"
            )
        entries.add(line)
    return entries


def inspect_pointer(
    git: Git,
    scan: Scan,
    manifest: str,
    pointer: str,
    field: str,
    value: Any,
    target: str,
    shallow_or_partial: bool,
    repository: str = SELF_REPOSITORY,
    base_branch: str | None = None,
) -> None:
    if is_explanatory_field(field):
        scan.excluded += 1
        return

    scan.recognized += 1

    if field not in BASE_POINTER_FIELDS and field != BASE_TREE_FIELD:
        scan.declarations += 1
        scan.add(
            "INVALID",
            manifest,
            pointer,
            f"reason=unsupported_base_field field={json_quote(field)}",
        )
        return

    scan.declarations += 1

    if not isinstance(value, str) or not value.strip():
        scan.add(
            "INVALID",
            manifest,
            pointer,
            f"reason=invalid_value_type value={json_quote(value)}",
        )
        return

    declared = value.strip()

    if declared.upper() in {
        "NOT_VERIFIED",
        "NOT_CAPTURED_IN_THIS_REGISTRATION_READ",
        "NOT_RECORDED",
        "NOT_AVAILABLE",
        "NOT_APPLICABLE",
    }:
        scan.add(
            "INCOMPLETE",
            manifest,
            pointer,
            f"reason=unverified_pointer_value value={json_quote(declared)}",
        )
        return

    if not HEX40.fullmatch(declared):
        scan.add(
            "INVALID",
            manifest,
            pointer,
            f"reason=sha_must_be_40_hex value={json_quote(declared)}",
        )
        return

    sha = declared.lower()

    if not is_self_repository(repository) and field != BASE_TREE_FIELD:
        object_type = git.object_type(sha)

        if object_type is None:
            if shallow_or_partial:
                scan.add(
                    "INCOMPLETE",
                    manifest,
                    pointer,
                    "reason=external_repository_object_unavailable_in_incomplete_object_database "
                    f"repository={json_quote(repository)} sha={sha}",
                )
            else:
                scan.add_external(manifest, pointer, repository, sha)
            return

        if object_type != "commit":
            scan.add(
                "INVALID",
                manifest,
                pointer,
                f"reason=object_is_not_commit object_type={object_type} "
                f"sha={sha}",
            )
            return

        try:
            ancestor = git.is_ancestor(sha, target)
        except GitFailure as exc:
            scan.add(
                "INCOMPLETE",
                manifest,
                pointer,
                f"reason=external_repository_ancestry_check_failed "
                f"detail={json_quote(str(exc))} sha={sha}",
            )
            return

        if ancestor is True:
            scan.add(
                "INVALID",
                manifest,
                pointer,
                f"reason=external_repository_sha_is_local_ancestor "
                f"repository={json_quote(repository)} sha={sha} "
                f"target={target}",
            )
            scan.hard_fail = True
            return

        if shallow_or_partial:
            scan.add(
                "INCOMPLETE",
                manifest,
                pointer,
                f"reason=external_repository_local_commit_ancestry_unproven "
                f"repository={json_quote(repository)} sha={sha} "
                f"target={target}",
            )
            return

        scan.add_external(manifest, pointer, repository, sha)
        return

    if not is_self_repository(repository):
        scan.add_external(manifest, pointer, repository, sha)
        return

    if field == BASE_TREE_FIELD:
        object_type = git.object_type(sha)
        if object_type is None:
            category = "INCOMPLETE" if shallow_or_partial else "INVALID"
            reason = (
                "object_missing_in_incomplete_object_database"
                if shallow_or_partial
                else "object_missing_in_complete_object_database"
            )
            scan.add(category, manifest, pointer, f"reason={reason} sha={sha}")
        else:
            scan.add(
                "INVALID",
                manifest,
                pointer,
                f"reason=tree_sha_is_not_a_commit_pointer "
                f"object_type={object_type} sha={sha}",
            )
        return

    object_type = git.object_type(sha)
    if object_type is None:
        if is_exempt_historical_squashed_release_base(
            manifest, pointer, field, base_branch, sha
        ):
            scan.valid += 1
            return
        category = "INCOMPLETE" if shallow_or_partial else "INVALID"
        reason = (
            "object_missing_in_incomplete_object_database"
            if shallow_or_partial
            else "object_missing_in_complete_object_database"
        )
        scan.add(category, manifest, pointer, f"reason={reason} sha={sha}")
        return

    if object_type != "commit":
        scan.add(
            "INVALID",
            manifest,
            pointer,
            f"reason=object_is_not_commit object_type={object_type} sha={sha}",
        )
        return

    try:
        ancestor = git.is_ancestor(sha, target)
    except GitFailure as exc:
        scan.add(
            "INCOMPLETE",
            manifest,
            pointer,
            f"reason=ancestry_check_failed detail={json_quote(str(exc))} sha={sha}",
        )
        return

    if ancestor is True:
        scan.valid += 1
        return

    if is_exempt_historical_squashed_release_base(
        manifest, pointer, field, base_branch, sha
    ):
        scan.valid += 1
        return

    try:
        release_ancestor = is_ancestor_of_declared_release_branch(
            git, pointer, field, base_branch, sha
        )
    except GitFailure as exc:
        scan.add(
            "INCOMPLETE",
            manifest,
            pointer,
            f"reason=ancestry_check_failed detail={json_quote(str(exc))} sha={sha}",
        )
        return

    if release_ancestor:
        scan.valid += 1
        return

    if shallow_or_partial:
        scan.add(
            "INCOMPLETE",
            manifest,
            pointer,
            f"reason=shallow_history_cannot_prove_ancestry sha={sha} target={target}",
        )
    else:
        scan.add(
            "POLICY",
            manifest,
            pointer,
            f"reason=commit_is_not_ancestor sha={sha} target={target}",
        )


def scan_commit(root: Path, commit: str) -> tuple[Scan, str]:
    git = Git(root)
    target = git.resolve_target(commit)
    shallow_or_partial = git.is_shallow_or_partial()
    manifests = git.list_manifests(target)

    if not manifests:
        raise GitFailure(
            f"no manifest.yaml files found under {MANIFEST_ROOT} at {target}"
        )

    scan = Scan(manifests=len(manifests))

    for manifest in manifests:
        try:
            raw = git.read_blob(target, manifest)
            document = yaml.safe_load(raw.decode("utf-8", "strict"))
        except (GitFailure, UnicodeError, yaml.YAMLError) as exc:
            scan.fatal = True
            scan.add(
                "INCOMPLETE",
                manifest,
                "/",
                f"reason=manifest_unreadable detail={json_quote(str(exc))}",
            )
            continue

        if not isinstance(document, dict):
            scan.fatal = True
            scan.add(
                "INCOMPLETE",
                manifest,
                "/",
                "reason=manifest_top_level_is_not_mapping",
            )
            continue

        repository = normalize_repository(document.get("repository"))
        raw_base_branch = document.get("base_branch")
        base_branch = (
            raw_base_branch.strip()
            if isinstance(raw_base_branch, str) and raw_base_branch.strip()
            else None
        )

        for pointer, field, value in walk_fields(document):
            if is_explanatory_field(field):
                scan.excluded += 1
                continue
            inspect_pointer(
                git,
                scan,
                manifest,
                pointer or "/",
                field,
                value,
                target,
                shallow_or_partial,
                repository,
                base_branch=base_branch,
            )

    scan.findings.sort(key=lambda finding: finding.line)
    scan.external_findings.sort()
    return scan, target


def print_scan(scan: Scan, target: str) -> None:
    for finding in scan.findings or []:
        print(finding.line)

    for line in scan.external_findings or []:
        print(line)

    print(
        "BASE POINTERS: "
        f"target={target} manifests={scan.manifests} "
        f"recognized={scan.recognized} declarations={scan.declarations} "
        f"excluded_note_source={scan.excluded} valid={scan.valid} "
        f"invalid={scan.invalid} policy={scan.policy} "
        f"incomplete={scan.incomplete} external={scan.external}"
    )


def compare_baseline(current: set[str], expected: set[str]) -> bool:
    additions = sorted(current - expected)
    stale = sorted(expected - current)

    for line in additions:
        print(f"BASELINE_NEW {line}")
    for line in stale:
        print(f"BASELINE_STALE {line}")

    return not additions and not stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--commit",
        required=True,
        help="full 40-character candidate commit SHA",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=DEFAULT_ROOT,
        help="repository root (default: script-derived repository root)",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        help="optional exact finding-set baseline; never modified",
    )
    args = parser.parse_args(argv)

    root = args.root.resolve()
    if not root.is_dir():
        print(f"INCOMPLETE: repository root does not exist: {root}", file=sys.stderr)
        return 2

    try:
        scan, target = scan_commit(root, args.commit)
        print_scan(scan, target)

        if scan.fatal:
            return 2

        current = {finding.identity for finding in scan.findings or []}

        if args.baseline is not None:
            baseline_path = (
                args.baseline
                if args.baseline.is_absolute()
                else root / args.baseline
            )
            expected = parse_baseline(baseline_path, root)
            matched = compare_baseline(current, expected)
            return 1 if scan.hard_fail or not matched else 0

        if scan.incomplete:
            return 2
        if scan.invalid or scan.policy:
            return 1
        return 0

    except (GitFailure, OSError, UnicodeError, ValueError) as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
