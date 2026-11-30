#!/usr/bin/env python3
"""Bind an existing A claim ref to the pull request that implements it.

The A claim record (``refs/heads/aid-claims/<AID>``) is created exactly once and
never rewritten: ``pull_request_number: null`` is the historical fact "no pull
request existed at claim time", not a field to be repaired. Authorisation for a
pull request is therefore carried by a *second*, append-only record:

    refs/heads/aid-claim-bindings/<AID>

One ref per claim, holding one commit whose tree carries exactly one file
(``scripts/ci/aid-claim-bindings/<AID>.yaml``) and whose single parent is the A
claim ref object SHA that was bound.

Why a ref and not a file inside the claim commit or the ledger:

* the claim commit is immutable and already published, so a file cannot be
  added to it;
* the B ledger is a projection of A and must not become an authority;
* a ref name is a server-side compare-and-swap: creating it is one atomic
  operation, and every binding commit shares the same parent, so two writers
  racing for the same claim always produce *sibling* commits and the second
  push is rejected as a non-fast-forward. That is the one-way transition
  "unbound -> bound", enforced by Git rather than by this script;
* nothing here force-pushes, so an existing binding can never be rebound,
  unbound or overwritten.

``bind()`` validates before it writes: the A ref exists, is ``CLAIMED``, is not
expired, carries no conflicting pull request, has no existing binding (or an
identical one), the target pull request exists in this repository, its head
branch is the claimed source branch, and the pull request really closes the
claimed issue. A caller-supplied number is never taken as proof of any of this.

Exit codes: 0 BOUND (or IDEMPOTENT), 1 REFUSED, 2 INCOMPLETE, 4 CONFIGURATION.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

import yaml

AID_RE = re.compile(r"^AID-[0-9]{4}-[0-9]{3}$")
RFC3339_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
BINDING_REF_PREFIX = "refs/heads/aid-claim-bindings/"
CLAIM_RECORD_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
BINDING_RECORD_TEMPLATE = "scripts/ci/aid-claim-bindings/{work_item_id}.yaml"
# Local scratch namespace; never pushed.
WORK_REF_PREFIX = "refs/aid-claim-binding-work/"
SCHEMA_VERSION = 1
KIND = "pr_binding"
EXIT_BOUND = 0
EXIT_REFUSED = 1
EXIT_INCOMPLETE = 2
EXIT_CONFIGURATION = 4

FACTS_QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      number
      state
      headRefName
      headRepository { nameWithOwner }
      baseRepository { nameWithOwner }
      closingIssuesReferences(first: 50) { nodes { number } }
    }
  }
}
"""


class Refused(RuntimeError):
    """The binding may not be created; nothing was written."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class Incomplete(RuntimeError):
    """The facts could not be established, so no verdict may be reported."""


def git(*args: str, cwd: str | None = None, input_bytes: bytes | None = None):
    return subprocess.run(
        ["git", *args], cwd=cwd, input=input_bytes, capture_output=True
    )


def must(*args: str, cwd: str | None = None, input_bytes: bytes | None = None) -> bytes:
    result = git(*args, cwd=cwd, input_bytes=input_bytes)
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


def parse_iso(value: object) -> dt.datetime | None:
    if not isinstance(value, str) or not RFC3339_RE.match(value):
        return None
    try:
        return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=dt.timezone.utc
        )
    except ValueError:
        return None


def remote_ref(remote: str, ref: str, *, cwd: str | None = None) -> str | None:
    """The remote's object SHA for one exact ref, or None when it is absent."""
    out = must("ls-remote", "--heads", remote, ref, cwd=cwd).decode("utf-8", "strict")
    for line in out.splitlines():
        sha, _, name = line.partition("\t")
        if name.strip() == ref:
            return sha.strip()
    return None


def fetch_into(remote: str, ref: str, local: str, *, cwd: str | None = None) -> str:
    must("fetch", "--no-tags", "--quiet", remote, f"+{ref}:{local}", cwd=cwd)
    return must("rev-parse", "--verify", f"{local}^{{commit}}", cwd=cwd).decode().strip()


