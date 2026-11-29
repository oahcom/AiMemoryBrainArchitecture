#!/usr/bin/env python3
"""Verify that every newly introduced work-item id holds a valid claim ref.

This checker owns exactly one question: *outside* the candidate tree, does
another work item already own this id, and does this change hold a valid claim?
Inside-tree duplicate declarations stay with ``check_work_item_uniqueness.py``;
that rule is not reimplemented here (p76 section 5).

Verdicts (p76 section 4), never merged into one vague "duplicate":

  CLAIM_VALID    exit 0  ref, record, identity binding and status all valid
  UNCLAIMED_ID   exit 1  the candidate introduces an id with no claim ref
  CLAIM_INVALID  exit 1  the ref exists but the record cannot authorise this use
  INCOMPLETE     exit 2  refs could not be listed or read; uniqueness unproven

A 404, a network error or an API permission error is never interpreted as
"unclaimed": only a complete listing may produce UNCLAIMED_ID.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

import yaml

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
MANIFEST_ROOT = "14-ai-development/work-items"
MANIFEST_RE = re.compile(
    rf"^{MANIFEST_ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3}})/manifest\.ya?ml$"
)
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
TERMINAL_STATUSES = frozenset({"MERGED", "ABANDONED", "EXPIRED"})
TIMEOUT = 120

# Repository the checker reads. ``None`` means the current working directory;
# tests point it at a throwaway repository.
_GIT_CWD: str | None = None


def _git_command(args: tuple[str, ...]) -> list[str]:
    return ["git", "-C", _GIT_CWD, *args] if _GIT_CWD else ["git", *args]


class Incomplete(RuntimeError):
    """Uniqueness cannot be proven; the check must fail closed."""


def git(*args: str) -> str:
    try:
        result = subprocess.run(
            _git_command(args), capture_output=True, timeout=TIMEOUT, text=True, encoding="utf-8", errors="replace"
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Incomplete(f"git {' '.join(args)}: {type(exc).__name__}: {exc}") from exc
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} exited {result.returncode}: "
            f"{result.stderr.strip()}"
        )
    return result.stdout


def try_git(*args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            _git_command(args), capture_output=True, timeout=TIMEOUT, text=True, encoding="utf-8", errors="replace"
        )
    except (OSError, subprocess.SubprocessError):
        return None


def resolve(ref: str, label: str) -> str:
    if not ref:
        raise Incomplete(f"{label} ref is empty")
    return git("rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def list_claim_refs(remote: str) -> dict[str, str]:
    """Map AID -> ref object SHA. A failed listing is INCOMPLETE, never empty."""
    result = try_git("ls-remote", "--heads", remote, f"{CLAIM_REF_PREFIX}*")
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(
            f"cannot list {CLAIM_REF_PREFIX}* on {remote}: {detail or 'git ls-remote failed'}"
        )
    claims: dict[str, str] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith(CLAIM_REF_PREFIX):
            continue
        work_item_id = ref[len(CLAIM_REF_PREFIX):]
        if not AID_RE.match(work_item_id):
            raise Incomplete(f"claim ref {ref} does not carry an AID suffix")
        claims[work_item_id] = sha.strip()
    return claims


def fetch_claim_refs(remote: str, claims: dict[str, str]) -> None:
    if not claims:
        return
    result = try_git(
        "fetch",
        "--no-tags",
        "--quiet",
        remote,
        f"+{CLAIM_REF_PREFIX}*:refs/aid-claims-check/*",
    )
    if result is None or result.returncode:
        detail = "" if result is None else result.stderr.strip()
        raise Incomplete(f"cannot fetch claim refs from {remote}: {detail}")


def read_record(sha: str, work_item_id: str) -> tuple[dict | None, str]:
    """Return (record, reason). A missing or unreadable record is a violation."""
    path = RECORD_PATH_TEMPLATE.format(work_item_id=work_item_id)
    result = try_git("show", f"{sha}:{path}")
    if result is None or result.returncode:
        return None, f"claim ref {sha} carries no readable {path}"
    try:
        data = yaml.safe_load(result.stdout)
    except yaml.YAMLError as exc:
        return None, f"{path} at {sha} is not valid YAML: {exc}"
    if not isinstance(data, dict):
        return None, f"{path} at {sha} is not a mapping"
    return data, ""


def validate_record(
    record: dict,
    *,
    work_item_id: str,
    ref_sha: str,
    pull_request: int | None,
) -> list[str]:
    """Every reason this record cannot authorise the current change."""
    problems: list[str] = []
    if record.get("schema_version") != 1:
        problems.append(f"schema_version is {record.get('schema_version')!r}, expected 1")
    if record.get("work_item_id") != work_item_id:
        problems.append(
            f"record declares work_item_id {record.get('work_item_id')!r}, "
            f"ref suffix is {work_item_id!r}"
        )
    status = record.get("status")
    if status not in KNOWN_STATUSES:
        problems.append(f"status {status!r} is not one of {sorted(KNOWN_STATUSES)}")
    elif status in TERMINAL_STATUSES:
        problems.append(
            f"status {status} is a permanent tombstone; the id is never reissued"
        )

    claim = record.get("claim")
    if not isinstance(claim, dict):
        problems.append("claim block is missing or not a mapping")
        claim = {}
    for key in ("principal", "actor", "created_at", "expires_at", "nonce"):
        if not claim.get(key):
            problems.append(f"claim.{key} is missing")
    for key in ("created_at", "expires_at"):
        value = claim.get(key)
        if isinstance(value, str) and not re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$", value
        ):
            problems.append(f"claim.{key} {value!r} is not UTC RFC 3339")

    target = record.get("target")
    expected_manifest = f"{MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    if not isinstance(target, dict):
        problems.append("target block is missing or not a mapping")
    elif target.get("manifest_path") != expected_manifest:
        problems.append(
            f"target.manifest_path is {target.get('manifest_path')!r}, "
            f"expected {expected_manifest!r}"
        )

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        problems.append("provenance block is missing or not a mapping")
    else:
        declared = provenance.get("claim_commit")
        if declared not in (None, "SELF", ref_sha):
            problems.append(
                f"provenance.claim_commit {declared!r} neither SELF nor the ref "
                f"object SHA {ref_sha}"
            )

    bound = claim.get("pull_request_number")
    if bound is not None and pull_request is not None and bound != pull_request:
        problems.append(
            f"claim is bound to pull request {bound}, this change is {pull_request}"
        )
    return problems


def manifest_ids_at(tree: str) -> dict[str, str]:
    """Map AID -> manifest path for one tree."""
    listing = try_git(
        "ls-tree", "-r", "-z", "--name-only", "--full-tree", tree, "--", MANIFEST_ROOT
    )
    if listing is None or listing.returncode:
        raise Incomplete(f"cannot list {MANIFEST_ROOT} on {tree}")
    ids: dict[str, str] = {}
    for path in listing.stdout.split("\0"):
        if not path or not MANIFEST_RE.match(path):
            continue
        result = try_git("show", f"{tree}:{path}")
        if result is None or result.returncode:
            raise Incomplete(f"cannot read {path} on {tree}")
        try:
            data = yaml.safe_load(result.stdout)
        except yaml.YAMLError as exc:
            raise Incomplete(f"{path} on {tree} is not valid YAML: {exc}") from exc
        work_item_id = data.get("work_item_id") if isinstance(data, dict) else None
        if isinstance(work_item_id, str) and AID_RE.match(work_item_id):
            ids.setdefault(work_item_id, path)
    return ids


def changed_manifest_ids(base: str, head: str) -> dict[str, str]:
    """Ids introduced or re-identified by this change."""
    base_ids = manifest_ids_at(base)
    head_ids = manifest_ids_at(head)
    return {
        work_item_id: path
        for work_item_id, path in head_ids.items()
        if base_ids.get(work_item_id) != path
    }


def _check(
    *,
    base_ref: str,
    head_ref: str,
    remote: str,
    pull_request: int | None,
    verify_all: bool,
    repo: str | None = None,
) -> int:
    global _GIT_CWD
    _GIT_CWD = repo
    base = resolve(base_ref, "base")
    head = resolve(head_ref, "candidate")

    claims = list_claim_refs(remote)
    fetch_claim_refs(remote, claims)

    if verify_all:
        targets = manifest_ids_at(head)
    else:
        targets = changed_manifest_ids(base, head)

    violations: list[str] = []
    checked = 0
    for work_item_id, manifest_path in sorted(targets.items()):
        ref_sha = claims.get(work_item_id)
        if ref_sha is None:
            violations.append(
                f"UNCLAIMED_ID {work_item_id} ({manifest_path}): no "
                f"{CLAIM_REF_PREFIX}{work_item_id}; claim the id before adding "
                "the record"
            )
            continue
        record, reason = read_record(ref_sha, work_item_id)
        if record is None:
            violations.append(
                f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                f"commit={ref_sha}: {reason}"
            )
            continue
        problems = validate_record(
            record, work_item_id=work_item_id, ref_sha=ref_sha, pull_request=pull_request
        )
        if problems:
            violations.append(
                f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                f"commit={ref_sha}: {'; '.join(problems)}"
            )
            continue
        checked += 1

    if verify_all:
        for work_item_id in sorted(set(claims) - set(manifest_ids_at(head))):
            # A claim without a manifest is legal only for a tombstone.
            record, reason = read_record(claims[work_item_id], work_item_id)
            if record is None:
                violations.append(
                    f"CLAIM_INVALID {work_item_id} ref={CLAIM_REF_PREFIX}{work_item_id} "
                    f"commit={claims[work_item_id]}: {reason}"
                )

    summary = (
        f"base={base} head={head} claim_refs={len(claims)} "
        f"checked={checked} violations={len(violations)} "
        f"mode={'verify-all' if verify_all else 'changed'}"
    )
    if violations:
        for violation in violations:
            print(f"VIOLATION: {violation}")
        print(f"WORK ITEM ID CLAIM: VIOLATION ({summary})")
        return 1
    print(f"WORK ITEM ID CLAIM: PASS ({summary})")
    return 0


def check(**kwargs) -> int:
    try:
        return _check(**kwargs)
    except Incomplete as exc:
        print(f"WORK ITEM ID CLAIM: INCOMPLETE ({exc})")
        return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--head-ref", default="HEAD")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--pull-request", type=int, default=None)
    parser.add_argument("--repository", default=None)
    parser.add_argument("--verify-all", action="store_true")
    parser.add_argument("--repo", default=None, help="repository to inspect")
    args = parser.parse_args(argv)

    if args.pull_request is not None and not args.repository:
        print(
            "WORK ITEM ID CLAIM: INCOMPLETE (--pull-request requires --repository)"
        )
        return 2
    try:
        return check(
            base_ref=args.base_ref,
            head_ref=args.head_ref,
            remote=args.remote,
            pull_request=args.pull_request,
            verify_all=args.verify_all,
            repo=args.repo,
        )
    except Incomplete as exc:
        print(f"WORK ITEM ID CLAIM: INCOMPLETE ({exc})")
        return 2


if __name__ == "__main__":
    sys.exit(main())
