#!/usr/bin/env python3
"""Inventory, verify, plan and apply historical work-item claims.

Read-only first (p76 section 6.1). ``inventory`` never creates a ref;
``apply`` is the only command that writes, and it only ever creates a ref that
does not exist. An existing ref with a different record stops the run; it is
never overwritten.

Classification:
  manifest present at the source ref      -> MERGED   (provenance: historical_main_snapshot)
  open pull request, not on the source     -> CLAIMED
  closed-unmerged pull request             -> ABANDONED
  only prose mentions, no allocation       -> AMBIGUOUS_REFERENCE (never imported)
  two manifest paths declaring one id      -> HISTORICAL_COLLISION (never imported)

Exit codes: 0 ok, 1 violations, 2 incomplete.

Acceptance command from p76 section 6.3:
  migrate_work_item_claims.py verify --input INV --fail-on-collision --fail-on-ambiguous
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

import yaml

from claim_work_item_id import GitHub, ApiError

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
AID_ANY = re.compile(r"AID-[0-9]{4}-[0-9]{3}")
MANIFEST_ROOT = "14-ai-development/work-items"
MANIFEST_RE = re.compile(
    rf"^{MANIFEST_ROOT}/(?P<dir>AID-[0-9]{{4}}-[0-9]{{3}})/manifest\.ya?ml$"
)
RECORD_PATH_TEMPLATE = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
CLAIM_REF_PREFIX = "refs/heads/aid-claims/"
EXIT_OK, EXIT_VIOLATION, EXIT_INCOMPLETE = 0, 1, 2


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def scan_manifests(source_ref: str) -> tuple[str, list[dict], list[dict]]:
    commit = git("rev-parse", "--verify", f"{source_ref}^{{commit}}").strip()
    listing = git("ls-tree", "-r", "-z", "--name-only", "--full-tree", commit, "--", MANIFEST_ROOT)
    by_id: dict[str, list[dict]] = {}
    for path in listing.split("\0"):
        if not path or not MANIFEST_RE.match(path):
            continue
        blob = git("rev-parse", f"{commit}:{path}").strip()
        text = git("show", f"{commit}:{path}")
        data = yaml.safe_load(text)
        work_item_id = data.get("work_item_id") if isinstance(data, dict) else None
        if not isinstance(work_item_id, str) or not AID_RE.match(work_item_id):
            continue
        by_id.setdefault(work_item_id, []).append(
            {"manifest_path": path, "blob_sha": blob, "declared_dir": MANIFEST_RE.match(path).group("dir")}
        )
    entries: list[dict] = []
    collisions: list[dict] = []
    for work_item_id, records in sorted(by_id.items()):
        if len(records) > 1:
            collisions.append(
                {
                    "work_item_id": work_item_id,
                    "reason": "more than one manifest path declares this id at the source ref",
                    "paths": sorted(record["manifest_path"] for record in records),
                }
            )
            continue
        record = records[0]
        entries.append(
            {
                "work_item_id": work_item_id,
                "status": "MERGED",
                "manifest_path": record["manifest_path"],
                "blob_sha": record["blob_sha"],
                "source_commit": commit,
                "provenance_kind": "historical_main_snapshot",
                "evidence": [
                    {"type": "manifest", "ref": f"{source_ref}@{commit}", "path": record["manifest_path"]}
                ],
            }
        )
    return commit, entries, collisions


def scan_pull_requests(api: GitHub, max_pages: int) -> list[dict]:
    found: list[dict] = []
    for page in range(1, max_pages + 1):
        status, data = api.call(
            "GET", api.repo_path(f"/pulls?state=all&per_page=100&page={page}")
        )
        if status != 200 or not isinstance(data, list):
            raise ApiError(f"cannot list pull requests (page {page}): HTTP {status}")
        if not data:
            break
        for pull in data:
            text = f"{pull.get('title') or ''}\n{pull.get('body') or ''}"
            ids = sorted(set(AID_ANY.findall(text)))
            if not ids:
                continue
            found.append(
                {
                    "number": pull["number"],
                    "state": pull["state"],
                    "merged": bool(pull.get("merged_at")),
                    "head_ref": (pull.get("head") or {}).get("ref"),
                    "ids": ids,
                }
            )
        if len(data) < 100:
            break
    return found


def enrich(entries: list[dict], collisions: list[dict], pulls: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Fold pull-request evidence into entries; never guess an allocation."""
    merged_ids = {entry["work_item_id"]: entry for entry in entries}
    extra: dict[str, dict] = {}
    ambiguous: list[dict] = []
    for pull in pulls:
        for work_item_id in pull["ids"]:
            evidence = {
                "type": "pull-request",
                "number": pull["number"],
                "state": pull["state"],
                "merged": pull["merged"],
                "head_ref": pull["head_ref"],
            }
            if work_item_id in merged_ids:
                merged_ids[work_item_id]["evidence"].append(evidence)
                if pull["state"] == "open" and not pull["merged"]:
                    ambiguous.append(
                        {
                            "work_item_id": work_item_id,
                            "reason": "id is on the source ref and an open pull request claims it too",
                            "evidence": evidence,
                        }
                    )
                continue
            bucket = extra.setdefault(
                work_item_id,
                {
                    "work_item_id": work_item_id,
                    "status": "CLAIMED" if pull["state"] == "open" and not pull["merged"] else "ABANDONED",
                    "manifest_path": None,
                    "blob_sha": None,
                    "source_commit": None,
                    "provenance_kind": "historical_pull_request_evidence",
                    "evidence": [],
                },
            )
            bucket["evidence"].append(evidence)
            if pull["state"] == "open" and not pull["merged"]:
                bucket["status"] = "CLAIMED"
    entries = entries + [extra[key] for key in sorted(extra)]
    for entry in entries:
        if entry["manifest_path"] is None and len(entry["evidence"]) > 1:
            # Several closed-unmerged references to one absent id is the
            # AID-2026-292 shape: one abandoned allocation, not a free number.
            entry["status"] = "ABANDONED"
    return entries, collisions, ambiguous


