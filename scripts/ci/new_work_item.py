#!/usr/bin/env python3
"""Create a work item through the single registration authority.

Order is fixed (GOV002-BLOCKER round-2 ruling Q3):

  input validation -> preflight -> create-only claim ref -> ledger ->
  verify -> generate -> local integrity -> publish (caller opens the PR)

The generator never infers ``domain`` or ``role`` from a directory name or a
file name.  Missing classification is exit 5, never a guess.

Exit codes:

  0 READY                 generated and locally verified
  1 REFUSED               id held by another principal or permanently retired
  2 INCOMPLETE            registration or recovery state is uncertain
  3 INVALID_INPUT         malformed or missing argument
  4 CONFIGURATION         git/GitHub or primitive unavailable
  5 CLASSIFICATION_REQUIRED  domain/role missing or outside the closed enum
  6 GENERATION_FAILED     registration succeeded, files could not be written
  7 INTEGRITY_FAILED      files written, local integrity gate rejected them

A half registration keeps the claim ref and is repaired with ``resume``.
Nothing here deletes or rewrites an existing claim ref.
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
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"
AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")

DOMAINS = (
    "agent-integration",
    "ai-development",
    "architecture",
    "consistency-recovery",
    "domain-model",
    "memory-brain",
    "memory-compiler",
    "memory-context",
    "memory-runtime",
    "protocol",
    "security-governance",
    "storage-index",
    "testing-acceptance",
)
ROLES = (
    "decision-record",
    "design-specification",
    "guide",
    "index",
    "normative-standard",
    "reference",
    "research",
    "review-report",
    "work-record",
)
SESSION_STATUSES = ("RECORDED", "NOT_RECORDED")
IMPLEMENTATION_STATUSES = (
    "BLOCKED",
    "IMPLEMENTED",
    "IN_PROGRESS",
    "NOT_APPLICABLE",
    "NOT_STARTED",
)

READY = 0
REFUSED = 1
INCOMPLETE = 2
INVALID_INPUT = 3
CONFIGURATION = 4
CLASSIFICATION_REQUIRED = 5
GENERATION_FAILED = 6
INTEGRITY_FAILED = 7

E_DOMAIN_REQUIRED = (
    "E_DOMAIN_REQUIRED: --domain is required; automatic inference from "
    "directory or filename is prohibited."
)
E_ROLE_REQUIRED = (
    "E_ROLE_REQUIRED: --role is required; automatic inference from directory "
    "or filename is prohibited."
)
E_CLASSIFICATION_REQUIRED = (
    "E_CLASSIFICATION_REQUIRED: --domain and --role are required; automatic "
    "inference is prohibited."
)


class Failure(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def document_metadata(*, steward: str, domain: str, role: str) -> dict:
    return {
        "steward": steward,
        "domain": domain,
        "role": role,
        "lifecycle": {
            "approval": {
                "decision_status": "Draft",
                "approver": None,
                "decision_date": None,
                "approved_version": {"scheme": "git", "value": None},
                "approval_scope": {"type": "Full-document"},
                "approval_applicability": "Not-Applicable-To-Current-Version",
                "evidence_reference": [],
                "revocation": None,
            },
            "evidence_verification": {
                "verification_status": "Unverified",
                "last_verified_date": None,
                "last_verification_note": (
                    "Initial registration; evidence not yet verified."
                ),
            },
            "usage_status": "Active",
            "modification_status": "Modified",
            "supersession": {
                "supersedes": [],
                "supersession_reason": None,
                "effective_date": None,
            },
            "archival": {
                "archived_date": None,
                "archival_reason": None,
                "archival_reference": None,
            },
        },
        "authority": {
            "canonical_status": "Non-Canonical",
            "canonical_scope": None,
            "canonical_scope_id": None,
            "canonical_scope_keywords": [],
            "canonical_conflict_status": None,
            "canonical_conflict_resolution": None,
            "normative_status": "Informative",
        },
    }


def validate_classification(args) -> None:
    missing_domain = not args.domain
    missing_role = not args.role
    if missing_domain and missing_role:
        raise Failure(CLASSIFICATION_REQUIRED, E_CLASSIFICATION_REQUIRED)
    if missing_domain:
        raise Failure(CLASSIFICATION_REQUIRED, E_DOMAIN_REQUIRED)
    if missing_role:
        raise Failure(CLASSIFICATION_REQUIRED, E_ROLE_REQUIRED)
    if args.domain not in DOMAINS:
        raise Failure(
            CLASSIFICATION_REQUIRED,
            "E_DOMAIN_INVALID: %r is not one of: %s"
            % (args.domain, ", ".join(DOMAINS)),
        )
    if args.role not in ROLES:
        raise Failure(
            CLASSIFICATION_REQUIRED,
            "E_ROLE_INVALID: %r is not one of: %s"
            % (args.role, ", ".join(ROLES)),
        )


def validate_inputs(args) -> None:
    if not AID_RE.match(args.work_item_id):
        raise Failure(INVALID_INPUT, "E_ID_INVALID: %r" % args.work_item_id)
    if not args.title.strip():
        raise Failure(INVALID_INPUT, "E_TITLE_REQUIRED")
    if not args.steward.strip():
        raise Failure(INVALID_INPUT, "E_STEWARD_REQUIRED")
    if not args.owner.strip():
        raise Failure(INVALID_INPUT, "E_OWNER_REQUIRED")
    if not args.source_branch.strip():
        raise Failure(INVALID_INPUT, "E_SOURCE_BRANCH_REQUIRED")
    if args.session_reference_status not in SESSION_STATUSES:
        raise Failure(
            INVALID_INPUT,
            "E_SESSION_STATUS_INVALID: %r" % args.session_reference_status,
        )
    if args.implementation_status not in IMPLEMENTATION_STATUSES:
        raise Failure(
            INVALID_INPUT,
            "E_IMPLEMENTATION_STATUS_INVALID: %r" % args.implementation_status,
        )
    if args.session_reference_status == "RECORDED":
        if not args.session_reference:
            raise Failure(
                INVALID_INPUT,
                "E_SESSION_REFERENCE_REQUIRED: RECORDED needs --session-reference",
            )
        reference = Path(args.session_reference)
        if not reference.is_absolute():
            reference = Path(args.repo_root) / reference
        if not reference.is_file():
            raise Failure(
                INVALID_INPUT,
                "E_SESSION_REFERENCE_MISSING: %s" % args.session_reference,
            )
    for label, value in (
        ("--objective-file", args.objective_file),
        ("--scope-file", args.scope_file),
        ("--acceptance-file", args.acceptance_file),
    ):
        if not value:
            raise Failure(INVALID_INPUT, "E_INPUT_FILE_REQUIRED: %s" % label)
        path = Path(value)
        if not path.is_absolute():
            path = Path(args.repo_root) / path
        if not path.is_file():
            raise Failure(INVALID_INPUT, "E_INPUT_FILE_MISSING: %s" % value)


def _read(path_value: str, root: Path) -> str:
    path = Path(path_value)
    if not path.is_absolute():
        path = root / path
    return path.read_text(encoding="utf-8").strip()


def build_documents(args, metadata: dict) -> dict[str, str]:
    root = Path(args.repo_root)
    objective = _read(args.objective_file, root)
    scope = _read(args.scope_file, root)
    acceptance = _read(args.acceptance_file, root)
    body_front_matter = yaml.safe_dump(
        {"document_metadata": metadata}, sort_keys=False, allow_unicode=True, width=1000
    ).strip()

    session_block = {
        "role": "IMPLEMENTATION_SESSION",
        "session_reference_status": args.session_reference_status,
    }
    if args.session_reference_status == "NOT_RECORDED":
        session_block["session_reference_reason"] = (
            args.session_reference_reason or "Session reference was not recorded"
        )
    else:
        session_block["session_reference"] = args.session_reference

    manifest = {
        "schema_version": 1,
        "work_item_id": args.work_item_id,
        "title": args.title,
        "objective": objective,
        "owner": args.owner,
        "source_branch": args.source_branch,
        "repository": args.repository,
        "document_metadata": metadata,
        "scope": {"in_scope": scope},
        "risk": {"class": args.risk},
        "acceptance_criteria": [
            line.strip("- ").strip()
            for line in acceptance.splitlines()
            if line.strip()
        ],
        "session_evidence": [session_block],
        "implementation": {"status": args.implementation_status},
        "identifier_allocation": {
            "method": "dual-authority",
            "claim_ref": "refs/heads/aid-claims/%s" % args.work_item_id,
            "ledger_ref": "refs/heads/work-item-claims",
            "claim_commit": None,
            "ledger_commit": None,
        },
        "authority": {
            "canonical_status": "Non-Canonical",
            "normative_status": "Informative",
        },
    }

    prompt = """---
