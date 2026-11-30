---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-452/manifest.yaml"
        - "#1826"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本文件为三轮提示词归档载体；执行者将在占位处逐字附加原始提示词并机械计算文件摘要。占位内容不构成提示词 provenance 或哈希已验证的声明。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "本文件归档 AID-2026-452 前三轮实施提示词的原始正文输入。"
    canonical_scope_id: "ai-development/aid-2026-452-implementation-prompt-archive"
    canonical_scope_keywords:
      - "AID-2026-452"
      - "prompt"
      - "round-1"
      - "round-2"
      - "round-3"
      - "required-context-ratchet"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt Archive — AID-2026-452

This archive is the three-round prompt-body container for the implementation work in AID-2026-452. The executing operator is responsible for appending the three executed prompt bodies verbatim at the placeholders below and mechanically calculating the final file byte count, SHA-256 digest, and Git blob SHA.

The implementing session reference is recorded as `6b0d8397-8f44-83ec-9e42-eb4b2fcd6cb4` on account `acct2`. Session provenance remains `NOT_VERIFIED`. No prompt hash or prompt provenance is asserted as verified by this archive.

## Round 1

You are the sole author of every repository artifact for one governance work item. I am the executor: I apply your output byte-for-byte, run all verification locally and in CI, open the pull request and drive the checks. You do not need to verify anything and you must not ask me to upload files: every file you have to change is pasted in full below. Do not ask questions, do not propose alternatives, do not add commentary. Produce the deliverable.

# Repository

`oahcom/AiMemoryBrainArchitecture`. Python 3 standard library only (no third-party imports in the checker or its tests). CI runs on `ubuntu-latest` with `python3`. Development happens on Windows, so paths are POSIX in code and tests must be able to run on both. Every Markdown file needs `document_metadata` front matter (not relevant to the files you produce in this round).

# Work item

`AID-2026-452`. Base commit `83612cc1f17416b0f7f17c0a509b032c77cff52c` (`origin/main`). Branch `feat/2026-11-30-required-context-ratchet`.

# What already exists on `main` (merged as PR #1787, commit `4e6e90c8f`)

`scripts/ci/check_required_context_drift.py` compares three sources with **absolute set equality**: the platform's main-branch required status contexts, the effective inventory in `scripts/ci/config/main-required-contexts.json`, and the `declared-check-contexts` fenced block in `14-ai-development/PR-GOVERNANCE-001.md`. Violation types are `missing_from_snapshot`, `extra_in_snapshot`, `missing_from_declaration`; declaration-only entries are notices; HTTP 401/403/404 on the protection endpoint falls back to the branch summary; anything unevaluable is `INCOMPLETE` with exit 2; `--offline` never touches the network. A dedicated workflow runs it as job name `Required context drift` on `pull_request` and `merge_group`.

## The defect this work item removes

