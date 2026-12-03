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

Exit codes: 0 CLAIMED, 3 ALREADY_CLAIMED, 4 ID_ALREADY_PRESENT_IN_BASE_TREE,
2 ERROR (nothing was decided).
"""
from __future__ import annotations

import argparse
import base64
import http.client
import json
import os
import re
import secrets
import subprocess
import sys
import urllib.error
import urllib.request

import yaml
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
CANDIDATE_REF_PREFIX = "refs/heads/aid-claim-candidates/"
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
KNOWN_STATUSES = frozenset({"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"})
EXIT_CLAIMED = 0
EXIT_ERROR = 2
EXIT_ALREADY_CLAIMED = 3

# A claim ref can never be updated (ruleset 28372909 forbids update, deletion
# and non-fast-forward with no bypass actor). A record created without a
# binding target therefore can never acquire one, and every pull request that
# cites the id stays red forever. The only defence is to refuse creation.
UNBOUND_CLAIM_PROBLEM = (
    "claim refs are immutable (ruleset 28372909); a claim created without a "
    "binding target can never be bound and will block every PR that cites this "
    "AID: pass --pull-request <N> or --issue <N>"
)


class ApiError(RuntimeError):
    """The API could not answer; no verdict may be reported."""


class IdAlreadyPresentInTree(RuntimeError):
    """The id is already occupied by the authoritative tree.

    Raised before any candidate commit, candidate ref or claim ref exists, so a
    rejected request leaves no trace on the server.
    """


EXIT_ID_ALREADY_PRESENT_IN_TREE = 4
TREE_MANIFEST_ROOT = "14-ai-development/work-items"
TREE_INDEX_PATH = f"{TREE_MANIFEST_ROOT}/INDEX.md"
TREE_MANIFEST_RE = re.compile(
    rf"^{TREE_MANIFEST_ROOT}/AID-[0-9]{{4}}-[0-9]{{3,4}}/manifest\.ya?ml$"
)
# Only top-level work_item_id / aid declarations are matched here.
# The ^ anchor is intentional: indented keys are not flat identity fields.
DECLARED_ID_RE = re.compile(
    r"^(?:work_item_id|aid):\s*[\"']?(AID-[0-9]{4}-[0-9]{3,4})[\"']?\s*$",
    re.M,
)
STAGE0_RECORD_TYPE_RE = re.compile(
    r"""^record_type:\s*["']?STAGE_0_WORK_ITEM_REGISTRATION["']?\s*(?:#.*)?$""",
    re.M,
)

WORK_ITEM_BLOCK_RE = re.compile(r"^work_item:\s*(?:#.*)?$", re.M)

NESTED_FIELD_RE = re.compile(
    r"""^([ \t]+)(proposed_id|identifier_status):\s*(.*?)\s*(?:#.*)?$"""
)

APPROVED_STAGE0_IDENTIFIER_STATUS = (
    "coordinator_verified_unique_see_identifier_evidence"
)

INDEX_ID_RE = re.compile(
    r"\[(AID-[0-9]{4}-[0-9]{3,4})\]"
    r"\((AID-[0-9]{4}-[0-9]{3,4})/manifest\.ya?ml\)"
)
def _yaml_plain_scalar(value: str) -> str:
    """Read the simple scalar forms used by the identity fields.

    This deliberately is not a general YAML parser. Identity declarations are
    restricted to one-line scalar values; unsupported YAML forms are not
    interpreted as identities.
    """
    value = value.strip()
    if value.startswith(("'", '"')):
        quote = value[0]
        if len(value) < 2 or value[-1] != quote:
            return ""
        return value[1:-1]
    return value


