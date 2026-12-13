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
import atexit
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

try:
    import yaml
except ImportError:
    print("INCOMPLETE: PyYAML is required; install PyYAML==6.0.2", file=sys.stderr)
    raise SystemExit(2)

_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_YAML_LOADER)


DEFAULT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_ROOT = "14-ai-development/work-items"

SELF_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
RELEASE_BRANCH_RE = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")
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
        self._release_ref_cache: dict[str, str | None] = {}
        self._release_branches_cache: list[str] | None = None
        self._common_ancestor_cache: dict[tuple[str, str], bool] = {}
        self._object_type_cache: dict[str, str | None] = {}
        self._ancestor_cache: dict[tuple[str, str], bool] = {}
        self._manifest_pointer_cache: dict[
            tuple[str, str], tuple[str | None, str | None] | None
        ] = {}
        self._batch_proc: subprocess.Popen[bytes] | None = None
        self._batch_check_proc: subprocess.Popen[bytes] | None = None
        atexit.register(self.close)

    def close(self) -> None:
        for attr in ("_batch_proc", "_batch_check_proc"):
            proc = getattr(self, attr, None)
            setattr(self, attr, None)
            if proc is None:
                continue
            try:
                if proc.stdin is not None:
                    proc.stdin.close()
            except OSError:
                pass
            try:
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.terminate()
                    proc.wait(timeout=2)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            for pipe in (proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass

    def _ensure_batch(self) -> subprocess.Popen[bytes]:
        if self._batch_proc is not None and self._batch_proc.poll() is None:
            return self._batch_proc
        try:
            self._batch_proc = subprocess.Popen(
                ["git", "cat-file", "--batch"],
                cwd=self.root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise GitFailure(f"cannot execute git cat-file --batch: {exc}") from exc
        return self._batch_proc

    def _ensure_batch_check(self) -> subprocess.Popen[bytes]:
        if (
            self._batch_check_proc is not None
            and self._batch_check_proc.poll() is None
        ):
            return self._batch_check_proc
        try:
            self._batch_check_proc = subprocess.Popen(
                ["git", "cat-file", "--batch-check"],
                cwd=self.root,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise GitFailure(
                f"cannot execute git cat-file --batch-check: {exc}"
            ) from exc
        return self._batch_check_proc

    def _batch_read_blob(self, spec: str) -> bytes | None:
        if "\n" in spec or "\r" in spec:
            return None
        proc = self._ensure_batch()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            proc.stdin.write((spec + "\n").encode("utf-8"))
            proc.stdin.flush()
            header = proc.stdout.readline()
        except OSError as exc:
            self.close()
            raise GitFailure(f"cannot read Git blob {spec}: {exc}") from exc
        if not header:
            self.close()
            raise GitFailure(f"git cat-file --batch closed unexpectedly for {spec}")
        line = header.decode("utf-8", "replace").rstrip("\r\n")
        if line.endswith(" missing") or line.endswith(" ambiguous"):
            return None
        parts = line.split()
        if len(parts) < 3:
            raise GitFailure(f"unexpected git cat-file --batch header for {spec}: {line!r}")
        obj_type = parts[1]
        try:
            size = int(parts[2])
        except ValueError as exc:
            raise GitFailure(f"invalid blob size for {spec}: {line!r}") from exc
        data = proc.stdout.read(size)
        trailer = proc.stdout.read(1)
        if len(data) != size or trailer != b"\n":
            self.close()
            raise GitFailure(f"truncated git cat-file --batch payload for {spec}")
        if obj_type != "blob":
            return None
        return data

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
        spec = f"{commit}:{path}"
        data = self._batch_read_blob(spec)
        if data is None:
            raise GitFailure(f"git cat-file blob {spec} failed (missing or non-blob)")
        return data

    def object_type(self, sha: str) -> str | None:
        if sha in self._object_type_cache:
            return self._object_type_cache[sha]
        if "\n" in sha or "\r" in sha:
            return None
        proc = self._ensure_batch_check()
        assert proc.stdin is not None and proc.stdout is not None
        try:
            proc.stdin.write((sha + "\n").encode("utf-8"))
            proc.stdin.flush()
            header = proc.stdout.readline()
        except OSError as exc:
            self.close()
            raise GitFailure(f"git cat-file --batch-check failed: {exc}") from exc
        if not header:
            self.close()
            raise GitFailure(f"git cat-file --batch-check closed unexpectedly for {sha}")
        line = header.decode("utf-8", "replace").rstrip("\r\n")
        if line.endswith(" missing") or line.endswith(" ambiguous"):
            self._object_type_cache[sha] = None
            return None
        parts = line.split()
        obj_type = parts[1] if len(parts) >= 3 else None
        self._object_type_cache[sha] = obj_type
        return obj_type

    def is_ancestor(self, ancestor: str, descendant: str) -> bool | None:
        key = (ancestor, descendant)
        if key in self._ancestor_cache:
            return self._ancestor_cache[key]
        result = self.run(
            "merge-base", "--is-ancestor", ancestor, descendant
        )
        if result.returncode == 0:
            self._ancestor_cache[key] = True
            return True
        if result.returncode == 1:
            self._ancestor_cache[key] = False
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise GitFailure(
            detail or f"git merge-base --is-ancestor failed ({result.returncode})"
        )

    def resolve_release_branch(self, branch: str) -> str | None:
        if not RELEASE_BRANCH_RE.fullmatch(branch):
            return None
        if branch in self._release_ref_cache:
            return self._release_ref_cache[branch]

        resolved_commit: str | None = None
        ref = f"refs/remotes/origin/{branch}^{{commit}}"
        result = self.run("rev-parse", "--verify", "--end-of-options", ref)
        if result.returncode == 0:
            candidate = result.stdout.decode("ascii", "strict").strip()
            if HEX40.fullmatch(candidate):
                resolved_commit = candidate.lower()

        self._release_ref_cache[branch] = resolved_commit
        return resolved_commit

    def list_release_branches(self) -> list[str]:
        if self._release_branches_cache is not None:
            return self._release_branches_cache

        result = self.run(
            "for-each-ref",
            "--format=%(refname)",
            "refs/remotes/origin/release/",
        )
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise GitFailure(
                detail or f"git for-each-ref failed ({result.returncode})"
            )

        prefix = "refs/remotes/origin/"
        branches: set[str] = set()
        for raw_line in result.stdout.decode("utf-8", "replace").splitlines():
            ref = raw_line.strip()
            if ref.startswith(prefix):
                candidate = ref[len(prefix):]
                if RELEASE_BRANCH_RE.fullmatch(candidate):
                    branches.add(candidate)

        ordered = sorted(branches)
        self._release_branches_cache = ordered
        return ordered

    def has_common_ancestor(self, commit_a: str, commit_b: str) -> bool:
        key = (commit_a, commit_b)
        if key in self._common_ancestor_cache:
            return self._common_ancestor_cache[key]
        result = self.run("merge-base", commit_a, commit_b)
        if result.returncode == 0:
            self._common_ancestor_cache[key] = True
            return True
        if result.returncode == 1:
            self._common_ancestor_cache[key] = False
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise GitFailure(
            detail or f"git merge-base failed ({result.returncode})"
        )

    def read_manifest_base_pointer(
        self, commit: str, manifest: str
    ) -> tuple[str | None, str | None] | None:
        key = (commit, manifest)
        if key in self._manifest_pointer_cache:
            return self._manifest_pointer_cache[key]
        raw = self._batch_read_blob(f"{commit}:{manifest}")
        if raw is None:
            self._manifest_pointer_cache[key] = None
            return None
        try:
            document = _load_yaml(raw.decode("utf-8", "strict"))
        except (UnicodeError, yaml.YAMLError):
            self._manifest_pointer_cache[key] = None
            return None
        if not isinstance(document, dict):
            self._manifest_pointer_cache[key] = None
            return None
        raw_branch = document.get("base_branch")
        branch = (
            raw_branch.strip()
            if isinstance(raw_branch, str) and raw_branch.strip()
            else None
        )
        raw_sha = document.get("base_commit_sha")
        sha = (
            raw_sha.strip().lower()
            if isinstance(raw_sha, str) and HEX40.fullmatch(raw_sha.strip())
            else None
        )
        entry = (branch, sha)
        self._manifest_pointer_cache[key] = entry
        return entry


def _has_release_manifest_provenance(
    git: Git,
    release_tip: str,
    normalized_branch: str,
    sha: str,
    manifest: str,
) -> bool:
    """Verify exact `(normalized_branch, sha)` provenance at `manifest`.

    Checks the declared `refs/remotes/origin/release/YYYY-MM-DD` ref first,
    then any strict descendant `refs/remotes/origin/release/YYYY-MM-DD` ref
    that carries `release_tip` in its ancestry (e.g. a PR opened against
    release/D that landed on successor release/D+1 and was cherry-picked onto
    main). Local `refs/heads/release/*` branches are never trusted.
    """
    if git.read_manifest_base_pointer(release_tip, manifest) == (
        normalized_branch,
        sha,
    ):
        return True

    for candidate_branch in git.list_release_branches():
        if candidate_branch == normalized_branch:
            continue
        candidate_tip = git.resolve_release_branch(candidate_branch)
        if candidate_tip is None or candidate_tip == release_tip:
            continue
        if git.is_ancestor(release_tip, candidate_tip) is not True:
            continue
        if git.read_manifest_base_pointer(candidate_tip, manifest) == (
            normalized_branch,
            sha,
        ):
            return True

    return False


def is_verified_squashed_release_base(
    git: Git,
    manifest: str,
    pointer: str,
    field: str,
    base_branch: str | None,
    sha: str,
    target: str,
) -> bool:
    """Verify a non-ancestor /base_commit_sha via release/* squash provenance.

    Fail-closed invariants (all must hold):
    1. Only top-level `/base_commit_sha` (`field == "base_commit_sha"`).
    2. `base_branch` strictly matches `^release/\\d{4}-\\d{2}-\\d{2}$`.
    3. The declared remote release branch ref (`refs/remotes/origin/release/...`;
       local `refs/heads/release/...` branches are never trusted) resolves to
       a real commit sharing history with `target`.
    4. `sha` is a verified commit ancestor of that remote release branch ref.
    5. The declared remote release ref (or a strict descendant
       `refs/remotes/origin/release/YYYY-MM-DD` ref carrying `release_tip` as
       an ancestor) must itself record that exact `(base_branch, sha)` at
       `manifest`; newly invented or tampered unreachable pointers fail closed.

    Note: This checker verifies remote `origin/release/*` convergence pointers
    under CI-controlled checkout; GitHub Ruleset / branch-protection
    enforcement on `release/*` is a separate repository-administration boundary.
    """
    if pointer != "/base_commit_sha" or field != "base_commit_sha":
        return False
    if not isinstance(base_branch, str):
        return False
    normalized_branch = base_branch.strip()
    if not RELEASE_BRANCH_RE.fullmatch(normalized_branch):
        return False

    release_tip = git.resolve_release_branch(normalized_branch)
    if release_tip is None:
        return False

    if not git.has_common_ancestor(release_tip, target):
        return False

    if git.is_ancestor(sha, release_tip) is not True:
        return False

    return _has_release_manifest_provenance(
        git, release_tip, normalized_branch, sha, manifest
    )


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

    try:
        if is_verified_squashed_release_base(
            git,
            manifest,
            pointer,
            field,
            base_branch,
            sha,
            target,
        ):
            scan.valid += 1
            return
    except GitFailure as exc:
        scan.add(
            "INCOMPLETE",
            manifest,
            pointer,
            f"reason=release_provenance_check_failed detail={json_quote(str(exc))} sha={sha}",
        )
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
            document = _load_yaml(raw.decode("utf-8", "strict"))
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