Absolute equality makes the gate unable to maintain itself. When the Owner adds or removes one required context on the platform (twice within 48 hours), the pull request that repairs the snapshot necessarily fails: with the snapshot still at the old count it reports `missing_from_snapshot`, and with the snapshot already at the new count, while the platform is still old, it reports `extra_in_snapshot`. Either order is red, so the repair deadlocks. Changing the platform first reds every in-flight pull request at once (the mechanism behind #1666's two simultaneous red lights). The repository already uses the correct criterion elsewhere: **NEW = V(candidate) − V(base)**.

# Required behaviour (implement exactly this)

1. New option `--diff-base <ref>`. When given, resolve `V(base)` and `V(candidate)`: `V(x)` is the set of drift violation strings computed from the snapshot and declaration **as they exist in the tree at ref x**, compared against **one** platform observation taken exactly once per run (never fetched twice; a second fetch would race the Owner's edit). Exit 1 only when `NEW = V(candidate) - V(base)` is non-empty, printing one line per new violation in the form `NEW <violation_type>: <context>` plus a `::error::NEW <violation_type>: <context>` annotation. `V(base)` is printed as `BASELINE <violation_type>: <context>` for information only and never changes the exit code.
2. **Fail closed.** If `--diff-base` is given and the ref cannot be resolved, the run is `INCOMPLETE` with exit 2 and never degrades into the absolute comparison. If `--diff-base` is combined with `--offline`, that is also `INCOMPLETE` with exit 2 (the ratchet needs the platform truth), and it must be stated in the module docstring. Define explicitly, in the module docstring and in a test, what happens when the base-side snapshot file (or the base-side declaration file) does not exist at the ref; choose one behaviour and hold it. Fail-closed is the expected choice, and `INCOMPLETE` exit 2 is preferable to silently treating the base as empty.
3. With no `--diff-base`, the existing absolute comparison is unchanged (backwards compatible) and the output says `mode=absolute`; with `--diff-base` it says `mode=ratchet`. Print the mode line from `print_result` before the `source=` line.
4. Keep the local-violation rule honest: a `duplicate_in_declaration` entry is a defect of the candidate tree, so it stays a violation in both modes and does not participate in `NEW`.
5. Read the base-side files through git, not the network: `git -C <root> show <ref>:<path>`. Make that injectable (a `read_ref_file` hook parameter with a subprocess default) so the unit tests can run offline with no repository. Keep the existing injectable `api_get` hook.
6. Keep every existing behaviour intact: protection endpoint first, branch-summary fallback for 401/403/404, `INCOMPLETE` for transport errors, non-JSON bodies, non-object payloads, missing/null `required_status_checks`, malformed snapshot or declaration, duplicate declarations reported, `declared_only=` notices, `::error::` annotations, exit codes 0/1/2, diagnostics on stderr, `source=` reporting.
7. Tests: keep the twelve existing cases green and add at least eight new ones covering, at minimum:
   - the same violation present on both sides -> PASS (exit 0);
   - the base has one violation and the candidate repaired it -> PASS;
   - the candidate introduces one new violation -> VIOLATION, and the output contains that `NEW` line and no other `NEW` line;
   - both sides carry different violations -> `NEW` contains only the added one and the removed one appears only as `BASELINE`;
   - `--diff-base` naming a ref that does not exist -> exit 2;
   - the base-side snapshot file absent at the ref -> the behaviour you defined;
   - the ratchet with HTTP 401, with HTTP 403, and with a non-JSON body -> exit 2 each;
   - `mode=absolute` and `mode=ratchet` appear correctly.
   Also assert that the platform is fetched exactly once per run.
8. Workflow `.github/workflows/required-context-drift.yml`: add `fetch-depth: 0` to the checkout step (the ratchet needs `origin/main`) and pass `--diff-base origin/main` to the checker invocation. Keep the job name `Required context drift`, both triggers, the self-test step, the summary line and the exit-code propagation exactly as they are.
9. Data files: the snapshot gains the twentieth context and the governance declaration block gains the same line, because after this pull request the Owner adds `Required context drift` to the platform's `required_status_checks.contexts`. In `scripts/ci/config/main-required-contexts.json` append `"Required context drift"` to the single effective inventory's `contexts` array and extend the `source` string so it records that the entry was added by `AID-2026-452` as the Owner-applied twentieth required context; keep `schema_version`, `effective_from`, `effective_until: null`, `note` and the single-inventory shape unchanged. In `14-ai-development/PR-GOVERNANCE-001.md`, change **only** the fenced `declared-check-contexts` block: add the line `Required context drift` and leave every other line of that block, and every other byte of the document, untouched. The block currently ends with `Protection fingerprint` then `Work-item claim uniqueness`; place the new line so the block stays alphabetical-ish is not required - put it immediately after `Work-item claim uniqueness`, i.e. as the last line.

# Output contract

Emit exactly the seven sections below, in this order, each introduced by a line of the form `===FILE=== <name>`. Nothing outside the sections. Wrap each file body in a four-backtick fence so nested fences survive.

1. `===FILE=== issue-title` - one line, English, no trailing period, names the problem (the ratchet / the deadlock), and mentions `--diff-base` or `NEW = V(candidate) - V(base)`.
2. `===FILE=== issue-body` - GitHub Issue body in Markdown, English, with these sections in this order: `## Problem`, `## The deadlock`, `## Required behaviour`, `## Acceptance criteria`, `## Scope boundaries`, `## Verification to be supplied by the executor`, `## Status and authority`. Requirements: it must contain, on their own lines and with exactly these label spellings, `AI-assisted work: YES` and `Session evidence reference(s):` followed by a bullet list containing `` `14-ai-development/work-items/AID-2026-452/session-evidence.md` ``. It must state that this work item changes `scripts/ci/check_required_context_drift.py`, `scripts/ci/test_check_required_context_drift.py`, `.github/workflows/required-context-drift.yml`, `scripts/ci/config/main-required-contexts.json`, and only the declaration block of `14-ai-development/PR-GOVERNANCE-001.md`. It must state that the platform-side addition of `Required context drift` is an Owner action performed after the first check run on the pull request, and that the pull request is expected to fail `Required context drift` once with `extra_in_snapshot` before that addition, because a snapshot may not claim a context the platform does not yet require. It must state that CI, independent review and Owner acceptance are not claimed.
3. `===FILE=== detector` - the complete new `scripts/ci/check_required_context_drift.py`.
4. `===FILE=== tests` - the complete new `scripts/ci/test_check_required_context_drift.py`.
5. `===FILE=== workflow` - the complete new `.github/workflows/required-context-drift.yml`.
6. `===FILE=== snapshot` - the complete new `scripts/ci/config/main-required-contexts.json`.
7. `===FILE=== declaration-block` - the complete new fenced block of `14-ai-development/PR-GOVERNANCE-001.md` including its `<!-- declared-check-contexts: ... -->` marker line, with the one added context line.

# Current file: scripts/ci/check_required_context_drift.py

````python
#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
) -> tuple[list[str], str]:
    """Read protected contexts, falling back to the branch summary when needed."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read or parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
) -> dict:
    """Evaluate required-context consistency and return diagnostics."""
    root = Path(root)
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path

    result = {
        "status": "PASS",
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
    }

    try:
        snapshot = _load_snapshot(snapshot_path)
        declared = _load_declaration(declaration_path)

        if len(declared) != len(set(declared)):
            duplicates = sorted(
                context
                for context in set(declared)
                if declared.count(context) > 1
            )
            for context in duplicates:
                result["violations"].append(
                    f"duplicate_in_declaration: {context}"
                )

        snapshot_set = set(snapshot)
        declared_set = set(declared)

        for context in sorted(snapshot_set - declared_set):
            result["violations"].append(
                f"missing_from_declaration: {context}"
            )

        for context in sorted(declared_set - snapshot_set):
            result["diagnostics"].append(
                f"declared_only={context}"
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
            required_set = set(required)

            for context in sorted(required_set - snapshot_set):
                result["violations"].append(
                    f"missing_from_snapshot: {context}"
                )

            for context in sorted(snapshot_set - required_set):
                result["violations"].append(
                    f"extra_in_snapshot: {context}"
                )

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print diagnostics and the final status to stderr."""
    stream = stream or sys.stderr

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    for violation in result["violations"]:
        print(violation, file=stream)
        print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
````

# Current file: scripts/ci/test_check_required_context_drift.py

````python
#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")

    def write_snapshot(self, contexts):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def write_declaration(self, contexts):
        body = (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )
        (self.root / self.declaration_path).write_text(
            body,
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    def run_evaluation(self, api_get=None, offline=False):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue()

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.protection_payload(["Context A"])

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("API rate limit exceeded", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)


if __name__ == "__main__":
    unittest.main()
````

# Current file: .github/workflows/required-context-drift.yml

````yaml
name: Required context drift

on:
  pull_request:
    types: [opened, synchronize, reopened]
  merge_group:
    types: [checks_requested]

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}
  cancel-in-progress: true

jobs:
  required-context-drift:
    name: Required context drift
    runs-on: ubuntu-latest
    timeout-minutes: 5

    permissions:
      contents: read

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Run required-context drift self-tests
        run: python3 scripts/ci/test_check_required_context_drift.py

      - name: Check required-context drift
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        shell: bash
        run: |
          output_file="$(mktemp)"
          set +e
          python3 scripts/ci/check_required_context_drift.py 2>&1 | tee "$output_file"
          status=${PIPESTATUS[0]}

          tail -n 1 "$output_file" >> "$GITHUB_STEP_SUMMARY"
          rm -f "$output_file"

          exit "$status"
````

# Current file: scripts/ci/config/main-required-contexts.json

````json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-30T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot from GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection; observed at 2026-11-30T08:39:00Z for AID-2026-444",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head. This snapshot is strictly compared as a set against the platform-observed required contexts by scripts/ci/check_required_context_drift.py.",
      "contexts": [
        "GOV-DOC-001 structural checks",
        "Branch freshness vs base",
        "audit",
        "GOV-DOC-002 metadata checks",
        "BMCP protocol index (hard gate)",
        "BMCP conformance suite (hard gate)",
        "Schema non-empty audit (hard gate)",
        "Bilingual docs coverage (ratchet)",
        "Rust clippy (hard gate)",
        "Repository hygiene (hard gate)",
        "Rust format (hard gate)",
        "Rust doctests (hard gate)",
        "Session Evidence",
        "Session Evidence self-test (base)",
        "Session Evidence self-test (head)",
        "rust-workspace-test",
        "Session identity ratchet",
        "Work-item claim uniqueness",
        "Session identity preflight"
      ]
    }
  ]
}
````