def read_yaml_at(commit: str, path: str, *, cwd: str | None = None) -> dict:
    raw = must("show", f"{commit}:{path}", cwd=cwd)
    try:
        data = yaml.safe_load(raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - unreadable record is INCOMPLETE
        raise Incomplete(f"{path} at {commit} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise Incomplete(f"{path} at {commit} is not a mapping")
    return data


def claim_facts(record: dict, work_item_id: str) -> dict:
    """Validate the A claim record and return the fields a binding may cite."""
    if record.get("schema_version") != SCHEMA_VERSION:
        raise Refused(
            "A_CLAIM_INVALID",
            f"A claim declares schema_version {record.get('schema_version')!r}, "
            f"expected {SCHEMA_VERSION}",
        )
    if record.get("work_item_id") != work_item_id:
        raise Refused(
            "A_CLAIM_INVALID",
            f"A claim declares {record.get('work_item_id')!r}, expected {work_item_id}",
        )
    if record.get("status") != "CLAIMED":
        raise Refused(
            "A_CLAIM_NOT_CLAIMED",
            f"A claim status is {record.get('status')!r}; only CLAIMED can be bound",
        )
    claim = record.get("claim")
    if not isinstance(claim, dict):
        raise Refused("A_CLAIM_INVALID", "A claim has no claim mapping")
    source_branch = claim.get("source_branch")
    if not isinstance(source_branch, str) or not source_branch.strip():
        raise Refused("A_CLAIM_INVALID", "A claim has no source_branch")
    issue_number = claim.get("issue_number")
    if issue_number is not None and (
        not isinstance(issue_number, int) or issue_number <= 0
    ):
        raise Refused(
            "A_CLAIM_INVALID", f"A claim issue_number {issue_number!r} is invalid"
        )
    expires_at = parse_iso(claim.get("expires_at"))
    if expires_at is None:
        raise Refused("A_CLAIM_INVALID", "A claim has no valid expires_at")
    recorded_pr = claim.get("pull_request_number")
    if recorded_pr is not None and (
        not isinstance(recorded_pr, int) or recorded_pr <= 0
    ):
        raise Refused(
            "A_CLAIM_INVALID", f"A claim pull_request_number {recorded_pr!r} is invalid"
        )
    return {
        "source_branch": source_branch,
        "issue_number": issue_number,
        "expires_at": expires_at,
        "recorded_pull_request": recorded_pr,
        "principal": claim.get("principal"),
        "actor": claim.get("actor"),
    }


def render_binding(
    *,
    work_item_id: str,
    claim_ref: str,
    claim_record_sha: str,
    pull_request: int,
    repository: str,
    source_branch: str,
    bound_at: dt.datetime,
    actor: str,
    issue_number: int,
) -> str:
    """The immutable binding record; deterministic for a given bound_at."""
    return (
        f"schema_version: {SCHEMA_VERSION}\n"
        f"kind: {KIND}\n"
        f"work_item_id: {work_item_id}\n"
        f"claim_ref: {claim_ref}\n"
        f"claim_record_sha: {claim_record_sha}\n"
        f"pull_request_number: {pull_request}\n"
        f"repository: {repository}\n"
        f"source_branch: {source_branch}\n"
        f'bound_at: "{iso(bound_at)}"\n'
        f"actor: {actor}\n"
        f"issue_number: {issue_number}\n"
    )


def write_binding_commit(
    *,
    claim_record_sha: str,
    path: str,
    text: str,
    message: str,
    actor: str,
    bound_at: dt.datetime,
    cwd: str | None = None,
) -> str:
    """Build the binding commit: parent is the exact A ref object SHA."""
    scratch = os.path.join(tempfile.gettempdir(), f"binding-index-{os.getpid()}")
    stamp = iso(bound_at)
    env = dict(
        os.environ,
        GIT_INDEX_FILE=scratch,
        GIT_AUTHOR_NAME=actor,
        GIT_AUTHOR_EMAIL=f"{actor}@users.noreply.github.com",
        GIT_AUTHOR_DATE=stamp,
        GIT_COMMITTER_NAME=actor,
        GIT_COMMITTER_EMAIL=f"{actor}@users.noreply.github.com",
        GIT_COMMITTER_DATE=stamp,
    )

    def run(*args: str, input_bytes: bytes | None = None):
        return subprocess.run(
            ["git", *args], cwd=cwd, env=env, input=input_bytes, capture_output=True
        )

    def checked(*args: str, input_bytes: bytes | None = None) -> str:
        result = run(*args, input_bytes=input_bytes)
        if result.returncode:
            raise Incomplete(
                f"git {' '.join(args)} exited {result.returncode}: "
                f"{result.stderr.decode('utf-8', 'replace').strip()}"
            )
        return result.stdout.decode().strip()

    try:
        checked("read-tree", "--empty")
        blob = checked("hash-object", "-w", "--stdin", input_bytes=text.encode("utf-8"))
        checked("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
        tree = checked("write-tree")
        return checked(
            "commit-tree", tree, "-p", claim_record_sha, "-m", message
        )
    finally:
        if os.path.exists(scratch):
            os.remove(scratch)


def existing_binding(
    *, remote: str, work_item_id: str, cwd: str | None = None
) -> tuple[str, dict] | None:
    binding_ref = BINDING_REF_PREFIX + work_item_id
    sha = remote_ref(remote, binding_ref, cwd=cwd)
    if sha is None:
        return None
    local = WORK_REF_PREFIX + work_item_id
    fetched = fetch_into(remote, binding_ref, local, cwd=cwd)
    record = read_yaml_at(
        fetched,
        BINDING_RECORD_TEMPLATE.format(work_item_id=work_item_id),
        cwd=cwd,
    )
    return fetched, record


def validate_pull_request(
    facts: dict,
    *,
    claim: dict,
    repository: str,
    pull_request: int,
) -> None:
    """Every fact the caller cannot assert: existence, repo, branch, issue link."""
    if facts.get("number") != pull_request:
        raise Refused(
            "PULL_REQUEST_MISMATCH",
            f"pull request facts describe {facts.get('number')!r}, "
            f"not {pull_request}",
        )
    if str(facts.get("state", "")).upper() not in {"OPEN"}:
        raise Refused(
            "PULL_REQUEST_NOT_OPEN",
            f"pull request {pull_request} is {facts.get('state')!r}",
        )
    if str(facts.get("repository", "")).casefold() != repository.casefold():
        raise Refused(
            "PULL_REQUEST_REPOSITORY_MISMATCH",
            f"pull request {pull_request} targets "
            f"{facts.get('repository')!r}, not {repository!r}",
        )
    head_repository = facts.get("head_repository")
    if str(head_repository or "").casefold() != repository.casefold():
        raise Refused(
            "PULL_REQUEST_HEAD_REPOSITORY_MISMATCH",
            f"pull request {pull_request} head repository is {head_repository!r}; "
            "a fork branch is not this repository's branch",
        )
    if facts.get("head_branch") != claim["source_branch"]:
        raise Refused(
            "SOURCE_BRANCH_MISMATCH",
            f"pull request {pull_request} head branch is "
            f"{facts.get('head_branch')!r}, the claim's source_branch is "
            f"{claim['source_branch']!r}",
        )
    issue_number = claim["issue_number"]
    if issue_number is None:
        raise Refused(
            "CLAIM_HAS_NO_ISSUE",
            "the claim records no issue_number, so no pull request can be shown "
            "to belong to its issue",
        )
    if issue_number not in set(facts.get("closing_issues") or ()):
        raise Refused(
            "ISSUE_NOT_LINKED",
            f"pull request {pull_request} does not close issue {issue_number}; "
            "a number supplied by the caller is not evidence of the link",
        )


def bind(
    *,
    work_item_id: str,
    pull_request: int,
    repository: str,
    facts,
    remote: str = "origin",
    actor: str | None = None,
    claim_ref_prefix: str = CLAIM_REF_PREFIX,
    binding_ref_prefix: str = BINDING_REF_PREFIX,
    now: dt.datetime | None = None,
    cwd: str | None = None,
) -> tuple[int, dict]:
    """Create the one-way binding. Returns (exit_code, report)."""
    if not AID_RE.match(work_item_id):
        return EXIT_CONFIGURATION, {
            "result": "CONFIGURATION",
            "reason": f"{work_item_id!r} is not a work-item id",
        }
    if pull_request is None or pull_request <= 0:
        return EXIT_CONFIGURATION, {
            "result": "CONFIGURATION",
            "reason": f"pull request {pull_request!r} is not a positive integer",
        }
    if not repository or "/" not in repository:
        return EXIT_CONFIGURATION, {
            "result": "CONFIGURATION",
            "reason": f"repository {repository!r} is not owner/name",
        }

    claim_ref = claim_ref_prefix + work_item_id
    binding_ref = binding_ref_prefix + work_item_id
    moment = now or now_utc()
    report: dict = {
        "work_item_id": work_item_id,
        "claim_ref": claim_ref,
        "binding_ref": binding_ref,
        "pull_request_number": pull_request,
        "repository": repository,
    }

    try:
        claim_sha = remote_ref(remote, claim_ref, cwd=cwd)
        if claim_sha is None:
            raise Refused("A_CLAIM_MISSING", f"{claim_ref} does not exist on {remote}")
        report["claim_record_sha"] = claim_sha

        local = WORK_REF_PREFIX + work_item_id
        fetched = fetch_into(remote, claim_ref, local, cwd=cwd)
        if fetched != claim_sha:
            raise Incomplete(
                f"{claim_ref} moved from {claim_sha} to {fetched} while reading it"
            )
        record = read_yaml_at(
            fetched,
            CLAIM_RECORD_TEMPLATE.format(work_item_id=work_item_id),
            cwd=cwd,
        )
        claim = claim_facts(record, work_item_id)
        report["source_branch"] = claim["source_branch"]
        report["issue_number"] = claim["issue_number"]

        if claim["expires_at"] <= moment:
            raise Refused(
                "CLAIM_EXPIRED",
                f"A claim expired at {iso(claim['expires_at'])}; an expired claim "
                "cannot acquire a new pull-request authorisation",
            )
        recorded = claim["recorded_pull_request"]
        if recorded is not None and recorded != pull_request:
            raise Refused(
                "CLAIM_BOUND_TO_OTHER_PULL_REQUEST",
                f"A claim already records pull request {recorded}; a binding cannot "
                f"move it to {pull_request}",
            )

        existing = existing_binding(remote=remote, work_item_id=work_item_id, cwd=cwd)
        if existing is not None:
            sha, record_ = existing
            report["existing_binding_sha"] = sha
            same = (
                record_.get("pull_request_number") == pull_request
                and record_.get("claim_record_sha") == claim_sha
                and str(record_.get("repository", "")).casefold()
                == repository.casefold()
            )
            if same:
                report.update(result="IDEMPOTENT", binding_sha=sha)
                return EXIT_BOUND, report
            raise Refused(
                "ALREADY_BOUND",
                f"{binding_ref} already binds this claim to pull request "
                f"{record_.get('pull_request_number')!r} "
                f"(claim_record_sha={record_.get('claim_record_sha')!r}, "
                f"repository={record_.get('repository')!r}); a binding is never "
                "rebound, replaced or overwritten",
            )

        if facts is None:
            raise Incomplete("no pull-request facts source is configured")
        pr = facts(pull_request)
        if pr is None:
            raise Refused(
                "PULL_REQUEST_NOT_FOUND",
                f"pull request {pull_request} does not exist in {repository}",
            )
        validate_pull_request(
            pr, claim=claim, repository=repository, pull_request=pull_request
        )
        actor = actor or pr.get("viewer") or claim["actor"] or claim["principal"]
        if not actor:
            raise Incomplete("the binding actor could not be established")
        report["actor"] = actor

        text = render_binding(
            work_item_id=work_item_id,
            claim_ref=claim_ref,
            claim_record_sha=claim_sha,
            pull_request=pull_request,
            repository=repository,
            source_branch=claim["source_branch"],
            bound_at=moment,
            actor=actor,
            issue_number=claim["issue_number"],
        )
        commit = write_binding_commit(
            claim_record_sha=claim_sha,
            path=BINDING_RECORD_TEMPLATE.format(work_item_id=work_item_id),
            text=text,
            message=(
                f"bind({work_item_id}): pull request {pull_request} implements the "
                f"A claim {claim_sha}\n"
            ),
            actor=actor,
            bound_at=moment,
            cwd=cwd,
        )
        report["binding_sha"] = commit

        push = git("push", "--porcelain", remote, f"{commit}:{binding_ref}", cwd=cwd)
        if push.returncode:
            # Another writer won the ref, or it was created between the read and
            # the push. Re-read: an identical binding is idempotent, anything
            # else is refused. Never force.
            existing = existing_binding(
                remote=remote, work_item_id=work_item_id, cwd=cwd
            )
            if existing is None:
                raise Incomplete(
                    "push of "
                    f"{binding_ref} was rejected and no binding exists: "
                    f"{push.stderr.decode('utf-8', 'replace').strip()}"
                )
            sha, record_ = existing
            report["existing_binding_sha"] = sha
            if (
                record_.get("pull_request_number") == pull_request
                and record_.get("claim_record_sha") == claim_sha
            ):
                report.update(result="IDEMPOTENT", binding_sha=sha)
                return EXIT_BOUND, report
            raise Refused(
                "ALREADY_BOUND",
                f"{binding_ref} is held by pull request "
                f"{record_.get('pull_request_number')!r}; this claim is already "
                "bound to another pull request",
            )

        observed = remote_ref(remote, binding_ref, cwd=cwd)
        if observed != commit:
            raise Incomplete(
                f"{binding_ref} reads back as {observed!r} after pushing {commit}"
            )
    except Refused as exc:
        report.update(result="REFUSED", code=exc.code, reason=str(exc))
        return EXIT_REFUSED, report
    except Incomplete as exc:
        report.update(result="INCOMPLETE", reason=str(exc))
        return EXIT_INCOMPLETE, report

    report["result"] = "BOUND"
    return EXIT_BOUND, report


class GitHubFacts:
    """Pull-request facts from one GraphQL query; the only network caller."""

    def __init__(
        self,
        repository: str,
        token: str,
        api_url: str = "https://api.github.com",
    ) -> None:
        self.repository = repository
        self.token = token
        self.api_url = api_url.rstrip("/")

    def __call__(self, number: int) -> dict | None:
        owner, name = self.repository.split("/", 1)
        body = json.dumps(
            {
                "query": FACTS_QUERY,
                "variables": {"owner": owner, "name": name, "number": number},
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            self.api_url + "/graphql", data=body, method="POST"
        )
        request.add_header("Authorization", f"Bearer {self.token}")
        request.add_header("Accept", "application/vnd.github+json")
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read() or b"null")
        except urllib.error.HTTPError as exc:
            raise Incomplete(
                f"GraphQL pull request query failed: HTTP {exc.code} "
                f"{exc.read().decode('utf-8', 'replace')}"
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise Incomplete(f"GraphQL pull request query failed: {exc}") from exc
        if not isinstance(payload, dict) or payload.get("errors"):
            raise Incomplete(f"GraphQL pull request query returned {payload!r}")
        data = payload.get("data") or {}
        viewer = (data.get("viewer") or {}).get("login")
        repository = data.get("repository") or {}
        node = repository.get("pullRequest")
        if node is None:
            return None
        return {
            "number": node.get("number"),
            "state": node.get("state"),
            "head_branch": node.get("headRefName"),
            "head_repository": (node.get("headRepository") or {}).get("nameWithOwner"),
            "repository": (node.get("baseRepository") or {}).get("nameWithOwner"),
            "closing_issues": [
                item.get("number")
                for item in (node.get("closingIssuesReferences") or {}).get(
                    "nodes", []
                )
            ],
            "viewer": viewer,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", required=True, help="work item id to bind")
    parser.add_argument("--pull-request", type=int, required=True)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--actor", default=None)
    parser.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", "https://api.github.com"))
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    if not token:
        print(f"BIND CONFIGURATION: no token in ${args.token_env} or $GH_TOKEN")
        return EXIT_CONFIGURATION
    if not args.repository:
        print("BIND CONFIGURATION: --repository or $GITHUB_REPOSITORY is required")
        return EXIT_CONFIGURATION

    code, report = bind(
        work_item_id=args.id,
        pull_request=args.pull_request,
        repository=args.repository,
        facts=GitHubFacts(args.repository, token, args.api_url),
        remote=args.remote,
        actor=args.actor,
    )

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"{report['result']} {args.id} pull_request={args.pull_request}")
        for key in (
            "binding_ref",
            "claim_record_sha",
            "binding_sha",
            "existing_binding_sha",
            "source_branch",
            "issue_number",
            "actor",
            "code",
            "reason",
        ):
            if report.get(key) is not None:
                print(f"{key}: {report[key]}")
    return code


if __name__ == "__main__":
    sys.exit(main())
