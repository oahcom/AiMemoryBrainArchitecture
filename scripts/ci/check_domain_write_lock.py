#!/usr/bin/env python3
"""AIMB advisory domain write-lock checker. Standard library only."""

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

EXIT_PASS = 0
EXIT_CONFLICT = 1
EXIT_CONFIG = 2
EXIT_INCOMPLETE = 3

HEX_SHA = re.compile(r"^[0-9a-fA-F]{40,64}$")
VALID_STATUS = {"active", "merged", "closed", "lock_released"}
VALID_MODE = {"write", "read"}


class InvalidMetadata(Exception):
    pass


class IncompleteSnapshot(Exception):
    pass


def normalize_path(value):
    if not isinstance(value, str) or not value:
        raise ValueError("empty path")
    if value.startswith("/") or "\\" in value or ":" in value:
        raise ValueError("absolute or platform-specific path")
    if any(x in value for x in ("*", "?", "//")):
        raise ValueError("glob or repeated separator")
    parts = value.rstrip("/").split("/")
    if not parts or any(x in ("", ".", "..") for x in parts):
        raise ValueError("invalid path segment")
    return unicodedata.normalize("NFC", "/".join(parts)).casefold()


def paths_overlap(left, right):
    a, b = normalize_path(left), normalize_path(right)
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IncompleteSnapshot(str(exc)) from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InvalidMetadata(str(exc)) from exc