# Current region of 14-ai-development/PR-GOVERNANCE-001.md (lines 262-291, verbatim)

````markdown
**Measured platform state, `2026-11-25`, from `GET /repos/oahcom/AiMemoryBrainArchitecture` and `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` (HTTP 200).** This is a dated measurement, not a standing assertion; re-read it before relying on it. The repository reports `private: false`, `visibility: public`, so the plan/visibility limitation above is moot here and is not available as a ground for BLOCKED.

- **Status checks — enforced.** 19 platform-required contexts, `strict: false`, `enforce_admins: {enabled: true}`, `allow_force_pushes: {enabled: false}`, `allow_deletions: {enabled: false}`. A required check that fails or is absent on the exact Head cannot merge through the normal path. The 19 platform-required contexts are included in the declaration below, which also contains the additional documented context `Protection fingerprint`. All 20 declared contexts must be produced by a workflow in this tree; only the 19 platform-required contexts are subject to the merge-group wiring requirement:

<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->
```text
GOV-DOC-001 structural checks
Branch freshness vs base
audit
GOV-DOC-002 metadata checks
BMCP protocol index (hard gate)
BMCP conformance suite (hard gate)
Schema non-empty audit (hard gate)
Bilingual docs coverage (ratchet)
Rust clippy (hard gate)
Repository hygiene (hard gate)
Rust format (hard gate)
Rust doctests (hard gate)
Session Evidence
Session Evidence self-test (base)
Session Evidence self-test (head)
rust-workspace-test
Session identity ratchet
Session identity preflight
Protection fingerprint
Work-item claim uniqueness
```

- **Pull-request reviews — not enforced.** `required_pull_request_reviews` is absent from the protection payload (the key is not present, not `null`). This is not an unset flag waiting to be flipped: the repository has one write identity, so `author == merger == approver` at the account layer, and requiring an approving review would deadlock every PR. `required_conversation_resolution` is also `{enabled: false}`. No PR body, workflow comment, label or AI self-review may be read as a review gate this repository does not have; §6.1 remains a process requirement only.
- **The deliberately-failing-head experiment — passed, `2026-11-25`, and the result is dated for a reason.** Pull request #1038 added one always-failing `#[test]` at head `b5cf4f25`, `cargo fmt --all -- --check` still exited 0, and the required `rust-workspace-test` failed with check run `138943464904`. The merge was attempted through the API rather than read off a page: `PUT /repos/oahcom/AiMemoryBrainArchitecture/pulls/1038/merge` returned `405 Required status check "rust-workspace-test" is failing`. Immediately before that attempt the same payload reported `mergeable: true` with `mergeable_state: blocked` — the boolean is a cache that does not include check outcomes, so a merge gated on it would have concluded this head was mergeable. The pull request was closed unmerged and the branch kept so the run stays reachable. What this proves is the normal path on this date with this payload; it does NOT prove that a bypass route, a renamed job or a later payload behaves the same, and it MUST be re-run after any material change to the protection configuration or to the workflows that produce these contexts.
````

## Round 2

Round 2 of the same work item (`AID-2026-452`). I applied your round-1 output verbatim and ran the suite. The detector is behaviourally correct in every case I exercised; four of your new tests are wrong, and the detector prints one diagnostic twice. Produce the corrected complete files.

# Exact local result of your round-1 files

`python scripts/ci/test_check_required_context_drift.py` from the repository root:

