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
import os
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "config" / "release-owners.json"
DEFAULT_REQUIRED_CONTEXTS_PATH = (
    Path(__file__).resolve().parent
    / "config"
    / "main-required-contexts.json"
)
REQUIRED_CONTEXTS_REPO_PATH = (
    "scripts/ci/config/main-required-contexts.json"
)

APPROVAL_BLOCK_RE = re.compile(
    r"AIMBA_RELEASE_APPROVAL\s*:\s*(?P<body>(?:(?!\s*AIMBA_RELEASE_APPROVAL\s*:)[^\n]*\n?){1,12})",
    re.IGNORECASE,
)
KV_RE = re.compile(r"^\s*([a-zA-Z0-9_-]+)\s*:\s*(.*?)\s*$")
_ALLOWED_APPROVAL_KEYS = frozenset({"owner", "release_sha", "session_id", "verdict", "rejected_prs", "summary"})
PR_NUM_RE = re.compile(r"#?(\d+)")
_FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_TRAILING_FENCED_APPROVAL_RE = re.compile(
    r"(?:^|\n)[ \t]*(`{3,}|~{3,})[a-zA-Z0-9_-]*[ \t]*\n"
    r"(?P<inner>[ \t]*AIMBA_RELEASE_APPROVAL[ \t]*:.*?)\n"
    r"[ \t]*\1[ \t]*\s*\Z",
    re.IGNORECASE | re.DOTALL,
)
_HTML_PRE_CODE_CLOSED_RE = re.compile(r"<(pre|code)\b[^>]*>.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
_HTML_PRE_CODE_UNCLOSED_RE = re.compile(r"<(pre|code)\b[^>]*>.*$", re.IGNORECASE | re.DOTALL)
_HTML_COMMENT_CLOSED_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_HTML_COMMENT_UNCLOSED_RE = re.compile(r"<!--.*$", re.DOTALL)
_DISPATCH_SESSION_RE = re.compile(r"verified_conversation_id=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", re.IGNORECASE)
_OWNER_BODY_CONFLICT_RE = re.compile(
    r"(?:^\s*(?:[#>*_\-\s]*)(?:final[\s_-]+verdict|verdict|decision|status|conclusion|最终裁决|裁决|结论)[*_\s]*[:：][*_\s]*(?:REJECT|ACCEPT_WITH_CHANGES|CHANGES_REQUESTED|BLOCK|FAIL)\b"
    r"|\b(?:cannot\s+approve|do\s+not\s+approve|don't\s+approve|not\s+approved|unable\s+to\s+approve|accept_with_changes|changes_requested)\b"
    r"|不予批准|不能批准|不予通过|拒绝合入|驳回发布)",
    re.IGNORECASE | re.MULTILINE,
)


def _strip_inline_code_spans(text: str) -> str:
    """Strip single- and multi-line backtick inline code spans (Fail-Closed on unclosed backticks)."""
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "`":
            j = i
            while j < n and text[j] == "`":
                j += 1
            ticks = j - i
            close_pat = "`" * ticks
            k = j
            found = -1
            while True:
                pos = text.find(close_pat, k)
                if pos == -1:
                    break
                before_ok = pos == 0 or text[pos - 1] != "`"
                after_ok = (pos + ticks) >= n or text[pos + ticks] != "`"
                if before_ok and after_ok:
                    found = pos
                    break
                k = pos + 1
            if found == -1:
                # Unclosed backtick span: Fail-Closed strip through EOF
                break
            i = found + ticks
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


_HTML_PRE_CODE_OPEN_RE = re.compile(r"<(pre|code)\b[^>]*>", re.IGNORECASE)
_HTML_PRE_CLOSE_RE = re.compile(r"</pre\s*>", re.IGNORECASE)
_HTML_CODE_CLOSE_RE = re.compile(r"</code\s*>", re.IGNORECASE)


def _strip_non_authoritative_text(text: str) -> str:
    """Single-pass left-to-right scanner stripping blockquotes, fences, HTML comments, <pre>/<code>, and inline backticks."""
    s = text or ""
    n = len(s)
    out: list[str] = []
    i = 0
    while i < n:
        at_line_start = i == 0 or s[i - 1] == "\n"
        if at_line_start:
            line_end = s.find("\n", i)
            if line_end == -1:
                line_end = n
            line = s[i:line_end]
            if line.lstrip().startswith(">"):
                pos = line_end + 1 if line_end < n else n
                while pos < n:
                    next_end = s.find("\n", pos)
                    if next_end == -1:
                        next_end = n
                    cur_line = s[pos:next_end]
                    cur_stripped = cur_line.lstrip()
                    if (
                        not cur_stripped
                        or _FENCE_LINE_RE.match(cur_line)
                        or cur_stripped.startswith("<!--")
                        or _HTML_PRE_CODE_OPEN_RE.match(cur_stripped)
                        or cur_stripped.startswith("#")
                    ):
                        break
                    pos = next_end + 1 if next_end < n else n
                i = pos
                continue
            fm = _FENCE_LINE_RE.match(line)
            if fm:
                fence = fm.group(1)
                fchar = fence[0]
                flen = len(fence)
                pos = line_end + 1 if line_end < n else n
                while pos < n:
                    next_end = s.find("\n", pos)
                    if next_end == -1:
                        next_end = n
                    cur_line = s[pos:next_end]
                    cm = _FENCE_LINE_RE.match(cur_line)
                    pos = next_end + 1 if next_end < n else n
                    if cm and cm.group(1)[0] == fchar and len(cm.group(1)) >= flen and not cm.group(2).strip():
                        break
                else:
                    # Unclosed fence: Fail-Closed strip through EOF
                    i = n
                    break
                i = pos
                continue

        if s.startswith("<!--", i):
            end = s.find("-->", i + 4)
            if end == -1:
                break
            i = end + 3
            continue

        pm = _HTML_PRE_CODE_OPEN_RE.match(s, i)
        if pm:
            tag = pm.group(1).lower()
            close_re = _HTML_PRE_CLOSE_RE if tag == "pre" else _HTML_CODE_CLOSE_RE
            cm = close_re.search(s, pm.end())
            if cm is None:
                break
            i = cm.end()
            continue

        if s[i] == "`":
            j = i
            while j < n and s[j] == "`":
                j += 1
            ticks = j - i
            close_pat = "`" * ticks
            k = j
            found = -1
            while True:
                pos = s.find(close_pat, k)
                if pos == -1:
                    break
                before_ok = pos == 0 or s[pos - 1] != "`"
                after_ok = (pos + ticks) >= n or s[pos + ticks] != "`"
                if before_ok and after_ok:
                    found = pos
                    break
                k = pos + 1
            if found == -1:
                break
            i = found + ticks
            continue

        out.append(s[i])
        i += 1
    return "".join(out)


def strip_non_authoritative_markdown(text: str) -> str:
    """Strip non-authoritative Markdown/HTML constructs so quoted/example text can never forge verdicts."""
    return _strip_non_authoritative_text(text)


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


def _validate_repo_relative_path(raw_path: str, *, repo_root: Path | None = None) -> Path:
    """Reject empty, absolute, backslash, NUL, '..'-traversal, or symlink-escaping paths."""
    if not raw_path or "\x00" in raw_path or "\\" in raw_path:
        raise ValueError(f"Invalid repository-relative path: {raw_path!r}")
    rel = Path(raw_path.strip())
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError(f"Path traversal or absolute path forbidden: {raw_path!r}")
    if repo_root is not None:
        root_resolved = repo_root.resolve()
        target_resolved = (root_resolved / rel).resolve()
        if not target_resolved.is_relative_to(root_resolved):
            raise ValueError(f"Path escapes repository root: {raw_path!r}")
    return rel


def _read_repo_file(repo_root: Path, rel_path: str, *, trusted_ref: str | None = None) -> str:
    """Read a repository file from a trusted Git ref (preferred) or confined working tree."""
    if trusted_ref is not None:
        ref = trusted_ref.strip()
        if not ref or ref.startswith("-"):
            raise ValueError(f"Invalid trusted Git ref: {trusted_ref!r}")
        clean_rel = _validate_repo_relative_path(rel_path)
        proc = subprocess.run(
            ["git", "show", f"{ref}:{clean_rel.as_posix()}"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout
    clean_rel = _validate_repo_relative_path(rel_path, repo_root=repo_root)
    target = repo_root / clean_rel
    if not target.is_file():
        raise FileNotFoundError(f"Missing baseline owner prompt: {target}")
    return target.read_text(encoding="utf-8")


def _normalize_pr_numbers(values: Sequence[int]) -> tuple[int, ...]:
    """Normalize positive PR numbers and preserve first-occurrence order."""
    result: list[int] = []
    seen: set[int] = set()

    for value in values:
        if isinstance(value, bool):
            raise ValueError(f"Invalid PR number: {value!r}")

        if isinstance(value, int):
            number = value
        elif isinstance(value, str):
            match = re.fullmatch(r"#?([1-9][0-9]*)", value.strip())
            if not match:
                raise ValueError(f"Invalid PR number: {value!r}")
            number = int(match.group(1))
        else:
            raise ValueError(f"Invalid PR number: {value!r}")

        if number <= 0:
            raise ValueError(f"Invalid PR number: {value!r}")

        if number not in seen:
            seen.add(number)
            result.append(number)

    return tuple(result)


def _load_required_status_checks(
    repo_root: Path,
    *,
    trusted_ref: str | None = None,
) -> tuple[str, ...]:
    """Load the active main required-context inventory, failing closed on corruption."""
    rel_path = REQUIRED_CONTEXTS_REPO_PATH

    try:
        if trusted_ref is not None:
            ref = trusted_ref.strip()
            if not ref or ref.startswith("-"):
                raise ValueError(f"Invalid trusted Git ref: {trusted_ref!r}")

            clean_rel = _validate_repo_relative_path(rel_path)
            try:
                proc = subprocess.run(
                    ["git", "show", f"{ref}:{clean_rel.as_posix()}"],
                    cwd=str(repo_root),
                    capture_output=True,
                    text=True,
                    check=True,
                )
            except subprocess.CalledProcessError:
                # Fall back only when the Git ref exists but the requested
                # inventory path does not. An invalid ref remains an error.
                ref_check = subprocess.run(
                    ["git", "rev-parse", "--verify", ref],
                    cwd=str(repo_root),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if ref_check.returncode != 0:
                    raise
                raise FileNotFoundError(
                    f"Missing {rel_path} at trusted ref {ref}"
                )

            raw = proc.stdout
        else:
            clean_rel = _validate_repo_relative_path(
                rel_path,
                repo_root=repo_root,
            )
            target = repo_root / clean_rel
            if not target.is_file():
                raise FileNotFoundError(target)
            raw = target.read_text(encoding="utf-8")

    except FileNotFoundError:
        if not DEFAULT_REQUIRED_CONTEXTS_PATH.is_file():
            raise ValueError(
                "Required-status-check inventory is missing from both "
                f"the repository and module fallback: {rel_path}"
            )

        raw = DEFAULT_REQUIRED_CONTEXTS_PATH.read_text(
            encoding="utf-8"
        )

    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(
            "Invalid main-required-contexts.json JSON"
        ) from exc

    if not isinstance(data, dict):
        raise ValueError("Required-context inventory must be an object")

    inventories = data.get("inventories")
    if not isinstance(inventories, list):
        raise ValueError("Required-context inventories must be a list")

    if any(not isinstance(item, dict) for item in inventories):
        raise ValueError(
            "Required-context inventories must contain only objects"
        )

    active = [
        item for item in inventories
        if item.get("effective_until") is None
    ]

    if not active:
        raise ValueError(
            "No active required-context inventory (effective_until is null)"
        )

    def _parse_effective_from(item: Mapping[str, Any]) -> datetime:
        value = item.get("effective_from")
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Ambiguous active required-context inventories: each "
                "active entry requires a valid effective_from timestamp"
            )
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(
                "Ambiguous active required-context inventories: each "
                "active entry requires a valid effective_from timestamp"
            ) from exc
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    if len(active) == 1:
        selected = active[0]
        if "effective_from" in selected:
            _parse_effective_from(selected)
    else:
        dated_active = [
            (_parse_effective_from(item), item) for item in active
        ]
        selected = max(dated_active, key=lambda entry: entry[0])[1]
    contexts = selected.get("contexts")

    if (
        not isinstance(contexts, list)
        or not contexts
        or any(
            not isinstance(item, str) or not item.strip()
            for item in contexts
        )
    ):
        raise ValueError(
            "Active required-context inventory has invalid or empty contexts"
        )

    # Preserve inventory order while eliminating accidental duplicates.
    return tuple(dict.fromkeys(item.strip() for item in contexts))


def _validate_required_status_checks(
    values: Sequence[str],
) -> tuple[str, ...]:
    """Validate an explicitly supplied required-status-check inventory."""
    if isinstance(values, (str, bytes)):
        raise ValueError("required_status_checks must be a non-empty sequence")

    if not isinstance(values, Sequence) or not values:
        raise ValueError("required_status_checks must be a non-empty sequence")

    if any(not isinstance(item, str) or not item.strip() for item in values):
        raise ValueError(
            "required_status_checks must contain only non-empty strings"
        )

    return tuple(dict.fromkeys(item.strip() for item in values))


def load_release_owners(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "owners" not in data or "chief_owner" not in data:
        raise ValueError(f"Invalid release owners config: {config_path}")
    return data


def load_release_owners_from_git(
    repo_root: Path,
    ref: str,
    rel_path: str = "scripts/ci/config/release-owners.json",
) -> dict[str, Any]:
    """Load release-owners.json strictly from a trusted Git ref (e.g. main_sha)."""
    raw = _read_repo_file(repo_root, rel_path, trusted_ref=ref)
    data = json.loads(raw)
    if not isinstance(data, dict) or "owners" not in data or "chief_owner" not in data:
        raise ValueError(f"Invalid release owners config at {ref}:{rel_path}")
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
        norm = raw_path.strip()
        while norm.startswith("./"):
            norm = norm[2:]
        norm = norm.lstrip("/")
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
    trusted_ref: str | None = None,
    integrated_prs: Sequence[int] | None = None,
    candidate_prs: Sequence[int] | None = None,
    required_status_checks: Sequence[str] | None = None,
) -> str:
    """Build a self-contained cold-start ChatGPT prompt reusing the repo baseline prompt."""
    spec = config["owners"][owner_id]
    baseline_prompt = _read_repo_file(
        repo_root,
        spec["prompt_path"],
        trusted_ref=trusted_ref,
    ).strip()

    role = spec["role"]
    is_chief = bool(spec.get("is_chief_owner"))
    stage_label = (
        "FINAL CHIEF RELEASE OWNER SIGN-OFF (Stage 2)"
        if is_chief
        else f"MODULE OWNER RELEASE GATE — Owner {owner_id} (Stage 1)"
    )

    # None means not explicitly classified. An empty sequence means
    # explicitly empty. Preserve this distinction in the generated prompt.
    included_numbers = _normalize_pr_numbers(pr_numbers)

    integrated_numbers = (
        None
        if integrated_prs is None
        else _normalize_pr_numbers(integrated_prs)
    )
    candidate_numbers = (
        None
        if candidate_prs is None
        else _normalize_pr_numbers(candidate_prs)
    )

    included_set = set(included_numbers)
    for classification_name, classified_numbers in (
        ("integrated_prs", integrated_numbers),
        ("candidate_prs", candidate_numbers),
    ):
        if classified_numbers is not None:
            outside = set(classified_numbers) - included_set
            if outside:
                raise ValueError(
                    f"{classification_name} contains PRs absent from pr_numbers: "
                    + ", ".join(f"#{number}" for number in sorted(outside))
                )

    if integrated_numbers is not None and candidate_numbers is not None:
        overlap = set(integrated_numbers) & set(candidate_numbers)
        if overlap:
            raise ValueError(
                "PRs cannot be both integrated and candidate PRs: "
                + ", ".join(f"#{number}" for number in sorted(overlap))
            )

    if required_status_checks is None:
        required_checks = _load_required_status_checks(
            repo_root,
            trusted_ref=trusted_ref,
        )
    else:
        required_checks = _validate_required_status_checks(
            required_status_checks
        )

    pr_list = (
        ", ".join(f"#{n}" for n in included_numbers)
        if included_numbers
        else "(none)"
    )

    if integrated_numbers is None and candidate_numbers is None:
        pr_classification = (
            "The Included PRs above may contain either or both of these "
            "categories; the existing caller supplies no per-PR classification:\n"
            "- Integrated PRs: PRs already MERGED into the daytime "
            "`release/YYYY-MM-DD` integration branch and already subject "
            "to Phase 0 evidence audit. NEVER reject solely because their "
            "GitHub state is not OPEN.\n"
            "- Candidate PRs: PRs still OPEN on GitHub and rehearsed for "
            "integration through `release-staging/YYYY-MM-DD`.\n"
            "Do not infer an individual PR's category or GitHub state "
            "without evidence."
        )
    else:
        integrated_text = (
            ", ".join(f"#{n}" for n in integrated_numbers)
            if integrated_numbers
            else "(none — explicitly empty)"
        )
        candidate_text = (
            ", ".join(f"#{n}" for n in candidate_numbers)
            if candidate_numbers
            else "(none — explicitly empty)"
        )

        if integrated_numbers is None:
            integrated_text = (
                "(not separately supplied; do not infer classification)"
            )
        if candidate_numbers is None:
            candidate_text = (
                "(not separately supplied; do not infer classification)"
            )

        pr_classification = (
            f"- Integrated PRs: {integrated_text}. These are MERGED into "
            "`release/YYYY-MM-DD` and have undergone Phase 0 evidence audit. "
            "Do not reject solely because they are not OPEN.\n"
            f"- Candidate PRs: {candidate_text}. These remain OPEN on GitHub "
            "and are rehearsed through `release-staging/YYYY-MM-DD`."
        )

    required_checks_text = "\n".join(
        f"- `{context}`" for context in required_checks
    )

    prior_block = ""
    if prior_module_approvals:
        lines = ["## Stage 1 Module Owner Approvals (B-I)"]
        for item in prior_module_approvals:
            lines.append(
                f"- Owner {item.owner}: `{item.verdict}` "
                f"(session=`{item.session_id}`, "
                f"sha=`{item.release_sha[:12]}`) — {item.summary}"
            )
        prior_block = "\n".join(lines) + "\n\n"

    files_preview = "\n".join(
        f"- `{f}`" for f in changed_files[:80]
    )
    if len(changed_files) > 80:
        files_preview += (
            f"\n- ... ({len(changed_files) - 80} more files)"
        )

    return (
        f"{baseline_prompt}\n\n"
        f"---\n"
        f"# {stage_label}\n"
        f"- Role: Owner {owner_id} — {role}\n"
        f"- Candidate Branch: `{release_branch}`\n"
        f"- Candidate HEAD SHA (must match verbatim): `{release_sha}`\n"
        f"- Included PRs: {pr_list}\n\n"
        f"## Release Train Context\n"
        f"`release/YYYY-MM-DD` is the daytime integration branch. "
        f"`release-staging/YYYY-MM-DD` is the rehearsal branch for "
        f"candidate PR integration. These are distinct branch roles.\n"
        f"{pr_classification}\n\n"
        f"## Main Required Status Checks\n"
        f"The following exact inventory is the configured main "
        f"`required_status_checks` list:\n"
        f"{required_checks_text}\n\n"
        f"Only these listed contexts are treated as main required "
        f"status checks for this review. Other checks, including "
        f"`Repository hygiene`, may be useful informational evidence "
        f"but are not substitutes for domain technical review and "
        f"must NOT independently justify rejecting the release.\n"
        f"This separation does NOT weaken review authority: reject any "
        f"real code, architecture, security, or test defect within "
        f"your domain, including a real defect in an already MERGED "
        f"integrated PR. Populate the exact offending PR numbers in "
        f"`rejected_prs`.\n\n"
        f"{prior_block}"
        f"## Changed Files (`main..{release_branch}`)\n"
        f"{files_preview}\n\n"
        f"## Diff Summary\n"
        f"{diff_summary[:6000]}\n\n"
        f"## Anti-Bias & Independent Verification\n"
        f"- Default stance: skeptical and adversarial; independently review the candidate, NOT a rubber-stamp exercise.\n"
        f"- Do NOT anchor on green CI checks, prior Stage 1 approvals, or another owner's conclusions; independently validate every material claim.\n"
        f"- Independently verify cross-PR semantic conflicts, architecture and security invariants, edge cases, reversibility/rollback safety, and test blind spots.\n"
        f"- Cite exact repository file paths, symbols, or named invariants in `summary` so the rationale is concrete and auditable.\n"
        f"- Reject and populate exact offending PR numbers in `rejected_prs` if ANY real defect or material unverified risk exists; do not approve on absence of a reproduced failure.\n\n"
        f"## Single-Turn Automated Release Train Mode Override\n"
        f"This is a single-turn, stateless automated Release Train Gate review. "
        f"Use the supplied `release_sha`, `included_prs`, `changed_files`, "
        f"and `diff_summary` as the authoritative review boundary for this turn. "
        f"Do not stop for clarification, request additional human input, "
        f"or output `INPUTS REQUIRED`. Review the available evidence within "
        f"your assigned authority. If required evidence is genuinely missing, "
        f"record the exact missing evidence and its impact, and return "
        f"`verdict: REJECT` in the mandatory approval block. "
        f"Regardless of APPROVE or REJECT, you MUST end with a valid "
        f"`AIMBA_RELEASE_APPROVAL:` block. Never omit that block.\n\n"
        f"## Trusted Session ID Handling\n"
        f"If your own `so-mcp` session UUID is not directly visible in-context, write `session_id: NOT_AVAILABLE`. Never fabricate a session UUID; the trusted dispatcher binds your verified `session_id` automatically.\n\n"
        f"## Mandatory Output Contract\n"
        f"Evaluate cross-PR semantic conflicts, domain/architecture invariants, "
        f"test blind spots, reversibility, and scope fidelity within your authority. "
        f"End your response with the exact machine-verifiable block as raw plain text "
        f"(do NOT wrap it in a Markdown code fence such as ```yaml or ```, and do NOT prefix lines with '>'):\n\n"
        f"AIMBA_RELEASE_APPROVAL:\n"
        f"owner: {owner_id}\n"
        f"release_sha: {release_sha}\n"
        f"session_id: NOT_AVAILABLE (if your own so-mcp UUID is not directly visible in-context; otherwise use the visible UUID)\n"
        f"verdict: APPROVE or REJECT\n"
        f"rejected_prs: <comma-separated PR numbers if REJECT, else none>\n"
        f"summary: <concise one-line rationale>\n"
    )


def _parse_single_approval_block(
    body: str,
    *,
    expected_owner: str,
    expected_sha: str,
    expected_session_id: str | None = None,
    require_expected_session_id: bool = False,
) -> tuple[OwnerApproval | None, str]:
    fields: dict[str, str] = {}
    extra_lines: list[str] = []
    seen_non_kv_after_fields = False
    for line in body.splitlines():
        if not line.strip():
            continue
        m = KV_RE.match(line)
        if not m:
            extra_lines.append(line)
            if fields:
                seen_non_kv_after_fields = True
            continue
        key = m.group(1).strip().lower()
        if key not in _ALLOWED_APPROVAL_KEYS:
            return None, f"Owner {expected_owner}: unknown field {key!r} in AIMBA_RELEASE_APPROVAL block (Fail-Closed)"
        if key in fields:
            return None, f"Owner {expected_owner}: duplicate field {key!r} in AIMBA_RELEASE_APPROVAL block (Fail-Closed)"
        if seen_non_kv_after_fields:
            extra_lines.append(line)
            continue
        fields[key] = m.group(2).strip().strip("`")

    owner = fields.get("owner", "").upper()
    sha = fields.get("release_sha", "")
    session_id = fields.get("session_id", "")
    verdict = fields.get("verdict", "").upper()
    summary = fields.get("summary", "")

    if owner != expected_owner.upper():
        return None, f"Owner mismatch: expected {expected_owner}, got {owner!r}"
    if sha != expected_sha:
        return None, f"Owner {expected_owner}: release_sha mismatch ({sha!r} != {expected_sha!r})"
    trusted_session_id = (expected_session_id or "").strip()
    if require_expected_session_id and not trusted_session_id:
        return None, f"Owner {expected_owner}: missing required dispatcher expected_session_id (Fail-Closed)"
    session_id_placeholder = session_id.strip().lower() in {"not_available", "n/a", "auto"}
    if trusted_session_id:
        if session_id_placeholder:
            session_id = trusted_session_id
        elif session_id != trusted_session_id:
            return None, f"Owner {expected_owner}: session_id mismatch ({session_id!r} != dispatcher {trusted_session_id!r})"
    elif not session_id or session_id.startswith("<") or session_id_placeholder:
        return None, f"Owner {expected_owner}: missing valid session_id"
    if verdict not in ("APPROVE", "REJECT"):
        return None, f"Owner {expected_owner}: invalid verdict {verdict!r}"

    if verdict == "APPROVE":
        normalized_summary = " ".join(
            "".join(char for char in summary.lower() if not unicodedata.category(char).startswith("P")).split()
        )
        boilerplate_summaries = {
            "ok", "lgtm", "looks good", "looks good to me", "approved", "approve",
            "pass", "passed", "good", "fine", "yes", "ship it", "none", "na",
        }
        if normalized_summary in boilerplate_summaries or len(re.sub(r"\s", "", summary)) < 12:
            return None, f"Owner {expected_owner}: summary must cite concrete review rationale (boilerplate/too short)"

    raw_rejected = fields.get("rejected_prs", "")
    rejected_prs: list[int] = []
    if raw_rejected and raw_rejected.lower() not in ("none", "n/a", "-"):
        for token in PR_NUM_RE.findall(raw_rejected):
            rejected_prs.append(int(token))
    if verdict == "APPROVE" and extra_lines and _OWNER_BODY_CONFLICT_RE.search("\n".join(extra_lines)):
        return None, f"Owner {expected_owner}: conflicting rejection phrase in approval block (Fail-Closed)"
    if verdict == "APPROVE" and _OWNER_BODY_CONFLICT_RE.search(summary):
        return None, f"Owner {expected_owner}: conflicting rejection phrase in summary (Fail-Closed)"
    if verdict == "APPROVE" and rejected_prs:
        return None, f"Owner {expected_owner}: contradictory APPROVE verdict with non-empty rejected_prs {rejected_prs!r} (Fail-Closed)"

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


def parse_owner_approval(
    text: str,
    *,
    expected_owner: str,
    expected_sha: str,
    expected_session_id: str | None = None,
    require_expected_session_id: bool = False,
) -> tuple[OwnerApproval | None, str]:
    """Strictly parse authoritative `AIMBA_RELEASE_APPROVAL` block(s); Fail-Closed on code/quote spoofing, malformed blocks, or conflict."""
    if require_expected_session_id and not (expected_session_id and expected_session_id.strip()):
        return None, f"Owner {expected_owner}: missing required dispatcher expected_session_id (Fail-Closed)"

    auth_text = strip_non_authoritative_markdown(text or "")
    matches = list(APPROVAL_BLOCK_RE.finditer(auth_text))
    used_trailing_fence = False
    if not matches and require_expected_session_id:
        tf_match = _TRAILING_FENCED_APPROVAL_RE.search(text or "")
        if tf_match is not None:
            inner = tf_match.group("inner")
            if not any(_FENCE_LINE_RE.match(ln) for ln in inner.splitlines()):
                matches = list(APPROVAL_BLOCK_RE.finditer(inner))
                used_trailing_fence = bool(matches)
    if not matches:
        return None, f"Owner {expected_owner}: missing authoritative AIMBA_RELEASE_APPROVAL block"

    parsed_blocks: list[OwnerApproval] = []
    for m in matches:
        item, reason = _parse_single_approval_block(
            m.group("body"),
            expected_owner=expected_owner,
            expected_sha=expected_sha,
            expected_session_id=expected_session_id,
            require_expected_session_id=require_expected_session_id,
        )
        if item is None:
            if "summary must cite concrete review rationale" in reason:
                return None, reason
            return None, f"Owner {expected_owner}: malformed/conflicting AIMBA_RELEASE_APPROVAL block ({reason})"
        parsed_blocks.append(item)

    verdicts = {b.verdict for b in parsed_blocks}
    if len(verdicts) > 1:
        return None, f"Owner {expected_owner}: conflicting AIMBA_RELEASE_APPROVAL blocks ({sorted(verdicts)})"

    chosen = parsed_blocks[-1]
    if chosen.verdict == "APPROVE":
        outside_text = auth_text if used_trailing_fence else APPROVAL_BLOCK_RE.sub("", auth_text)
        if _OWNER_BODY_CONFLICT_RE.search(outside_text):
            return None, f"Owner {expected_owner}: conflicting rejection phrase in authoritative body"

    return chosen, "OK"


def verify_all_owner_approvals(
    required_module_owners: Sequence[str],
    chief_owner: str,
    approvals: Sequence[OwnerApproval],
    *,
    expected_sha: str,
    forbidden_sessions: Sequence[str] = (),
) -> ApprovalGateDecision:
    """Verify every required B-I owner + Chief Owner A approved with distinct sessions (Fail-Closed on conflicts)."""
    required_all = [o.upper() for o in required_module_owners] + [chief_owner.upper()]
    all_by_owner: dict[str, list[OwnerApproval]] = {}
    for item in approvals:
        if item.release_sha == expected_sha:
            all_by_owner.setdefault(item.owner.upper(), []).append(item)

    conflict_owners: list[str] = []
    conflict_rejected_prs: set[int] = set()
    by_owner: dict[str, OwnerApproval] = {}
    for owner, items in all_by_owner.items():
        verdicts = {it.verdict for it in items}
        if len(verdicts) > 1:
            conflict_owners.append(owner)
            for it in items:
                if it.verdict != "APPROVE":
                    conflict_rejected_prs.update(it.rejected_prs)
                    by_owner[owner] = it
        else:
            by_owner[owner] = items[-1]

    missing = [o for o in required_all if o not in by_owner]
    rejected_owners: list[str] = []
    rejected_prs: set[int] = set()
    used_sessions: set[str] = set()
    forbidden = {s.strip() for s in forbidden_sessions if s and s.strip()}

    for owner in required_all:
        if owner in conflict_owners:
            rejected_owners.append(owner)
            rejected_prs.update(conflict_rejected_prs)
            continue
        item = by_owner.get(owner)
        if item is None:
            continue
        owner_items = all_by_owner.get(owner, [item])
        if item.verdict != "APPROVE":
            rejected_owners.append(owner)
            for it in owner_items:
                rejected_prs.update(it.rejected_prs)
            continue
        for it in owner_items:
            if it.session_id in forbidden:
                return ApprovalGateDecision(
                    approved=False,
                    reason=f"Owner {owner} session {it.session_id!r} collides with PR worker session",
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
        if conflict_owners:
            return ApprovalGateDecision(
                approved=False,
                reason=f"Conflicting approvals across comments/sessions for owner(s): {', '.join(sorted(set(conflict_owners)))} (Fail-Closed)",
                rejected_owners=tuple(rejected_owners),
                rejected_prs=tuple(sorted(rejected_prs)),
                approvals=tuple(by_owner.values()),
            )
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


def dispatch_chatgpt_owner_eval_with_session(
    eval_cmd: Sequence[str],
    prompt: str,
    *,
    timeout_seconds: int | None = None,
    require_session_id: bool = True,
) -> tuple[str, str]:
    """Invoke stateless ChatGPT/so-mcp eval command and require verified_conversation_id on stderr (Fail-Closed)."""
    resolved_timeout = _resolve_owner_eval_timeout(timeout_seconds)
    try:
        proc = subprocess.run(
            list(eval_cmd),
            input=prompt,
            capture_output=True,
            text=True,
            timeout=resolved_timeout,
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()[:800]
        raise RuntimeError(f"Dispatcher exited with status {exc.returncode}: {detail}") from exc
    m = _DISPATCH_SESSION_RE.search(proc.stderr or "")
    sid = m.group(1) if m else ""
    if require_session_id and not sid:
        raise RuntimeError("Dispatcher did not emit verified_conversation_id on stderr (Fail-Closed)")
    return proc.stdout, sid


def dispatch_chatgpt_owner_eval(
    eval_cmd: Sequence[str],
    prompt: str,
    *,
    timeout_seconds: int | None = None,
) -> str:
    """Invoke an external stateless ChatGPT/so-mcp evaluation command via stdin/stdout."""
    out, _ = dispatch_chatgpt_owner_eval_with_session(
        eval_cmd, prompt, timeout_seconds=timeout_seconds, require_session_id=False
    )
    return out


def _resolve_owner_eval_timeout(explicit_timeout: int | None) -> int:
    """Resolve the owner evaluator deadline, failing loudly on unsafe configuration."""
    if explicit_timeout is not None:
        if isinstance(explicit_timeout, bool) or not isinstance(explicit_timeout, int) or explicit_timeout < 60:
            raise ValueError("Owner evaluation timeout must be an integer of at least 60 seconds")
        return explicit_timeout

    raw_timeout = os.environ.get("AIMBA_OWNER_EVAL_TIMEOUT_SECONDS")
    if raw_timeout is None:
        return 2400
    try:
        timeout = int(raw_timeout.strip())
    except (AttributeError, ValueError) as exc:
        raise ValueError(
            "AIMBA_OWNER_EVAL_TIMEOUT_SECONDS must be a positive integer of at least 60 seconds"
        ) from exc
    if timeout < 60:
        raise ValueError(
            "AIMBA_OWNER_EVAL_TIMEOUT_SECONDS must be a positive integer of at least 60 seconds"
        )
    return timeout
