#!/usr/bin/env python3
"""Hold every platform-required check context to merge-queue & AST wiring.

Four conditions, each silent when broken:

1. WIRING. Every context actually required by branch protection must be
   produced by at least one workflow subscribing to
   `merge_group: types: [checks_requested]`.

   The governance declaration may contain additional produced contexts that are
   not platform-required. Those extra contexts are not merge gates and do not
   need merge_group subscriptions.

2. AST ANTI-BYPASS & RELEASE/* COVERAGE (Layer-12 Meta-Gate, #3328).
   Workflow YAML is parsed via `yaml.safe_load` AST (with duplicate-key and
   line-number tracking), rejecting silent bypasses on required-context
   producers:
   - `paths:` / `paths-ignore:` on `pull_request` (or `merge_group`) that can
     silently skip a required context;
   - constant-false `if:` conditions (`if: false`, `if: ${{ false }}`, `if: 0`,
     `if: 0 == 1`, etc.) on a job producing a required context;
   - duplicate job IDs or duplicate job display names in `jobs:`;
   - `pull_request.branches` / `branches-ignore` filters that exclude
     `release/*` branches.

3. CONCURRENCY ISOLATION. document-management.yml is read-only and re-fetches
   the current target base, so it does not serialize across pull requests; it
   isolates by workflow, event type and pull-request number instead, with
   `github.ref_name` as the non-PR fallback (AID-2026-013, `0962fbdc5`).
   `cancel-in-progress: false` is required, `queue` must stay undeclared, and a
   target-branch selector (`pull_request.base.ref`, `merge_group.base_ref`,
   `github.ref` as a group key) must not come back.

4. COUNT. A workflow comment stating "<N> required contexts live in this file"
   must state the number of declared contexts that workflow actually produces.

Exit codes:
    0  PASS
    1  VIOLATION   a condition above is false
    2  INCOMPLETE  the declaration, the platform set, or a workflow is unreadable
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import fnmatch
import re
import sys
from pathlib import Path
from typing import Any

import yaml

from check_declared_check_contexts import (
    DOC_PATH,
    WORKFLOWS,
    declared_contexts,
    fetch_protected_contexts,
    strip_yaml_comments,
    workflow_files,
)

ISOLATED_WORKFLOW = "document-management.yml"
SAMPLE_RELEASE_BRANCH = "release/2026-12-12"

JOB_ID_RE = re.compile(r"^  ([A-Za-z_][\w-]*):\s*$")
JOB_NAME_RE = re.compile(r"^    name:\s*(.+?)\s*$")
MERGE_GROUP_RE = re.compile(r"^\s+merge_group\s*:")
COUNT_CLAIM_RE = re.compile(r"^#\s*([A-Za-z]+|\d+)\s+required contexts?\b")

NUMBERS = {
    word: value
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen".split()
    )
}

_CONST_FALSE_EXPRS = frozenset({
    "false",
    "0",
    "''",
    '""',
    "null",
    "!true",
    "0 == 1",
    "1 == 0",
    "false == true",
    "true == false",
})


@dataclass
class JobAST:
    """Parsed metadata for a single job under `jobs:`."""

    job_id: str
    line: int
    display_name: str | None = None
    name_line: int | None = None
    if_expr: Any = None
    if_line: int | None = None


@dataclass
class WorkflowAST:
    """Structured AST summary of a GitHub Actions workflow YAML file."""

    doc: dict[str, Any] = field(default_factory=dict)
    parse_error: str | None = None
    duplicate_job_ids: list[tuple[str, int]] = field(default_factory=list)
    duplicate_job_names: list[tuple[str, int]] = field(default_factory=list)
    jobs: dict[str, JobAST] = field(default_factory=dict)
    merge_group: tuple[int, bool] | None = None
    pr_paths_line: int | None = None
    mg_paths_line: int | None = None
    pr_excludes_release_line: int | None = None


class _LineTrackingLoader(yaml.SafeLoader):
    """YAML SafeLoader that tracks 1-based line numbers and duplicate keys."""

    def __init__(self, stream: Any) -> None:
        super().__init__(stream)
        self.key_lines: dict[tuple[int, Any], int] = {}
        self.duplicate_keys: dict[int, list[tuple[Any, int]]] = {}


def _construct_tracked_mapping(
    loader: _LineTrackingLoader,
    node: yaml.nodes.MappingNode,
    deep: bool = False,
) -> dict[Any, Any]:
    loader.flatten_mapping(node)
    mapping: dict[Any, Any] = {}
    mapping_id = id(mapping)
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        line = key_node.start_mark.line + 1
        if key in mapping:
            loader.duplicate_keys.setdefault(mapping_id, []).append((key, line))
        else:
            loader.key_lines[(mapping_id, key)] = line
        value = loader.construct_object(value_node, deep=deep)
        mapping[key] = value
    return mapping


_LineTrackingLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_tracked_mapping,
)


def is_constant_false_if(expr: Any) -> bool:
    """Return True if a GitHub Actions `if:` expression is statically false."""
    if expr is None:
        return False
    if isinstance(expr, bool):
        return expr is False
    if isinstance(expr, (int, float)):
        return expr == 0
    if not isinstance(expr, str):
        return False
    normalized = expr.strip()
    if normalized.startswith("${{") and normalized.endswith("}}"):
        normalized = normalized[3:-2].strip()
    lowered = re.sub(r"\s+", " ", normalized).lower()
    if not lowered or lowered in _CONST_FALSE_EXPRS:
        return True
    if lowered.startswith("false &&") or lowered.endswith("&& false"):
        return True
    return False


def release_branches_covered(
    branches: Any,
    branches_ignore: Any,
    sample_branch: str = SAMPLE_RELEASE_BRANCH,
) -> bool:
    """Return True when trigger branch filters allow `release/*` branches."""
    if isinstance(branches_ignore, str):
        branches_ignore = [branches_ignore]
    if isinstance(branches_ignore, list):
        for pattern in branches_ignore:
            if isinstance(pattern, str) and fnmatch.fnmatchcase(sample_branch, pattern):
                return False

    if branches is None:
        return True
    if isinstance(branches, str):
        branches = [branches]
    if not isinstance(branches, list) or not branches:
        return True

    matched = False
    for pattern in branches:
        if not isinstance(pattern, str):
            continue
        if pattern.startswith("!"):
            if fnmatch.fnmatchcase(sample_branch, pattern[1:]):
                matched = False
        elif pattern in {"*", "**", "release/*", "release/**"}:
            matched = True
        elif fnmatch.fnmatchcase(sample_branch, pattern):
            matched = True
    return matched


def _extract_on_block(doc: dict[str, Any]) -> Any:
    if "on" in doc:
        return doc["on"]
    if True in doc:
        return doc[True]
    return None


def _parse_merge_group_ast(
    on_block: Any,
    loader: _LineTrackingLoader,
    on_line: int,
) -> tuple[tuple[int, bool] | None, int | None]:
    """Return ((mg_line, checks_requested_ok) | None, mg_paths_line | None)."""
    if isinstance(on_block, str):
        if on_block == "merge_group":
            return (on_line, True), None
        return None, None
    if isinstance(on_block, list):
        if "merge_group" in on_block:
            return (on_line, True), None
        return None, None
    if not isinstance(on_block, dict):
        return None, None
    if "merge_group" not in on_block:
        return None, None

    mg_line = loader.key_lines.get((id(on_block), "merge_group"), on_line)
    mg_cfg = on_block["merge_group"]
    if mg_cfg is None:
        return (mg_line, True), None
    if not isinstance(mg_cfg, dict):
        return (mg_line, False), None

    mg_paths_line: int | None = None
    for path_key in ("paths", "paths-ignore"):
        if path_key in mg_cfg and mg_cfg[path_key]:
            mg_paths_line = loader.key_lines.get((id(mg_cfg), path_key), mg_line)
            break

    if "types" not in mg_cfg or mg_cfg["types"] is None:
        return (mg_line, True), mg_paths_line

    types_val = mg_cfg["types"]
    if isinstance(types_val, str):
        types_list = [types_val]
    elif isinstance(types_val, list):
        types_list = [str(item) for item in types_val]
    else:
        types_list = []
    return (mg_line, "checks_requested" in types_list), mg_paths_line


def parse_workflow_ast(text: str) -> WorkflowAST:
    """Parse a workflow YAML file into a structured AST with line metadata."""
    result = WorkflowAST()
    loader = _LineTrackingLoader(text)
    try:
        loaded = loader.get_single_data()
    except yaml.YAMLError as exc:
        result.parse_error = f"invalid YAML: {exc}"
        return result
    finally:
        loader.dispose()

    if not isinstance(loaded, dict):
        result.parse_error = "workflow root must be a YAML mapping"
        return result

    result.doc = loaded
    doc_id = id(loaded)
    on_line = (
        loader.key_lines.get((doc_id, "on"))
        or loader.key_lines.get((doc_id, True))
        or 1
    )
    on_block = _extract_on_block(loaded)
    result.merge_group, result.mg_paths_line = _parse_merge_group_ast(
        on_block, loader, on_line
    )

    if isinstance(on_block, dict) and "pull_request" in on_block:
        pr_line = loader.key_lines.get((id(on_block), "pull_request"), on_line)
        pr_cfg = on_block["pull_request"]
        if isinstance(pr_cfg, dict):
            for path_key in ("paths", "paths-ignore"):
                if path_key in pr_cfg and pr_cfg[path_key]:
                    result.pr_paths_line = loader.key_lines.get(
                        (id(pr_cfg), path_key), pr_line
                    )
                    break
            if not release_branches_covered(
                pr_cfg.get("branches"), pr_cfg.get("branches-ignore")
            ):
                result.pr_excludes_release_line = (
                    loader.key_lines.get((id(pr_cfg), "branches"))
                    or loader.key_lines.get((id(pr_cfg), "branches-ignore"))
                    or pr_line
                )

    jobs_block = loaded.get("jobs")
    if isinstance(jobs_block, dict):
        jobs_id = id(jobs_block)
        for dup_key, dup_line in loader.duplicate_keys.get(jobs_id, []):
            result.duplicate_job_ids.append((str(dup_key), dup_line))

        seen_display_names: dict[str, int] = {}
        for job_id, job_cfg in jobs_block.items():
            job_id_str = str(job_id)
            job_line = loader.key_lines.get((jobs_id, job_id), 1)
            display_name: str | None = None
            name_line: int | None = None
            if_expr: Any = None
            if_line: int | None = None
            if isinstance(job_cfg, dict):
                raw_name = job_cfg.get("name")
                if isinstance(raw_name, str) and raw_name.strip():
                    display_name = raw_name.strip()
                    name_line = loader.key_lines.get((id(job_cfg), "name"), job_line)
                    if display_name in seen_display_names:
                        result.duplicate_job_names.append((display_name, name_line))
                    else:
                        seen_display_names[display_name] = name_line
                if "if" in job_cfg:
                    if_expr = job_cfg.get("if")
                    if_line = loader.key_lines.get((id(job_cfg), "if"), job_line)
            result.jobs[job_id_str] = JobAST(
                job_id=job_id_str,
                line=job_line,
                display_name=display_name,
                name_line=name_line,
                if_expr=if_expr,
                if_line=if_line,
            )

    return result


def block(lines: list[str], header: str) -> tuple[int, int] | None:
    """Line range (1-based, inclusive header) of a top-level `header:` mapping."""
    for index, line in enumerate(lines):
        if line.rstrip() == header:
            end = index + 1
            while end < len(lines):
                candidate = lines[end]
                if candidate.strip() and not candidate[0].isspace():
                    break
                end += 1
            return index + 1, end
    return None


def job_contexts(text: str) -> dict[str, int]:
    """Job id and display name -> 1-based line number via YAML AST."""
    parsed = parse_workflow_ast(text)
    if parsed.parse_error is None:
        found: dict[str, int] = {}
        for job in parsed.jobs.values():
            found.setdefault(job.job_id, job.line)
            if job.display_name is not None:
                found.setdefault(job.display_name, job.name_line or job.line)
        return found

    found = {}
    stripped = strip_yaml_comments(text).splitlines()
    bounds = block(stripped, "jobs:")
    if bounds is None:
        return found
    start, end = bounds
    current: str | None = None
    for offset in range(start, end):
        line = stripped[offset]
        job_id = JOB_ID_RE.match(line)
        if job_id:
            current = job_id.group(1)
            found.setdefault(current, offset + 1)
            continue
        job_name = JOB_NAME_RE.match(line)
        if job_name and current is not None:
            found.setdefault(job_name.group(1).strip("'\""), offset + 1)
    return found


def merge_group_subscription(text: str) -> tuple[int, bool] | None:
    """(line number, types include checks_requested) for `merge_group:` in `on:`."""
    parsed = parse_workflow_ast(text)
    if parsed.parse_error is None:
        return parsed.merge_group

    stripped = strip_yaml_comments(text).splitlines()
    bounds = block(stripped, "on:")
    if bounds is None:
        return None
    start, end = bounds
    for offset in range(start, end):
        match = MERGE_GROUP_RE.match(stripped[offset])
        if not match:
            continue
        indent = len(stripped[offset]) - len(stripped[offset].lstrip())
        types_ok = True
        for child in range(offset + 1, end):
            line = stripped[child]
            if not line.strip():
                continue
            child_indent = len(line) - len(line.lstrip())
            if child_indent <= indent:
                break
            if line.strip().startswith("types:"):
                value = line.split("types:", 1)[1].strip()
                items = re.findall(r"[A-Za-z_][\w-]*", value)
                if not items:
                    types_indent = child_indent
                    for item_line in stripped[child + 1 : end]:
                        if not item_line.strip():
                            continue
                        item_indent = len(item_line) - len(item_line.lstrip())
                        if item_indent <= types_indent:
                            break
                        items.extend(re.findall(r"[A-Za-z_][\w-]*", item_line))
                types_ok = "checks_requested" in items
                break
        return offset + 1, types_ok
    return None


def concurrency_group_expression(stripped: list[str], start: int, end: int) -> str:
    """The `group:` value only, folded scalar or inline, comments already gone."""
    for offset in range(start, end):
        line = stripped[offset]
        if not re.match(r"^\s+group:", line):
            continue
        value = line.split("group:", 1)[1].strip()
        if value not in {">", ">-", "|", "|-", ""}:
            return value
        indent = len(line) - len(line.lstrip())
        parts = []
        for child in range(offset + 1, end):
            child_line = stripped[child]
            if not child_line.strip():
                continue
            if len(child_line) - len(child_line.lstrip()) <= indent:
                break
            parts.append(child_line.strip())
        return " ".join(parts)
    return ""


def count_claims(text: str) -> list[tuple[int, int]]:
    """(line number, claimed count) for every `<N> required contexts` comment."""
    claims = []
    for index, line in enumerate(text.splitlines()):
        match = COUNT_CLAIM_RE.match(line.strip())
        if not match:
            continue
        token = match.group(1).lower()
        if token.isdigit():
            claims.append((index + 1, int(token)))
        elif token in NUMBERS:
            claims.append((index + 1, NUMBERS[token]))
    return claims


def concurrency_isolation_violations(path: str, text: str) -> list[str]:
    """document-management.yml must isolate per workflow/event/PR (AID-2026-013)."""
    problems = []
    stripped = strip_yaml_comments(text).splitlines()
    bounds = block(stripped, "concurrency:")
    if bounds is None:
        return [f"::error::{path}: has no `concurrency:` block"]
    start, end = bounds
    body = "\n".join(stripped[start - 1 : end])

    if not re.search(r"^\s*cancel-in-progress:\s*false\s*$", body, re.MULTILINE):
        problems.append(
            f"::error::{path}:{start}: concurrency must set `cancel-in-progress: false`"
        )

    if re.search(r"^\s*queue\s*:", body, re.MULTILINE):
        problems.append(
            f"::error::{path}:{start}: concurrency must not declare `queue`; "
            "per-PR/event isolation uses the default single-pending behaviour"
        )

    group = concurrency_group_expression(stripped, start, end)
    for token in (
        "github.workflow",
        "github.event_name",
        "github.event.pull_request.number",
        "github.ref_name",
    ):
        if token not in group:
            problems.append(
                f"::error::{path}:{start}: the concurrency `group` must include "
                f"`{token}`; AID-2026-013 isolates by workflow, event and PR"
            )

    if re.search(r"github\.ref(?![\w])", group):
        problems.append(
            f"::error::{path}:{start}: the concurrency `group` must not key off "
            "the target branch via `github.ref`; AID-2026-013 isolates per PR"
        )
    for token in (
        "github.event.pull_request.base.ref",
        "github.event.merge_group.base_ref",
    ):
        if token in group:
            problems.append(
                f"::error::{path}:{start}: the concurrency `group` must not use "
                f"target-branch selector `{token}`; AID-2026-013 isolates per PR"
            )
    return problems


@dataclass
class ProducerRecord:
    """One workflow job producing a context, with AST safety facts."""

    relative: str
    line: int
    subscription: tuple[int, bool] | None
    job: JobAST | None
    ast: WorkflowAST

    def bypass_reasons(self, context: str, where: str) -> list[str]:
        """Return AST bypass violations preventing this producer from satisfying MG-01."""
        reasons: list[str] = []
        if self.subscription is None:
            reasons.append(
                f"::error::{self.relative}:{self.line}: produces platform-required "
                f"context {context!r} (declared at {where}) but the "
                "`on:` block has no `merge_group` entry; "
                "a merge-group candidate never reports this context"
            )
        elif not self.subscription[1]:
            reasons.append(
                f"::error::{self.relative}:{self.subscription[0]}: produces "
                f"platform-required context {context!r} "
                f"(declared at {where}) but its `merge_group` entry "
                "does not request `checks_requested`; "
                "the queue never schedules it"
            )
        if self.ast.mg_paths_line is not None:
            reasons.append(
                f"::error::{self.relative}:{self.ast.mg_paths_line}: produces "
                f"platform-required context {context!r} but `merge_group` "
                "declares `paths`/`paths-ignore` bypass filter"
            )
        if self.ast.pr_paths_line is not None:
            reasons.append(
                f"::error::{self.relative}:{self.ast.pr_paths_line}: produces "
                f"platform-required context {context!r} but `pull_request` "
                "declares `paths`/`paths-ignore`, which silently skips the gate"
            )
        if self.ast.pr_excludes_release_line is not None:
            reasons.append(
                f"::error::{self.relative}:{self.ast.pr_excludes_release_line}: produces "
                f"platform-required context {context!r} but `pull_request` branch "
                "filters exclude `release/*` branches"
            )
        if self.job is not None and is_constant_false_if(self.job.if_expr):
            if_line = self.job.if_line or self.job.line
            reasons.append(
                f"::error::{self.relative}:{if_line}: job {self.job.job_id!r} "
                f"produces platform-required context {context!r} with a "
                f"constant-false `if:` condition ({self.job.if_expr!r})"
            )
        return reasons


def main(
    root: Path | None = None,
    protection: list[str] | None = None,
    *,
    branches: list[str] | None = None,
) -> int:
    """Verify merge_group wiring & YAML AST safety for platform-required contexts.

    Exit codes:
        0 PASS
        1 VIOLATION
        2 INCOMPLETE
    """
    root = Path(root or ".").resolve()
    doc = root / DOC_PATH

    if not doc.is_file():
        print(
            f"::error::INCOMPLETE: declaring document is absent: {DOC_PATH}",
            file=sys.stderr,
        )
        return 2

    doc_text = doc.read_text(encoding="utf-8")
    declared = declared_contexts(doc_text)

    if declared is None:
        print(
            f"::error::INCOMPLETE: no declared-context block in {DOC_PATH}",
            file=sys.stderr,
        )
        return 2

    if protection is None:
        target_branches = branches or ["main"]
        merged_protection: list[str] = []
        seen_contexts: set[str] = set()
        for branch_name in target_branches:
            try:
                branch_contexts = fetch_protected_contexts(branch=branch_name)
            except TypeError:
                branch_contexts = fetch_protected_contexts()
            except Exception as error:  # noqa: BLE001
                print(
                    "::error::INCOMPLETE: platform required contexts could "
                    f"not be read for branch {branch_name!r}: "
                    f"{type(error).__name__}: {error}",
                    file=sys.stderr,
                )
                return 2
            if (
                not isinstance(branch_contexts, list)
                or not branch_contexts
                or not all(isinstance(c, str) and c for c in branch_contexts)
            ):
                print(
                    "::error::INCOMPLETE: platform required contexts are "
                    "missing, empty, or malformed",
                    file=sys.stderr,
                )
                return 2
            if len(branch_contexts) != len(set(branch_contexts)):
                print(
                    "::error::INCOMPLETE: platform required contexts contain "
                    "duplicates; the authoritative set is ambiguous",
                    file=sys.stderr,
                )
                return 2
            for ctx in branch_contexts:
                if ctx not in seen_contexts:
                    seen_contexts.add(ctx)
                    merged_protection.append(ctx)
        protection = merged_protection

    if (
        not isinstance(protection, list)
        or not protection
        or not all(isinstance(context, str) and context for context in protection)
    ):
        print(
            "::error::INCOMPLETE: platform required contexts are "
            "missing, empty, or malformed",
            file=sys.stderr,
        )
        return 2

    if len(protection) != len(set(protection)):
        print(
            "::error::INCOMPLETE: platform required contexts contain "
            "duplicates; the authoritative set is ambiguous",
            file=sys.stderr,
        )
        return 2

    required = protection
    doc_lines = doc_text.splitlines()

    def doc_line(context: str) -> int:
        return next(
            (i + 1 for i, line in enumerate(doc_lines) if line.strip() == context),
            0,
        )

    workflows = workflow_files(root / WORKFLOWS)
    if not workflows:
        print(
            f"::error::INCOMPLETE: no workflows under {WORKFLOWS}",
            file=sys.stderr,
        )
        return 2

    produced: dict[str, list[ProducerRecord]] = {}
    violations: list[str] = []

    for path in workflows:
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        wf_ast = parse_workflow_ast(text)
        if wf_ast.parse_error is not None:
            print(
                f"::error::INCOMPLETE: {relative}: {wf_ast.parse_error}",
                file=sys.stderr,
            )
            return 2

        for dup_id, dup_line in wf_ast.duplicate_job_ids:
            violations.append(
                f"::error::{relative}:{dup_line}: duplicate job id {dup_id!r} "
                "in `jobs:` mapping"
            )
        for dup_name, dup_line in wf_ast.duplicate_job_names:
            if dup_name in required:
                violations.append(
                    f"::error::{relative}:{dup_line}: duplicate job display name "
                    f"{dup_name!r} for platform-required context"
                )

        subscription = wf_ast.merge_group
        for job in wf_ast.jobs.values():
            produced.setdefault(job.job_id, []).append(
                ProducerRecord(relative, job.line, subscription, job, wf_ast)
            )
            if job.display_name is not None:
                produced.setdefault(job.display_name, []).append(
                    ProducerRecord(
                        relative,
                        job.name_line or job.line,
                        subscription,
                        job,
                        wf_ast,
                    )
                )

        if path.name == ISOLATED_WORKFLOW:
            violations.extend(concurrency_isolation_violations(relative, text))

        declared_here = [
            context
            for context in declared
            if any(source.relative == relative for source in produced.get(context, []))
        ]

        for line, claimed in count_claims(text):
            if claimed != len(declared_here):
                violations.append(
                    f"::error::{relative}:{line}: the comment claims "
                    f"{claimed} required contexts, but this workflow "
                    f"produces {len(declared_here)} of the "
                    f"{len(declared)} declared in {DOC_PATH}"
                )

    for context in required:
        sources = produced.get(context)
        where = f"{DOC_PATH}:{doc_line(context)}"

        if not sources:
            violations.append(
                f"::error::{where}: platform requires context "
                f"{context!r}, but no job under {WORKFLOWS} produces it"
            )
            continue

        valid_source = next(
            (source for source in sources if not source.bypass_reasons(context, where)),
            None,
        )
        if valid_source is not None:
            continue

        violations.extend(sources[0].bypass_reasons(context, where))

    if violations:
        for violation in violations:
            print(violation, file=sys.stderr)

        print(
            "REQUIRED CONTEXT MERGE_GROUP WIRING: "
            f"FAIL ({len(violations)} violation(s))",
            file=sys.stderr,
        )
        return 1

    for context in required:
        where = f"{DOC_PATH}:{doc_line(context)}"
        source = next(
            src for src in produced[context] if not src.bypass_reasons(context, where)
        )
        assert source.subscription is not None
        print(
            f"OK  {context}  {source.relative}:{source.line}  "
            f"merge_group={source.relative}:{source.subscription[0]} "
            "(checks_requested)",
            file=sys.stderr,
        )

    extra = sorted(set(declared) - set(required))
    print(f"PLATFORM REQUIRED CONTEXTS: {len(required)}", file=sys.stderr)
    print(f"DECLARED BUT NOT PLATFORM-REQUIRED: {len(extra)}", file=sys.stderr)

    for context in extra:
        print(
            f"INFO  {context}: declared and produced, "
            "but not currently required by branch protection; "
            "MG-01 merge_group wiring does not apply",
            file=sys.stderr,
        )

    print(
        "REQUIRED CONTEXT MERGE_GROUP WIRING: "
        f"PASS ({len(required)} platform-required contexts)",
        file=sys.stderr,
    )
    return 0


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify merge_group wiring and AST safety for required check contexts."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root directory (defaults to current working directory).",
    )
    parser.add_argument(
        "--branches",
        default="main",
        help="Comma-separated protected branch names to query (e.g. main,release/2026-12-12).",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    parsed_args = _parse_args()
    branch_list = [b.strip() for b in parsed_args.branches.split(",") if b.strip()]
    sys.exit(main(root=parsed_args.root, branches=branch_list or ["main"]))
