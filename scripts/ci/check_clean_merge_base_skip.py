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
PR_GATE_WORKFLOW = "pr-gate.yml"
SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")
# Scope contract: this detector ONLY gates clean merge-base fast-pass skipping of
# the 3 jobs inside `.github/workflows/pr-gate.yml` listed in `REQUIRED_CHECKS`
# below. Independent workflows and branch-protection required checks outside
# `pr-gate.yml` (e.g. any Rust/RT/layering or separate repository gate workflows)
# are NOT controlled by `fast-pass-gate` and execute independently under GitHub
# branch protection.
REQUIRED_CHECKS: tuple[str, ...] = (
    "BMCP conformance suite (hard gate)",
    "GOV-DOC-001 structural checks",
    "Test reachability",
)
SAFE_DOC_PREFIXES: tuple[str, ...] = (
    "docs/",
    "00-",
    "01-",
    "02-",
    "03-",
    "04-",
    "05-",
    "06-",
    "07-",
    "09-",
    "10-",
    "11-",
    "12-",
    "13-",
)
WORK_ITEM_PREFIX = "14-ai-development/work-items/"


@dataclass(frozen=True)
class FastPassDecision:
    fast_pass: bool
    reason: str
    p1: str = ""
    p2: str = ""
    tree_sha: str = ""


def _norm_path(path: str) -> str:
    norm = path.lower()
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def is_safe_docs_only_path(path: str) -> bool:
    """Strict allowlist: only pure architecture/docs markdown files (never governance manifests) may fast-pass."""
    norm = _norm_path(path)
    if not norm or norm != norm.strip() or ".." in norm.split("/"):
        return False
    if norm.rsplit("/", 1)[-1].lower() == "index.md":
        return False
    if norm.startswith(WORK_ITEM_PREFIX):
        rel = norm[len(WORK_ITEM_PREFIX):]
        parts = rel.split("/")
        if len(parts) == 2 and parts[0].startswith("aid-") and parts[1].endswith(".md"):
            return True
        return False
    if any(norm.startswith(prefix) for prefix in SAFE_DOC_PREFIXES):
        return norm.endswith(".md")
    return False


def is_high_risk_path(path: str) -> bool:
    """Fail-closed path gate: any path outside the strict pure-docs allowlist is high-risk."""
    return not is_safe_docs_only_path(path)


def _run_git(args: list[str], cwd: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=cwd, text=True, capture_output=True, timeout=TIMEOUT_SECONDS, check=False
    )


def _github_headers(token: str) -> dict[str, str]:
    if not token or not token.strip():
        raise RuntimeError("GITHUB_TOKEN is required to inspect parent1 workflow/check runs")
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token.strip()}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "aimba-clean-merge-base-fast-pass",
    }


def _fetch_paginated_list(
    url_template: str, list_key: str, token: str, opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]]:
    headers = _github_headers(token)
    items: list[dict[str, Any]] = []
    for page in range(1, MAX_CHECK_PAGES + 1):
        req = urllib.request.Request(url_template.format(page=page), headers=headers, method="GET")
        try:
            with opener(req, timeout=TIMEOUT_SECONDS) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"GitHub {list_key} API error on page {page}: {exc}") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get(list_key), list):
            raise RuntimeError(f"Unexpected {list_key} payload on page {page}")
        batch = payload[list_key]
        items.extend(batch)
        if len(batch) < 100:
            return items
    raise RuntimeError(f"{list_key} pagination exceeded {MAX_CHECK_PAGES} pages")


