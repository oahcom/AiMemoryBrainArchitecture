#!/usr/bin/env python3
"""Claim a work-item id by creating a create-only git ref.

The only atomic step is the ``POST /git/refs`` on
``refs/heads/aid-claims/<AID>``. GitHub answers ``201`` to exactly one creator
of a given ref name; every later creator gets ``409`` or ``422``. Nothing else
in this tool decides ownership: the candidate commit, the upload and the pull
request all sit outside the critical section.

Execution order (p76 section 1):
  1. validate the id, the authenticated caller identity and the request context;
  2. publish the candidate commit that carries the claim record;
  3. create the claim ref with a create-only POST;
  4. only a ``201`` prints ``CLAIMED``;
  5. ``409``/``422`` prints ``ALREADY_CLAIMED`` after reading the existing ref,
     and never rewrites, overwrites or deletes it;
  6. delete the candidate ref; a failed cleanup is candidate litter only.

Exit codes: 0 CLAIMED, 3 ALREADY_CLAIMED, 2 ERROR (nothing was decided).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
CANDIDATE_REF_PREFIX = "refs/heads/aid-claim-candidates/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
EXIT_CLAIMED = 0
EXIT_ERROR = 2
EXIT_ALREADY_CLAIMED = 3


class ApiError(RuntimeError):
    """The API could not answer; no verdict may be reported."""


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def rfc3339(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def manifest_path_for(work_item_id: str) -> str:
    return f"14-ai-development/work-items/{work_item_id}/manifest.yaml"


def validate_request(
    work_item_id: str,
    manifest_path: str,
    issue_number: int | None,
    source_branch: str,
    expires_days: int,
    principal: str,
    declared_principal: str | None,
) -> list[str]:
    """Step 1. Return the list of context problems; empty means valid."""
    problems: list[str] = []
    if not AID_RE.match(work_item_id):
        problems.append(f"work_item_id {work_item_id!r} is not AID-YYYY-NNN")
    if manifest_path != manifest_path_for(work_item_id):
        problems.append(
            f"manifest_path {manifest_path!r} must be "
            f"{manifest_path_for(work_item_id)!r} for {work_item_id}"
        )
    if issue_number is not None and issue_number <= 0:
        problems.append(f"issue_number {issue_number!r} is not a positive integer")
    if not source_branch.strip():
        problems.append("source_branch is empty")
    if expires_days <= 0:
        problems.append(f"expires_days {expires_days!r} is not positive")
    if not principal:
        problems.append("the authenticated caller identity is empty")
    if declared_principal is not None and declared_principal != principal:
        problems.append(
            f"--principal {declared_principal!r} disagrees with the "
            f"authenticated identity {principal!r}; the caller's own claim "
            "about who it is is not evidence"
        )
    return problems


def render_record(
    *,
    work_item_id: str,
    principal: str,
    actor: str,
    issue_number: int | None,
    source_branch: str,
    created_at: datetime,
    expires_at: datetime,
    nonce: str,
    manifest_path: str,
) -> str:
    """The immutable claim record. Deterministic for a given nonce and clock."""
    issue = "null" if issue_number is None else str(issue_number)
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        "status: CLAIMED\n"
        "\n"
        "claim:\n"
        f"  principal: {principal}\n"
        f"  actor: {actor}\n"
        f"  issue_number: {issue}\n"
        "  pull_request_number: null\n"
        f"  source_branch: {source_branch}\n"
        f'  created_at: "{rfc3339(created_at)}"\n'
        f'  expires_at: "{rfc3339(expires_at)}"\n'
        f'  nonce: "{nonce}"\n'
        "\n"
        "target:\n"
        f"  manifest_path: {manifest_path}\n"
        "\n"
        "provenance:\n"
        "  kind: live_claim\n"
        "  claim_commit: SELF\n"
        "  claim_commit_derivation: ref_object_sha\n"
    )


def classify_create(status: int) -> str:
    if status == 201:
        return "CLAIMED"
    if status in (409, 422):
        return "ALREADY_CLAIMED"
    raise ApiError(f"unexpected create-ref status {status}: no occupancy verdict")


class GitHub:
    """Minimal REST client. The only place that talks to the network."""

    def __init__(self, api_url: str, repository: str, token: str) -> None:
        self.api_url = api_url.rstrip("/")
        self.repository = repository
        self.token = token

    def call(self, method: str, path: str, body: dict | None = None) -> tuple[int, object]:
        url = self.api_url + path
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("X-GitHub-Api-Version", "2022-11-28")
        request.add_header("Authorization", f"Bearer {self.token}")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read()
                return response.status, (json.loads(payload) if payload else None)
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            try:
                parsed = json.loads(payload) if payload else None
            except json.JSONDecodeError:
                parsed = payload.decode("utf-8", "replace")
            return exc.code, parsed
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ApiError(f"{method} {path}: {type(exc).__name__}: {exc}") from exc

    def repo_path(self, suffix: str) -> str:
        return f"/repos/{self.repository}{suffix}"


def resolve_base_commit(api, base_ref: str) -> str:
    status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{base_ref}"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot resolve base ref {base_ref}: HTTP {status}")
    return data["object"]["sha"]


def publish_candidate(api, *, base_sha: str, record_path: str, record_text: str, message: str) -> str:
    """Step 2: build the commit and make its objects exist on GitHub."""
    status, base_commit = api.call("GET", api.repo_path(f"/git/commits/{base_sha}"))
    if status != 200:
        raise ApiError(f"cannot read base commit {base_sha}: HTTP {status}")
    base_tree = base_commit["tree"]["sha"]

    status, blob = api.call(
        "POST",
        api.repo_path("/git/blobs"),
        {"content": record_text, "encoding": "utf-8"},
    )
    if status != 201:
        raise ApiError(f"cannot create claim blob: HTTP {status} {blob}")

    status, tree = api.call(
        "POST",
        api.repo_path("/git/trees"),
        {
            "base_tree": base_tree,
            "tree": [
                {"path": record_path, "mode": "100644", "type": "blob", "sha": blob["sha"]}
            ],
        },
    )
    if status != 201:
        raise ApiError(f"cannot create claim tree: HTTP {status} {tree}")

    status, commit = api.call(
        "POST",
        api.repo_path("/git/commits"),
        {"message": message, "tree": tree["sha"], "parents": [base_sha]},
    )
    if status != 201:
        raise ApiError(f"cannot create claim commit: HTTP {status} {commit}")
    return commit["sha"]


def read_existing_claim(api, claim_ref: str) -> dict:
    """Step 5: read-only inspection of the ref that beat us."""
    suffix = claim_ref[len("refs/heads/") :]
    status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{suffix}"))
    if status != 200 or not isinstance(data, dict):
        return {"ref": claim_ref, "sha": None, "readable": False}
    return {"ref": claim_ref, "sha": data["object"]["sha"], "readable": True}


def claim(
    api,
    *,
    work_item_id: str,
    manifest_path: str,
    issue_number: int | None,
    source_branch: str,
    expires_days: int,
    base_ref: str,
    declared_principal: str | None = None,
    nonce: str | None = None,
    keep_candidate: bool = False,
    now: datetime | None = None,
) -> tuple[int, dict]:
    """Run the six steps. Returns (exit_code, report)."""
    status, user = api.call("GET", "/user")
    if status != 200 or not isinstance(user, dict):
        raise ApiError(f"cannot authenticate the caller: HTTP {status}")
    principal = user.get("login")
    if not principal:
        raise ApiError("authenticated user payload carries no login")

    problems = validate_request(
        work_item_id,
        manifest_path,
        issue_number,
        source_branch,
        expires_days,
        principal,
        declared_principal,
    )
    if problems:
        return EXIT_ERROR, {"result": "ERROR", "problems": problems}

    created_at = now or utc_now()
    expires_at = created_at + timedelta(days=expires_days)
    nonce = nonce or secrets.token_hex(16)
    record_text = render_record(
        work_item_id=work_item_id,
        principal=principal,
        actor=principal,
        issue_number=issue_number,
        source_branch=source_branch,
        created_at=created_at,
        expires_at=expires_at,
        nonce=nonce,
        manifest_path=manifest_path,
    )
    record_path = RECORD_PATH_TEMPLATE.format(work_item_id=work_item_id)
    claim_ref = CLAIM_REF_PREFIX + work_item_id
    candidate_ref = CANDIDATE_REF_PREFIX + f"{work_item_id}-{nonce[:12]}"

    base_sha = resolve_base_commit(api, base_ref)
    candidate_sha = publish_candidate(
        api,
        base_sha=base_sha,
        record_path=record_path,
        record_text=record_text,
        message=f"claim({work_item_id}): create-only claim record",
    )
    status, created = api.call(
        "POST",
        api.repo_path("/git/refs"),
        {"ref": candidate_ref, "sha": candidate_sha},
    )
    if status != 201:
        raise ApiError(f"cannot publish candidate ref {candidate_ref}: HTTP {status} {created}")

    # ---- critical section: exactly one request may create this ref name ----
    create_status, create_body = api.call(
        "POST",
        api.repo_path("/git/refs"),
        {"ref": claim_ref, "sha": candidate_sha},
    )
    verdict = classify_create(create_status)

    report = {
        "work_item_id": work_item_id,
        "claim_ref": claim_ref,
        "candidate_ref": candidate_ref,
        "candidate_sha": candidate_sha,
        "create_status": create_status,
        "record": record_text,
    }

    if verdict == "CLAIMED":
        report.update(
            result="CLAIMED",
            claim_commit=create_body.get("object", {}).get("sha", candidate_sha),
            principal=principal,
            expires_at=rfc3339(expires_at),
        )
        code = EXIT_CLAIMED
    else:
        existing = read_existing_claim(api, claim_ref)
        report.update(
            result="ALREADY_CLAIMED",
            existing=existing,
            create_error=create_body,
        )
        code = EXIT_ALREADY_CLAIMED

    if not keep_candidate:
        cleanup_status, _ = api.call(
            "DELETE", api.repo_path(f"/git/refs/{candidate_ref[len('refs/'):]}")
        )
        report["candidate_cleanup_status"] = cleanup_status
        if cleanup_status not in (204, 200, 404):
            report["candidate_cleanup_warning"] = (
                "candidate ref was not deleted; candidate litter only, the claim "
                "ref is unaffected"
            )
    return code, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("claim", help="claim one work-item id")
    p.add_argument("--work-item-id", required=True)
    p.add_argument("--manifest-path")
    p.add_argument("--issue", type=int, default=None)
    p.add_argument("--source-branch", default="")
    p.add_argument("--expires-days", type=int, default=14)
    p.add_argument("--base-ref", default="main")
    p.add_argument("--principal", default=None, help="only accepted if it matches the token")
    p.add_argument("--nonce", default=None)
    p.add_argument("--keep-candidate", action="store_true")
    p.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    p.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    p.add_argument("--token-env", default="GITHUB_TOKEN")
    p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    if not token:
        print(f"ERROR: no token in ${args.token_env} or $GH_TOKEN", file=sys.stderr)
        return EXIT_ERROR
    if not args.repository:
        print("ERROR: --repository or $GITHUB_REPOSITORY is required", file=sys.stderr)
        return EXIT_ERROR

    manifest_path = args.manifest_path or manifest_path_for(args.work_item_id)
    api = GitHub(args.api_url, args.repository, token)
    try:
        code, report = claim(
            api,
            work_item_id=args.work_item_id,
            manifest_path=manifest_path,
            issue_number=args.issue,
            source_branch=args.source_branch,
            expires_days=args.expires_days,
            base_ref=args.base_ref,
            declared_principal=args.principal,
            nonce=args.nonce,
            keep_candidate=args.keep_candidate,
        )
    except ApiError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"{report['result']} {report.get('work_item_id', args.work_item_id)}")
        print(f"claim_ref: {report.get('claim_ref')}")
        print(f"create_status: {report.get('create_status')}")
        if report["result"] == "CLAIMED":
            print(f"claim_commit: {report['claim_commit']}")
            print(f"expires_at: {report['expires_at']}")
        else:
            existing = report.get("existing", {})
            print(f"existing_ref_sha: {existing.get('sha')}")
            print("the existing claim ref was not modified")
        if report.get("problems"):
            for problem in report["problems"]:
                print(f"problem: {problem}")
    return code


if __name__ == "__main__":
    sys.exit(main())