````text
﻿python : .............F....FF...F....
所在位置 行:1 字符: 51
+ ... NG='utf-8'; python scripts\ci\test_check_required_context_drift.py 2> ...
+                 ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (.............F....FF...F....:String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
======================================================================
FAIL: test_new_candidate_violation_produces_exactly_one_new_line (__main__.RequiredContextDriftTests.test_new_candidate
_violation_produces_exactly_one_new_line)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-452\scripts\ci\test_check_required_context_drift.py", line 446, in test_new_candidate_violation_prod
uces_exactly_one_new_line
    self.assertEqual(code, 1)
AssertionError: 0 != 1

======================================================================
FAIL: test_ratchet_http_401_returns_incomplete (__main__.RequiredContextDriftTests.test_ratchet_http_401_returns_incomp
lete)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-452\scripts\ci\test_check_required_context_drift.py", line 568, in test_ratchet_http_401_returns_inc
omplete
    self.assertIn("branch-summary", output)
AssertionError: 'branch-summary' not found in 'mode=ratchet\nincomplete: Branch-summary fallback required_status_checks
 is missing, null, or not an object\nREQUIRED CONTEXT DRIFT: INCOMPLETE\n'

======================================================================
FAIL: test_ratchet_http_403_returns_incomplete (__main__.RequiredContextDriftTests.test_ratchet_http_403_returns_incomp
lete)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-452\scripts\ci\test_check_required_context_drift.py", line 598, in test_ratchet_http_403_returns_inc
omplete
    self.assertIn("API rate limit exceeded", output)
AssertionError: 'API rate limit exceeded' not found in 'mode=ratchet\nincomplete: Branch-summary fallback required_stat
us_checks is missing, null, or not an object\nREQUIRED CONTEXT DRIFT: INCOMPLETE\n'

======================================================================
FAIL: test_repaired_base_violation_passes (__main__.RequiredContextDriftTests.test_repaired_base_violation_passes)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "D:\code\wt-452\scripts\ci\test_check_required_context_drift.py", line 434, in test_repaired_base_violation_pass
es
    self.assertEqual(result["baseline_violations"], [])
AssertionError: Lists differ: ['missing_from_snapshot: Context B'] != []

First list contains 1 additional elements.
First extra element 0:
'missing_from_snapshot: Context B'

- ['missing_from_snapshot: Context B']
+ []

----------------------------------------------------------------------
Ran 28 tests in 0.072s

FAILED (failures=4)
````

# What is wrong, precisely

1. `test_ratchet_http_401_returns_incomplete` and `test_ratchet_http_403_returns_incomplete`: your `api_get` raises only for the protection path and returns a nested payload with `required_status_checks: None` for the branch-summary path. The implementation then legitimately reports `Branch-summary fallback required_status_checks is missing, null, or not an object` - capital `B`, and no mention of the original HTTP status, because the fallback path was reached and failed on shape rather than on transport. Either make both API paths raise (which is what the two absolute-mode tests already do and what produces the "Protection endpoint and branch-summary fallback both failed: ..." message), or assert what the implementation actually prints. Do not weaken the test into a bare `assertEqual(code, 2)`; each of the two tests must still prove that a ratchet run with a 401 and with a 403 ends in INCOMPLETE and never in PASS or VIOLATION.
2. `test_repaired_base_violation_passes`: the fixture is right and the assertion is wrong. With the platform at `["Context A", "Context B"]`, a base snapshot of `["Context A"]` and a candidate snapshot of `["Context A", "Context B"]`, the base genuinely carries `missing_from_snapshot: Context B`, so `baseline_violations` must be that one-element list and the run must still pass because `NEW` is empty. Assert exactly that, including that `BASELINE missing_from_snapshot: Context B` appears in the printed output.
3. `test_new_candidate_violation_produces_exactly_one_new_line`: the fixture is identical to `test_same_violation_on_both_sides_passes`, so it cannot produce a new violation and returns 0. Give it a clean base (platform `["Context A", "Context B"]`, base snapshot and declaration `["Context A", "Context B"]`) and a candidate that drops `Context B` from the snapshot and declaration, so the only new violation is `missing_from_snapshot: Context B`; keep the assertions that exactly one line starts with `NEW `, that the `::error::NEW ...` annotation is present, and that the status is VIOLATION.
4. The detector extends `result["diagnostics"]` with `candidate_diagnostics` twice in ratchet mode (once before the `if diff_base is None:` branch and once inside the `else`), so every `declared_only=` notice is printed twice. Remove the duplicate.

Nothing else in the detector may change: the fail-closed rules, the single platform observation, the `mode=` line, the `NEW`/`BASELINE` printing, the duplicate-declaration rule, the exit-code contract and the twelve original tests all stay exactly as they are. All 28 tests must pass, offline, on Windows and on Linux, with no network and no repository.

# Output contract

Exactly two sections, in this order, each introduced by its own line, each body wrapped in a four-backtick fence, nothing else:

1. `===FILE=== detector` - the complete corrected `scripts/ci/check_required_context_drift.py`.
2. `===FILE=== tests` - the complete corrected `scripts/ci/test_check_required_context_drift.py`.

# Current scripts/ci/check_required_context_drift.py (as applied, round 1)

````python
#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records.

Absolute mode compares the candidate tree directly with one platform
observation.

Ratchet mode, selected by --diff-base <ref>, evaluates the base and candidate
trees against exactly one shared platform observation. Its blocking drift set
is NEW = V(candidate) - V(base). Existing base violations are informational.

Candidate-local duplicate declarations remain blocking violations in both
modes and are excluded from the ratchet difference.

Ratchet mode requires the base snapshot and declaration files to exist and be
readable at the specified Git ref. A missing base-side file, unresolved ref,
or malformed base-side file produces INCOMPLETE (exit 2); it is never treated
as an empty baseline and never falls back to absolute comparison.

--diff-base cannot be combined with --offline. Ratchet evaluation requires
the live platform observation and therefore produces INCOMPLETE (exit 2) when
both options are supplied.

Base files are read through git show, not through GitHub or another network
service. The read_ref_file hook allows this operation to be replaced in tests.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
) -> tuple[list[str], str]:
    """Read one platform observation, with the established fallback."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _parse_snapshot_text(text: str) -> list[str]:
    """Parse and validate a snapshot JSON document."""
    try:
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read: {exc}"
        ) from exc

    return _parse_snapshot_text(text)


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _parse_declaration_text(doc_text: str) -> list[str]:
    """Parse and validate a declared context block."""
    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    return _parse_declaration_text(doc_text)


def _read_ref_file(root: Path, ref: str, path: str) -> str:
    """Read a UTF-8 repository file at a Git ref using git show."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{path}"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeError) as exc:
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or (
            f"git show exited {completed.returncode}"
        )
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {detail}"
        )

    return completed.stdout


def _repository_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path for git show."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise IncompleteError(
            f"Ratchet file path is outside repository root: {path}"
        ) from exc

    return relative.as_posix()


