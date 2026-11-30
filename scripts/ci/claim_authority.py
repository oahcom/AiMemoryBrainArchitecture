#!/usr/bin/env python3
"""Single public entry point for work-item id registration.

Two authorities must agree before an id may be used:

  ① ``refs/heads/aid-claims/<AID>`` -- create-only, the atomic race winner.
     Written by ``claim_work_item_id.py``, read by ``check_work_item_claims.py``.
  ② ``refs/heads/work-item-claims`` -- the ledger record (owner, PR, status
     history).  Written by ``claim_work_item.py``, read by
     ``check_work_item_uniqueness.py --registry-ref``.

Neither primitive can register the other, and a git ref update and a branch
push are not one transaction.  This module therefore composes the two
primitives instead of reimplementing either atomic step, and adds the two
things neither has:

  * an order that fails closed on a half registration (``register``), and
  * a read-only agreement verdict shared by the CLI and the PR preflight
    (``evaluate``).

Exit codes (GOV002-BLOCKER ruling Q1.4):

  0 READY                      both authorities agree
  1 REFUSED                    held by another principal or another pull request
  2 INCOMPLETE                 half registration, or an authority is unreadable
  3 CONFIGURATION              bad arguments or a missing primitive
  4 ID_ALREADY_PRESENT_IN_TREE the id already exists on the base tree

A half registration is *not* rolled back: deleting a claim ref that already
won the race would let a competing request take the same id.  Repair is
``resume``, which never reallocates the id and never resets the claim time.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
CLAIM_TRACKING_PREFIX = "refs/remotes/origin/aid-claims/"
CLAIM_HEADS_PREFIX = "refs/heads/aid-claims/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{aid}.yaml"
LEDGER_REF = "refs/remotes/origin/work-item-claims"
LEDGER_PATH = "14-ai-development/work-items/registry/work-item-claims.yaml"
MANIFEST_ROOT = "14-ai-development/work-items"
DEFAULT_REPOSITORY = "oahcom/AiMemoryBrainArchitecture"

READY = 0
REFUSED = 1
INCOMPLETE = 2
CONFIGURATION = 3
ALREADY_IN_TREE = 4

# Ledger status -> claim-record statuses that still describe the same holder.
# A claim stays CLAIMED while the ledger may have advanced to MERGED; the
# reverse never holds, so the map is deliberately one-directional.
STATUS_COMPATIBLE = {
    "CLAIMED": {"CLAIMED", "MERGED"},
    "MERGED": {"CLAIMED", "MERGED"},
    "ABANDONED": {"ABANDONED", "EXPIRED"},
    "EXPIRED": {"EXPIRED", "ABANDONED"},
    "WITHDRAWN_BEFORE_MERGE": {"CLAIMED", "MERGED"},
}

# Terminal correction (round-2 ruling Q1): the ledger entry leaves the active
# claim set, but the id is never reissued and the original evidence is kept.
TOMBSTONE_STATUSES = frozenset({"WITHDRAWN_BEFORE_MERGE"})


@dataclass
class Verdict:
    code: int
    label: str
    reasons: list[str] = field(default_factory=list)
    detail: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        payload = {"verdict": self.label, "exit": self.code, "reasons": self.reasons}
        payload.update(self.detail)
        return payload


def _status_of(entry: dict) -> str | None:
    value = entry.get("status")
    return value if isinstance(value, str) else None


def evaluate(
    claim: dict | None,
    ledger: dict | None,
    *,
    work_item_id: str,
    repository: str,
    pull_request: int | None = None,
) -> Verdict:
    """Compare the two authorities.  Pure: no git, no network, no writes."""
    reasons: list[str] = []
    if claim is None:
        reasons.append("CLAIM_REF_MISSING: no refs/heads/aid-claims/%s" % work_item_id)
    if ledger is None:
        reasons.append("LEDGER_ENTRY_MISSING: no ledger record for %s" % work_item_id)
    if claim is None and ledger is None:
        return Verdict(INCOMPLETE, "UNREGISTERED", reasons)
    if claim is None or ledger is None:
        # Exactly one side exists.  Ruling Q1.3: keep it, mark it, refuse to
        # treat it as registered, and repair through resume rather than delete.
        return Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", reasons)

    if claim.get("work_item_id") != work_item_id:
        reasons.append(
            "CLAIM_AID_MISMATCH: claim record declares %r"
            % (claim.get("work_item_id"),)
        )
    if ledger.get("work_item_id") != work_item_id:
        reasons.append(
            "LEDGER_AID_MISMATCH: ledger entry declares %r"
            % (ledger.get("work_item_id"),)
        )

    owner = repository.split("/")[0] if repository else ""
    principal = (claim.get("claim") or {}).get("principal")
    if owner and principal and principal != owner:
        reasons.append(
            "OWNER_MISMATCH: claim principal %r, repository owner %r"
            % (principal, owner)
        )
    ledger_repository = ledger.get("repository")
    if repository and ledger_repository and ledger_repository != repository:
        reasons.append(
            "REPOSITORY_MISMATCH: ledger %r, expected %r"
            % (ledger_repository, repository)
        )

    claim_pr = (claim.get("claim") or {}).get("pull_request_number")
    ledger_pr = ledger.get("pull_request")
    if claim_pr is not None and ledger_pr is not None:
        try:
            same_pr = int(claim_pr) == int(ledger_pr)
        except (TypeError, ValueError):
            same_pr = False
        if not same_pr:
            reasons.append(
                "PR_MISMATCH: claim record PR %r, ledger PR %r"
                % (claim_pr, ledger_pr)
            )
    elif pull_request is not None and ledger_pr is not None:
        try:
            if int(ledger_pr) != int(pull_request):
                reasons.append(
                    "PR_MISMATCH: ledger PR %r, requested PR %r"
                    % (ledger_pr, pull_request)
                )
        except (TypeError, ValueError):
            reasons.append("PR_UNREADABLE: ledger PR %r" % (ledger_pr,))

    claim_status = _status_of(claim)
    ledger_status = _status_of(ledger)
    if ledger_status not in STATUS_COMPATIBLE or claim_status is None:
        reasons.append(
            "STATUS_UNREADABLE: claim %r, ledger %r"
            % (claim_status, ledger_status)
        )
    elif claim_status not in STATUS_COMPATIBLE[ledger_status]:
        reasons.append(
            "STATUS_INCOMPATIBLE: claim %r, ledger %r"
            % (claim_status, ledger_status)
        )

    if ledger_status in TOMBSTONE_STATUSES:
        # The correction must be an append-only, evidence-backed history event;
        # a bare status edit is not a correction and must not read as VALID.
        events = [
            event
            for event in (ledger.get("history") or [])
            if isinstance(event, dict) and event.get("event") == ledger_status
        ]
        if not events:
            reasons.append(
                "TOMBSTONE_HISTORY_MISSING: %s is %s without a history event"
                % (work_item_id, ledger_status)
            )
        else:
            evidence = events[-1].get("evidence")
            if not events[-1].get("reason_code") or not isinstance(evidence, dict):
                reasons.append(
                    "TOMBSTONE_EVIDENCE_INCOMPLETE: %s history event lacks "
                    "reason_code or evidence" % work_item_id
                )
            elif evidence.get("main_contains_work_item") is not False:
                reasons.append(
                    "TOMBSTONE_MAIN_PRESENCE_UNPROVEN: %s withdrawal requires "
                    "evidence.main_contains_work_item: false" % work_item_id
                )

    detail = {}
    if ledger_status in TOMBSTONE_STATUSES:
        detail = {
            "historical_integrity": "VALID" if not reasons else "INCOMPLETE",
            "current_status": ledger_status,
            "reservation": "PERMANENTLY_RETIRED",
            "new_registration_eligible": False,
        }

    if reasons:
        return Verdict(INCOMPLETE, "INCONSISTENT", reasons, detail)
    if detail:
        return Verdict(READY, "TOMBSTONED", [], detail)
    return Verdict(READY, "READY")


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode:
        return None
    return result.stdout


def read_claim(root: Path, work_item_id: str) -> dict | None:
    ref = CLAIM_TRACKING_PREFIX + work_item_id
    path = RECORD_PATH_TEMPLATE.format(aid=work_item_id)
    document = _git(root, "show", "%s:%s" % (ref, path))
    if document is None:
        return None
    try:
        loaded = yaml.safe_load(document)
    except yaml.YAMLError:
        return None
    return loaded if isinstance(loaded, dict) else None


def read_ledger_entry(root: Path, work_item_id: str) -> dict | None:
    document = _git(root, "show", "%s:%s" % (LEDGER_REF, LEDGER_PATH))
    if document is None:
        return None
    try:
        loaded = yaml.safe_load(document)
    except yaml.YAMLError:
        return None
    claims = (loaded or {}).get("claims") if isinstance(loaded, dict) else None
    if not isinstance(claims, list):
        return None
    matching = [c for c in claims if isinstance(c, dict) and c.get("work_item_id") == work_item_id]
    return matching[0] if len(matching) == 1 else None


def read_ledger_document(root: Path) -> tuple[dict | None, str | None]:
    """Read the whole authoritative ledger document and its commit."""
    commit = _git(root, "rev-parse", "--verify", "%s^{commit}" % LEDGER_REF)
    if commit is None:
        return None, None
    document = _git(root, "show", "%s:%s" % (LEDGER_REF, LEDGER_PATH))
    if document is None:
        return None, commit.strip()
    try:
        loaded = yaml.safe_load(document)
    except yaml.YAMLError:
        return None, commit.strip()
    return (loaded if isinstance(loaded, dict) else None), commit.strip()


def cmd_correct(root: Path, args) -> int:
    """Append a terminal correction; never deletes a ref, a row, or a history."""
    if args.status not in TOMBSTONE_STATUSES:
        return _emit(
            Verdict(
                CONFIGURATION,
                "CONFIGURATION",
                ["unsupported --status %r; allowed: %s"
                 % (args.status, ", ".join(sorted(TOMBSTONE_STATUSES)))],
            ),
            args,
        )
    if not AID_RE.match(args.work_item_id):
        return _emit(Verdict(CONFIGURATION, "CONFIGURATION", ["AID format"]), args)

    claim = read_claim(root, args.work_item_id)
    if claim is None:
        return _emit(
            Verdict(
                INCOMPLETE,
                "INCOMPLETE",
                ["CLAIM_REF_MISSING: no refs/heads/aid-claims/%s"
                 % args.work_item_id],
            ),
            args,
        )
    claim_commit = _git(root, "rev-parse", CLAIM_TRACKING_PREFIX + args.work_item_id)
    claim_commit = claim_commit.strip() if claim_commit else None
    if args.expected_claim_commit and claim_commit != args.expected_claim_commit:
        return _emit(
            Verdict(
                REFUSED,
                "REFUSED",
                ["CLAIM_COMMIT_MISMATCH: expected %s, found %s"
                 % (args.expected_claim_commit, claim_commit)],
            ),
            args,
        )

    ledger_doc, ledger_commit = read_ledger_document(root)
    if ledger_doc is None or ledger_commit is None:
        return _emit(
            Verdict(
                INCOMPLETE,
                "INCOMPLETE",
                ["LEDGER_UNREADABLE: cannot read %s at %s" % (LEDGER_PATH, LEDGER_REF)],
            ),
            args,
        )
    entries = [
        entry
        for entry in ledger_doc.get("claims") or []
        if isinstance(entry, dict) and entry.get("work_item_id") == args.work_item_id
    ]
    if len(entries) != 1:
        return _emit(
            Verdict(
                INCOMPLETE,
                "INCOMPLETE",
                ["LEDGER_ENTRY_COUNT: %d entries for %s"
                 % (len(entries), args.work_item_id)],
            ),
            args,
        )
    entry = entries[0]
    if args.expected_pull_request is not None and entry.get("pull_request") != args.expected_pull_request:
        return _emit(
            Verdict(
                REFUSED,
                "REFUSED",
                ["LEDGER_PR_MISMATCH: expected %r, found %r"
                 % (args.expected_pull_request, entry.get("pull_request"))],
            ),
            args,
        )

    existing_events = [
        event
        for event in (entry.get("history") or [])
        if isinstance(event, dict) and event.get("event") == args.status
    ]
    if entry.get("status") in TOMBSTONE_STATUSES:
        if existing_events and existing_events[-1].get("reason_code") == args.reason_code:
            return _emit(_verdict(root, args), args)  # idempotent
        return _emit(
            Verdict(
                REFUSED,
                "REFUSED",
                ["TERMINAL_EVENT_CONFLICT: %s already has a different terminal event"
                 % args.work_item_id],
            ),
            args,
        )
    if entry.get("status") not in {"CLAIMED", "MERGED"}:
        return _emit(
            Verdict(
                REFUSED,
                "REFUSED",
                ["CLAIM_NOT_ACTIVE: %s is %r" % (args.work_item_id, entry.get("status"))],
            ),
            args,
        )

    if not args.evidence_file:
        return _emit(
            Verdict(CONFIGURATION, "CONFIGURATION", ["--evidence-file is required"]),
            args,
        )
    evidence_path = Path(args.evidence_file)
    if not evidence_path.is_absolute():
        evidence_path = root / evidence_path
    try:
        evidence = yaml.safe_load(evidence_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        return _emit(
            Verdict(CONFIGURATION, "CONFIGURATION", ["evidence file unreadable: %s" % exc]),
            args,
        )
    if not isinstance(evidence, dict):
        return _emit(Verdict(CONFIGURATION, "CONFIGURATION", ["evidence is not a mapping"]), args)
    problems = []
    if evidence.get("work_item_id") != args.work_item_id:
        problems.append("evidence work_item_id mismatch")
    if evidence.get("reason_code") != args.reason_code:
        problems.append("evidence reason_code mismatch")
    if evidence.get("present_in_main") is not False:
        problems.append("evidence present_in_main must be false")
    if args.require_main_absence:
        in_main = _git(
            root,
            "cat-file", "-e",
            "origin/main:%s/%s/manifest.yaml" % (MANIFEST_ROOT, args.work_item_id),
        )
        if in_main is not None:
            problems.append("ID_PRESENT_IN_MAIN: %s is already on origin/main" % args.work_item_id)
    if problems:
        return _emit(Verdict(REFUSED, "REFUSED", problems), args)

    event = {
        "event": args.status,
        "previous_status": entry.get("status"),
        "previous_pull_request": entry.get("pull_request"),
        "previous_owner_work_item": entry.get("owner_work_item"),
        "reason_code": args.reason_code,
        "evidence": {
            "claim_ref_commit": claim_commit,
            "source_branch": (claim.get("claim") or {}).get("source_branch"),
            "declared_pr_body_id": evidence.get("declared_pr_body_id"),
            "candidate_manifest_path": evidence.get(
                "candidate_manifest_path",
                "%s/%s/manifest.yaml" % (MANIFEST_ROOT, args.work_item_id),
            ),
            "main_contains_work_item": False,
        },
        "recorded_at": args.recorded_at or _now_iso(),
    }
    entry["status"] = args.status
    entry["updated_at"] = event["recorded_at"]
    entry["history"] = list(entry.get("history") or []) + [event]
    ledger_doc["registry"] = dict(ledger_doc.get("registry") or {})
    ledger_doc["registry"]["updated_at"] = event["recorded_at"]
    payload = yaml.safe_dump(
        ledger_doc, sort_keys=False, allow_unicode=True, width=1000
    ).encode("utf-8")

    if args.dry_run:
        sys.stdout.write(payload.decode("utf-8"))
        return 0

    commit = _commit_ledger(root, ledger_commit, payload,
                            "governance: withdraw %s before merge" % args.work_item_id)
    if commit is None:
        return _emit(
            Verdict(INCOMPLETE, "INCOMPLETE", ["LEDGER_COMMIT_FAILED"]), args
        )
    push = _git(root, "push", "--porcelain", "origin",
                "%s:refs/heads/work-item-claims" % commit)
    if push is None:
        return _emit(
            Verdict(INCOMPLETE, "INCOMPLETE", ["LEDGER_PUSH_FAILED: ref moved or push rejected"]),
            args,
        )
    return _emit(
        Verdict(
            READY,
            "TOMBSTONED",
            [],
            {"ledger_commit": commit, "current_status": args.status,
             "reservation": "PERMANENTLY_RETIRED",
             "new_registration_eligible": False},
        ),
        args,
    )


def _now_iso() -> str:
    import datetime

    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _commit_ledger(root: Path, base: str, payload: bytes, message: str) -> str | None:
    """Write one ledger blob through a scratch index and commit on ``base``."""
    import os
    import tempfile

    handle, scratch = tempfile.mkstemp(prefix="claim-authority-index-")
    os.close(handle)
    os.remove(scratch)
    env = dict(os.environ, GIT_INDEX_FILE=scratch)
    try:
        for argv in (
            ["read-tree", base],
            ["hash-object", "-w", "--stdin"],
        ):
            result = subprocess.run(
                ["git", "-C", str(root), *argv],
                input=payload if argv[0] == "hash-object" else None,
                capture_output=True,
                env=env,
            )
            if result.returncode:
                return None
            if argv[0] == "hash-object":
                blob = result.stdout.decode().strip()
        result = subprocess.run(
            ["git", "-C", str(root), "update-index", "--add", "--cacheinfo",
             "100644,%s,%s" % (blob, LEDGER_PATH)],
            capture_output=True, env=env,
        )
        if result.returncode:
            return None
        tree = subprocess.run(
            ["git", "-C", str(root), "write-tree"], capture_output=True, env=env
        )
        if tree.returncode:
            return None
        commit = subprocess.run(
            ["git", "-C", str(root), "commit-tree", tree.stdout.decode().strip(),
             "-p", base, "-m", message],
            capture_output=True,
        )
        if commit.returncode:
            return None
        return commit.stdout.decode().strip()
    finally:
        if os.path.exists(scratch):
            os.remove(scratch)


def _run(script: Path, argv: list[str]) -> int:
    try:
        result = subprocess.run(
            [sys.executable, str(script), *argv],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        print("PRIMITIVE_UNAVAILABLE: %s" % exc, file=sys.stderr)
        return CONFIGURATION
    if result.stdout:
        sys.stderr.write(result.stdout)
    return result.returncode


def _map_claim_ref_exit(code: int) -> int:
    # claim_work_item_id.py: 0 CLAIMED, 3 ALREADY_CLAIMED, 4 IN_TREE, 2 ERROR
    return {0: READY, 3: REFUSED, 4: ALREADY_IN_TREE, 2: INCOMPLETE}.get(code, INCOMPLETE)


def _map_ledger_exit(code: int) -> int:
    # claim_work_item.py: 0 CLAIMED, 1 REFUSED, 2 INCOMPLETE,
    # 3 LOST_THE_RACE, 4 CONFIGURATION
    return {0: READY, 1: REFUSED, 2: INCOMPLETE, 3: INCOMPLETE, 4: CONFIGURATION}.get(
        code, INCOMPLETE
    )


def _verdict(root: Path, args) -> Verdict:
    claim = read_claim(root, args.work_item_id)
    ledger = read_ledger_entry(root, args.work_item_id)
    return evaluate(
        claim,
        ledger,
        work_item_id=args.work_item_id,
        repository=args.repository,
        pull_request=args.pull_request,
    )


def cmd_verify(root: Path, args) -> int:
    return _emit(_verdict(root, args), args)


def cmd_register(root: Path, args) -> int:
    if not AID_RE.match(args.work_item_id):
        return _emit(Verdict(CONFIGURATION, "CONFIGURATION", ["AID format"]), args)
    if (root / MANIFEST_ROOT / args.work_item_id).is_dir():
        return _emit(
            Verdict(
                ALREADY_IN_TREE,
                "ID_ALREADY_PRESENT_IN_TREE",
                ["%s/%s already exists" % (MANIFEST_ROOT, args.work_item_id)],
            ),
            args,
        )

    existing = read_claim(root, args.work_item_id)
    if existing is not None:
        principal = (existing.get("claim") or {}).get("principal")
        if principal and principal != args.repository.split("/")[0]:
            return _emit(
                Verdict(
                    REFUSED,
                    "REFUSED",
                    ["CLAIM_HELD_BY_OTHER_PRINCIPAL: %r" % (principal,)],
                ),
                args,
            )
        # Same principal already won the race: resume instead of re-claiming.
        return cmd_resume(root, args)

    if args.no_write:
        return _emit(Verdict(READY, "PREFLIGHT_OK", []), args)

    claim_script = root / "scripts/ci/claim_work_item_id.py"
    ledger_script = root / "scripts/ci/claim_work_item.py"
    for script in (claim_script, ledger_script):
        if not script.is_file():
            return _emit(
                Verdict(CONFIGURATION, "CONFIGURATION", ["missing %s" % script]), args
            )

    claim_argv = [
        "claim",
        "--work-item-id", args.work_item_id,
        "--repository", args.repository,
        "--expires-days", str(args.expires_days),
    ]
    if args.source_branch:
        claim_argv += ["--source-branch", args.source_branch]
    code = _map_claim_ref_exit(_run(claim_script, claim_argv))
    if code != READY:
        return _emit(
            Verdict(code, "REFUSED" if code == REFUSED else "INCOMPLETE",
                    ["claim ref step returned %d" % code]),
            args,
        )

    ledger_argv = ["--id", args.work_item_id, "--repository", args.repository]
    if args.pull_request is not None:
        ledger_argv += ["--pull-request", str(args.pull_request)]
    if args.note:
        ledger_argv += ["--note", args.note]
    code = _map_ledger_exit(_run(ledger_script, ledger_argv))
    if code != READY:
        # The claim ref is kept on purpose (ruling Q1.3).  Report the half
        # registration so the caller repairs it with `resume`.
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", ["ledger step returned %d" % code]),
            args,
        )
    return _emit(_verdict(root, args), args)


def cmd_resume(root: Path, args) -> int:
    claim = read_claim(root, args.work_item_id)
    if claim is None:
        return _emit(
            Verdict(
                INCOMPLETE,
                "INCOMPLETE",
                ["CLAIM_REF_MISSING: nothing to resume; run register first"],
            ),
            args,
        )
    ledger = read_ledger_entry(root, args.work_item_id)
    if ledger is not None:
        return _emit(_verdict(root, args), args)

    principal = (claim.get("claim") or {}).get("principal")
    if principal and principal != args.repository.split("/")[0]:
        return _emit(
            Verdict(REFUSED, "REFUSED", ["CLAIM_HELD_BY_OTHER_PRINCIPAL: %r" % (principal,)]),
            args,
        )
    if args.no_write:
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", ["ledger entry missing"]), args
        )

    ledger_script = root / "scripts/ci/claim_work_item.py"
    if not ledger_script.is_file():
        return _emit(
            Verdict(CONFIGURATION, "CONFIGURATION", ["missing %s" % ledger_script]), args
        )
    ledger_argv = ["--id", args.work_item_id, "--repository", args.repository]
    if args.pull_request is not None:
        ledger_argv += ["--pull-request", str(args.pull_request)]
    if args.note:
        ledger_argv += ["--note", args.note]
    code = _map_ledger_exit(_run(ledger_script, ledger_argv))
    if code != READY:
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", ["ledger step returned %d" % code]),
            args,
        )
    return _emit(_verdict(root, args), args)


def _emit(verdict: Verdict, args) -> int:
    if getattr(args, "json", False):
        print(json.dumps(verdict.as_dict(), indent=2))
    else:
        print("VERDICT %s exit=%d" % (verdict.label, verdict.code))
        for reason in verdict.reasons:
            print("  " + reason)
        for key, value in verdict.detail.items():
            print("%s: %s" % (key, str(value).lower() if isinstance(value, bool) else value))
    return verdict.code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def shared(p, *, writes: bool) -> None:
        p.add_argument("--work-item-id", required=True)
        p.add_argument("--repository", default=DEFAULT_REPOSITORY)
        p.add_argument("--pull-request", type=int, default=None)
        p.add_argument("--repo-root", default=".")
        p.add_argument("--json", action="store_true")
        if writes:
            p.add_argument("--note", default=None)
            p.add_argument("--no-write", action="store_true")

    register = sub.add_parser("register", help="preflight, then register both authorities")
    shared(register, writes=True)
    register.add_argument("--source-branch", default=None)
    register.add_argument("--expires-days", type=int, default=14)

    resume = sub.add_parser("resume", help="repair a PARTIAL_REGISTRATION without reallocating")
    shared(resume, writes=True)

    verify = sub.add_parser("verify", help="read both authorities and report agreement")
    shared(verify, writes=False)

    correct = sub.add_parser(
        "correct",
        help="append an evidence-backed terminal correction (never releases the id)",
    )
    shared(correct, writes=False)
    correct.add_argument("--status", required=True)
    correct.add_argument("--reason-code", required=True)
    correct.add_argument("--evidence-file", required=True)
    correct.add_argument("--expected-claim-commit", default=None)
    correct.add_argument("--expected-pull-request", type=int, default=None)
    correct.add_argument("--require-main-absence", action="store_true")
    correct.add_argument("--dry-run", action="store_true")
    correct.add_argument("--recorded-at", default=None)

    args = parser.parse_args(argv)
    root = Path(args.repo_root).resolve()
    handler = {
        "register": cmd_register,
        "resume": cmd_resume,
        "verify": cmd_verify,
        "correct": cmd_correct,
    }[args.command]
    return handler(root, args)


if __name__ == "__main__":
    sys.exit(main())