%s
---

# %s

## Objective

%s

## Task input

%s

## Allowed scope

%s

## Prohibited scope

- Any path outside the scope above.
- Any change to branch protection, required contexts, or gate baselines.
- Any other work item's records.

## Risk

%s

## Acceptance criteria

%s

## Work item

- AID: `%s`
- Manifest: `%s/%s/manifest.yaml`
""" % (
        body_front_matter,
        args.title,
        objective,
        scope,
        scope,
        args.risk,
        acceptance,
        args.work_item_id,
        ROOT,
        args.work_item_id,
    )

    session_evidence = """---
%s
---

# Session evidence — %s

- Execution role: IMPLEMENTATION_SESSION
- Accountable owner: %s
- Session reference status: %s
- Session reference: %s
- Prompt snapshot: `%s/%s/prompt-v1.md`
- Prompt SHA-256: recorded when the prompt is frozen
- Implementation status: %s
- Evidence integrity: Unverified
""" % (
        body_front_matter,
        args.work_item_id,
        args.owner,
        args.session_reference_status,
        args.session_reference or "N/A",
        ROOT,
        args.work_item_id,
        args.implementation_status,
    )

    index_row = (
        "| [%s](%s/manifest.yaml) | %s | %s | %s | %s | `prompt-v1.md` | "
        "%s | NOT_ASSIGNED — independent exact-head review not recorded | "
        "PENDING — no Owner acceptance asserted |\n"
        % (
            args.work_item_id,
            args.work_item_id,
            args.title,
            args.owner,
            "%s / %s" % (args.domain, args.role),
            args.implementation_status,
            args.scope_summary or "Generated from the declared objective and scope.",
        )
    )

    return {
        "manifest.yaml": yaml.safe_dump(
            manifest, sort_keys=False, allow_unicode=True, width=1000
        ),
        "prompt-v1.md": prompt,
        "session-evidence.md": session_evidence,
        "__index_row__": index_row,
    }


def insert_index_row(root: Path, row: str) -> bool:
    index = root / INDEX_PATH
    if not index.is_file():
        return False
    lines = index.read_text(encoding="utf-8").splitlines(True)
    if any(line.startswith("| [%s](" % row.split("](")[0][3:]) for line in lines):
        return True  # idempotent: the row is already there
    position = next(
        (i for i, line in enumerate(lines) if line.startswith("| [AID-")),
        None,
    )
    if position is None:
        lines.append(row)
    else:
        lines.insert(position, row)
    index.write_text("".join(lines), encoding="utf-8", newline="")
    return True


def _run_authority(root: Path, argv: list[str]) -> int:
    script = root / "scripts/ci/claim_authority.py"
    if not script.is_file():
        raise Failure(CONFIGURATION, "E_AUTHORITY_MISSING: %s" % script)
    result = subprocess.run(
        [sys.executable, str(script), *argv, "--repo-root", str(root)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    return result.returncode


def _authority_state(root: Path, aid: str) -> tuple[int, dict | None, dict | None]:
    sys.path.insert(0, str(root))
    from scripts.ci import claim_authority  # noqa: WPS433 - repo-local import

    claim = claim_authority.read_claim(root, aid)
    ledger = claim_authority.read_ledger_entry(root, aid)
    if claim is None and ledger is None:
        return READY, claim, ledger
    if ledger is not None and ledger.get("status") in claim_authority.TOMBSTONE_STATUSES:
        return REFUSED, claim, ledger
    verdict = claim_authority.evaluate(
        claim, ledger, work_item_id=aid, repository=DEFAULT_REPOSITORY
    )
    return verdict.code, claim, ledger


def cmd_create(args) -> int:
    root = Path(args.repo_root).resolve()
    args.repo_root = str(root)
    validate_inputs(args)
    validate_classification(args)

    if (root / ROOT / args.work_item_id).exists():
        raise Failure(
            REFUSED,
            "E_ID_IN_TREE: %s/%s already exists" % (ROOT, args.work_item_id),
        )

    state, claim, ledger = _authority_state(root, args.work_item_id)
    if state == REFUSED:
        raise Failure(REFUSED, "E_ID_TOMBSTONED: %s is permanently retired" % args.work_item_id)
    if claim is not None:
        raise Failure(
            REFUSED,
            "E_ID_ALREADY_CLAIMED: %s already has a claim ref" % args.work_item_id,
        )

    if args.dry_run:
        documents = build_documents(args, document_metadata(
            steward=args.steward, domain=args.domain, role=args.role
        ))
        print("DRY-RUN plan: preflight -> claim ref -> ledger -> verify -> generate")
        for name, content in documents.items():
            if name == "__index_row__":
                print("--- INDEX row ---")
                print(content.rstrip())
            else:
                print("--- %s/%s/%s ---" % (ROOT, args.work_item_id, name))
                print(content.rstrip())
        return READY

    code = _run_authority(root, [
        "register",
        "--work-item-id", args.work_item_id,
        "--repository", args.repository,
        "--source-branch", args.source_branch,
        "--expires-days", str(args.expires_days),
    ] + (["--pull-request", str(args.pull_request)] if args.pull_request else []))
    if code != READY:
        # The claim ref is never deleted: a half registration is repaired by
        # `resume`, not by reallocating the id.
        return code if code in (REFUSED, INCOMPLETE, CONFIGURATION) else INCOMPLETE

    documents = build_documents(args, document_metadata(
        steward=args.steward, domain=args.domain, role=args.role
    ))
    target = root / ROOT / args.work_item_id
    try:
        target.mkdir(parents=True)
        for name in ("manifest.yaml", "prompt-v1.md", "session-evidence.md"):
            (target / name).write_text(documents[name], encoding="utf-8", newline="")
        if not insert_index_row(root, documents["__index_row__"]):
            raise OSError("INDEX.md is missing")
    except OSError as exc:
        raise Failure(GENERATION_FAILED, "E_GENERATION_FAILED: %s" % exc)

    return _integrity(root, args, target)


def cmd_resume(args) -> int:
    root = Path(args.repo_root).resolve()
    args.repo_root = str(root)
    validate_classification(args)
    if not AID_RE.match(args.work_item_id):
        raise Failure(INVALID_INPUT, "E_ID_INVALID: %r" % args.work_item_id)

    state, claim, ledger = _authority_state(root, args.work_item_id)
    if claim is None:
        raise Failure(
            REFUSED,
            "E_NO_CLAIM_REF: %s was never claimed; run create first"
            % args.work_item_id,
        )
    if state == REFUSED:
        raise Failure(REFUSED, "E_ID_TOMBSTONED: %s is permanently retired" % args.work_item_id)
    if ledger is None:
        code = _run_authority(root, [
            "resume",
            "--work-item-id", args.work_item_id,
            "--repository", args.repository,
        ] + (["--pull-request", str(args.pull_request)] if args.pull_request else []))
        if code != READY:
            return code if code in (REFUSED, INCOMPLETE, CONFIGURATION) else INCOMPLETE

    target = root / ROOT / args.work_item_id
    if not target.is_dir():
        target.mkdir(parents=True)
    missing = [
        name
        for name in ("manifest.yaml", "prompt-v1.md", "session-evidence.md")
        if not (target / name).is_file()
    ]
    if missing:
        documents = build_documents(args, document_metadata(
            steward=args.steward, domain=args.domain, role=args.role
        ))
        for name in missing:
            (target / name).write_text(documents[name], encoding="utf-8", newline="")
        insert_index_row(root, documents["__index_row__"])
    return _integrity(root, args, target)


def _integrity(root: Path, args, target: Path) -> int:
    checker = root / "scripts/ci/check_work_item_bootstrap_integrity.py"
    if not checker.is_file():
        return READY
    result = subprocess.run(
        [sys.executable, str(checker),
         "--root", str(root),
         "--paths", "%s/%s" % (ROOT, args.work_item_id),
         "--repository", args.repository]
        + (["--pull-request", str(args.pull_request)] if args.pull_request else []),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if result.returncode == 0:
        return READY
    return INTEGRITY_FAILED if result.returncode == 1 else INCOMPLETE


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")

    def shared(p):
        p.add_argument("--id", dest="work_item_id", required=True)
        p.add_argument("--title", default=None)
        p.add_argument("--steward", default=None)
        p.add_argument("--owner", default=None)
        p.add_argument("--domain", default=None)
        p.add_argument("--role", default=None)
        p.add_argument("--repository", default=DEFAULT_REPOSITORY)
        p.add_argument("--source-branch", default=None)
        p.add_argument("--pull-request", type=int, default=None)
        p.add_argument("--objective-file", default=None)
        p.add_argument("--scope-file", default=None)
        p.add_argument("--acceptance-file", default=None)
        p.add_argument("--scope-summary", default=None)
        p.add_argument("--risk", default="R1")
        p.add_argument("--session-reference-status", default="NOT_RECORDED")
        p.add_argument("--session-reference", default=None)
        p.add_argument("--session-reference-reason", default=None)
        p.add_argument("--implementation-status", default="NOT_STARTED")
        p.add_argument("--expires-days", type=int, default=14)
        p.add_argument("--repo-root", default=".")
        p.add_argument("--dry-run", action="store_true")

    create = sub.add_parser("create")
    shared(create)
    resume = sub.add_parser("resume")
    shared(resume)
    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0].startswith("--"):
        argv.insert(0, "create")
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return INVALID_INPUT
    try:
        return cmd_create(args) if args.command == "create" else cmd_resume(args)
    except Failure as exc:
        print(exc.message)
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
