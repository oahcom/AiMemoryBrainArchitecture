#!/usr/bin/env python3
"""Fail-closed detector for conflict-free, unedited merge-base PR updates."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

DEFAULT_API_URL = "https://api.github.com"
TIMEOUT_SECONDS = 20
MAX_CHECK_PAGES = 10
GITHUB_ACTIONS_APP_ID = 15368
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
REQUIRED_CHECKS: tuple[str, ...] = (
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
)
HIGH_RISK_PREFIXES: tuple[str, ...] = (".github/", "scripts/", "08-bmcp-protocol/", "tests/ci/")
HIGH_RISK_FILENAMES: frozenset[str] = frozenset({"pyproject.toml", "setup.py", "setup.cfg", "poetry.lock", "uv.lock"})


@dataclass(frozen=True)
class FastPassDecision:
    fast_pass: bool
    reason: str
    p1: str = ""
    p2: str = ""
    tree_sha: str = ""


def is_high_risk_path(path: str) -> bool:
    """Return True if path touches CI workflows, scripts, BMCP, CI tests, or dependency manifests."""
    norm = path.lower()
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm:
        return False
    if any(norm.startswith(prefix) for prefix in HIGH_RISK_PREFIXES):
        return True
    parts = norm.split("/")
    name = parts[-1]
    return (
        name in HIGH_RISK_FILENAMES
        or name.startswith("requirements")
        or (name.startswith("package") and name.endswith(".json"))
        or "requirements" in parts[:-1]
    )


def _run_git(args: list[str], cwd: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=cwd, text=True, capture_output=True, timeout=TIMEOUT_SECONDS, check=False
    )


def fetch_commit_check_runs(
    repo: str, commit_sha: str, token: str, api_url: str = DEFAULT_API_URL,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]]:
    """Fetch all GitHub Check Runs for commit_sha with bounded pagination."""
    if not token or not token.strip():
        raise RuntimeError("GITHUB_TOKEN is required to inspect parent1 check runs")
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-clean-merge-base-fast-pass",
    }
    base = api_url.rstrip("/")
    runs: list[dict[str, Any]] = []
    for page in range(1, MAX_CHECK_PAGES + 1):
        url = f"{base}/repos/{repo}/commits/{commit_sha}/check-runs?per_page=100&page={page}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with opener(req, timeout=TIMEOUT_SECONDS) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"GitHub check-runs API error on page {page}: {exc}") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("check_runs"), list):
            raise RuntimeError(f"Unexpected check-runs payload on page {page}")
        batch = payload["check_runs"]
        runs.extend(batch)
        if len(batch) < 100:
            return runs
    raise RuntimeError(f"check-runs pagination exceeded {MAX_CHECK_PAGES} pages")


def _run_matches_pr(run: dict[str, Any], pr_number: int, base_ref: str) -> bool:
    prs = run.get("pull_requests")
    if not isinstance(prs, list) or not prs:
        return False
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        num = pr.get("number")
        base = pr.get("base")
        if (
            isinstance(num, int) and not isinstance(num, bool) and num == pr_number
            and isinstance(base, dict) and base.get("ref") == base_ref
        ):
            return True
    return False


def verify_parent_checks_green(
    check_runs: list[dict[str, Any]],
    *,
    pr_number: int,
    base_ref: str,
    required_checks: tuple[str, ...] = REQUIRED_CHECKS,
) -> tuple[bool, str]:
    """Verify every required check has its latest GitHub Actions PR run completed=success."""
    if not isinstance(pr_number, int) or isinstance(pr_number, bool) or pr_number <= 0 or not base_ref:
        return False, "invalid pr_number or base_ref for check-run verification"
    latest_by_name: dict[str, dict[str, Any]] = {}
    for run in check_runs:
        if not isinstance(run, dict):
            continue
        name = run.get("name")
        if not isinstance(name, str) or name not in required_checks:
            continue
        app = run.get("app")
        if not isinstance(app, dict) or app.get("id") != GITHUB_ACTIONS_APP_ID or app.get("slug") != "github-actions":
            continue
        run_id = run.get("id")
        if not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0:
            continue
        if not _run_matches_pr(run, pr_number, base_ref):
            continue
        prev = latest_by_name.get(name)
        if prev is None or run_id >= prev["id"]:
            latest_by_name[name] = run
    bad = [
        f"{req}=missing" if req not in latest_by_name
        else f"{req}={latest_by_name[req].get('status')}/{latest_by_name[req].get('conclusion')}"
        for req in required_checks
        if req not in latest_by_name
        or latest_by_name[req].get("status") != "completed"
        or latest_by_name[req].get("conclusion") != "success"
    ]
    if bad:
        return False, "parent1 required PR checks not green: " + ", ".join(bad)
    return True, "all parent1 required PR checks completed/success"


def evaluate_clean_merge_base(
    *, event_name: str, event_action: str, base_ref: str, head_sha: str, before_sha: str,
    pr_number: int, repo: str, token: str, cwd: str = ".", api_url: str = DEFAULT_API_URL,
    required_checks: tuple[str, ...] = REQUIRED_CHECKS,
    check_runs_fetcher: Callable[..., list[dict[str, Any]]] = fetch_commit_check_runs,
) -> FastPassDecision:
    """Evaluate all fail-closed invariants for merge-base fast-pass."""
    if event_name != "pull_request" or event_action != "synchronize":
        return FastPassDecision(False, f"event {event_name}/{event_action} is not pull_request/synchronize")
    if not base_ref or base_ref == "main":
        return FastPassDecision(False, f"base_ref {base_ref!r} is not eligible for fast-pass")
    if not SHA_RE.fullmatch(head_sha) or not SHA_RE.fullmatch(before_sha):
        return FastPassDecision(False, f"invalid head_sha or before_sha ({head_sha!r}, {before_sha!r})")
    if not isinstance(pr_number, int) or isinstance(pr_number, bool) or pr_number <= 0:
        return FastPassDecision(False, f"invalid pr_number: {pr_number!r}")

    shallow_res = _run_git(["rev-parse", "--is-shallow-repository"], cwd)
    if shallow_res.returncode != 0 or shallow_res.stdout.strip().lower() != "false":
        return FastPassDecision(False, f"shallow or unreadable git repository ({shallow_res.stdout.strip()!r})")

    parents_res = _run_git(["rev-list", "--parents", "-n", "1", head_sha], cwd)
    if parents_res.returncode != 0:
        return FastPassDecision(False, f"cannot resolve parents of {head_sha}: {parents_res.stderr.strip()}")
    tokens = parents_res.stdout.strip().split()
    if len(tokens) != 3:
        return FastPassDecision(False, f"HEAD is not a 2-parent merge commit (parent_count={max(len(tokens) - 1, 0)})")
    _, p1, p2 = tokens
    if p1.lower() != before_sha.lower():
        return FastPassDecision(False, f"parent1 {p1[:12]} does not match event.before {before_sha[:12]}", p1=p1, p2=p2)

    if _run_git(["merge-base", "--is-ancestor", p1, f"origin/{base_ref}"], cwd).returncode != 1:
        return FastPassDecision(False, f"parent1 {p1[:12]} is already an ancestor of origin/{base_ref} (or git error)", p1=p1, p2=p2)
    if _run_git(["merge-base", "--is-ancestor", p2, f"origin/{base_ref}"], cwd).returncode != 0:
        return FastPassDecision(False, f"parent2 {p2[:12]} is not an ancestor of origin/{base_ref}", p1=p1, p2=p2)

    tree_res = _run_git(["rev-parse", f"{head_sha}^{{tree}}"], cwd)
    head_tree = tree_res.stdout.strip()
    if tree_res.returncode != 0 or not SHA_RE.fullmatch(head_tree):
        return FastPassDecision(False, "cannot resolve HEAD tree SHA", p1=p1, p2=p2)

    mt_res = _run_git(["merge-tree", "--write-tree", p1, p2], cwd)
    mt_tree = mt_res.stdout.splitlines()[0].strip() if mt_res.stdout.splitlines() else ""
    if mt_res.returncode != 0 or not SHA_RE.fullmatch(mt_tree):
        return FastPassDecision(False, f"git merge-tree failed or detected conflicts (rc={mt_res.returncode})", p1=p1, p2=p2)
    if mt_tree != head_tree:
        return FastPassDecision(
            False, f"HEAD tree {head_tree[:12]} differs from clean merge-tree {mt_tree[:12]} (evil merge or manual edit)",
            p1=p1, p2=p2, tree_sha=head_tree,
        )

    mb_res = _run_git(["merge-base", "--all", p1, p2], cwd)
    mb_lines = [line.strip() for line in mb_res.stdout.splitlines() if line.strip()]
    if mb_res.returncode != 0 or len(mb_lines) != 1 or not SHA_RE.fullmatch(mb_lines[0]):
        return FastPassDecision(
            False, f"merge-base(p1, p2) is missing or ambiguous (count={len(mb_lines)})",
            p1=p1, p2=p2, tree_sha=head_tree,
        )

    diff_res = _run_git(["diff", "--name-only", "-z", f"{mb_lines[0]}..{p2}"], cwd)
    if diff_res.returncode != 0:
        return FastPassDecision(False, f"git diff {mb_lines[0][:12]}..{p2[:12]} failed", p1=p1, p2=p2, tree_sha=head_tree)
    changed_paths = [p for p in diff_res.stdout.split("\0") if p]
    risky = [p for p in changed_paths if is_high_risk_path(p)]
    if risky:
        return FastPassDecision(
            False, f"target-branch delta touched high-risk path(s): {', '.join(risky[:5])}",
            p1=p1, p2=p2, tree_sha=head_tree,
        )

    try:
        runs = check_runs_fetcher(repo, p1, token, api_url=api_url)
    except Exception as exc:
        return FastPassDecision(False, f"failed to fetch parent1 check runs: {exc}", p1=p1, p2=p2, tree_sha=head_tree)
    ok, check_msg = verify_parent_checks_green(runs, pr_number=pr_number, base_ref=base_ref, required_checks=required_checks)
    if not ok:
        return FastPassDecision(False, check_msg, p1=p1, p2=p2, tree_sha=head_tree)
    return FastPassDecision(
        True,
        f"clean merge-base fast-pass verified (pr=#{pr_number}, p1={p1[:12]}, p2={p2[:12]}, tree={head_tree[:12]}, delta_files={len(changed_paths)})",
        p1=p1, p2=p2, tree_sha=head_tree,
    )


def _write_github_output(output_path: str, decision: FastPassDecision) -> None:
    clean_reason = decision.reason.replace("\r", " ").replace("\n", " ")
    with Path(output_path).open("a", encoding="utf-8") as handle:
        handle.write(
            f"fast_pass={'true' if decision.fast_pass else 'false'}\n"
            f"reason={clean_reason}\np1={decision.p1}\np2={decision.p2}\ntree_sha={decision.tree_sha}\n"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate clean merge-base fast-pass eligibility.")
    parser.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""))
    parser.add_argument("--event-action", default=os.environ.get("GITHUB_EVENT_ACTION", ""))
    parser.add_argument("--base-ref", default=os.environ.get("GITHUB_BASE_REF", ""))
    parser.add_argument("--head-sha", default=os.environ.get("PR_HEAD_SHA", ""))
    parser.add_argument("--before-sha", default=os.environ.get("PR_BEFORE_SHA", ""))
    parser.add_argument("--pr-number", default=os.environ.get("PR_NUMBER", ""))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", DEFAULT_API_URL))
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args(argv)
    try:
        pr_num = int(args.pr_number) if str(args.pr_number).strip().isdigit() else 0
        decision = evaluate_clean_merge_base(
            event_name=args.event_name, event_action=args.event_action, base_ref=args.base_ref,
            head_sha=args.head_sha, before_sha=args.before_sha, pr_number=pr_num, repo=args.repo,
            token=os.environ.get("GITHUB_TOKEN", "") or os.environ.get("GH_TOKEN", ""),
            cwd=args.cwd, api_url=args.api_url,
        )
    except Exception as exc:
        decision = FastPassDecision(False, f"fail-closed unexpected error: {exc}")
    if args.github_output:
        _write_github_output(args.github_output, decision)
    print(json.dumps(decision.__dict__, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
