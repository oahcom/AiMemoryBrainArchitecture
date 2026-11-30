#!/usr/bin/env python3
"""Single public entry point for dual-authority work-item registration.

The create-only A ref is the allocation authority:
  refs/heads/aid-claims/<AID>

The B ledger is a projection and status-history authority:
  refs/heads/work-item-claims

Both records must bind the same Work Item ID and pull-request number. A
registration is READY only when both authorities are readable and agree.
A partial registration is retained and repaired through ``resume``; the
winning A claim is never deleted or reallocated.

Exit codes:
  0 READY
  1 REFUSED
  2 INCOMPLETE
  3 CONFIGURATION
  4 ID_ALREADY_PRESENT_IN_TREE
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

# The A claim and B ledger may differ in status only where the same
# reservation has progressed through its permitted lifecycle.
STATUS_COMPATIBLE = {
    "CLAIMED": {"CLAIMED", "MERGED"},
    "MERGED": {"CLAIMED", "MERGED"},
    "ABANDONED": {"ABANDONED", "EXPIRED"},
    "EXPIRED": {"EXPIRED", "ABANDONED"},
}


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


def _positive_int(value) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def evaluate(
    claim: dict | None,
    ledger: dict | None,
    *,
    work_item_id: str,
    repository: str,
    pull_request: int | None = None,
) -> Verdict:
    """Compare A and B without performing git, network, or write operations."""
    reasons: list[str] = []
    if claim is None:
        reasons.append("CLAIM_REF_MISSING: no refs/heads/aid-claims/%s" % work_item_id)
    if ledger is None:
        reasons.append("LEDGER_ENTRY_MISSING: no ledger record for %s" % work_item_id)
    if claim is None and ledger is None:
        return Verdict(INCOMPLETE, "UNREGISTERED", reasons)
    if claim is None or ledger is None:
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

    # A and B must both carry the PR binding. A missing A-side binding is
    # not repaired by a PR value found only in the B projection.
    claim_pr_raw = (claim.get("claim") or {}).get("pull_request_number")
    ledger_pr_raw = ledger.get("pull_request")
    claim_pr = _positive_int(claim_pr_raw)
    ledger_pr = _positive_int(ledger_pr_raw)

    if claim_pr is None:
        reasons.append(
            "CLAIM_PR_UNBOUND: claim record pull_request_number is missing or invalid"
        )
    if ledger_pr is None:
        reasons.append("LEDGER_PR_UNBOUND: ledger pull_request is missing or invalid")
    if claim_pr is not None and ledger_pr is not None and claim_pr != ledger_pr:
        reasons.append(
            "PR_MISMATCH: claim record PR %r, ledger PR %r"
            % (claim_pr_raw, ledger_pr_raw)
        )
    if pull_request is not None:
        requested_pr = _positive_int(pull_request)
        if requested_pr is None:
            reasons.append("REQUESTED_PR_INVALID: pull request must be a positive integer")
        else:
            if claim_pr is not None and claim_pr != requested_pr:
                reasons.append(
                    "CLAIM_PR_MISMATCH: claim PR %r, requested PR %r"
                    % (claim_pr_raw, requested_pr)
                )
            if ledger_pr is not None and ledger_pr != requested_pr:
                reasons.append(
                    "LEDGER_PR_MISMATCH: ledger PR %r, requested PR %r"
                    % (ledger_pr_raw, requested_pr)
                )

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

    if reasons:
        return Verdict(INCOMPLETE, "INCONSISTENT", reasons)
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
    matching = [
        item for item in claims
        if isinstance(item, dict) and item.get("work_item_id") == work_item_id
    ]
    return matching[0] if len(matching) == 1 else None


def _verdict(root: Path, args) -> Verdict:
    return evaluate(
        read_claim(root, args.work_item_id),
        read_ledger_entry(root, args.work_item_id),
        work_item_id=args.work_item_id,
        repository=args.repository,
        pull_request=args.pull_request,
    )


def _emit(verdict: Verdict, args) -> int:
    if getattr(args, "json", False):
        print(json.dumps(verdict.as_dict(), indent=2))
    else:
        print("VERDICT %s exit=%d" % (verdict.label, verdict.code))
        for reason in verdict.reasons:
            print("  " + reason)
        for key, value in verdict.detail.items():
            print("%s: %s" % (
                key, str(value).lower() if isinstance(value, bool) else value
            ))
    return verdict.code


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
    return {
        0: READY,
        3: REFUSED,
        4: ALREADY_IN_TREE,
        2: INCOMPLETE,
    }.get(code, INCOMPLETE)


def _map_ledger_exit(code: int) -> int:
    # claim_work_item.py: 0 CLAIMED, 1 REFUSED, 2 INCOMPLETE,
    # 3 LOST_THE_RACE, 4 CONFIGURATION
    return {
        0: READY,
        1: REFUSED,
        2: INCOMPLETE,
        3: INCOMPLETE,
        4: CONFIGURATION,
    }.get(code, INCOMPLETE)


def cmd_verify(root: Path, args) -> int:
    return _emit(_verdict(root, args), args)


def cmd_register(root: Path, args) -> int:
    if not AID_RE.fullmatch(args.work_item_id):
        return _emit(Verdict(CONFIGURATION, "CONFIGURATION", ["AID format"]), args)
    if _positive_int(args.pull_request) is None:
        return _emit(
            Verdict(CONFIGURATION, "CONFIGURATION", ["--pull-request is required and must be positive"]),
            args,
        )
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
                Verdict(REFUSED, "REFUSED", [
                    "CLAIM_HELD_BY_OTHER_PRINCIPAL: %r" % principal
                ]),
                args,
            )
        return cmd_resume(root, args)

    if args.no_write:
        return _emit(Verdict(READY, "PREFLIGHT_OK", []), args)

    claim_script = root / "scripts/ci/claim_work_item_id.py"
    ledger_script = root / "scripts/ci/claim_work_item.py"
    for script in (claim_script, ledger_script):
        if not script.is_file():
            return _emit(
                Verdict(CONFIGURATION, "CONFIGURATION", ["missing %s" % script]),
                args,
            )

    claim_argv = [
        "claim",
        "--work-item-id", args.work_item_id,
        "--repository", args.repository,
        "--expires-days", str(args.expires_days),
        "--pull-request", str(args.pull_request),
    ]
    if args.source_branch:
        claim_argv += ["--source-branch", args.source_branch]

    code = _map_claim_ref_exit(_run(claim_script, claim_argv))
    if code != READY:
        label = "REFUSED" if code == REFUSED else (
            "ID_ALREADY_PRESENT_IN_TREE" if code == ALREADY_IN_TREE else "INCOMPLETE"
        )
        return _emit(
            Verdict(code, label, ["claim ref step returned %d" % code]),
            args,
        )

    ledger_argv = [
        "--id", args.work_item_id,
        "--repository", args.repository,
        "--pull-request", str(args.pull_request),
    ]
    if args.note:
        ledger_argv += ["--note", args.note]
    code = _map_ledger_exit(_run(ledger_script, ledger_argv))
    if code != READY:
        return _emit(
            Verdict(
                INCOMPLETE,
                "PARTIAL_REGISTRATION",
                ["ledger step returned %d; A claim is retained for resume" % code],
            ),
            args,
        )
    return _emit(_verdict(root, args), args)


def cmd_resume(root: Path, args) -> int:
    claim = read_claim(root, args.work_item_id)
    if claim is None:
        return _emit(
            Verdict(INCOMPLETE, "INCOMPLETE", [
                "CLAIM_REF_MISSING: nothing to resume; run register first"
            ]),
            args,
        )

    claim_data = claim.get("claim") or {}
    principal = claim_data.get("principal")
    if principal and principal != args.repository.split("/")[0]:
        return _emit(
            Verdict(REFUSED, "REFUSED", [
                "CLAIM_HELD_BY_OTHER_PRINCIPAL: %r" % principal
            ]),
            args,
        )

    # The A record is immutable allocation evidence. Resume must use its
    # original PR binding and may not manufacture or replace that binding.
    bound_pr = _positive_int(claim_data.get("pull_request_number"))
    if bound_pr is None:
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", [
                "CLAIM_PR_UNBOUND: A claim has no valid pull_request_number; "
                "do not synthesize a new A binding during resume"
            ]),
            args,
        )
    requested_pr = _positive_int(args.pull_request) if args.pull_request is not None else bound_pr
    if requested_pr != bound_pr:
        return _emit(
            Verdict(REFUSED, "REFUSED", [
                "CLAIM_PR_MISMATCH: immutable A claim PR %r, requested PR %r"
                % (bound_pr, args.pull_request)
            ]),
            args,
        )

    ledger = read_ledger_entry(root, args.work_item_id)
    if ledger is not None:
        return _emit(_verdict(root, args), args)

    if args.no_write:
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", ["ledger entry missing"]),
            args,
        )

    ledger_script = root / "scripts/ci/claim_work_item.py"
    if not ledger_script.is_file():
        return _emit(
            Verdict(CONFIGURATION, "CONFIGURATION", ["missing %s" % ledger_script]),
            args,
        )

    ledger_argv = [
        "--id", args.work_item_id,
        "--repository", args.repository,
        "--pull-request", str(bound_pr),
    ]
    if args.note:
        ledger_argv += ["--note", args.note]
    code = _map_ledger_exit(_run(ledger_script, ledger_argv))
    if code != READY:
        return _emit(
            Verdict(INCOMPLETE, "PARTIAL_REGISTRATION", [
                "ledger step returned %d" % code
            ]),
            args,
        )
    return _emit(_verdict(root, args), args)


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

    resume = sub.add_parser("resume", help="repair a partial registration without reallocating")
    shared(resume, writes=True)

    verify = sub.add_parser("verify", help="read both authorities and report agreement")
    shared(verify, writes=False)

    args = parser.parse_args(argv)
    root = Path(args.repo_root).resolve()
    handler = {
        "register": cmd_register,
        "resume": cmd_resume,
        "verify": cmd_verify,
    }[args.command]
    return handler(root, args)


if __name__ == "__main__":
    sys.exit(main())
