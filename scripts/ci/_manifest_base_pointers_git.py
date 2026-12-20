"""Git object-database and release-branch provenance helpers for check_manifest_base_pointers."""
from __future__ import annotations

import atexit
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("INCOMPLETE: PyYAML is required; install PyYAML==6.0.2", file=sys.stderr)
    raise SystemExit(2)

_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(text: str) -> Any:
    return yaml.load(text, Loader=_YAML_LOADER)


MANIFEST_ROOT = "14-ai-development/work-items"
HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
RELEASE_BRANCH_RE = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")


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
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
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