def _stage0_nested_identity(text: str) -> tuple[str | None, str | None]:
    """Return (proposed_id, identifier_status) from a STAGE_0 work_item block.

    Only direct child fields of the top-level work_item mapping are considered.
    For non-STAGE_0 manifests, or manifests without a top-level work_item
    mapping, return (None, None).
    """
    if STAGE0_RECORD_TYPE_RE.search(text) is None:
        return None, None

    lines = text.splitlines()
    block_start = None
    for index, line in enumerate(lines):
        if WORK_ITEM_BLOCK_RE.fullmatch(line):
            block_start = index
            break

    if block_start is None:
        return None, None

    fields: dict[str, str] = {}
    direct_child_indent: str | None = None

    for line in lines[block_start + 1 :]:
        if line.strip() and not line[0].isspace():
            break

        match = NESTED_FIELD_RE.match(line)
        if match is None:
            continue

        indent, key, raw_value = match.groups()
        if direct_child_indent is None:
            direct_child_indent = indent
        if indent != direct_child_indent:
            continue

        fields[key] = _yaml_plain_scalar(raw_value)

    return fields.get("proposed_id"), fields.get("identifier_status")


def _manifest_declared_identities(text: str) -> tuple[set[str], str | None]:
    """Return recognized identities and an unverified STAGE_0 candidate.

    Top-level work_item_id / aid fields retain their flat-manifest behavior.
    A nested proposed_id is recognized only for the exact approved STAGE_0
    status. An unapproved proposed_id is returned separately so the caller can
    reject a matching claim attempt through the existing ApiError path.
    """
    declared = {
        match.group(1)
        for match in DECLARED_ID_RE.finditer(text)
    }

    proposed_id, identifier_status = _stage0_nested_identity(text)
    if proposed_id is None:
        return declared, None

    if not AID_RE.fullmatch(proposed_id):
        return declared, None

    if identifier_status == APPROVED_STAGE0_IDENTIFIER_STATUS:
        declared.add(proposed_id)
        return declared, None

    return declared, proposed_id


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
    pull_request_number: int | None = None,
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
    if issue_number is None and pull_request_number is None:
        problems.append(UNBOUND_CLAIM_PROBLEM)
    if issue_number is not None and issue_number <= 0:
        problems.append(f"issue_number {issue_number!r} is not a positive integer")
    if pull_request_number is not None and pull_request_number <= 0:
        problems.append(
            f"pull_request_number {pull_request_number!r} is not a positive integer"
        )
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
    pull_request_number: int | None = None,
) -> str:
    """The immutable claim record. Deterministic for a given nonce and clock."""
    issue = "null" if issue_number is None else str(issue_number)
    pull_request = (
        "null" if pull_request_number is None else str(pull_request_number)
    )
    return (
        "schema_version: 1\n"
        f"work_item_id: {work_item_id}\n"
        "status: CLAIMED\n"
        "\n"
        "claim:\n"
        f"  principal: {principal}\n"
        f"  actor: {actor}\n"
        f"  issue_number: {issue}\n"
        f"  pull_request_number: {pull_request}\n"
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
        "  claim_ref: refs/heads/aid-claims/" + work_item_id + "\n"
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
                status = response.status
                payload = response.read()
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            try:
                parsed = json.loads(payload) if payload else None
            except json.JSONDecodeError:
                parsed = payload.decode("utf-8", "replace")
            return exc.code, parsed
        except (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            http.client.HTTPException,
        ) as exc:
            raise ApiError(f"{method} {path}: {type(exc).__name__}: {exc}") from exc
        if not payload:
            return status, None
        try:
            return status, json.loads(payload)
        except json.JSONDecodeError as exc:
            # A body that stops mid-JSON is a truncated read, not an answer.
            raise ApiError(
                f"{method} {path}: response body is not complete JSON "
                f"({type(exc).__name__}: {exc})"
            ) from exc

    def repo_path(self, suffix: str) -> str:
        return f"/repos/{self.repository}{suffix}"


def resolve_base_commit(api, base_ref: str) -> str:
    status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{base_ref}"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot resolve base ref {base_ref}: HTTP {status}")
    return data["object"]["sha"]