def cmd_inventory(args: argparse.Namespace) -> int:
    commit, entries, collisions = scan_manifests(args.source_ref)
    ambiguous: list[dict] = []
    incomplete: list[dict] = []
    if args.include_pull_requests or args.include_issues:
        token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
        repository = args.repository or os.environ.get("GITHUB_REPOSITORY", "")
        if not token or not repository:
            print(
                "INCOMPLETE: --include-pull-requests/--include-issues needs a token "
                f"in ${args.token_env}/$GH_TOKEN and --repository",
                file=sys.stderr,
            )
            return EXIT_INCOMPLETE
        api = GitHub(args.api_url, repository, token)
        try:
            pulls = scan_pull_requests(api, args.max_pages)
        except ApiError as exc:
            print(f"INCOMPLETE: {exc}", file=sys.stderr)
            return EXIT_INCOMPLETE
        entries, collisions, ambiguous = enrich(entries, collisions, pulls)
        if args.include_issues:
            incomplete.append(
                {
                    "reason": "issue-body scanning is not implemented; run with "
                    "--include-pull-requests and adjudicate issues manually",
                }
            )
    inventory = {
        "generated_at": now(),
        "source_ref": args.source_ref,
        "source_commit": commit,
        "entries": entries,
        "collisions": collisions,
        "ambiguous": ambiguous,
        "incomplete": incomplete,
    }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(inventory, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        f"inventory: entries={len(entries)} collisions={len(collisions)} "
        f"ambiguous={len(ambiguous)} incomplete={len(incomplete)} -> {args.output}"
    )
    return EXIT_OK


