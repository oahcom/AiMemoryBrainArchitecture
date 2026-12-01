#!/usr/bin/env python3
"""Deterministic AIMB work-item merge event scheduler."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_CONFIG = 2
EXIT_INCOMPLETE = 3
EXIT_CONFLICT = 7


class Conflict(Exception):
    pass


class Invalid(Exception):
    pass


class Incomplete(Exception):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def event_id(work_item_id, event_type):
    raw = (work_item_id + ":" + event_type).encode("utf-8")
    return "evt-" + hashlib.sha256(raw).hexdigest()


def load_state(path):
    try:
        state = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise Incomplete("state file missing") from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise Invalid(str(exc)) from exc
    if state.get("schema_version") != 1:
        raise Invalid("unsupported state schema")
    if type(state.get("revision")) is not int:
        raise Invalid("revision must be integer")
    for key in ("work_items", "events", "dead_letters"):
        if not isinstance(state.get(key), list):
            raise Invalid(key + " must be a list")
    return state


def dead_letter(state, event, reason):
    record = {"event_id": event.get("event_id"), "reason": reason,
              "payload": event}
    if record not in state["dead_letters"]:
        state["dead_letters"].append(record)


def apply_event(state, event, expected_revision):
    if state["revision"] != expected_revision:
        raise Conflict("revision mismatch")

    if not isinstance(event, dict):
        raise Invalid("event must be an object")
    if event.get("event_type") != "WORK_ITEM_MERGED":
        dead_letter(state, event, "UNKNOWN_EVENT_TYPE")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "UNKNOWN_EVENT_TYPE"}

    wid = event.get("work_item_id")
    if not isinstance(wid, str) or not wid:
        dead_letter(state, event, "INVALID_WORK_ITEM_ID")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "INVALID_WORK_ITEM_ID"}

    expected_id = event_id(wid, "WORK_ITEM_MERGED")
    if event.get("event_id") != expected_id:
        dead_letter(state, event, "INVALID_EVENT_ID")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "INVALID_EVENT_ID"}

    previous = next(
        (x for x in state["events"] if x.get("event_id") == expected_id),
        None,
    )
    if previous is not None:
        if canonical(previous.get("payload")) == canonical(event):
            return previous["result"]
        dead_letter(state, event, "EVENT_PAYLOAD_CONFLICT")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "EVENT_PAYLOAD_CONFLICT"}

    item = next(
        (x for x in state["work_items"] if x.get("work_item_id") == wid),
        None,
    )
    if item is None:
        dead_letter(state, event, "UNKNOWN_WORK_ITEM")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "UNKNOWN_WORK_ITEM"}

    source_sha = event.get("source_sha")
    new_base = event.get("new_base")
    if not isinstance(source_sha, str) or not isinstance(new_base, str):
        dead_letter(state, event, "MISSING_MERGE_SHA")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "MISSING_MERGE_SHA"}

    if item.get("status") not in ("MERGED", "CLOSED"):
        # A parent must be confirmed merged before it can invalidate children.
        dead_letter(state, event, "PARENT_NOT_MERGED")
        state["revision"] += 1
        return {"result": "REJECTED", "reason": "PARENT_NOT_MERGED"}

    changed = []
    for child in state["work_items"]:
        if child.get("parent_work_item_id") == wid:
            if child.get("status") in ("READY", "ACTIVE"):
                child["status"] = "REBASE_REQUIRED"
                child["current_base"] = new_base
                changed.append(child["work_item_id"])

    result = {
        "result": "APPLIED",
        "event_id": expected_id,
        "work_item_id": wid,
        "children_marked_rebase_required": sorted(changed),
    }
    state["events"].append({
        "event_id": expected_id,
        "event_type": "WORK_ITEM_MERGED",
        "payload": event,
        "result": result,
    })
    state["revision"] += 1
    return result


def git_paths(base, head):
    try:
        output = subprocess.check_output(
            ["git", "diff", "--name-only", "--no-renames", base, head],
            text=True, encoding="utf-8",
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise Incomplete("git diff failed: " + str(exc)) from exc
    return set(x for x in output.splitlines() if x)


def git_blob(commit, path):
    try:
        return subprocess.check_output(
            ["git", "rev-parse", commit + ":" + path],
            text=True, encoding="ascii", stderr=subprocess.PIPE,
        ).strip()
    except subprocess.CalledProcessError:
        return None


def verify(original_base, original_head, new_base, new_head, waivers):
    waiver_map = {}
    for waiver in waivers:
        if not isinstance(waiver, dict):
            raise Invalid("waiver must be an object")
        path = waiver.get("path")
        if not isinstance(path, str):
            raise Invalid("waiver path missing")
        if not all(
            isinstance(waiver.get(k), str) and waiver[k].strip()
            for k in ("reason", "approved_by", "event_id")
        ):
            raise Invalid("waiver requires reason, approved_by, event_id")
        if path in waiver_map:
            raise Invalid("duplicate waiver")
        waiver_map[path] = waiver

    original = git_paths(original_base, original_head)
    current = git_paths(new_base, new_head)
    missing = sorted(original - current)
    classifications = []

    for path in missing:
        base_blob = git_blob(new_base, path)
        original_blob = git_blob(original_head, path)

        if base_blob is not None and base_blob == original_blob:
            classification = "ALREADY_IN_BASE"
        elif path in waiver_map:
            classification = "INTENTIONALLY_DROPPED"
        else:
            classification = "UNEXPECTEDLY_MISSING"

        classifications.append({
            "path": path,
            "classification": classification,
            "original_head_blob": original_blob,
            "new_base_blob": base_blob,
        })

    unexpected = [
        x["path"] for x in classifications
        if x["classification"] == "UNEXPECTEDLY_MISSING"
    ]
    return {
        "schema_version": 1,
        "original_base": original_base,
        "original_head": original_head,
        "new_base": new_base,
        "new_head": new_head,
        "original_paths_count": len(original),
        "current_paths_count": len(current),
        "missing_paths": classifications,
        "result": "FAIL" if unexpected else "PASS",
        "unexpectedly_missing": unexpected,
    }


def write_state(path, state):
    target = Path(path)
    target.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    apply_parser = sub.add_parser("apply-event")
    apply_parser.add_argument("--state", required=True)
    apply_parser.add_argument("--event-json", required=True)
    apply_parser.add_argument("--expected-revision", required=True, type=int)

    verify_parser = sub.add_parser("verify")
    for arg in ("original-base", "original-head", "new-base", "new-head"):
        verify_parser.add_argument("--" + arg, required=True)
    verify_parser.add_argument("--waivers", default=None)

    args = parser.parse_args()

    try:
        if args.command == "apply-event":
            state = load_state(args.state)
            try:
                event = json.loads(
                    Path(args.event_json).read_text(encoding="utf-8")
                )
            except (OSError, json.JSONDecodeError) as exc:
                raise Invalid(str(exc)) from exc

            result = apply_event(state, event, args.expected_revision)
            write_state(args.state, state)
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
            return (
                EXIT_OK if result["result"] == "APPLIED"
                else EXIT_FAIL
            )

        waivers = []
        if args.waivers:
            waivers = json.loads(
                Path(args.waivers).read_text(encoding="utf-8")
            )
        report = verify(
            args.original_base, args.original_head,
            args.new_base, args.new_head, waivers,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return EXIT_OK if report["result"] == "PASS" else EXIT_FAIL

    except Conflict as exc:
        print(json.dumps({"result": "CAS_CONFLICT", "error": str(exc)}))
        return EXIT_CONFLICT
    except Incomplete as exc:
        print(json.dumps({"result": "INCOMPLETE", "error": str(exc)}))
        return EXIT_INCOMPLETE
    except (Invalid, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"result": "INVALID", "error": str(exc)}))
        return EXIT_CONFIG


if __name__ == "__main__":
    sys.exit(main())
