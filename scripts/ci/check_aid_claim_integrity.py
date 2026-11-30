#!/usr/bin/env python3
"""Detect deletions, rewrites and unreviewed additions in the AID claim refs.

``refs/heads/aid-claims/<AID>`` is create-only, but a GitHub branch ref can be
deleted by anyone holding ``contents: write``. Deleting it also destroys the
claim record, which lives only in that ref's tree. AID occupancy therefore
cannot rest on the live ref alone:

* ``A`` (live claim refs)      = allocation-time linearization point
* ``A_ever`` (this snapshot)   = append-only history of every ref ever observed
* ``B`` (``work-item-claims``) = durable occupancy record
* ``D`` (main manifests)       = durable occupancy record

Occupied(x) <=> x in A_ever or B or D, and Occupied(x) => NeverReallocate(x).
A missing ref is a historical integrity exception, never a free identifier, and
is never recreated (recreating it would fabricate a second create event for an
already allocated id).

Exit codes: 0 pass, 1 integrity violation, 2 cannot reach a verdict.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

ROOT = "14-ai-development/work-items"
REGISTRY = ROOT + "/registry/work-item-claims.yaml"
CLAIM_PREFIX = "refs/heads/aid-claims/"
DEFAULT_SNAPSHOT = "scripts/ci/aid-claims/ever-seen.json"
DEFAULT_REGISTRY_REF = "refs/remotes/origin/work-item-claims"
AID_RE = re.compile(r"AID-\d{4}-\d{3}\Z")

# Ledger rows written by the create-only ref protocol. Rows with another method
# are historical migration evidence and are not expected to have a live ref.
NEW_PROTOCOL_METHOD = "git-ref"


class Incomplete(Exception):
    """The detector cannot reach a verdict; never a PASS."""


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode:
        raise Incomplete(
            f"git {' '.join(args)} failed: {result.stderr.strip()}"
        )
    return result.stdout


def load_snapshot(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise Incomplete(f"snapshot is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise Incomplete("snapshot is not a JSON object")
    if data.get("schema_version") != 1:
        raise Incomplete(
            f"snapshot schema_version is {data.get('schema_version')!r}, expected 1"
        )
    refs = data.get("refs")
    missing = data.get("historical_missing", {})
    if not isinstance(refs, dict) or not isinstance(missing, dict):
        raise Incomplete("snapshot refs/historical_missing must be objects")
    for group in (refs, missing):
        for aid, entry in group.items():
            if not AID_RE.match(aid):
                raise Incomplete(f"snapshot holds an invalid AID {aid!r}")
            if isinstance(entry, str):
                sha = entry
            elif isinstance(entry, dict):
                sha = entry.get("original_ref_sha")
                if sha is None and entry.get("sha_never_observed") is True:
                    # The ref was gone before this repository ever observed it;
                    # the exception is recorded rather than invented.
                    continue
            else:
                raise Incomplete(f"snapshot entry for {aid} is not a sha or object")
            if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
                raise Incomplete(f"snapshot entry for {aid} has no full 40-char sha")
    return {"refs": refs, "historical_missing": missing}


def live_refs(remote: str) -> dict:
    out = git("ls-remote", "--heads", remote, CLAIM_PREFIX + "*")
    live = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        if not ref.startswith(CLAIM_PREFIX):
            raise Incomplete(f"unexpected ref {ref} in claim namespace")
        live[ref[len(CLAIM_PREFIX):]] = sha
    return live


def ledger_claims(ref: str) -> list:
    try:
        import yaml
    except ImportError as exc:  # pragma: no cover - CI installs PyYAML
        raise Incomplete(f"PyYAML is required: {exc}") from exc
    text = git("show", f"{ref}:{REGISTRY}")
    try:
        data = yaml.safe_load(text)
    except Exception as exc:  # noqa: BLE001 - any parse failure is INCOMPLETE
        raise Incomplete(f"{REGISTRY} on {ref} is unreadable: {exc}") from exc
    claims = data.get("claims") if isinstance(data, dict) else None
    if not isinstance(claims, list):
        raise Incomplete(f"{REGISTRY} on {ref} declares no claims list")
    return claims


def manifest_ids(commit: str) -> set:
    out = git("ls-tree", "--name-only", commit, ROOT + "/")
    ids = set()
    for line in out.splitlines():
        name = line.strip().rsplit("/", 1)[-1]
        if AID_RE.match(name):
            ids.add(name)
    return ids


def evaluate(snapshot: dict, live: dict, claims: list, d_ids: set) -> dict:
    """Pure A/B/D reconciliation. No I/O, so the test can pin every rule."""
    recorded = dict(snapshot["refs"])
    historical = dict(snapshot["historical_missing"])
    ledger = {}
    for claim in claims:
        if isinstance(claim, dict) and AID_RE.match(str(claim.get("work_item_id"))):
            ledger.setdefault(claim["work_item_id"], claim)

    violations = []
    warnings = []

    # Recorded-but-gone and recorded-but-rewritten refs.
    missing_a = sorted(aid for aid in recorded if aid not in live)
    for aid in missing_a:
        violations.append(
            f"MISSING_A {aid} was recorded with sha {recorded[aid]} and no longer "
            "exists on origin; it stays permanently occupied and must not be "
            "recreated"
        )
    changed = sorted(
        aid for aid in recorded if aid in live and live[aid] != recorded[aid]
    )
    for aid in changed:
        violations.append(
            f"CHANGED_SHA {aid} was recorded with sha {recorded[aid]} but the live "
            f"ref is {live[aid]}; a rewritten ref is not a new allocation"
        )

    # Live refs nobody reviewed into the snapshot.
    unreviewed = sorted(aid for aid in live if aid not in recorded)
    for aid in unreviewed:
        if aid in historical:
            violations.append(
                f"DUPLICATE_OCCUPANCY {aid} is both live and recorded as a "
                "historical missing ref"
            )
        else:
            violations.append(
                f"UNREGISTERED_A {aid} exists on origin but is absent from "
                f"{DEFAULT_SNAPSHOT}; append it in a reviewed pull request"
            )

    # A create-only allocation must land in B or D, otherwise its occupancy
    # evidence would vanish together with the ref.
    for aid in sorted(live):
        in_b = aid in ledger
        in_d = aid in d_ids
        if not in_b and not in_d:
            violations.append(
                f"A_ONLY_ALLOCATION {aid} holds {CLAIM_PREFIX}{aid} but has no "
                "ledger row and no main manifest; its occupancy would disappear "
                "with the ref"
            )

    # A new-protocol ledger row whose ref is gone is an exception only when the
    # snapshot recorded the ref before it disappeared.
    for aid, claim in sorted(ledger.items()):
        reservation = claim.get("reservation") or {}
        if reservation.get("method") != NEW_PROTOCOL_METHOD:
            continue
        if aid in live or aid in historical:
            continue
        violations.append(
            f"MISSING_A {aid} carries a {NEW_PROTOCOL_METHOD} ledger row but has "
            "no live claim ref and no recorded historical exception"
        )

    missing_d = sorted(aid for aid in set(live) | set(historical) if aid not in d_ids)
    if missing_d:
        warnings.append(
            "MISSING_D (not an allocation failure): " + " ".join(missing_d)
        )

    return {
        "A_NOW_COUNT": len(live),
        "A_EVER_COUNT": len(recorded) + len(historical),
        "B_COUNT": len(ledger),
        "D_COUNT": len(d_ids),
        "MISSING_A": missing_a,
        "UNREGISTERED_A": unreviewed,
        "MISSING_B": sorted(
            aid for aid in set(live) | set(historical) if aid not in ledger
        ),
        "MISSING_D": missing_d,
        "STATE_MISMATCH": changed,
        "DUPLICATE_OCCUPANCY": sorted(
            aid for aid in live if aid in historical
        ),
        "violations": violations,
        "warnings": warnings,
    }


def report(result: dict) -> None:
    print("AID CLAIM INTEGRITY REPORT")
    print()
    for key in ("A_NOW_COUNT", "A_EVER_COUNT", "B_COUNT", "D_COUNT",
                "MISSING_A", "UNREGISTERED_A", "MISSING_B", "MISSING_D",
                "STATE_MISMATCH", "DUPLICATE_OCCUPANCY"):
        value = result[key]
        print(f"{key}: {value if not isinstance(value, list) else ' '.join(value)}")
    print()
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
    for violation in result["violations"]:
        print(f"VIOLATION: {violation}")
    print()
    print("RESULT: " + ("FAIL" if result["violations"] else "PASS"))


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default=DEFAULT_SNAPSHOT)
    parser.add_argument("--remote", default="origin", help="git remote to read")
    parser.add_argument(
        "--registry-ref",
        default=DEFAULT_REGISTRY_REF,
        help="ref holding work-item-claims.yaml",
    )
    parser.add_argument(
        "--main", default="origin/main", help="commit whose manifests are read"
    )
    args = parser.parse_args(argv)

    try:
        with open(args.snapshot, encoding="utf-8") as handle:
            snapshot = load_snapshot(handle.read())
        result = evaluate(
            snapshot,
            live_refs(args.remote),
            ledger_claims(args.registry_ref),
            manifest_ids(args.main),
        )
    except Incomplete as exc:
        print("AID CLAIM INTEGRITY REPORT")
        print(f"RESULT: INCOMPLETE ({exc})")
        return 2
    except OSError as exc:
        print("AID CLAIM INTEGRITY REPORT")
        print(f"RESULT: INCOMPLETE (snapshot cannot be read: {exc})")
        return 2

    report(result)
    return 1 if result["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
