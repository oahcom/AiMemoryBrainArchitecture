#!/usr/bin/env python3
"""Evaluate PR Release Train 3-state readiness (boarding / waiting / blocked) and sticky status board (Issue #2830)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TRAIN_LABELS = ("train:boarding", "train:waiting", "train:blocked")
STICKY_MARKER = "<!-- AIMBA_RELEASE_TRAIN_STATUS_BOARD -->"
RELEASE_BRANCH_RE = re.compile(r"^release/\d{4}-\d{2}-\d{2}$")
EVIDENCE_RE = re.compile(r"<!--\s*AIMBA_REVIEW_EVIDENCE:\s*(\{.*?\})\s*-->", re.DOTALL)
RELATED_ISSUE_RE = re.compile(r"Related issue\(s\):\s*(.+)", re.IGNORECASE)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)
FINAL_APPROVE_LINE_RE = re.compile(r"^Final Verdict:\s*APPROVE$", re.MULTILINE)

DEFAULT_REQUIRED_CHECKS = (
    "rust-workspace-test",
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "rt-gates",
    "crate-layering",
    "Test reachability",
    "pure-arch-guard",
)
BLOCKING_LABELS = ("hold", "release-ejected", "rust-impl-out-of-scope")
HASH_FIELDS = (
    "reviewer_1_prompt_sha256",
    "reviewer_2_prompt_sha256",
    "reviewer_1_reply_sha256",
    "reviewer_2_reply_sha256",
)
REPLY_FIELDS = ("reviewer_1_reply", "reviewer_2_reply")


@dataclass
class TrainStatusResult:
    state: str  # "train:boarding" | "train:waiting" | "train:blocked"
    blockers: list[str] = field(default_factory=list)
    waiting_reasons: list[str] = field(default_factory=list)
    checks_summary: dict[str, str] = field(default_factory=dict)
    owner_review_summary: str = "NONE"

    def to_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "blockers": self.blockers,
            "waiting_reasons": self.waiting_reasons,
            "checks_summary": self.checks_summary,
            "owner_review_summary": self.owner_review_summary,
        }


def _check_sort_key(chk: dict[str, Any]) -> tuple[str, int]:
    timestamps = (
        str(chk.get("completed_at") or ""),
        str(chk.get("started_at") or ""),
        str(chk.get("created_at") or ""),
    )
    return (max(timestamps), int(chk.get("id") or 0))


def _has_valid_evidence(comments: list[dict[str, Any]], head_sha: str) -> tuple[bool, str]:
    for c in reversed(comments):
        body = c.get("body") or ""
        m = EVIDENCE_RE.search(body)
        if not m:
            continue
        try:
            payload = json.loads(m.group(1))
        except Exception:
            return False, "AIMBA_REVIEW_EVIDENCE JSON malformed"
        if payload.get("head_sha") != head_sha:
            return False, f"AIMBA_REVIEW_EVIDENCE head_sha mismatch (expected {head_sha[:12]})"
        if payload.get("verdict") != "APPROVE_2X":
            return False, f"AIMBA_REVIEW_EVIDENCE verdict must be APPROVE_2X (got {payload.get('verdict')})"
        sessions = [payload.get("worker_session"), payload.get("reviewer_1"), payload.get("reviewer_2")]
        if any(not isinstance(s, str) or not s.strip() for s in sessions) or len(set(sessions)) != 3:
            return False, "AIMBA_REVIEW_EVIDENCE requires 3 distinct non-empty session IDs"
        for hf in HASH_FIELDS:
            val = payload.get(hf)
            if not isinstance(val, str) or not SHA256_RE.match(val):
                return False, f"AIMBA_REVIEW_EVIDENCE missing/invalid 64-hex `{hf}`"
        if payload.get("reviewer_1_reply_sha256") == payload.get("reviewer_2_reply_sha256"):
            return False, "AIMBA_REVIEW_EVIDENCE reviewer_1 and reviewer_2 reply_sha256 must be distinct"
        for rf in REPLY_FIELDS:
            rval = payload.get(rf)
            if not isinstance(rval, str) or not FINAL_APPROVE_LINE_RE.search(rval):
                return False, f"AIMBA_REVIEW_EVIDENCE `{rf}` missing exact `Final Verdict: APPROVE` line"
        return True, "OK"
    return False, "Missing AIMBA_REVIEW_EVIDENCE comment bound to current HEAD"


def _evaluate_reviews(reviews: list[dict[str, Any]]) -> tuple[list[str], str]:
    latest_by_user: dict[str, tuple[tuple[str, int], str]] = {}
    for rev in reviews:
        state = str(rev.get("state") or "").upper()
        if state not in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            continue
        user = (rev.get("user") or {}).get("login") or "unknown"
        key = (str(rev.get("submitted_at") or ""), int(rev.get("id") or 0))
        if user not in latest_by_user or key >= latest_by_user[user][0]:
            latest_by_user[user] = (key, state)

    rejected = sorted(u for u, (_, st) in latest_by_user.items() if st == "CHANGES_REQUESTED")
    approved = sorted(u for u, (_, st) in latest_by_user.items() if st == "APPROVED")
    if rejected:
        return (
            [f"Review/Owner rejection active (`CHANGES_REQUESTED`) from: {', '.join(rejected)} — address findings and obtain re-approval."],
            f"CHANGES_REQUESTED ({', '.join(rejected)})",
        )
    if approved:
        return [], f"APPROVED ({', '.join(approved)})"
    return [], "NONE"


def evaluate_pr_train_status(
    pr: dict[str, Any],
    checks: list[dict[str, Any]],
    comments: list[dict[str, Any]],
    required_checks: tuple[str, ...] = DEFAULT_REQUIRED_CHECKS,
    behind_by: int | None = 0,
    reviews: list[dict[str, Any]] | None = None,
) -> TrainStatusResult:
    blockers: list[str] = []
    waiting_reasons: list[str] = []

    base_ref = (pr.get("base") or {}).get("ref") or pr.get("baseRefName") or ""
    head_sha = (pr.get("head") or {}).get("sha") or pr.get("headRefOid") or ""
    labels = {
        (l["name"] if isinstance(l, dict) else str(l))
        for l in (pr.get("labels") or [])
    }
    mergeable_state = str(pr.get("mergeable_state") or pr.get("mergeStateStatus") or "").upper()
    body = pr.get("body") or ""

    # 1. Target branch check
    if not RELEASE_BRANCH_RE.match(base_ref):
        blockers.append(f"Target branch `{base_ref}` is not an active `release/YYYY-MM-DD` branch — retarget base branch.")

    # 2. Blocking labels
    for bl in BLOCKING_LABELS:
        if bl in labels:
            blockers.append(f"Blocking label `{bl}` is present — resolve and remove `{bl}`.")

    # 3. Conflicts / behind_by (fail-closed when behind_by is None)
    if mergeable_state == "DIRTY" or pr.get("mergeable") is False:
        blockers.append("PR has merge conflicts with target branch — merge latest `origin/release/YYYY-MM-DD` and resolve conflicts.")
    elif behind_by is None:
        blockers.append("Base freshness UNKNOWN (Compare API failed) — fail-closed until `behind_by == 0` is verified.")
    elif behind_by > 0:
        blockers.append(f"PR is behind target branch by {behind_by} commit(s) — merge latest `origin/release/YYYY-MM-DD` so `behind_by == 0`.")

    # 4. Related Issue linkage
    m_issue = RELATED_ISSUE_RE.search(body)
    if not m_issue or not m_issue.group(1).strip():
        blockers.append("PR body missing `Related issue(s):` linkage — add `#<issue>` or `NONE`.")

    # 5. Required CI checks (select latest non-CANCELLED check run by timestamp/id)
    latest_by_name: dict[str, dict[str, Any]] = {}
    for chk in checks:
        name = chk.get("name") or ""
        if name not in required_checks:
            continue
        concl = str(chk.get("conclusion") or "").upper()
        if concl == "CANCELLED":
            continue
        prev = latest_by_name.get(name)
        if prev is None or _check_sort_key(chk) >= _check_sort_key(prev):
            latest_by_name[name] = chk

    checks_summary: dict[str, str] = {}
    for req_name in required_checks:
        chk = latest_by_name.get(req_name)
        if not chk:
            checks_summary[req_name] = "MISSING"
            blockers.append(f"Required CI `{req_name}` has not run on HEAD `{head_sha[:12]}`.")
            continue
        status = str(chk.get("status") or "").upper()
        concl = str(chk.get("conclusion") or "").upper()
        if status != "COMPLETED":
            checks_summary[req_name] = status or "PENDING"
            waiting_reasons.append(f"Required CI `{req_name}` is still `{status or 'PENDING'}`.")
        elif concl == "SUCCESS":
            checks_summary[req_name] = "SUCCESS"
        else:
            checks_summary[req_name] = concl or "FAILURE"
            blockers.append(f"Required CI `{req_name}` failed (`{concl or 'FAILURE'}`) — fix and re-run on frozen HEAD.")

    # 6. Complete 11-field AIMBA_REVIEW_EVIDENCE
    ev_ok, ev_msg = _has_valid_evidence(comments, head_sha)
    if not ev_ok:
        blockers.append(f"Independent review evidence not satisfied: {ev_msg}.")

    # 7. Owner / PR Review rejection gate
    rev_blockers, owner_summary = _evaluate_reviews(reviews or [])
    blockers.extend(rev_blockers)

    # 8. Mutually exclusive 3-state classification
    if blockers:
        state = "train:blocked"
    elif "ready-for-release" not in labels:
        waiting_reasons.append("Missing `ready-for-release` label — add `ready-for-release` when ready to board.")
        state = "train:waiting"
    elif waiting_reasons:
        state = "train:waiting"
    else:
        state = "train:boarding"

    return TrainStatusResult(
        state=state,
        blockers=blockers,
        waiting_reasons=waiting_reasons,
        checks_summary=checks_summary,
        owner_review_summary=owner_summary,
    )


def render_sticky_comment(pr_number: int, head_sha: str, base_ref: str, res: TrainStatusResult) -> str:
    badge_map = {
        "train:boarding": "🟢 **BOARDING READY / 准入就绪待登车 (`train:boarding`)**",
        "train:waiting": "🔵 **WAITING / 未进列车 (`train:waiting`)**",
        "train:blocked": "🔴 **BLOCKED / 不可进列车 (`train:blocked`)**",
    }
    lines = [
        STICKY_MARKER,
        f"### Release Train Readiness / 发布列车状态看板 — PR #{pr_number}",
        f"- **Status / 当前状态**: {badge_map[res.state]}",
        f"- **Base / 目标分支**: `{base_ref}` | **Frozen Head**: `{head_sha}`",
        f"- **Owner / PR Reviews**: `{res.owner_review_summary}`",
        "",
        "| Gate / 门禁项 | Status / 状态 |",
        "| --- | --- |",
    ]
    for name, st in res.checks_summary.items():
        lines.append(f"| `{name}` | `{st}` |")
    if res.blockers:
        lines.append("")
        lines.append("#### Blocking Reasons & Remediation / 阻断原因与修复指引")
        for b in res.blockers:
            lines.append(f"- {b}")
    if res.waiting_reasons:
        lines.append("")
        lines.append("#### Pending / 待完成项")
        for w in res.waiting_reasons:
            lines.append(f"- {w}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate PR Release Train 3-state readiness.")
    parser.add_argument("--input-json", required=True, help="Path to JSON payload with pr, checks, comments, reviews, behind_by")
    parser.add_argument("--output-json", help="Optional path to write evaluation JSON")
    parser.add_argument("--output-markdown", help="Optional path to write sticky comment Markdown")
    args = parser.parse_args()

    payload = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
    pr = payload["pr"]
    checks = payload.get("checks") or []
    comments = payload.get("comments") or []
    reviews = payload.get("reviews") or []
    raw_behind = payload.get("behind_by")
    behind_by = None if raw_behind is None else int(raw_behind)

    res = evaluate_pr_train_status(pr, checks, comments, behind_by=behind_by, reviews=reviews)
    if args.output_json:
        Path(args.output_json).write_text(json.dumps(res.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.output_markdown:
        pr_num = int(pr.get("number") or 0)
        head_sha = (pr.get("head") or {}).get("sha") or pr.get("headRefOid") or ""
        base_ref = (pr.get("base") or {}).get("ref") or pr.get("baseRefName") or ""
        Path(args.output_markdown).write_text(render_sticky_comment(pr_num, head_sha, base_ref, res), encoding="utf-8")
    print(f"Release Train Readiness: {res.state} (blockers={len(res.blockers)}, waiting={len(res.waiting_reasons)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