def load_inventory(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def validate_inventory(inventory: dict) -> list[str]:
    problems: list[str] = []
    seen: dict[str, int] = {}
    for entry in inventory.get("entries", []):
        work_item_id = entry.get("work_item_id")
        if not isinstance(work_item_id, str) or not AID_RE.match(work_item_id):
            problems.append(f"entry has an invalid work_item_id: {work_item_id!r}")
            continue
        seen[work_item_id] = seen.get(work_item_id, 0) + 1
        if entry.get("status") not in {"CLAIMED", "MERGED", "ABANDONED", "EXPIRED"}:
            problems.append(f"{work_item_id}: invalid status {entry.get('status')!r}")
        if entry.get("status") == "MERGED" and not entry.get("manifest_path"):
            problems.append(f"{work_item_id}: MERGED without a manifest_path")
    for work_item_id, count in sorted(seen.items()):
        if count > 1:
            problems.append(f"{work_item_id}: appears {count} times in the inventory")
    return problems


def cmd_verify(args: argparse.Namespace) -> int:
    inventory = load_inventory(args.input)
    problems = validate_inventory(inventory)
    collisions = inventory.get("collisions", [])
    ambiguous = inventory.get("ambiguous", [])
    incomplete = inventory.get("incomplete", [])

    for problem in problems:
        print(f"VIOLATION: {problem}")
    for collision in collisions:
        print(f"COLLISION: {collision['work_item_id']} {collision['reason']}")
    for item in ambiguous:
        print(f"AMBIGUOUS: {item['work_item_id']} {item['reason']}")
    for item in incomplete:
        print(f"INCOMPLETE: {item['reason']}")

    failed = False
    if problems:
        failed = True
    if collisions and args.fail_on_collision:
        failed = True
    if ambiguous and args.fail_on_ambiguous:
        failed = True
    if incomplete:
        print("MIGRATION VERIFY: INCOMPLETE")
        return EXIT_INCOMPLETE
    if failed:
        print(
            f"MIGRATION VERIFY: VIOLATION (entries={len(inventory.get('entries', []))} "
            f"collisions={len(collisions)} ambiguous={len(ambiguous)})"
        )
        return EXIT_VIOLATION
    print(
        f"MIGRATION VERIFY: PASS (entries={len(inventory.get('entries', []))} "
        f"collisions={len(collisions)} ambiguous={len(ambiguous)})"
    )
    return EXIT_OK


def render_record(entry: dict, generated_at: str) -> str:
    work_item_id = entry["work_item_id"]
    status = entry["status"]
    manifest = entry.get("manifest_path") or f"{MANIFEST_ROOT}/{work_item_id}/manifest.yaml"
    lines = [
        "schema_version: 1",
        f"work_item_id: {work_item_id}",
        f"status: {status}",
        "",
        "claim:",
        "  principal: NOT_RECORDED",
        "  actor: NOT_RECORDED",
        "  issue_number: null",
        "  pull_request_number: null",
        "  source_branch: null",
        f'  created_at: "{generated_at}"',
        '  expires_at: null',
        f'  nonce: "migration-{work_item_id}"',
        "",
        "target:",
        f"  manifest_path: {manifest}",
        "",
        "provenance:",
        f"  kind: {entry.get('provenance_kind', 'historical_main_snapshot')}",
        "  claim_commit: SELF",
        "  claim_commit_derivation: ref_object_sha",
    ]
    if entry.get("source_commit"):
        lines.append(f"  source_commit: {entry['source_commit']}")
    if entry.get("blob_sha"):
        lines.append(f"  manifest_blob_sha: {entry['blob_sha']}")
    lines.append("  evidence:")
    for evidence in entry.get("evidence", []):
        lines.append(f"    - {json.dumps(evidence, sort_keys=True)}")
    return "\n".join(lines) + "\n"


def cmd_plan(args: argparse.Namespace) -> int:
    inventory = load_inventory(args.input)
    problems = validate_inventory(inventory)
    if problems or inventory.get("collisions") or inventory.get("ambiguous"):
        for problem in problems:
            print(f"VIOLATION: {problem}")
        for collision in inventory.get("collisions", []):
            print(f"COLLISION: {collision['work_item_id']}")
        for item in inventory.get("ambiguous", []):
            print(f"AMBIGUOUS: {item['work_item_id']}")
        print("MIGRATION PLAN: refused; run verify and adjudicate first")
        return EXIT_VIOLATION
    generated_at = inventory.get("generated_at") or now()
    records = []
    for entry in inventory["entries"]:
        records.append(
            {
                "work_item_id": entry["work_item_id"],
                "status": entry["status"],
                "path": RECORD_PATH_TEMPLATE.format(work_item_id=entry["work_item_id"]),
                "content": render_record(entry, generated_at),
                "ref": CLAIM_REF_PREFIX + entry["work_item_id"],
            }
        )
    plan = {
        "generated_at": generated_at,
        "source_commit": inventory.get("source_commit"),
        "base_ref": args.base_ref,
        "records": records,
    }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(f"plan: records={len(records)} -> {args.output}")
    return EXIT_OK


def cmd_apply(args: argparse.Namespace) -> int:
    plan = load_inventory(args.plan)
    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    repository = args.repository or os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repository:
        print("INCOMPLETE: apply needs a token and --repository", file=sys.stderr)
        return EXIT_INCOMPLETE
    api = GitHub(args.api_url, repository, token)
    try:
        status, data = api.call("GET", api.repo_path(f"/git/ref/heads/{args.base_ref}"))
        if status != 200:
            raise ApiError(f"cannot resolve {args.base_ref}: HTTP {status}")
        base_sha = data["object"]["sha"]
        status, base_commit = api.call("GET", api.repo_path(f"/git/commits/{base_sha}"))
        if status != 200:
            raise ApiError(f"cannot read base commit: HTTP {status}")
        base_tree = base_commit["tree"]["sha"]

        tree_entries = []
        for record in plan["records"]:
            status, blob = api.call(
                "POST", api.repo_path("/git/blobs"),
                {"content": record["content"], "encoding": "utf-8"},
            )
            if status != 201:
                raise ApiError(f"cannot create blob for {record['work_item_id']}: HTTP {status}")
            tree_entries.append(
                {"path": record["path"], "mode": "100644", "type": "blob", "sha": blob["sha"]}
            )
        status, tree = api.call(
            "POST", api.repo_path("/git/trees"), {"base_tree": base_tree, "tree": tree_entries}
        )
        if status != 201:
            raise ApiError(f"cannot create migration tree: HTTP {status}")
        status, commit = api.call(
            "POST", api.repo_path("/git/commits"),
            {"message": args.message, "tree": tree["sha"], "parents": [base_sha]},
        )
        if status != 201:
            raise ApiError(f"cannot create migration commit: HTTP {status}")
        migration_sha = commit["sha"]

        imported = skipped = 0
        for record in plan["records"]:
            ref = record["ref"]
            suffix = ref[len("refs/heads/"):]
            probe_status, probe = api.call("GET", api.repo_path(f"/git/ref/heads/{suffix}"))
            if probe_status == 200:
                existing_sha = probe["object"]["sha"]
                existing, _ = read_record_at(api, existing_sha, record["path"])
                if existing is not None and existing.strip() == record["content"].strip():
                    skipped += 1
                    print(f"SKIP {record['work_item_id']} already imported at {existing_sha}")
                    continue
                print(
                    f"STOP {record['work_item_id']} exists at {existing_sha} with a "
                    "different record; nothing was overwritten"
                )
                return EXIT_VIOLATION
            create_status, body = api.call(
                "POST", api.repo_path("/git/refs"), {"ref": ref, "sha": migration_sha}
            )
            if create_status == 201:
                imported += 1
                print(f"IMPORTED {record['work_item_id']} -> {ref}")
            elif create_status in (409, 422):
                print(f"STOP {record['work_item_id']} was created concurrently; re-run apply")
                return EXIT_VIOLATION
            else:
                raise ApiError(f"cannot create {ref}: HTTP {create_status} {body}")
    except ApiError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return EXIT_INCOMPLETE
    print(f"apply: imported={imported} skipped={skipped} migration_commit={migration_sha}")
    return EXIT_OK


def read_record_at(api: GitHub, commit_sha: str, path: str) -> tuple[str | None, str]:
    status, data = api.call("GET", api.repo_path(f"/contents/{path}?ref={commit_sha}"))
    if status != 200 or not isinstance(data, dict):
        return None, f"cannot read {path} at {commit_sha}: HTTP {status}"
    import base64

    try:
        return base64.b64decode(data.get("content", "")).decode("utf-8"), ""
    except (ValueError, UnicodeDecodeError) as exc:
        return None, f"cannot decode {path}: {exc}"


def cmd_verify_remote(args: argparse.Namespace) -> int:
    plan = load_inventory(args.plan)
    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    repository = args.repository or os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repository:
        print("INCOMPLETE: verify-remote needs a token and --repository", file=sys.stderr)
        return EXIT_INCOMPLETE
    api = GitHub(args.api_url, repository, token)
    try:
        remote: dict[str, str] = {}
        page = 1
        while True:
            status, data = api.call(
                "GET", api.repo_path(f"/git/refs/heads/aid-claims?per_page=100&page={page}")
            )
            if status == 404:
                data = []
                status = 200
            if status != 200 or not isinstance(data, list):
                raise ApiError(f"cannot list claim refs: HTTP {status}")
            if not data:
                break
            for item in data:
                remote[item["ref"][len(CLAIM_REF_PREFIX):]] = item["object"]["sha"]
            if len(data) < 100:
                break
            page += 1
    except ApiError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return EXIT_INCOMPLETE

    planned = {record["work_item_id"]: record for record in plan["records"]}
    missing = sorted(set(planned) - set(remote))
    extra = sorted(set(remote) - set(planned))
    mismatched = []
    for work_item_id in sorted(set(planned) & set(remote)):
        content, _ = read_record_at(api, remote[work_item_id], planned[work_item_id]["path"])
        if content is None or content.strip() != planned[work_item_id]["content"].strip():
            mismatched.append(work_item_id)

    print(
        f"verify-remote: planned={len(planned)} remote={len(remote)} "
        f"missing={len(missing)} extra={len(extra)} mismatched={len(mismatched)}"
    )
    for work_item_id in missing:
        print(f"MISSING {work_item_id}")
    for work_item_id in extra:
        print(f"EXTRA {work_item_id}")
    for work_item_id in mismatched:
        print(f"MISMATCHED {work_item_id}")
    if missing or mismatched or (args.require_exact_set and extra):
        print("MIGRATION VERIFY-REMOTE: VIOLATION")
        return EXIT_VIOLATION
    print("MIGRATION VERIFY-REMOTE: PASS")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    parser.add_argument("--repository", default=None)
    parser.add_argument("--api-url", default="https://api.github.com")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inventory")
    p.add_argument("--source-ref", default="origin/main")
    p.add_argument("--include-pull-requests", action="store_true")
    p.add_argument("--include-issues", action="store_true")
    p.add_argument("--max-pages", type=int, default=5)
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_inventory)

    p = sub.add_parser("verify")
    p.add_argument("--input", required=True)
    p.add_argument("--fail-on-collision", action="store_true")
    p.add_argument("--fail-on-ambiguous", action="store_true")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("plan")
    p.add_argument("--input", required=True)
    p.add_argument("--base-ref", default="main")
    p.add_argument("--output", required=True)
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("apply")
    p.add_argument("--plan", required=True)
    p.add_argument("--base-ref", default="main")
    p.add_argument("--message", default="migrate(aid-claims): import historical claims")
    p.set_defaults(func=cmd_apply)

    p = sub.add_parser("verify-remote")
    p.add_argument("--plan", required=True)
    p.add_argument("--require-exact-set", action="store_true")
    p.set_defaults(func=cmd_verify_remote)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