def fetch_commit_check_runs(
    repo: str, commit_sha: str, token: str, api_url: str = DEFAULT_API_URL,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> list[dict[str, Any]]:
    """Fetch all GitHub Check Runs for commit_sha with bounded pagination."""
    base = api_url.rstrip("/")
    return _fetch_paginated_list(
        f"{base}/repos/{repo}/commits/{commit_sha}/check-runs?per_page=100&page={{page}}",
        "check_runs", token, opener=opener,
    )


def fetch_pr_gate_check_suite_ids(
    repo: str, commit_sha: str, token: str, api_url: str = DEFAULT_API_URL,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> frozenset[int]:
    """Return {check_suite_id} iff the latest pr-gate.yml pull_request run on commit_sha succeeded."""
    base = api_url.rstrip("/")
    runs = _fetch_paginated_list(
        f"{base}/repos/{repo}/actions/workflows/{PR_GATE_WORKFLOW}/runs?head_sha={commit_sha}&event=pull_request&per_page=100&page={{page}}",
        "workflow_runs", token, opener=opener,
    )
    target_sha = commit_sha.lower()
    latest: dict[str, Any] | None = None
    latest_id = 0
    for run in runs:
        if not isinstance(run, dict) or run.get("event") != "pull_request":
            continue
        if str(run.get("head_sha") or "").lower() != target_sha:
            continue
        run_id = run.get("id")
        if not isinstance(run_id, int) or isinstance(run_id, bool) or run_id <= 0:
            continue
        if run_id >= latest_id:
            latest_id = run_id
            latest = run
    if latest is None or latest.get("status") != "completed" or latest.get("conclusion") != "success":
        return frozenset()
    sid = latest.get("check_suite_id")
    if not (isinstance(sid, int) and not isinstance(sid, bool) and sid > 0):
        return frozenset()
    jobs = _fetch_paginated_list(
        f"{base}/repos/{repo}/actions/runs/{latest_id}/jobs?per_page=100&page={{page}}",
        "jobs", token, opener=opener,
    )
    if not _is_complete_pr_gate_run(jobs):
        return frozenset()
    return frozenset({sid})


_BMCP_FULL_STEPS = (
    "Check protocol index against schema message types",
    "Check version release policy and self-tests",
    "Run the full conformance suite",
)
_GOV_DOC_FULL_STEPS = (
    "Checkout repository",
    "GOV-DOC-001 structural checks and Check Run binding",
    "G1 APR-v2 DSSE Anti-Tamper Gate",
    "Segments 4, 5, 6 (parallel) - Repository hygiene, Work Item manifest schema, GOV-DOC-002",
    "Segment 7 - pure-arch-guard",
    "Segment 8 - work-item-id-claim",
    "Conditional - CM18-03 contract checks",
    "Conditional - Protection change records",
    "Required - actionlint",
    "Required - zizmor",
    "Aggregate GOV-DOC-001 structural checks verdict (hard-gate vs advisory)",
)
_REACHABILITY_FULL_STEPS = (
    "Checkout PR head with full history",
    "Check test reachability",
    "Release PR Owner Gate",
    "Aggregate Test reachability verdict (hard-gate vs advisory)",
)
_REACHABILITY_FAST_PASS_STEPS = (
    "Fast-pass audit log",
    # This verdict still runs on fast-pass and validates the trusted-base
    # release-owner/remediation gates even though the PR-head checkout is skipped.
    "Aggregate Test reachability verdict (hard-gate vs advisory)",
)

_FAILING_STEP_CONCLUSIONS = frozenset({"failure", "cancelled", "timed_out", "action_required"})


def _step_conclusions(job: dict[str, Any]) -> dict[str, str]:
    """Read the documented Actions jobs REST step fields (status/conclusion).

    The jobs endpoint does not expose the pre-continue-on-error ``outcome``.
    Keep a defensive check for it if another caller supplies it, but never rely
    on that undocumented field to detect masked failures.
    """
    out: dict[str, str] = {}
    steps = job.get("steps")
    if not isinstance(steps, list):
        return out
    for step in steps:
        if isinstance(step, dict) and isinstance(step.get("name"), str):
            conclusion = str(step.get("conclusion") or "")
            status = step.get("status")
            outcome = step.get("outcome")
            if status is None or str(status) != "completed":
                out[step["name"]] = f"incomplete:{status if status is not None else 'missing-status'}"
            elif outcome is not None and str(outcome) in _FAILING_STEP_CONCLUSIONS:
                out[step["name"]] = f"defensive-outcome:{outcome}"
            else:
                out[step["name"]] = conclusion
    return out


def _has_failing_step(step_map: dict[str, str]) -> bool:
    return any(
        val in _FAILING_STEP_CONCLUSIONS
        or val.startswith("defensive-outcome:")
        or val.startswith("incomplete:")
        for val in step_map.values()
    )


def _is_complete_pr_gate_run(jobs: list[dict[str, Any]]) -> bool:
    """Fail-closed: reject partial PR runs (e.g. edited/labeled/unlabeled) that skipped required guards."""
    by_name: dict[str, dict[str, Any]] = {}
    for job in jobs:
        if isinstance(job, dict) and isinstance(job.get("name"), str):
            by_name[job["name"]] = job
    for req in REQUIRED_CHECKS:
        job = by_name.get(req)
        if not job or job.get("status") != "completed" or job.get("conclusion") != "success":
            return False
    bmcp_steps = _step_conclusions(by_name["BMCP conformance suite (hard gate)"])
    if _has_failing_step(bmcp_steps):
        return False
    bmcp_ok = (
        bmcp_steps.get("Fast-pass audit log") == "success"
        or all(bmcp_steps.get(step) == "success" for step in _BMCP_FULL_STEPS)
    )
    gov_steps = _step_conclusions(by_name["GOV-DOC-001 structural checks"])
    if _has_failing_step(gov_steps):
        return False
    gov_ok = (
        gov_steps.get("Fast-pass audit log") == "success"
        or all(gov_steps.get(s) == "success" for s in _GOV_DOC_FULL_STEPS)
    )
    reach_steps = _step_conclusions(by_name["Test reachability"])
    if _has_failing_step(reach_steps):
        return False
    reach_ok = (
        all(reach_steps.get(step) == "success" for step in _REACHABILITY_FAST_PASS_STEPS)
        or all(reach_steps.get(s) == "success" for s in _REACHABILITY_FULL_STEPS)
    )
    return bmcp_ok and gov_ok and reach_ok


def _run_matches_pr(run: dict[str, Any], pr_number: int, base_ref: str) -> bool:
    prs = run.get("pull_requests")
    if not isinstance(prs, list) or not prs:
        return False
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        num, base = pr.get("number"), pr.get("base")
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
    allowed_check_suite_ids: frozenset[int],
    required_checks: tuple[str, ...] = REQUIRED_CHECKS,
) -> tuple[bool, str]:
    """Verify all 3 pr-gate.yml jobs in `required_checks` completed=success on parent1.

    Scoped strictly to `.github/workflows/pr-gate.yml`; external/independent workflows
    enforced by branch protection are evaluated independently and never skipped here.
    """
    if not isinstance(pr_number, int) or isinstance(pr_number, bool) or pr_number <= 0 or not base_ref:
        return False, "invalid pr_number or base_ref for check-run verification"
    if not allowed_check_suite_ids:
        return False, f"no completed/success {PR_GATE_WORKFLOW} pull_request workflow runs found on parent1"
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
        suite = run.get("check_suite")
        suite_id = suite.get("id") if isinstance(suite, dict) else None
        if not isinstance(suite_id, int) or isinstance(suite_id, bool) or suite_id <= 0 or suite_id not in allowed_check_suite_ids:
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
    return True, "all parent1 required pr-gate.yml PR checks completed/success"


def evaluate_clean_merge_base(
    *, event_name: str, event_action: str, base_ref: str, head_sha: str, before_sha: str,
    pr_number: int, repo: str, token: str, cwd: str = ".", api_url: str = DEFAULT_API_URL,
    head_ref: str = "",
    required_checks: tuple[str, ...] = REQUIRED_CHECKS,
    check_runs_fetcher: Callable[..., list[dict[str, Any]]] = fetch_commit_check_runs,
    suite_ids_fetcher: Callable[..., frozenset[int]] = fetch_pr_gate_check_suite_ids,
) -> FastPassDecision:
    """Evaluate all fail-closed invariants for merge-base fast-pass.

    Note: ``before`` (``github.event.before``) is GitHub's official top-level webhook
    field on ``pull_request`` (``action: "synchronize"``) events. If ``event_action``
    is not ``"synchronize"`` or ``before_sha`` is missing/malformed, this detector
    strictly fails closed (``fast_pass=False``) and falls back to full CI.
    """
    if event_name != "pull_request" or event_action != "synchronize":
        return FastPassDecision(False, f"event {event_name}/{event_action} is not pull_request/synchronize")
    if not base_ref or base_ref == "main" or base_ref.startswith("hotfix/"):
        return FastPassDecision(False, f"base_ref {base_ref!r} is not eligible for fast-pass")
    if head_ref.startswith("hotfix/"):
        return FastPassDecision(False, f"head_ref {head_ref!r} is not eligible for fast-pass")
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
    base_tip_res = _run_git(["rev-parse", f"origin/{base_ref}"], cwd)
    base_tip = base_tip_res.stdout.strip()
    if base_tip_res.returncode != 0 or not SHA_RE.fullmatch(base_tip):
        return FastPassDecision(False, f"cannot resolve origin/{base_ref} tip SHA", p1=p1, p2=p2)
    if _run_git(["merge-base", "--is-ancestor", p2, f"origin/{base_ref}"], cwd).returncode != 0:
        return FastPassDecision(False, f"parent2 {p2[:12]} is not an ancestor of origin/{base_ref}", p1=p1, p2=p2)
    if p2.lower() != base_tip.lower():
        return FastPassDecision(
            False,
            f"parent2 {p2[:12]} is stale relative to origin/{base_ref} tip {base_tip[:12]}",
            p1=p1, p2=p2,
        )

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
    mb_sha = mb_lines[0]

    pr_diff_res = _run_git(["diff", "--no-renames", "--name-only", "-z", f"{mb_sha}..{p1}"], cwd)
    if pr_diff_res.returncode != 0:
        return FastPassDecision(False, f"git diff {mb_sha[:12]}..{p1[:12]} failed", p1=p1, p2=p2, tree_sha=head_tree)
    pr_changed_paths = [p for p in pr_diff_res.stdout.split("\0") if p]
    pr_risky = [p for p in pr_changed_paths if is_high_risk_path(p)]
    if pr_risky:
        return FastPassDecision(
            False, f"PR delta (mb..p1) touched high-risk path(s): {', '.join(pr_risky[:5])}",
            p1=p1, p2=p2, tree_sha=head_tree,
        )

    diff_res = _run_git(["diff", "--no-renames", "--name-only", "-z", f"{mb_sha}..{p2}"], cwd)
    if diff_res.returncode != 0:
        return FastPassDecision(False, f"git diff {mb_sha[:12]}..{p2[:12]} failed", p1=p1, p2=p2, tree_sha=head_tree)
    changed_paths = [p for p in diff_res.stdout.split("\0") if p]
    risky = [p for p in changed_paths if is_high_risk_path(p)]
    if risky:
        return FastPassDecision(
            False, f"target-branch delta touched high-risk path(s): {', '.join(risky[:5])}",
            p1=p1, p2=p2, tree_sha=head_tree,
        )
    overlap = sorted({_norm_path(p) for p in pr_changed_paths} & {_norm_path(p) for p in changed_paths})
    if overlap:
        return FastPassDecision(
            False, f"non-disjoint same-file edit across mb..p1 and mb..p2: {', '.join(overlap[:5])}",
            p1=p1, p2=p2, tree_sha=head_tree,
        )

    try:
        allowed_suites = suite_ids_fetcher(repo, p1, token, api_url=api_url)
        runs = check_runs_fetcher(repo, p1, token, api_url=api_url)
    except Exception as exc:
        return FastPassDecision(False, f"failed to fetch parent1 workflow/check runs: {exc}", p1=p1, p2=p2, tree_sha=head_tree)
    ok, check_msg = verify_parent_checks_green(
        runs, pr_number=pr_number, base_ref=base_ref,
        allowed_check_suite_ids=allowed_suites, required_checks=required_checks,
    )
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


def _load_event_payload(event_path: str) -> dict[str, Any]:
    if not event_path:
        return {}
    path = Path(event_path)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate clean merge-base fast-pass eligibility.")
    parser.add_argument("--event-name", default=os.environ.get("GITHUB_EVENT_NAME", ""))
    parser.add_argument("--event-action", default=os.environ.get("GITHUB_EVENT_ACTION", ""))
    parser.add_argument("--base-ref", default=os.environ.get("GITHUB_BASE_REF", ""))
    parser.add_argument("--head-ref", default=os.environ.get("PR_HEAD_REF", ""))
    parser.add_argument("--head-sha", default=os.environ.get("PR_HEAD_SHA", ""))
    parser.add_argument("--before-sha", default=os.environ.get("PR_BEFORE_SHA", ""))
    parser.add_argument("--pr-number", default=os.environ.get("PR_NUMBER", ""))
    parser.add_argument("--event-path", default=os.environ.get("GITHUB_EVENT_PATH", ""))
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--api-url", default=os.environ.get("GITHUB_API_URL", DEFAULT_API_URL))
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""))
    args = parser.parse_args(argv)
    try:
        payload = _load_event_payload(args.event_path)
        pr_obj = payload.get("pull_request") if isinstance(payload.get("pull_request"), dict) else {}
        event_action = args.event_action or str(payload.get("action") or "")
        base_ref = args.base_ref or str((pr_obj.get("base") or {}).get("ref") or "")
        head_ref = args.head_ref or str((pr_obj.get("head") or {}).get("ref") or "")
        head_sha = args.head_sha or str((pr_obj.get("head") or {}).get("sha") or "")
        before_sha = args.before_sha or str(payload.get("before") or "")
        raw_pr_num = args.pr_number if str(args.pr_number).strip() else str(pr_obj.get("number") or "")
        pr_num = int(raw_pr_num) if str(raw_pr_num).strip().isdigit() else 0
        decision = evaluate_clean_merge_base(
            event_name=args.event_name, event_action=event_action, base_ref=base_ref,
            head_ref=head_ref,
            head_sha=head_sha, before_sha=before_sha, pr_number=pr_num, repo=args.repo,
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
