#!/usr/bin/env python3
"""Canonical A-I Module Owner & Chief Owner (Owner A) Release Approval Gate.

Maps changed paths in `main..release/YYYY-MM-DD` to the repository's canonical
Owners B-I (plus bilateral Security/Governance Owner I co-triggers) and Chief
Release Owner A using `scripts/ci/config/release-owners.json` and the existing
`14-ai-development/prompts/owners/{A..I}/owner-session-v*.md` prompts.

Enforces Fail-Closed release promotion:
  1. Every impacted Module Owner (B-I) must return `APPROVE` bound to the exact
     `release_sha` from a distinct cold-start session.
  2. Chief Owner A must then return `APPROVE` bound to the exact `release_sha`
     from a distinct cold-start session after reviewing B-I approvals.
  3. Any `REJECT`, SHA mismatch, duplicate/self-review session, or missing
     approval rejects promotion and surfaces any cited offending PR numbers.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config" / "release-owners.json"

APPROVAL_BLOCK_RE = re.compile(
    r"AIMBA_RELEASE_APPROVAL\s*:\s*(?P<body>(?:[^\n]*\n?){1,12})",
    re.IGNORECASE,
)
KV_RE = re.compile(r"^\s*([a-zA-Z0-9_-]+)\s*:\s*(.+?)\s*$")
PR_NUM_RE = re.compile(r"#?(\d+)")


@dataclass(frozen=True)
class OwnerApproval:
    owner: str
    release_sha: str
    session_id: str
    verdict: str  # "APPROVE" | "REJECT"
    rejected_prs: tuple[int, ...] = ()
    summary: str = ""


@dataclass(frozen=True)
class ApprovalGateDecision:
    approved: bool
    reason: str
    missing_owners: tuple[str, ...] = ()
    rejected_owners: tuple[str, ...] = ()
    rejected_prs: tuple[int, ...] = ()
    approvals: tuple[OwnerApproval, ...] = field(default_factory=tuple)


def load_release_owners(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "owners" not in data or "chief_owner" not in data:
        raise ValueError(f"Invalid release owners config: {config_path}")
    return data


def resolve_impacted_owners(
    changed_paths: Sequence[str],
    config: Mapping[str, Any],
) -> tuple[list[str], str]:
    """Deterministically resolve impacted module owners (B-I) and chief owner (A)."""
    owners_map = config["owners"]
    chief = str(config["chief_owner"]).upper()
    impacted: set[str] = set()

    for raw_path in changed_paths:
        norm = raw_path.strip().lstrip("./")
        if not norm:
            continue
        lower = norm.lower()
        for owner_id, spec in owners_map.items():
            oid = str(owner_id).upper()
            if oid == chief:
                continue
            prefixes = spec.get("path_prefixes") or []
            if any(norm.startswith(p) for p in prefixes):
                impacted.add(oid)
            keywords = spec.get("bilateral_path_keywords") or []
            if any(kw.lower() in lower for kw in keywords):
                impacted.add(oid)

    return sorted(impacted), chief


def build_owner_review_prompt(
    repo_root: Path,
    owner_id: str,
    config: Mapping[str, Any],
    *,
    release_branch: str,
    release_sha: str,
    pr_numbers: Sequence[int],
    changed_files: Sequence[str],
    diff_summary: str,
    prior_module_approvals: Sequence[OwnerApproval] = (),
) -> str:
    """Build a self-contained cold-start ChatGPT prompt reusing the repo baseline prompt."""
    spec = config["owners"][owner_id]
    prompt_file = repo_root / spec["prompt_path"]
    if not prompt_file.is_file():
        raise FileNotFoundError(f"Missing baseline owner prompt: {prompt_file}")
    baseline_prompt = prompt_file.read_text(encoding="utf-8").strip()

    role = spec["role"]
    is_chief = bool(spec.get("is_chief_owner"))
    stage_label = (
        "FINAL CHIEF RELEASE OWNER SIGN-OFF (Stage 2)"
        if is_chief
        else f"MODULE OWNER RELEASE GATE — Owner {owner_id} (Stage 1)"
    )

    prior_block = ""
    if prior_module_approvals:
        lines = ["## Stage 1 Module Owner Approvals (B-I)"]
        for item in prior_module_approvals:
            lines.append(
                f"- Owner {item.owner}: `{item.verdict}` "
                f"(session=`{item.session_id}`, sha=`{item.release_sha[:12]}`) — {item.summary}"
            )
        prior_block = "\n".join(lines) + "\n\n"

    pr_list = ", ".join(f"#{n}" for n in pr_numbers) if pr_numbers else "(none)"
    files_preview = "\n".join(f"- `{f}`" for f in changed_files[:80])
    if len(changed_files) > 80:
        files_preview += f"\n- ... ({len(changed_files) - 80} more files)"

    return (
        f"{baseline_prompt}\n\n"
        f"---\n"
        f"# {stage_label}\n"
        f"- Role: Owner {owner_id} — {role}\n"
        f"- Candidate Branch: `{release_branch}`\n"
        f"- Candidate HEAD SHA (must match verbatim): `{release_sha}`\n"
        f"- Included PRs: {pr_list}\n\n"
        f"{prior_block}"
        f"## Changed Files (`main..{release_branch}`)\n"
        f"{files_preview}\n\n"
        f"## Diff Summary\n"
        f"{diff_summary[:6000]}\n\n"
        f"## Mandatory Output Contract\n"
        f"Evaluate cross-PR semantic conflicts, domain/architecture invariants, "
        f"test blind spots, reversibility, and scope fidelity within your authority. "
        f"End your response with the exact machine-verifiable block:\n\n"
        f"AIMBA_RELEASE_APPROVAL:\n"
        f"owner: {owner_id}\n"
        f"release_sha: {release_sha}\n"
        f"session_id: <your-cold-start-session-id>\n"
        f"verdict: APPROVE or REJECT\n"
        f"rejected_prs: <comma-separated PR numbers if REJECT, else none>\n"
        f"summary: <concise one-line rationale>\n"
    )


def parse_owner_approval(
    text: str,
    *,
    expected_owner: str,
    expected_sha: str,
) -> tuple[OwnerApproval | None, str]:
    """Strictly parse an `AIMBA_RELEASE_APPROVAL` block; Fail-Closed on any mismatch."""
    matches = list(APPROVAL_BLOCK_RE.finditer(text or ""))
    if not matches:
        return None, f"Owner {expected_owner}: missing AIMBA_RELEASE_APPROVAL block"

    # Evaluate the latest approval block in the text.
    body = matches[-1].group("body")
    fields: dict[str, str] = {}
    for line in body.splitlines():
        m = KV_RE.match(line)
        if not m:
            if fields:
                break
            continue
        fields[m.group(1).strip().lower()] = m.group(2).strip().strip("`")

    owner = fields.get("owner", "").upper()
    sha = fields.get("release_sha", "")
    session_id = fields.get("session_id", "")
    verdict = fields.get("verdict", "").upper()
    summary = fields.get("summary", "")

    if owner != expected_owner.upper():
        return None, f"Owner mismatch: expected {expected_owner}, got {owner!r}"
    if sha != expected_sha:
        return None, f"Owner {expected_owner}: release_sha mismatch ({sha!r} != {expected_sha!r})"
    if not session_id or session_id.startswith("<"):
        return None, f"Owner {expected_owner}: missing valid session_id"
    if verdict not in ("APPROVE", "REJECT"):
        return None, f"Owner {expected_owner}: invalid verdict {verdict!r}"

    raw_rejected = fields.get("rejected_prs", "")
    rejected_prs: list[int] = []
    if raw_rejected and raw_rejected.lower() not in ("none", "n/a", "-"):
        for token in PR_NUM_RE.findall(raw_rejected):
            rejected_prs.append(int(token))

    return (
        OwnerApproval(
            owner=owner,
            release_sha=sha,
            session_id=session_id,
            verdict=verdict,
            rejected_prs=tuple(sorted(set(rejected_prs))),
            summary=summary,
        ),
        "OK",
    )


def verify_all_owner_approvals(
    required_module_owners: Sequence[str],
    chief_owner: str,
    approvals: Sequence[OwnerApproval],
    *,
    expected_sha: str,
    forbidden_sessions: Sequence[str] = (),
) -> ApprovalGateDecision:
    """Verify every required B-I owner + Chief Owner A approved with distinct sessions."""
    required_all = [o.upper() for o in required_module_owners] + [chief_owner.upper()]
    by_owner: dict[str, OwnerApproval] = {}
    for item in approvals:
        if item.release_sha == expected_sha:
            by_owner[item.owner.upper()] = item

    missing = [o for o in required_all if o not in by_owner]
    rejected_owners: list[str] = []
    rejected_prs: set[int] = set()
    used_sessions: set[str] = set()
    forbidden = {s.strip() for s in forbidden_sessions if s and s.strip()}

    for owner in required_all:
        item = by_owner.get(owner)
        if item is None:
            continue
        if item.verdict != "APPROVE":
            rejected_owners.append(owner)
            rejected_prs.update(item.rejected_prs)
            continue
        if item.session_id in forbidden:
            return ApprovalGateDecision(
                approved=False,
                reason=f"Owner {owner} session {item.session_id!r} collides with PR worker session",
                rejected_owners=(owner,),
                approvals=tuple(by_owner.values()),
            )
        if item.session_id in used_sessions:
            return ApprovalGateDecision(
                approved=False,
                reason=f"Owner {owner} reused approval session {item.session_id!r}",
                rejected_owners=(owner,),
                approvals=tuple(by_owner.values()),
            )
        used_sessions.add(item.session_id)

    if rejected_owners:
        return ApprovalGateDecision(
            approved=False,
            reason=f"Release rejected by owner(s): {', '.join(rejected_owners)}",
            rejected_owners=tuple(rejected_owners),
            rejected_prs=tuple(sorted(rejected_prs)),
            approvals=tuple(by_owner.values()),
        )

    if missing:
        return ApprovalGateDecision(
            approved=False,
            reason=f"Missing required release approval(s): {', '.join(missing)}",
            missing_owners=tuple(missing),
            approvals=tuple(by_owner.values()),
        )

    return ApprovalGateDecision(
        approved=True,
        reason=f"All required owners approved ({', '.join(required_all)})",
        approvals=tuple(by_owner[o] for o in required_all),
    )


def dispatch_chatgpt_owner_eval(
    eval_cmd: Sequence[str],
    prompt: str,
    *,
    timeout_seconds: int = 300,
) -> str:
    """Invoke an external stateless ChatGPT/so-mcp evaluation command via stdin/stdout."""
    proc = subprocess.run(
        list(eval_cmd),
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=True,
    )
    return proc.stdout