def _read_base_tree(
    root: Path,
    ref: str,
    snapshot_path: Path,
    declaration_path: Path,
    read_ref_file: Callable[[str, str], str],
) -> tuple[list[str], list[str]]:
    """Read and validate both required base-side files."""
    snapshot_name = _repository_path(snapshot_path, root)
    declaration_name = _repository_path(declaration_path, root)

    try:
        snapshot_text = read_ref_file(ref, snapshot_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        declaration_text = read_ref_file(ref, declaration_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        snapshot = _parse_snapshot_text(snapshot_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is invalid at ref {ref!r}: {exc}"
        ) from exc

    try:
        declared = _parse_declaration_text(declaration_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is invalid at ref {ref!r}: {exc}"
        ) from exc

    return snapshot, declared


def _duplicate_violations(declared: list[str]) -> list[str]:
    """Return candidate-local duplicate declaration violations."""
    duplicates = sorted(
        context
        for context in set(declared)
        if declared.count(context) > 1
    )
    return [
        f"duplicate_in_declaration: {context}"
        for context in duplicates
    ]


def _drift_violations(
    snapshot: list[str],
    declared: list[str],
    required: list[str],
) -> tuple[list[str], list[str]]:
    """Calculate tree-dependent drift violations and declaration notices."""
    snapshot_set = set(snapshot)
    declared_set = set(declared)
    required_set = set(required)

    violations = []

    for context in sorted(snapshot_set - declared_set):
        violations.append(f"missing_from_declaration: {context}")

    for context in sorted(required_set - snapshot_set):
        violations.append(f"missing_from_snapshot: {context}")

    for context in sorted(snapshot_set - required_set):
        violations.append(f"extra_in_snapshot: {context}")

    diagnostics = [
        f"declared_only={context}"
        for context in sorted(declared_set - snapshot_set)
    ]

    return violations, diagnostics


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
    diff_base=None,
    read_ref_file=None,
) -> dict:
    """Evaluate absolute drift or the NEW = V(candidate) - V(base) ratchet."""
    root = Path(root).resolve()
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    else:
        snapshot_path = snapshot_path.resolve()

    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path
    else:
        declaration_path = declaration_path.resolve()

    mode = "ratchet" if diff_base is not None else "absolute"

    result = {
        "status": "PASS",
        "mode": mode,
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
        "baseline_violations": [],
        "new_violations": [],
    }

    if diff_base is not None and offline:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            "incomplete: --diff-base cannot be combined with --offline; "
            "ratchet evaluation requires a platform observation"
        )
        return result

    try:
        candidate_snapshot = _load_snapshot(snapshot_path)
        candidate_declared = _load_declaration(declaration_path)

        candidate_duplicates = _duplicate_violations(candidate_declared)

        if diff_base is not None:
            reader = read_ref_file or (
                lambda ref, path: _read_ref_file(root, ref, path)
            )

            base_snapshot, base_declared = _read_base_tree(
                root,
                diff_base,
                snapshot_path,
                declaration_path,
                reader,
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
        else:
            required = []

        candidate_drift, candidate_diagnostics = _drift_violations(
            candidate_snapshot,
            candidate_declared,
            required,
        )
        result["diagnostics"].extend(candidate_diagnostics)

        if diff_base is None:
            result["violations"] = (
                candidate_duplicates + candidate_drift
            )
        else:
            base_drift, base_diagnostics = _drift_violations(
                base_snapshot,
                base_declared,
                required,
            )

            result["diagnostics"].extend(candidate_diagnostics)

            base_set = set(base_drift)
            candidate_set = set(candidate_drift)

            result["baseline_violations"] = sorted(base_set)
            result["new_violations"] = sorted(candidate_set - base_set)

            result["violations"] = (
                candidate_duplicates
                + result["new_violations"]
            )

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print mode, source, diagnostics, violations, and final status."""
    stream = stream or sys.stderr

    print(
        f"mode={result.get('mode', 'absolute')}",
        file=stream,
    )

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    if result.get("mode") == "ratchet":
        for violation in result["baseline_violations"]:
            print(f"BASELINE {violation}", file=stream)

        for violation in result["new_violations"]:
            print(f"NEW {violation}", file=stream)
            print(f"::error::NEW {violation}", file=stream)

        for violation in result["violations"]:
            if violation.startswith("duplicate_in_declaration: "):
                print(violation, file=stream)
                print(f"::error::{violation}", file=stream)
    else:
        for violation in result["violations"]:
            print(violation, file=stream)
            print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    parser.add_argument(
        "--diff-base",
        metavar="REF",
        help=(
            "Fail only on drift violations newly introduced relative to "
            "the specified Git ref. Requires a live platform observation."
        ),
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
        diff_base=args.diff_base,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
````

# Current scripts/ci/test_check_required_context_drift.py (as applied, round 1)

````python
#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")

    def write_snapshot(self, contexts, path=None):
        path = path or self.snapshot_path
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def snapshot_text(self, contexts):
        return json.dumps({
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        })

    def declaration_text(self, contexts):
        return (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )

    def write_declaration(self, contexts, path=None):
        path = path or self.declaration_path
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            self.declaration_text(contexts),
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    def run_evaluation(
        self,
        api_get=None,
        offline=False,
        diff_base=None,
        read_ref_file=None,
    ):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
            diff_base=diff_base,
            read_ref_file=read_ref_file,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue(), result

    def base_reader(self, snapshot, declaration):
        files = {
            "snapshot.json": self.snapshot_text(snapshot),
            "governance.md": self.declaration_text(declaration),
        }
        calls = []

        def read_ref_file(ref, path):
            calls.append((ref, path))
            if path not in files:
                raise FileNotFoundError(path)
            return files[path]

        return read_ref_file, calls

    def ratchet(
        self,
        base_snapshot,
        base_declaration,
        candidate_snapshot,
        candidate_declaration,
        required,
        api_get=None,
    ):
        self.write_snapshot(candidate_snapshot)
        self.write_declaration(candidate_declaration)
        reader, read_calls = self.base_reader(
            base_snapshot,
            base_declaration,
        )
        api_calls = []

        if api_get is None:
            def api_get(path):
                api_calls.append(path)
                return self.protection_payload(required)
        else:
            original_api_get = api_get

            def counted_api_get(path):
                api_calls.append(path)
                return original_api_get(path)

            api_get = counted_api_get

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(
            len(read_calls),
            2,
            "Both base files must be read exactly once",
        )
        self.assertEqual(
            len(api_calls),
            1,
            "The platform protection observation must be fetched exactly once",
        )

        return code, output, result

    # Original twelve regression cases.

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.protection_payload(["Context A"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("API rate limit exceeded", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, _ = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    # Ratchet regression cases.

    def test_same_violation_on_both_sides_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["status"], "PASS")

    def test_repaired_base_violation_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["baseline_violations"], [])
        self.assertEqual(result["status"], "PASS")

    def test_new_candidate_violation_produces_exactly_one_new_line(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        new_lines = [
            line for line in output.splitlines()
            if line.startswith("NEW ")
        ]
        self.assertEqual(
            new_lines,
            ["NEW missing_from_snapshot: Context B"],
        )
        self.assertIn(
            "::error::NEW missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(result["status"], "VIOLATION")

    def test_different_base_and_candidate_violations(self):
        code, output, result = self.ratchet(
            ["Context A", "Old"],
            ["Context A", "Old"],
            ["Context A", "New"],
            ["Context A", "New"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn("BASELINE extra_in_snapshot: Old", output)
        self.assertIn("NEW extra_in_snapshot: New", output)
        self.assertNotIn("NEW extra_in_snapshot: Old", output)
        self.assertNotIn("BASELINE extra_in_snapshot: New", output)
        self.assertEqual(
            result["new_violations"],
            ["extra_in_snapshot: New"],
        )

    def test_unresolved_base_ref_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def missing_ref(ref, path):
            raise FileNotFoundError(
                f"unknown ref or path: {ref}:{path}"
            )

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="does-not-exist",
            read_ref_file=missing_ref,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_snapshot_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "snapshot.json":
                raise FileNotFoundError(path)
            return self.declaration_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_declaration_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "governance.md":
                raise FileNotFoundError(path)
            return self.snapshot_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base declaration is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_ratchet_http_401_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError("HTTP 401 Unauthorized", status=401)
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("branch-summary", output)
        self.assertIn("INCOMPLETE", output)

    def test_ratchet_http_403_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError(
                    "HTTP 403 API rate limit exceeded",
                    status=403,
                )
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("API rate limit exceeded", output)
        self.assertIn("INCOMPLETE", output)

    def test_ratchet_non_json_response_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "not-json",
                0,
            )

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)

    def test_absolute_mode_is_reported(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=absolute", output)
        self.assertLess(
            output.index("mode=absolute"),
            output.index("source=protection"),
        )

    def test_ratchet_mode_is_reported(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertLess(
            output.index("mode=ratchet"),
            output.index("source=protection"),
        )

    def test_ratchet_offline_combination_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            offline=True,
            diff_base="origin/main",
            read_ref_file=lambda ref, path: "",
        )

        self.assertEqual(code, 2)
        self.assertIn("--diff-base cannot be combined with --offline", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["mode"], "ratchet")

    def test_candidate_duplicate_remains_violation_in_ratchet(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )
        self.assertNotIn(
            "NEW duplicate_in_declaration: Context A",
            output,
        )
        self.assertEqual(
            result["new_violations"],
            [],
        )

    def test_absolute_mode_duplicate_remains_violation(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )

    def test_ratchet_base_files_are_read_once_and_api_once(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)


if __name__ == "__main__":
    unittest.main()
````

## Round 3

Round 3 of the same work item (`AID-2026-452`). Round 2 fixed all four failing tests: 28 tests, OK. One real regression remains, and it is in the detector, not in a test.

# The regression

`--offline` is documented as snapshot-to-declaration validation with no platform comparison and no network call. Your refactor kept the platform comparison in the offline path by passing `required = []` into `_drift_violations`, so every snapshot context is reported as `extra_in_snapshot` and the run exits 1 on a healthy tree.

Executed in the real repository with your round-2 detector (`python scripts/ci/check_required_context_drift.py --offline`):

````text
mode=absolute
source=offline
declared_only=Protection fingerprint
extra_in_snapshot: BMCP conformance suite (hard gate)
::error::extra_in_snapshot: BMCP conformance suite (hard gate)
extra_in_snapshot: BMCP protocol index (hard gate)
::error::extra_in_snapshot: BMCP protocol index (hard gate)
extra_in_snapshot: Bilingual docs coverage (ratchet)
::error::extra_in_snapshot: Bilingual docs coverage (ratchet)
extra_in_snapshot: Branch freshness vs base
::error::extra_in_snapshot: Branch freshness vs base
extra_in_snapshot: GOV-DOC-001 structural checks
::error::extra_in_snapshot: GOV-DOC-001 structural checks
extra_in_snapshot: GOV-DOC-002 metadata checks
::error::extra_in_snapshot: GOV-DOC-002 metadata checks
extra_in_snapshot: Repository hygiene (hard gate)
::error::extra_in_snapshot: Repository hygiene (hard gate)
extra_in_snapshot: Required context drift
::error::extra_in_snapshot: Required context drift
extra_in_snapshot: Rust clippy (hard gate)
::error::extra_in_snapshot: Rust clippy (hard gate)
extra_in_snapshot: Rust doctests (hard gate)
::error::extra_in_snapshot: Rust doctests (hard gate)
extra_in_snapshot: Rust format (hard gate)
::error::extra_in_snapshot: Rust format (hard gate)
extra_in_snapshot: Schema non-empty audit (hard gate)
::error::extra_in_snapshot: Schema non-empty audit (hard gate)
extra_in_snapshot: Session Evidence
::error::extra_in_snapshot: Session Evidence
extra_in_snapshot: Session Evidence self-test (base)
::error::extra_in_snapshot: Session Evidence self-test (base)
extra_in_snapshot: Session Evidence self-test (head)
::error::extra_in_snapshot: Session Evidence self-test (head)
extra_in_snapshot: Session identity preflight
::error::extra_in_snapshot: Session identity preflight
extra_in_snapshot: Session identity ratchet
::error::extra_in_snapshot: Session identity ratchet
extra_in_snapshot: Work-item claim uniqueness
::error::extra_in_snapshot: Work-item claim uniqueness
extra_in_snapshot: audit
::error::extra_in_snapshot: audit
extra_in_snapshot: rust-workspace-test
::error::extra_in_snapshot: rust-workspace-test
REQUIRED CONTEXT DRIFT: VIOLATION
exit=1
````

That tree is healthy: the snapshot's twenty contexts are all covered by the twenty-one declared contexts. In the original pre-ratchet implementation, `--offline` printed only `mode=`-equivalent information, `declared_only=Protection fingerprint`, and `REQUIRED CONTEXT DRIFT: PASS`, exit 0.

# Required correction

In offline mode, compute and report only the tree-local checks: `missing_from_declaration` (snapshot contexts not declared), `duplicate_in_declaration`, and the `declared_only=` notices. Do not compute `missing_from_snapshot` or `extra_in_snapshot` at all when `offline` is true, in either mode, and do not let an empty `required` list reach `_drift_violations`. Keep everything else byte-identical: the ratchet semantics, the single platform observation, the `mode=` line, `NEW`/`BASELINE` printing, the duplicate-declaration rule, the exit-code contract and the existing 28 tests.

Add one regression test that would have caught this: an offline run whose snapshot contains a context absent from the declaration-covered set must report only the tree-local findings, must contain no line starting with `missing_from_snapshot:` or `extra_in_snapshot:`, must not call `api_get`, and must be PASS (exit 0) when the snapshot is a subset of the declaration. Make it assert on the printed output, not only on `result["violations"]`.

# Output contract

Exactly two sections, in this order, each introduced by its own line, each body wrapped in a four-backtick fence, nothing else:

1. `===FILE=== detector` - the complete corrected `scripts/ci/check_required_context_drift.py`.
2. `===FILE=== tests` - the complete corrected `scripts/ci/test_check_required_context_drift.py` (29 tests).

# Current scripts/ci/check_required_context_drift.py (as applied, round 2)

````python
#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records.

Absolute mode compares the candidate tree directly with one platform
observation.

Ratchet mode, selected by --diff-base <ref>, evaluates the base and candidate
trees against exactly one shared platform observation. Its blocking drift set
is NEW = V(candidate) - V(base). Existing base violations are informational.

Candidate-local duplicate declarations remain blocking violations in both
modes and are excluded from the ratchet difference.

Ratchet mode requires the base snapshot and declaration files to exist and be
readable at the specified Git ref. A missing base-side file, unresolved ref,
or malformed base-side file produces INCOMPLETE (exit 2); it is never treated
as an empty baseline and never falls back to absolute comparison.

--diff-base cannot be combined with --offline. Ratchet evaluation requires
the live platform observation and therefore produces INCOMPLETE (exit 2) when
both options are supplied.

Base files are read through git show, not through GitHub or another network
service. The read_ref_file hook allows this operation to be replaced in tests.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
) -> tuple[list[str], str]:
    """Read one platform observation, with the established fallback."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _parse_snapshot_text(text: str) -> list[str]:
    """Parse and validate a snapshot JSON document."""
    try:
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read: {exc}"
        ) from exc

    return _parse_snapshot_text(text)


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _parse_declaration_text(doc_text: str) -> list[str]:
    """Parse and validate a declared context block."""
    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    return _parse_declaration_text(doc_text)


