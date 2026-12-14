#!/usr/bin/env python3
"""Allocate a work-item id: the A claim ref plus its B ledger projection.

A (``refs/heads/aid-claims/<AID>``) is the only allocation authority: exactly
one create-only ``POST /git/refs`` returns 201. B (the ``work-item-claims``
ledger) is a read-only projection of A and a historical reservation record; it
can never allocate a new id. This tool is the single controlled writer that
performs both steps in order (DUAL-AUTHORITY Q2, option (b)):

  1. read A/B/D and validate the request (delegated to ``claim_work_item_id.py``);
  2. POST the create-only A ref; 201 means allocated, 409/422 means refused;
  3. only after a 201, append the B projection row with a CAS push;
  4. re-read both sides; only then report READY.

There is no cross-ref transaction on GitHub, so this is a saga. A 201 is never
rolled back because B failed; the only repair is a retried projection.

Exit codes: 0 CLAIMED (A+B verified); 1 REFUSED (A already holds the id, or the
id is already in the base tree); 2 INCOMPLETE (A undecided, or A claimed but the
B projection is pending); 3 CONFLICT (A/B identity or projection conflict, never
overwritten); 4 CONFIGURATION.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys

import yaml

from claim_work_item_id import UNBOUND_CLAIM_PROBLEM

REGISTRY = "14-ai-development/work-items/registry/work-item-claims.yaml"
REF = "refs/heads/work-item-claims"
ID_RE = re.compile(r"^AID-[0-9]{4}-[0-9]{3,4}$")
A_TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claim_work_item_id.py")
A_TOOL_ENV = "AID_CLAIM_TOOL"
PROJECTION_RETRIES = 5


class Incomplete(RuntimeError):
    pass


class Conflict(RuntimeError):
    pass


class Configuration(RuntimeError):
    pass


def git(*args: str, input_bytes: bytes | None = None):
    return subprocess.run(["git", *args], input=input_bytes, capture_output=True)


def must(*args: str, input_bytes: bytes | None = None) -> bytes:
    result = git(*args, input_bytes=input_bytes)
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(moment: dt.datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def load_ledger(commit: str, registry: str) -> dict:
    """Read the ledger from one commit; absent means an empty v2 document."""
    probe = git("cat-file", "-e", f"{commit}:{registry}")
    if probe.returncode:
        return {
            "schema_version": 2,
            "registry": {
                "repository": None,
                "canonical_branch": "work-item-claims",
                "canonical_path": registry,
                "policy": "a-authority-b-projection",
            },
            "claims": [],
        }
    raw = must("show", f"{commit}:{registry}")
    try:
        data = yaml.safe_load(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - unreadable ledger is INCOMPLETE
        raise Incomplete(f"{registry} on {commit} is unreadable: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") not in (1, 2):
        raise Incomplete(f"{registry} on {commit} is not a supported ledger")
    if not isinstance(data.get("claims"), list):
        raise Incomplete(f"{registry} on {commit} has no claims list")
    for entry in data["claims"]:
        if not isinstance(entry, dict):
            raise Incomplete(
                f"{registry} on {commit} contains a non-mapping claim entry"
            )
    data.setdefault("registry", {})
    data["registry"].setdefault("canonical_branch", "work-item-claims")
    data["registry"].setdefault("canonical_path", registry)
    data["registry"].setdefault("policy", "a-authority-b-projection")
    return data


def run_a_claim(args) -> tuple[int, dict]:
    """Step 1-2: delegate the only allocation to the A create-only writer."""
    tool = os.environ.get(A_TOOL_ENV) or A_TOOL
    command = [
        sys.executable,
        tool,
        "claim",
        "--work-item-id",
        args.id,
        "--source-branch",
        args.source_branch,
        "--expires-days",
        str(args.expires_days),
        "--repository",
        args.repository,
        "--json",
    ]
    if args.pull_request is not None:
        command.extend(["--pull-request", str(args.pull_request)])
    if args.issue is not None:
        command.extend(["--issue", str(args.issue)])
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    try:
        report = json.loads(result.stdout)
    except Exception as exc:  # noqa: BLE001 - no verdict without a report
        raise Incomplete(
            f"A claim tool returned no parseable JSON: {exc}; "
            f"exit={result.returncode}; stderr={result.stderr.strip()}"
        ) from exc
    if not isinstance(report, dict):
        raise Incomplete(f"A claim tool returned {type(report).__name__}, not an object")
    return result.returncode, report


def project_a_claim(args, report: dict) -> None:
    """Step 3: append the B projection row for an A claim that already won.

    Idempotent: the same A ref SHA never adds a second row. A conflicting
    existing row raises Conflict, never overwritten. A non-fast-forward push is
    retried by re-reading the ledger; A is never contacted again.
    """
    work_item_id = args.id
    claim_commit = report.get("claim_commit")
    if not claim_commit:
        raise Incomplete("A reported CLAIMED without a claim_commit")
    claim_ref = f"refs/heads/aid-claims/{work_item_id}"

    for _attempt in range(PROJECTION_RETRIES):
        fetch = git("fetch", "origin", f"+{args.ref}:{args.ref}")
        if fetch.returncode:
            stderr = fetch.stderr.decode("utf-8", "replace")
            if "couldn't find remote ref" not in stderr:
                raise Incomplete(f"cannot fetch {args.ref}: {stderr.strip()}")
        exists = git("rev-parse", "--verify", f"{args.ref}^{{commit}}")
        if exists.returncode:
            # A ledger ref that does not exist yet is bootstrapped from main;
            # this is the only case where the projection creates the ref.
            git("fetch", "origin", "main")
            base = must("rev-parse", "--verify", "origin/main^{commit}").decode().strip()
        else:
            base = exists.stdout.decode().strip()
        data = load_ledger(base, args.registry)

        matches = [
            c for c in data["claims"] if c.get("work_item_id") == work_item_id
        ]
        if len(matches) > 1:
            raise Conflict(
                f"ledger holds {len(matches)} rows for {work_item_id}; a duplicate "
                "projection is data corruption and must be fixed by hand"
            )
        if matches:
            row = matches[0]
            reservation = row.get("reservation")
            reservation = reservation if isinstance(reservation, dict) else {}
            expected_fields = {
                "reservation.ref": (reservation.get("ref"), claim_ref),
                "reservation.ref_commit_sha": (reservation.get("ref_commit_sha"), claim_commit),
                "pull_request": (row.get("pull_request"), args.pull_request),
                "repository": (row.get("repository"), args.repository),
                "owner_work_item": (row.get("owner_work_item"), work_item_id),
                "status": (row.get("status"), "CLAIMED"),
            }
            mismatches = [
                f"{field}={actual!r} (expected {expected!r})"
                for field, (actual, expected) in expected_fields.items()
                if actual != expected
            ]
            if not mismatches:
                return  # idempotent: the projection already matches A
            raise Conflict(
                f"ledger already holds {work_item_id} with conflicting projection fields: "
                f"{', '.join(mismatches)}; refusing to overwrite an existing row "
                f"with A ref {claim_ref} @ {claim_commit}"
            )

        stamp = iso(now_utc())
        data["claims"].append(
            {
                "work_item_id": work_item_id,
                "status": "CLAIMED",
                "repository": args.repository,
                "pull_request": args.pull_request,
                "owner_work_item": work_item_id,
                "claimed_at": stamp,
                "updated_at": stamp,
                "head_sha": None,
                "merge_commit_sha": None,
                "reservation": {
                    "method": "migration",
                    "ref": claim_ref,
                    "ref_commit_sha": claim_commit,
                },
                "evidence": [
                    {
                        "type": "aid-claim-ref",
                        "reference": claim_ref,
                        "description": (
                            f"A create-only claim {claim_commit} projected into the "
                            "ledger; the ledger does not allocate"
                        ),
                    }
                ],
            }
        )
        data["claims"].sort(key=lambda c: str(c.get("work_item_id")))
        data["schema_version"] = 2
        data["registry"]["repository"] = args.repository
        data["registry"]["updated_at"] = stamp
        data["registry"].setdefault("created_at", stamp)
        payload = yaml.safe_dump(
            data, sort_keys=False, allow_unicode=True, width=1000
        ).encode("utf-8")

        scratch = os.path.join(
            os.environ.get("TEMP", "/tmp"), f"projection-index-{os.getpid()}"
        )
        env = {"GIT_INDEX_FILE": scratch}
        full_env = dict(os.environ, **env)
        try:
            read = subprocess.run(
                ["git", "read-tree", base], capture_output=True, env=full_env
            )
            if read.returncode:
                raise Incomplete(read.stderr.decode("utf-8", "replace").strip())
            blob = subprocess.run(
                ["git", "hash-object", "-w", "--stdin"],
                input=payload,
                capture_output=True,
                env=full_env,
            )
            if blob.returncode:
                raise Incomplete(blob.stderr.decode("utf-8", "replace").strip())
            update = subprocess.run(
                [
                    "git",
                    "update-index",
                    "--add",
                    "--cacheinfo",
                    f"100644,{blob.stdout.decode().strip()},{args.registry}",
                ],
                capture_output=True,
                env=full_env,
            )
            if update.returncode:
                raise Incomplete(update.stderr.decode("utf-8", "replace").strip())
            tree = subprocess.run(
                ["git", "write-tree"], capture_output=True, env=full_env
            )
            if tree.returncode:
                raise Incomplete(tree.stderr.decode("utf-8", "replace").strip())
            commit = subprocess.run(
                [
                    "git",
                    "commit-tree",
                    tree.stdout.decode().strip(),
                    "-p",
                    base,
                    "-m",
                    f"project: {work_item_id} from A claim {claim_commit}\n",
                ],
                capture_output=True,
            )
            if commit.returncode:
                raise Incomplete(commit.stderr.decode("utf-8", "replace").strip())
        finally:
            if os.path.exists(scratch):
                os.remove(scratch)

        push = git(
            "push", "--porcelain", "origin",
            f"{commit.stdout.decode().strip()}:{args.ref}",
        )
        if push.returncode:
            # Non-fast-forward: another projection moved the ref. Re-read and
            # rebuild; never touch A again.
            continue
        return
    raise Incomplete(
        f"B projection for {work_item_id} could not be pushed after "
        f"{PROJECTION_RETRIES} attempts; A remains the allocated authority"
    )


def load_existing_a_claim(args) -> dict:
    """Read an existing A claim for projection repair; never allocate A.

    The A ref is the authority. Its actual ref object SHA, not a caller-
    supplied SHA or a B ledger value, is used for the projection.
    """
    claim_ref = f"refs/heads/aid-claims/{args.id}"
    local_ref = f"refs/aid-claims-repair/{args.id}"
    record_path = f"scripts/ci/aid-claims/records/{args.id}.yaml"

    must(
        "fetch",
        "--no-tags",
        "origin",
        f"+{claim_ref}:{local_ref}",
    )
    claim_commit = must(
        "rev-parse", "--verify", f"{local_ref}^{{commit}}"
    ).decode("utf-8", "strict").strip()

    raw = must("show", f"{claim_commit}:{record_path}")
    try:
        record = yaml.safe_load(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - no projection without valid A
        raise Incomplete(
            f"A claim {claim_ref} is not valid YAML: {exc}"
        ) from exc

    if not isinstance(record, dict):
        raise Incomplete(f"A claim {claim_ref} is not a mapping")
    if record.get("schema_version") != 1:
        raise Incomplete(
            f"A claim {claim_ref} has unsupported schema_version "
            f"{record.get('schema_version')!r}"
        )
    if record.get("work_item_id") != args.id:
        raise Conflict(
            f"A claim {claim_ref} declares "
            f"{record.get('work_item_id')!r}, expected {args.id}"
        )
    if record.get("status") != "CLAIMED":
        raise Incomplete(
            f"A claim {claim_ref} has status "
            f"{record.get('status')!r}; only CLAIMED can be projected"
        )

    claim = record.get("claim")
    if not isinstance(claim, dict):
        raise Incomplete(f"A claim {claim_ref} has no claim mapping")

    recorded_pr = claim.get("pull_request_number")
    if recorded_pr is not None and (
        isinstance(recorded_pr, bool) or not isinstance(recorded_pr, int) or recorded_pr <= 0
    ):
        raise Incomplete(
            f"A claim {claim_ref} has invalid pull_request_number "
            f"{recorded_pr!r}"
        )

    if args.pull_request is not None and args.pull_request != recorded_pr:
        raise Conflict(
            f"A claim {claim_ref} belongs to pull request "
            f"{recorded_pr!r}, not requested pull request "
            f"{args.pull_request}"
        )

    recorded_issue = claim.get("issue_number")
    if recorded_issue is not None and (
        isinstance(recorded_issue, bool)
        or not isinstance(recorded_issue, int)
        or recorded_issue <= 0
    ):
        raise Incomplete(
            f"A claim {claim_ref} has invalid issue_number {recorded_issue!r}"
        )

    if args.issue is not None and args.issue != recorded_issue:
        raise Conflict(
            f"A claim {claim_ref} belongs to issue "
            f"{recorded_issue!r}, not requested issue {args.issue}"
        )

    # Preserve the original A ownership binding in the B projection.
    args.pull_request = recorded_pr
    return {"claim_commit": claim_commit}


def parse_remote_repository(url: str) -> str | None:
    """Extract owner/repo from a hosted git remote URL (excludes local paths)."""
    match = re.match(
        r"^(?:(?:https?|ssh|git)://[^/]+/|[^/:@]+@[^/:]+:)([^/:]+/[^/]+?)(?:\.git)?/?$",
        url.strip(),
    )
    return match.group(1) if match else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True)
    parser.add_argument("--pull-request", type=int, default=None)
    parser.add_argument(
        "--issue",
        type=int,
        default=None,
        help="the issue this claim originates from, when no pull request exists yet",
    )
    parser.add_argument("--repository", default=None)
    parser.add_argument("--registry", default=REGISTRY)
    parser.add_argument("--ref", default=REF)
    parser.add_argument("--expires-days", type=int, default=14)
    parser.add_argument("--source-branch", default="")
    parser.add_argument("--note", default=None)
    parser.add_argument(
        "--repair-projection",
        action="store_true",
        help=(
            "project an already-existing live A claim into B without "
            "attempting to allocate or modify A"
        ),
    )
    args = parser.parse_args(argv)

    if not ID_RE.match(args.id):
        print(f"CLAIM CONFIGURATION: {args.id} is not a work-item id")
        return 4
    if args.pull_request is None and args.issue is None and not args.repair_projection:
        print(f"CLAIM CONFIGURATION: {UNBOUND_CLAIM_PROBLEM}")
        return 4
    if args.registry != REGISTRY or args.ref != REF:
        print(
            "CLAIM CONFIGURATION: --registry and --ref must be the canonical "
            f"{REGISTRY} and {REF}; a caller may not redirect the projection"
        )
        return 4
    if args.repository is None:
        url = must("remote", "get-url", "origin").decode().strip()
        match = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?$", url)
        if not match:
            print("CLAIM CONFIGURATION: cannot derive the repository from origin")
            return 4
        args.repository = match.group(1)
    if not args.source_branch:
        args.source_branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get(
            "GIT_BRANCH"
        ) or "manual"

    if args.repair_projection:
        origin_probe = git("remote", "get-url", "origin")
        origin_url = origin_probe.stdout.decode().strip() if origin_probe.returncode == 0 else ""
        origin_repo = parse_remote_repository(origin_url) if origin_url else None
        if origin_repo is not None and args.repository != origin_repo:
            print(
                f"CLAIM CONFIGURATION: --repository {args.repository!r} does not "
                f"match origin {origin_repo!r}"
            )
            return 4
        try:
            report = load_existing_a_claim(args)
        except Conflict as exc:
            print(f"A CLAIMED {args.id}; B PROJECTION CONFLICT: {exc}")
            print("ERROR: B_PROJECTION_CONFLICT")
            print("OUTCOME: CONFLICT")
            return 3
        except Incomplete as exc:
            print(f"CLAIM INCOMPLETE: existing A claim could not be verified: {exc}")
            print("OUTCOME: PENDING")
            return 2

        try:
            project_a_claim(args, report)
        except Conflict as exc:
            print(f"A CLAIMED {args.id}; B PROJECTION CONFLICT: {exc}")
            print("ERROR: B_PROJECTION_CONFLICT")
            print("OUTCOME: CONFLICT")
            return 3
        except Incomplete as exc:
            print(f"A CLAIMED {args.id}; B PROJECTION INCOMPLETE: {exc}")
            print("ERROR: B_PROJECTION_PENDING")
            print("OUTCOME: PENDING")
            return 2

        print(
            f"CLAIMED {args.id}; existing A authority; "
            "B projection updated"
        )
        print("OUTCOME: SUCCESS")
        return 0

    try:
        code, report = run_a_claim(args)
    except Incomplete as exc:
        print(f"CLAIM INCOMPLETE: A did not establish ownership: {exc}")
        print("OUTCOME: PENDING")
        return 2

    result = report.get("result")
    if code == 3 or result == "ALREADY_CLAIMED":
        print(f"CLAIM REFUSED: {args.id} is already held by A")
        return 1
    if code == 4 or result == "ID_ALREADY_PRESENT_IN_BASE_TREE":
        print(f"CLAIM REFUSED: {args.id} is already present in the base tree")
        return 1
    if code != 0 or result != "CLAIMED":
        print(f"CLAIM INCOMPLETE: A did not establish ownership: {report}")
        print("OUTCOME: PENDING")
        return 2

    try:
        project_a_claim(args, report)
    except Conflict as exc:
        print(f"A CLAIMED {args.id}; B PROJECTION CONFLICT: {exc}")
        print("ERROR: B_PROJECTION_CONFLICT")
        print("OUTCOME: CONFLICT")
        return 3
    except Incomplete as exc:
        print(f"A CLAIMED {args.id}; B PROJECTION INCOMPLETE: {exc}")
        print("ERROR: B_PROJECTION_PENDING")
        print("OUTCOME: PENDING")
        return 2

    print(f"CLAIMED {args.id}; A authority; B projection updated")
    print("OUTCOME: SUCCESS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
