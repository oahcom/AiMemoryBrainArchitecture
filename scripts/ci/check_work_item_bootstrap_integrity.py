#!/usr/bin/env python3
"""Bootstrap integrity gate for newly introduced work-item directories.

The gate validates results, never a marker: a ``bootstrap-generated: true``
field buys nothing if the metadata, the enums, the INDEX row, or the two
registration authorities disagree with the files.

Exit codes: 0 PASS; 1 VIOLATION; 2 INCOMPLETE (unreadable input).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = "14-ai-development/work-items"
INDEX_PATH = ROOT + "/INDEX.md"
AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
DOMAINS = {
    "agent-integration", "ai-development", "architecture", "consistency-recovery",
    "domain-model", "memory-brain", "memory-compiler", "memory-context",
    "memory-runtime", "protocol", "security-governance", "storage-index",
    "testing-acceptance",
}
ROLES = {
    "decision-record", "design-specification", "guide", "index",
    "normative-standard", "reference", "research", "review-report", "work-record",
}
SESSION_STATUSES = {"RECORDED", "NOT_RECORDED"}
IMPLEMENTATION_STATUSES = {
    "BLOCKED", "IMPLEMENTED", "IN_PROGRESS", "NOT_APPLICABLE", "NOT_STARTED",
}
REQUIRED_FILES = ("manifest.yaml", "prompt-v1.md", "session-evidence.md")


class Incomplete(Exception):
    pass


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def new_directories(root: Path, base: str, head: str) -> list[str]:
    result = git(root, "diff", "--name-only", "--diff-filter=A", base, head, "--", ROOT)
    if result.returncode:
        raise Incomplete("git diff failed: %s" % result.stderr.strip())
    directories = set()
    for path in result.stdout.splitlines():
        parts = path.split("/")
        if len(parts) >= 3 and AID_RE.match(parts[2]):
            directories.add("%s/%s" % (ROOT, parts[2]))
    return sorted(directories)


def front_matter(text: str) -> dict | None:
    if not text.startswith("---"):
        return None
    lines = text.splitlines()
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None
    try:
        loaded = yaml.safe_load("\n".join(lines[1:end]))
    except yaml.YAMLError:
        return None
    return loaded if isinstance(loaded, dict) else None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise Incomplete("cannot read %s: %s" % (path, exc))


def check_directory(root: Path, directory: str, *, repository: str,
                    pull_request: int | None) -> list[str]:
    import sys as _sys
    _sys.path.insert(0, str(root))
    from scripts.ci import claim_authority  # noqa: WPS433

    aid = directory.rsplit("/", 1)[-1]
    problems: list[str] = []
    target = root / directory

    for name in REQUIRED_FILES:
        if not (target / name).is_file():
            token = {
                "manifest.yaml": "MANIFEST",
                "prompt-v1.md": "PROMPT",
                "session-evidence.md": "SESSION_EVIDENCE",
            }[name]
            problems.append("BOOTSTRAP_%s_MISSING %s/%s" % (token, directory, name))
    if problems:
        return problems

    manifest_text = read_text(target / "manifest.yaml")
    try:
        manifest = yaml.safe_load(manifest_text)
    except yaml.YAMLError as exc:
        raise Incomplete("%s/manifest.yaml is unreadable: %s" % (directory, exc))
    if not isinstance(manifest, dict):
        raise Incomplete("%s/manifest.yaml is not a mapping" % directory)
    if manifest.get("work_item_id") != aid:
        problems.append(
            "BOOTSTRAP_AUTHORITY_MISMATCH %s/manifest.yaml declares %r"
            % (directory, manifest.get("work_item_id"))
        )
    metadata = manifest.get("document_metadata")
    if not isinstance(metadata, dict) or not metadata:
        problems.append("BOOTSTRAP_MANIFEST_METADATA_MISSING %s/manifest.yaml" % directory)
    else:
        problems.extend(_classification(directory, "manifest", metadata))

    for name in ("prompt-v1.md", "session-evidence.md"):
        block = front_matter(read_text(target / name))
        token = "PROMPT" if name == "prompt-v1.md" else "SESSION"
        if block is None or not isinstance(block.get("document_metadata"), dict):
            problems.append("BOOTSTRAP_%s_METADATA_MISSING %s/%s" % (
                token, directory, name))
            continue
        problems.extend(_classification(directory, name, block["document_metadata"]))

    session = manifest.get("session_evidence")
    if not isinstance(session, list) or not session or not isinstance(session[0], dict):
        problems.append("BOOTSTRAP_SESSION_STATUS_INVALID %s/session_evidence" % directory)
    elif session[0].get("session_reference_status") not in SESSION_STATUSES:
        problems.append(
            "BOOTSTRAP_SESSION_STATUS_INVALID %s/session_reference_status=%r"
            % (directory, session[0].get("session_reference_status"))
        )

    implementation = manifest.get("implementation")
    if not isinstance(implementation, dict) or implementation.get("status") not in IMPLEMENTATION_STATUSES:
        problems.append(
            "BOOTSTRAP_IMPLEMENTATION_STATUS_INVALID %s/implementation.status=%r"
            % (directory, (implementation or {}).get("status"))
        )

    claim = claim_authority.read_claim(root, aid)
    ledger = claim_authority.read_ledger_entry(root, aid)
    if claim is None or ledger is None:
        missing = "claim ref" if claim is None else "ledger entry"
        problems.append("BOOTSTRAP_DUAL_REGISTRATION_MISSING %s has no %s" % (aid, missing))
    else:
        owner = repository.split("/")[0]
        principal = (claim.get("claim") or {}).get("principal")
        if principal != owner or ledger.get("repository") != repository:
            problems.append(
                "BOOTSTRAP_AUTHORITY_MISMATCH %s claim principal=%r ledger repository=%r"
                % (aid, principal, ledger.get("repository"))
            )
        if ledger.get("status") in claim_authority.TOMBSTONE_STATUSES:
            problems.append("BOOTSTRAP_CLAIM_NOT_ACTIVE %s is %s" % (aid, ledger.get("status")))
        elif pull_request is not None and ledger.get("pull_request") != pull_request:
            problems.append(
                "BOOTSTRAP_PR_OWNER_MISMATCH %s ledger pull_request=%r expected=%r"
                % (aid, ledger.get("pull_request"), pull_request)
            )
        verdict = claim_authority.evaluate(
            claim, ledger, work_item_id=aid, repository=repository,
            pull_request=pull_request,
        )
        if verdict.code != claim_authority.READY:
            problems.append("BOOTSTRAP_AUTHORITY_MISMATCH %s: %s"
                            % (aid, "; ".join(verdict.reasons)))

    index = root / INDEX_PATH
    if not index.is_file():
        raise Incomplete("INDEX.md is missing")
    if "[%s](%s/manifest.yaml)" % (aid, aid) not in read_text(index):
        problems.append("BOOTSTRAP_INDEX_ENTRY_MISSING %s" % aid)
    return problems


def _classification(directory: str, source: str, metadata: dict) -> list[str]:
    problems = []
    if not isinstance(metadata.get("steward"), str) or not metadata.get("steward").strip():
        problems.append("BOOTSTRAP_CLASSIFICATION_INVALID %s/%s steward missing"
                        % (directory, source))
    if metadata.get("domain") not in DOMAINS:
        problems.append("BOOTSTRAP_CLASSIFICATION_INVALID %s/%s domain=%r"
                        % (directory, source, metadata.get("domain")))
    if metadata.get("role") not in ROLES:
        problems.append("BOOTSTRAP_CLASSIFICATION_INVALID %s/%s role=%r"
                        % (directory, source, metadata.get("role")))
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--base", default=None)
    parser.add_argument("--head", default=None)
    parser.add_argument("--paths", default=None,
                        help="comma-separated work-item directories to check")
    parser.add_argument("--registry-ref", default=None)
    parser.add_argument("--pull-request", type=int, default=None)
    parser.add_argument("--repository", default="oahcom/AiMemoryBrainArchitecture")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    try:
        if args.paths:
            directories = [p.strip() for p in args.paths.split(",") if p.strip()]
        else:
            if not args.base or not args.head:
                raise Incomplete("either --paths or both --base/--head are required")
            directories = new_directories(root, args.base, args.head)
        problems: list[str] = []
        for directory in directories:
            problems.extend(check_directory(
                root, directory, repository=args.repository,
                pull_request=args.pull_request,
            ))
    except Incomplete as exc:
        print("BOOTSTRAP INTEGRITY: INCOMPLETE (%s)" % exc)
        return 2

    if problems:
        for problem in problems:
            print("VIOLATION: %s" % problem)
        print("BOOTSTRAP INTEGRITY: VIOLATION (%d problem(s), %d director%s)"
              % (len(problems), len(directories),
                 "y" if len(directories) == 1 else "ies"))
        return 1
    print("BOOTSTRAP INTEGRITY: PASS (%d director%s)"
          % (len(directories), "y" if len(directories) == 1 else "ies"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