def _read_ref_file(root: Path, ref: str, path: str) -> str:
    """Read a UTF-8 repository file at a Git ref using git show."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{path}"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeError) as exc:
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or (
            f"git show exited {completed.returncode}"
        )
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {detail}"
        )

    return completed.stdout


def _repository_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path for git show."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise IncompleteError(
            f"Ratchet file path is outside repository root: {path}"
        ) from exc

    return relative.as_posix()


def _read_base_tree(
    root: Path,
    ref: str,
    snapshot_path: Path,
    declaration_path: Path,
    read_ref_file: Callable[[str, str], str],
) -> tuple[list[str], list[str]]:
    """Read and validate both required base-side files."""
    snapshot_name = _repository_path(snapshot_path, root)
    declaration_name = _repository_path(declaration_path, root)

    try:
        snapshot_text = read_ref_file(ref, snapshot_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        declaration_text = read_ref_file(ref, declaration_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        snapshot = _parse_snapshot_text(snapshot_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is invalid at ref {ref!r}: {exc}"
        ) from exc

    try:
        declared = _parse_declaration_text(declaration_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is invalid at ref {ref!r}: {exc}"
        ) from exc

    return snapshot, declared


def _duplicate_violations(declared: list[str]) -> list[str]:
    """Return candidate-local duplicate declaration violations."""
    duplicates = sorted(
        context
        for context in set(declared)
        if declared.count(context) > 1
    )
    return [
        f"duplicate_in_declaration: {context}"
        for context in duplicates
    ]


def _drift_violations(
    snapshot: list[str],
    declared: list[str],
    required: list[str],
) -> tuple[list[str], list[str]]:
    """Calculate tree-dependent drift violations and declaration notices."""
    snapshot_set = set(snapshot)
    declared_set = set(declared)
    required_set = set(required)

    violations = []

    for context in sorted(snapshot_set - declared_set):
        violations.append(f"missing_from_declaration: {context}")

    for context in sorted(required_set - snapshot_set):
        violations.append(f"missing_from_snapshot: {context}")

    for context in sorted(snapshot_set - required_set):
        violations.append(f"extra_in_snapshot: {context}")

    diagnostics = [
        f"declared_only={context}"
        for context in sorted(declared_set - snapshot_set)
    ]

    return violations, diagnostics


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
    diff_base=None,
    read_ref_file=None,
) -> dict:
    """Evaluate absolute drift or the NEW = V(candidate) - V(base) ratchet."""
    root = Path(root).resolve()
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    else:
        snapshot_path = snapshot_path.resolve()

    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path
    else:
        declaration_path = declaration_path.resolve()

    mode = "ratchet" if diff_base is not None else "absolute"

    result = {
        "status": "PASS",
        "mode": mode,
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
        "baseline_violations": [],
        "new_violations": [],
    }

    if diff_base is not None and offline:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            "incomplete: --diff-base cannot be combined with --offline; "
            "ratchet evaluation requires a platform observation"
        )
        return result

    try:
        candidate_snapshot = _load_snapshot(snapshot_path)
        candidate_declared = _load_declaration(declaration_path)

        candidate_duplicates = _duplicate_violations(candidate_declared)

        if diff_base is not None:
            reader = read_ref_file or (
                lambda ref, path: _read_ref_file(root, ref, path)
            )

            base_snapshot, base_declared = _read_base_tree(
                root,
                diff_base,
                snapshot_path,
                declaration_path,
                reader,
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
        else:
            required = []

        candidate_drift, candidate_diagnostics = _drift_violations(
            candidate_snapshot,
            candidate_declared,
            required,
        )
        result["diagnostics"].extend(candidate_diagnostics)

        if diff_base is None:
            result["violations"] = (
                candidate_duplicates + candidate_drift
            )
        else:
            base_drift, base_diagnostics = _drift_violations(
                base_snapshot,
                base_declared,
                required,
            )

            base_set = set(base_drift)
            candidate_set = set(candidate_drift)

            result["baseline_violations"] = sorted(base_set)
            result["new_violations"] = sorted(candidate_set - base_set)

            result["violations"] = (
                candidate_duplicates
                + result["new_violations"]
            )

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print mode, source, diagnostics, violations, and final status."""
    stream = stream or sys.stderr

    print(
        f"mode={result.get('mode', 'absolute')}",
        file=stream,
    )

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    if result.get("mode") == "ratchet":
        for violation in result["baseline_violations"]:
            print(f"BASELINE {violation}", file=stream)

        for violation in result["new_violations"]:
            print(f"NEW {violation}", file=stream)
            print(f"::error::NEW {violation}", file=stream)

        for violation in result["violations"]:
            if violation.startswith("duplicate_in_declaration: "):
                print(violation, file=stream)
                print(f"::error::{violation}", file=stream)
    else:
        for violation in result["violations"]:
            print(violation, file=stream)
            print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    parser.add_argument(
        "--diff-base",
        metavar="REF",
        help=(
            "Fail only on drift violations newly introduced relative to "
            "the specified Git ref. Requires a live platform observation."
        ),
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
        diff_base=args.diff_base,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
````

# Current scripts/ci/test_check_required_context_drift.py (as applied, round 2)

````python
#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")

    def write_snapshot(self, contexts, path=None):
        path = path or self.snapshot_path
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def snapshot_text(self, contexts):
        return json.dumps({
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        })

    def declaration_text(self, contexts):
        return (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )

    def write_declaration(self, contexts, path=None):
        path = path or self.declaration_path
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            self.declaration_text(contexts),
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    def run_evaluation(
        self,
        api_get=None,
        offline=False,
        diff_base=None,
        read_ref_file=None,
    ):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
            diff_base=diff_base,
            read_ref_file=read_ref_file,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue(), result

    def base_reader(self, snapshot, declaration):
        files = {
            "snapshot.json": self.snapshot_text(snapshot),
            "governance.md": self.declaration_text(declaration),
        }
        calls = []

        def read_ref_file(ref, path):
            calls.append((ref, path))
            if path not in files:
                raise FileNotFoundError(path)
            return files[path]

        return read_ref_file, calls

    def ratchet(
        self,
        base_snapshot,
        base_declaration,
        candidate_snapshot,
        candidate_declaration,
        required,
        api_get=None,
    ):
        self.write_snapshot(candidate_snapshot)
        self.write_declaration(candidate_declaration)
        reader, read_calls = self.base_reader(
            base_snapshot,
            base_declaration,
        )
        api_calls = []

        if api_get is None:
            def api_get(path):
                api_calls.append(path)
                return self.protection_payload(required)
        else:
            original_api_get = api_get

            def counted_api_get(path):
                api_calls.append(path)
                return original_api_get(path)

            api_get = counted_api_get

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(
            len(read_calls),
            2,
            "Both base files must be read exactly once",
        )
        self.assertEqual(
            len(api_calls),
            1,
            "The platform protection observation must be fetched exactly once",
        )

        return code, output, result

    # Original twelve regression cases.

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.protection_payload(["Context A"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, _ = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    # Ratchet regression cases.

    def test_same_violation_on_both_sides_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["status"], "PASS")

    def test_repaired_base_violation_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(
            result["baseline_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["new_violations"], [])
        self.assertEqual(result["status"], "PASS")
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_new_candidate_violation_produces_exactly_one_new_line(self):
        code, output, result = self.ratchet(
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        new_lines = [
            line for line in output.splitlines()
            if line.startswith("NEW ")
        ]
        self.assertEqual(
            new_lines,
            ["NEW missing_from_snapshot: Context B"],
        )
        self.assertIn(
            "::error::NEW missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["baseline_violations"],
            [],
        )
        self.assertEqual(
            result["new_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_different_base_and_candidate_violations(self):
        code, output, result = self.ratchet(
            ["Context A", "Old"],
            ["Context A", "Old"],
            ["Context A", "New"],
            ["Context A", "New"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn("BASELINE extra_in_snapshot: Old", output)
        self.assertIn("NEW extra_in_snapshot: New", output)
        self.assertNotIn("NEW extra_in_snapshot: Old", output)
        self.assertNotIn("BASELINE extra_in_snapshot: New", output)
        self.assertEqual(
            result["new_violations"],
            ["extra_in_snapshot: New"],
        )

    def test_unresolved_base_ref_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def missing_ref(ref, path):
            raise FileNotFoundError(
                f"unknown ref or path: {ref}:{path}"
            )

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="does-not-exist",
            read_ref_file=missing_ref,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_snapshot_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "snapshot.json":
                raise FileNotFoundError(path)
            return self.declaration_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_declaration_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "governance.md":
                raise FileNotFoundError(path)
            return self.snapshot_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base declaration is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_ratchet_http_401_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError("HTTP 401 Unauthorized", status=401)
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_http_403_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError(
                    "HTTP 403 API rate limit exceeded",
                    status=403,
                )
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_non_json_response_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "not-json",
                0,
            )

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)

    def test_absolute_mode_is_reported(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=absolute", output)
        self.assertLess(
            output.index("mode=absolute"),
            output.index("source=protection"),
        )

    def test_ratchet_mode_is_reported(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertLess(
            output.index("mode=ratchet"),
            output.index("source=protection"),
        )

    def test_ratchet_offline_combination_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            offline=True,
            diff_base="origin/main",
            read_ref_file=lambda ref, path: "",
        )

        self.assertEqual(code, 2)
        self.assertIn("--diff-base cannot be combined with --offline", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["mode"], "ratchet")

    def test_candidate_duplicate_remains_violation_in_ratchet(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )
        self.assertNotIn(
            "NEW duplicate_in_declaration: Context A",
            output,
        )
        self.assertEqual(
            result["new_violations"],
            [],
        )

    def test_absolute_mode_duplicate_remains_violation(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )

    def test_ratchet_base_files_are_read_once_and_api_once(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)


if __name__ == "__main__":
    unittest.main()
````