def _remote_tree_entries(api, base_sha: str) -> dict[str, str]:
    status, commit = api.call("GET", api.repo_path(f"/git/commits/{base_sha}"))
    if status != 200 or not isinstance(commit, dict):
        raise ApiError(f"cannot read base commit {base_sha}: HTTP {status}")
    tree_sha = commit["tree"]["sha"]
    status, data = api.call("GET", api.repo_path(f"/git/trees/{tree_sha}?recursive=1"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot read base tree {tree_sha}: HTTP {status}")
    if data.get("truncated"):
        raise ApiError(
            f"base tree {tree_sha} listing is truncated; the tree cannot be "
            "inspected completely, so no occupancy verdict is possible"
        )
    entries: dict[str, str] = {}
    for item in data.get("tree", []):
        if item.get("type") == "blob":
            entries[item["path"]] = item["sha"]
    return entries


def _local_tree_entries(base_sha: str, repo_root: str) -> dict[str, str]:
    """Every blob in ``base_sha``'s tree, read from the local object database.

    ``git ls-tree -r`` over a present commit is complete by construction, which
    is exactly what a truncated ``?recursive=1`` response is not. A missing
    object is an error, never an empty or partial answer: the caller must
    ``git fetch`` it and retry.
    """
    probe = subprocess.run(
        ["git", "cat-file", "-e", f"{base_sha}^{{commit}}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if probe.returncode:
        raise ApiError(
            f"base commit {base_sha} is not present in the local repository at "
            f"{repo_root}; cannot fall back to git ls-tree "
            f"({probe.stderr.strip() or f'exit {probe.returncode}'})"
        )
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "-z", base_sha],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if listing.returncode:
        raise ApiError(
            f"git ls-tree -r {base_sha} failed in {repo_root}: "
            f"{listing.stderr.strip() or f'exit {listing.returncode}'}"
        )
    entries: dict[str, str] = {}
    for record in listing.stdout.split("\0"):
        if not record:
            continue
        meta, _, path = record.partition("\t")
        fields = meta.split()
        if len(fields) != 3 or fields[1] != "blob":
            continue
        entries[path] = fields[2]
    return entries


def base_tree_entries(
    api, base_sha: str, repo_root: str | None = None
) -> dict[str, str]:
    """Every blob path in the base commit's tree, or an error.

    A truncated listing is not a partial answer: it is an unreadable tree, and
    the claim must not proceed on it. The REST walk is what truncates in
    practice (~1MB ``?recursive=1`` bodies), so a failed REST read falls back to
    the local object database through ``git ls-tree -r``. The fallback is
    complete or it raises: a base commit that is absent locally is an explicit
    error, never a partial or empty tree.

    Unverified hypothesis for why the body stops at ~981KB: a compressed
    response read as raw ``Content-Length`` bytes rather than through a declared
    ``Content-Encoding`` (AID-2026-824's claim only passed with a temporary
    copy that sent ``Accept-Encoding: gzip``). This fallback does not depend on
    that hypothesis being true.
    """
    try:
        return _remote_tree_entries(api, base_sha)
    except ApiError as remote_exc:
        try:
            return _local_tree_entries(base_sha, repo_root or os.getcwd())
        except ApiError as local_exc:
            raise ApiError(f"{remote_exc}; local git fallback failed: {local_exc}") from local_exc


def _local_blob_text(blob_sha: str, repo_root: str) -> str:
    """A blob's bytes, read from the local object database.

    A missing object is an explicit error, never an empty body: the caller
    falls back to the REST blob API, which is the only read that can cover a
    checkout that never fetched the base commit.
    """
    probe = subprocess.run(
        ["git", "cat-file", "-e", f"{blob_sha}^{{blob}}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        raise ApiError(
            f"blob {blob_sha} is not present in the local repository at {repo_root}"
        )
    read = subprocess.run(
        ["git", "cat-file", "blob", blob_sha],
        cwd=repo_root,
        capture_output=True,
    )
    if read.returncode != 0:
        detail = read.stderr.decode("utf-8", "replace").strip()
        raise ApiError(f"git cat-file blob {blob_sha} failed in {repo_root}: {detail}")
    return read.stdout.decode("utf-8", "replace")


def _blob_text(api, blob_sha: str, repo_root: str | None = None) -> str:
    """A blob's text: local object database first, REST blob API as fallback.

    Git blobs are content-addressed: the object stored under ``blob_sha`` is
    byte-identical to the one the API serves, so an occupancy verdict does not
    depend on which side supplies the bytes. Reading locally is not an
    approximation of the API answer -- it is the same answer, without 350-400
    requests per claim burning the REST core (and without the intermittent
    ``IncompleteRead`` / ``RemoteDisconnected`` those requests hit).

    Only a blob absent from the local repository falls back to the REST read;
    a local read failure never becomes "the blob does not exist". When the
    remote read fails too, the error propagates and the claim stops.
    """
    try:
        return _local_blob_text(blob_sha, repo_root or os.getcwd())
    except ApiError:
        pass

    status, data = api.call("GET", api.repo_path(f"/git/blobs/{blob_sha}"))
    if status != 200 or not isinstance(data, dict):
        raise ApiError(f"cannot read blob {blob_sha}: HTTP {status}")
    if data.get("encoding") != "base64":
        raise ApiError(
            f"blob {blob_sha} was not returned base64-encoded "
            f"(encoding={data.get('encoding')!r}); a body GitHub declined to "
            "encode is not the blob"
        )
    compact = "".join(str(data.get("content", "")).split())
    try:
        return base64.b64decode(compact, validate=True).decode("utf-8", "replace")
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiError(f"cannot decode blob {blob_sha}: {exc}") from exc


def check_id_absent_from_tree(
    api, *, base_sha: str, work_item_id: str, repo_root: str | None = None
) -> None:
    """Refuse an id the authoritative tree already owns.

    Three independent signals, any one of which is enough: the canonical
    manifest path exists, some manifest declares the id (even under a different
    directory), or INDEX already registers it.

    Top-level work_item_id / aid declarations retain their flat-manifest
    behavior. A nested STAGE_0 proposed_id is authoritative only when its
    identifier_status is the exact coordinator-verified value. If an
    unapproved nested candidate equals the requested id, reject through the
    existing ApiError path rather than silently trusting it or proceeding.

    ``repo_root`` lets the tree and blob reads come from the local object
    database; it changes where the bytes are read, never what they mean.
    """
    entries = base_tree_entries(api, base_sha, repo_root)

    canonical = f"{TREE_MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    if canonical in entries:
        raise IdAlreadyPresentInTree(
            f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
            f"(canonical manifest {canonical} exists at base {base_sha})"
        )

    manifests = sorted(path for path in entries if TREE_MANIFEST_RE.match(path))

    def declared_identities(
        path: str,
    ) -> tuple[str, set[str], str | None]:
        text = _blob_text(api, entries[path], repo_root)
        declared, unverified_nested = _manifest_declared_identities(text)
        return path, declared, unverified_nested

    if manifests:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for path, declared, unverified_nested in pool.map(
                declared_identities, manifests
            ):
                if work_item_id in declared:
                    raise IdAlreadyPresentInTree(
                        f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
                        f"(declared by {path} at base {base_sha})"
                    )

                if unverified_nested == work_item_id:
                    raise ApiError(
                        f"unverified STAGE_0 work_item.proposed_id "
                        f"{work_item_id} in {path}: "
                        "identifier_status must equal "
                        f"{APPROVED_STAGE0_IDENTIFIER_STATUS!r}; "
                        "the proposed id is not accepted as an identity"
                    )

    index_sha = entries.get(TREE_INDEX_PATH)
    if index_sha is not None:
        registered = {
            match.group(1) for match in INDEX_ID_RE.finditer(_blob_text(api, index_sha, repo_root))
        }
        if work_item_id in registered:
            raise IdAlreadyPresentInTree(
                f"ID_ALREADY_PRESENT_IN_BASE_TREE: {work_item_id} "
                f"(registered in {TREE_INDEX_PATH} at base {base_sha})"
            )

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


def verify_candidate_record(
    api,
    *,
    candidate_sha: str,
    work_item_id: str,
    record_path: str,
) -> None:
    """Step 2b: refuse to publish a candidate that cannot carry its own record.

    A claim ref is immutable, so a ref published over a commit without a
    readable record can never be repaired: every branch that later cites the
    id stays red forever. The commit is therefore re-read from GitHub and the
    record is parsed back before the ref is created.
    """
    status, commit = api.call("GET", api.repo_path(f"/git/commits/{candidate_sha}"))
    if status != 200 or not isinstance(commit, dict):
        raise ApiError(f"cannot read candidate commit {candidate_sha}: HTTP {status}")

    tree_sha = commit.get("tree", {}).get("sha")
    if not isinstance(tree_sha, str):
        raise ApiError(f"candidate commit {candidate_sha} carries no tree")

    status, tree = api.call("GET", api.repo_path(f"/git/trees/{tree_sha}?recursive=1"))
    if status != 200 or not isinstance(tree, dict):
        raise ApiError(f"cannot read candidate tree {tree_sha}: HTTP {status}")
    if tree.get("truncated"):
        raise ApiError(f"candidate tree {tree_sha} listing is truncated")

    entries = {
        item.get("path"): item.get("sha")
        for item in tree.get("tree", [])
        if item.get("type") == "blob"
    }
    blob_sha = entries.get(record_path)
    if not isinstance(blob_sha, str):
        raise ApiError(f"candidate does not contain {record_path}")

    try:
        record = yaml.safe_load(_blob_text(api, blob_sha))
    except yaml.YAMLError as exc:
        raise ApiError(f"candidate record is not valid YAML: {exc}") from exc
    if not isinstance(record, dict):
        raise ApiError("candidate record is not a mapping")

    if record.get("work_item_id") != work_item_id:
        raise ApiError(
            f"candidate record ID {record.get('work_item_id')!r} != {work_item_id!r}"
        )
    if record.get("status") != "CLAIMED":
        raise ApiError(f"candidate record status {record.get('status')!r} is not CLAIMED")

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        raise ApiError("candidate record has no provenance")
    if provenance.get("kind") != "live_claim":
        raise ApiError(f"candidate provenance kind {provenance.get('kind')!r} is not live_claim")
    if provenance.get("claim_ref") != CLAIM_REF_PREFIX + work_item_id:
        raise ApiError(
            f"candidate provenance claim_ref {provenance.get('claim_ref')!r} does not name this id"
        )
    if provenance.get("claim_commit") != "SELF":
        raise ApiError("candidate provenance claim_commit is not SELF")
    if provenance.get("claim_commit_derivation") != "ref_object_sha":
        raise ApiError("candidate provenance derivation is not ref_object_sha")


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
    pull_request_number: int | None = None,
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
        pull_request_number,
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
        pull_request_number=pull_request_number,
    )
    record_path = RECORD_PATH_TEMPLATE.format(work_item_id=work_item_id)
    claim_ref = CLAIM_REF_PREFIX + work_item_id
    candidate_ref = CANDIDATE_REF_PREFIX + f"{work_item_id}-{nonce[:12]}"

    base_sha = resolve_base_commit(api, base_ref)

    # Tree preflight: an id the authoritative tree already owns can never be
    # claimed, no matter how many create-only requests race for it. This runs
    # before any blob, tree, commit or candidate ref exists.
    try:
        check_id_absent_from_tree(api, base_sha=base_sha, work_item_id=work_item_id)
    except IdAlreadyPresentInTree as exc:
        return EXIT_ID_ALREADY_PRESENT_IN_TREE, {
            "result": "ID_ALREADY_PRESENT_IN_BASE_TREE",
            "work_item_id": work_item_id,
            "base_ref": base_ref,
            "base_sha": base_sha,
            "reason": str(exc),
        }

    candidate_sha = publish_candidate(
        api,
        base_sha=base_sha,
        record_path=record_path,
        record_text=record_text,
        message=f"claim({work_item_id}): create-only claim record",
    )
    verify_candidate_record(
        api,
        candidate_sha=candidate_sha,
        work_item_id=work_item_id,
        record_path=record_path,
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
        created_sha = create_body.get("object", {}).get("sha", candidate_sha)
        if created_sha != candidate_sha:
            raise ApiError(
                f"created claim ref points at {created_sha}, not the verified candidate {candidate_sha}"
            )
        report.update(
            result="CLAIMED",
            claim_commit=created_sha,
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
    p.add_argument(
        "--pull-request",
        type=int,
        default=None,
        help="the pull request this claim is bound to; recorded in the record",
    )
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
            pull_request_number=args.pull_request,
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
        elif report["result"] == "ID_ALREADY_PRESENT_IN_BASE_TREE":
            print(f"base_sha: {report.get('base_sha')}")
            print(f"reason: {report.get('reason')}")
            print("no candidate ref, claim ref or claim commit was created")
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