def parse_time(value):
    if not isinstance(value, str) or not value:
        raise InvalidMetadata("missing lease timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError("timezone required")
        return result.astimezone(timezone.utc)
    except ValueError as exc:
        raise InvalidMetadata("invalid lease timestamp") from exc


def validate_lease(lease):
    required = (
        "repo", "pr_number", "owner_pr", "owner",
        "domain_ids", "mode", "paths", "base_sha", "status",
        "lease_id", "expires_at",
    )
    if not isinstance(lease, dict) or any(k not in lease for k in required):
        raise InvalidMetadata("missing lease field")
    if type(lease["pr_number"]) is not int or type(lease["owner_pr"]) is not int:
        raise InvalidMetadata("PR numbers must be integers")
    if lease["owner_pr"] != lease["pr_number"]:
        raise InvalidMetadata("WRITE_LOCK_OWNER_MISMATCH")
    if lease["mode"] not in VALID_MODE or lease["status"] not in VALID_STATUS:
        raise InvalidMetadata("invalid mode or status")
    if not isinstance(lease["domain_ids"], list) or not lease["domain_ids"]:
        raise InvalidMetadata("domain_ids must be nonempty")
    if not isinstance(lease["paths"], list) or not lease["paths"]:
        raise InvalidMetadata("paths must be nonempty")
    if not HEX_SHA.fullmatch(str(lease["base_sha"])):
        raise InvalidMetadata("invalid base_sha")
    normalized = [normalize_path(p) for p in lease["paths"]]
    if len(set(normalized)) != len(normalized):
        raise InvalidMetadata("duplicate normalized path")
    if not all(isinstance(x, str) and x for x in lease["domain_ids"]):
        raise InvalidMetadata("invalid domain_ids")
    if not isinstance(lease["owner"], str) or not lease["owner"]:
        raise InvalidMetadata("invalid owner")
    if not isinstance(lease["lease_id"], str) or not lease["lease_id"]:
        raise InvalidMetadata("invalid lease_id")
    return normalized


def validate_domain_ownership(lease, domains):
    domain_map = {
        d["id"]: d for d in domains
        if isinstance(d, dict) and isinstance(d.get("id"), str)
    }
    declared = []
    for domain_id in lease["domain_ids"]:
        domain = domain_map.get(domain_id)
        if domain is None:
            raise InvalidMetadata("unknown domain: " + domain_id)
        if domain.get("owner") != lease["owner"]:
            raise InvalidMetadata("domain owner mismatch")
        prefixes = domain.get("paths")
        if not isinstance(prefixes, list) or not prefixes:
            raise InvalidMetadata("invalid domain paths")
        declared.extend(normalize_path(p) for p in prefixes)

    for path in lease["paths"]:
        normalized = normalize_path(path)
        if not any(
            normalized == prefix or normalized.startswith(prefix + "/")
            for prefix in declared
        ):
            raise InvalidMetadata("path outside declared domains: " + path)


def is_live(lease, now):
    return lease["status"] == "active" and parse_time(lease["expires_at"]) > now


def check(root, domains_path, state_path, pr, mode):
    root = Path(root).resolve()
    domains_doc = load_json(domains_path)
    state = load_json(state_path)

    if domains_doc.get("schema_version") != 1 or state.get("schema_version") != 1:
        raise InvalidMetadata("unsupported schema version")
    if not isinstance(domains_doc.get("domains"), list):
        raise InvalidMetadata("domains must be a list")
    if not isinstance(state.get("leases"), list):
        raise IncompleteSnapshot("leases missing")

    leases = state["leases"]
    candidates = []
    for lease in leases:
        normalized = validate_lease(lease)
        validate_domain_ownership(lease, domains_doc["domains"])
        if lease["status"] == "active":
            for path in lease["paths"]:
                candidate = root.joinpath(*path.split("/"))
                try:
                    candidate.resolve().relative_to(root)
                except ValueError as exc:
                    raise InvalidMetadata("path escapes root") from exc
        if lease["pr_number"] == pr:
            candidates.append(lease)

    if len(candidates) != 1:
        raise IncompleteSnapshot(
            "expected exactly one lease for PR %s, found %s"
            % (pr, len(candidates))
        )

    candidate = candidates[0]
    if candidate["mode"] != mode:
        raise InvalidMetadata("CLI mode differs from declared lease mode")

    now = datetime.now(timezone.utc)
    if candidate["status"] != "active" or not is_live(candidate, now):
        raise InvalidMetadata("candidate lease is not active and unexpired")

    active_writers = [
        x for x in leases
        if x["pr_number"] != pr
        and x["repo"].casefold() == candidate["repo"].casefold()
        and x["mode"] == "write"
        and is_live(x, now)
    ]
    print(
        "WRITE_LOCK_SNAPSHOT: claims=%d active_writers=%d"
        % (len(leases), len(active_writers) + 1)
    )

    if mode == "read":
        print("WRITE_LOCK_ADVISORY: PASS count=0")
        return EXIT_PASS

    conflicts = []
    for other in active_writers:
        for left in candidate["paths"]:
            for right in other["paths"]:
                if paths_overlap(left, right):
                    conflicts.append({
                        "pr": other["pr_number"],
                        "left": left,
                        "right": right,
                        "lease_id": other["lease_id"],
                    })

    if conflicts:
        for item in conflicts:
            print("WRITE_PATH_CONFLICT: " + json.dumps(item, sort_keys=True))
        print("ACTION: BLOCK_SECOND_ACTIVE_PR")
        print("WRITE_LOCK_ADVISORY: CONFLICTS count=%d" % len(conflicts))
        return EXIT_CONFLICT

    print("WRITE_LOCK_ADVISORY: PASS count=0")
    return EXIT_PASS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    parser.add_argument("--domains", required=True)
    parser.add_argument("--state", required=True)
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--mode", choices=sorted(VALID_MODE), required=True)
    args = parser.parse_args()
    try:
        return check(args.root, args.domains, args.state, args.pr, args.mode)
    except IncompleteSnapshot as exc:
        print("WRITE_LOCK_SNAPSHOT_INCOMPLETE: " + str(exc))
        return EXIT_INCOMPLETE
    except (InvalidMetadata, ValueError, KeyError, TypeError) as exc:
        code = (
            "WRITE_LOCK_OWNER_MISMATCH"
            if "WRITE_LOCK_OWNER_MISMATCH" in str(exc)
            else "WRITE_LOCK_METADATA_INVALID"
        )
        print(code + ": " + str(exc))
        print("ACTION: REPAIR_DECLARATION before activation.")
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
