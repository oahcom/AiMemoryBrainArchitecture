#!/usr/bin/env python3
"""Hold every platform-required check context to merge-queue wiring (YAML AST).

Conditions enforced via `yaml.safe_load` AST (#3328):

1. WIRING. Every context actually required by branch protection must be
   produced by at least one workflow subscribing to
   `merge_group: types: [checks_requested]` without silent bypasses:
   - no `paths:` or `paths-ignore:` filter on `pull_request` / `merge_group`
     triggers for a required-context producer;
   - no constant-false `if:` condition (e.g. `if: false`, `if: ${{ false }}`)
     on a job producing a required context;
   - no duplicate job keys or duplicate job display names within a workflow.

2. CONCURRENCY ISOLATION. document-management.yml is read-only and re-fetches
   the current target base, so it isolates by workflow, event type and
   pull-request number with `github.ref_name` fallback (AID-2026-013),
   `cancel-in-progress: false`, no `queue`, and no target-branch selector.

3. COUNT. A workflow comment stating "<N> required contexts live in this file"
   must state the number of declared contexts that workflow actually produces.

Exit codes:
    0  PASS
    1  VIOLATION   a condition above is false
    2  INCOMPLETE  the declaration, the platform set, or a workflow is unreadable
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from check_declared_check_contexts import (
    DOC_PATH,
    WORKFLOWS,
    declared_contexts,
    fetch_protected_contexts,
    workflow_files,
)

ISOLATED_WORKFLOW = "document-management.yml"
COUNT_CLAIM_RE = re.compile(r"^#\s*([A-Za-z]+|\d+)\s+required contexts?\b")

NUMBERS = {
    word: value
    for value, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve "
        "thirteen fourteen fifteen sixteen".split()
    )
}

_CONST_FALSE_EXPRS = frozenset({"false", "0", "null", "none", "''", '""', "!true"})
_EXPR_WRAP_RE = re.compile(r"^\$\{\{\s*(.*?)\s*\}\}$", re.DOTALL)
_FALSE_AND_RE = re.compile(r"^false\s*&&", re.IGNORECASE)
_NEGATED_TRUE_RE = re.compile(r"^!\s*(?:\(\s*true\s*\)|true)$", re.IGNORECASE)
_INEQUAL_LITERAL_RE = re.compile(r"""^(\d+|'[^']*'|"[^"]*")\s*==\s*(\d+|'[^']*'|"[^"]*")$""")
_CONST_FALSE_NEQ_RE = re.compile(
    r"""^(\d+|'[^']*'|"[^"]*"|true|false|null)\s*!=\s*(\d+|'[^']*'|"[^"]*"|true|false|null)$""",
    re.IGNORECASE,
)


@dataclass
class WorkflowAST:
    """Parsed YAML AST plus line numbers and duplicate-key diagnostics."""

    data: dict[str, Any]
    job_lines: dict[str, int] = field(default_factory=dict)
    duplicate_job_keys: list[tuple[str, int]] = field(default_factory=list)
    duplicate_job_names: list[tuple[str, int]] = field(default_factory=list)
    merge_group_line: int | None = None
    concurrency_line: int | None = None
    on_line: int | None = None


def _load_yaml_with_diagnostics(text: str) -> tuple[dict[str, Any], list[tuple[str, int]], dict[str, int]]:
    """Parse YAML via SafeLoader while recording line numbers and duplicate job keys."""
    dup_job_keys: list[tuple[str, int]] = []
    key_lines: dict[str, int] = {}

    class _TrackingSafeLoader(yaml.SafeLoader):
        pass

    def _construct_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        seen_keys: dict[Any, int] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            line = key_node.start_mark.line + 1
            if key in seen_keys:
                dup_job_keys.append((str(key), line))
            else:
                seen_keys[key] = line
            value = loader.construct_object(value_node, deep=deep)
            mapping[key] = value
            if isinstance(key, str) and key not in key_lines:
                key_lines[key] = line
            elif key is True and "on" not in key_lines:
                key_lines["on"] = line
        return mapping

    _TrackingSafeLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
        _construct_mapping,
    )

    loaded = yaml.load(text, Loader=_TrackingSafeLoader)  # noqa: S506 - SafeLoader subclass
    if loaded is None:
        return {}, dup_job_keys, key_lines
    if not isinstance(loaded, dict):
        raise yaml.YAMLError("workflow root must be a YAML mapping")
    return loaded, dup_job_keys, key_lines


def _extract_on_block(data: dict[str, Any]) -> Any:
    """Handle PyYAML 1.1 parsing `on:` as boolean True."""
    if "on" in data:
        return data["on"]
    if True in data:
        return data[True]
    return None


def _find_key_line(text: str, key: str, indent: int | None = None) -> int:
    """Locate 1-based line number of a YAML mapping key for error reporting."""
    pattern = (
        re.compile(rf"^[ ]{{{indent}}}{re.escape(key)}\s*:")
        if indent is not None
        else re.compile(rf"^\s*{re.escape(key)}\s*:")
    )
    for index, line in enumerate(text.splitlines(), 1):
        if pattern.match(line):
            return index
    return 1


def parse_workflow_ast(text: str) -> WorkflowAST:
    """Parse workflow text using yaml.safe_load semantics with AST diagnostics."""
    # Also run yaml.safe_load directly to guarantee pure SafeLoader compliance.
    raw = yaml.safe_load(text)
    if raw is not None and not isinstance(raw, dict):
        raise yaml.YAMLError("workflow root must be a YAML mapping")
    data, all_dups, key_lines = _load_yaml_with_diagnostics(text)
    jobs = data.get("jobs")
    job_lines: dict[str, int] = {}
    dup_job_names: list[tuple[str, int]] = []
    seen_display_names: dict[str, str] = {}

    if isinstance(jobs, dict):
        for job_id, job_cfg in jobs.items():
            jid = str(job_id)
            line = _find_key_line(text, jid, indent=2)
            job_lines[jid] = line
            if isinstance(job_cfg, dict) and isinstance(job_cfg.get("name"), str):
                display_name = job_cfg["name"].strip()
                if display_name:
                    if display_name in seen_display_names:
                        dup_job_names.append((display_name, line))
                    else:
                        seen_display_names[display_name] = jid
                    job_lines.setdefault(display_name, line)

    # Filter duplicate keys to those under jobs: (check against known job ids or top-level).
    job_key_dups = [
        (key, line)
        for key, line in all_dups
        if isinstance(jobs, dict) and key in jobs
    ]

    return WorkflowAST(
        data=data,
        job_lines=job_lines,
        duplicate_job_keys=job_key_dups,
        duplicate_job_names=dup_job_names,
        merge_group_line=_find_key_line(text, "merge_group") if "merge_group" in text else None,
        concurrency_line=key_lines.get("concurrency"),
        on_line=key_lines.get("on"),
    )


def is_constant_false_if(condition: Any) -> bool:
    """Return True if a GitHub Actions job `if:` expression is provably constant-false."""
    if condition is None:
        return False
    if isinstance(condition, bool):
        return condition is False
    if isinstance(condition, (int, float)):
        return condition == 0
    if not isinstance(condition, str):
        return False
    expr = condition.strip()
    match = _EXPR_WRAP_RE.match(expr)
    if match:
        expr = match.group(1).strip()
    lowered = expr.casefold()
    if lowered in _CONST_FALSE_EXPRS:
        return True
    if _NEGATED_TRUE_RE.match(lowered):
        return True
    if _FALSE_AND_RE.match(lowered):
        return True
    eq_match = _INEQUAL_LITERAL_RE.match(lowered)
    if eq_match and eq_match.group(1).strip("'\"") != eq_match.group(2).strip("'\""):
        return True
    neq_match = _CONST_FALSE_NEQ_RE.match(lowered)
    if neq_match and neq_match.group(1).strip("'\"") == neq_match.group(2).strip("'\""):
        return True
    return False


def job_contexts(text: str) -> dict[str, int]:
    """Job id and display name -> 1-based line number, parsed from YAML AST."""
    ast_doc = parse_workflow_ast(text)
    return dict(ast_doc.job_lines)


def merge_group_subscription(text: str) -> tuple[int, bool] | None:
    """(line number, types include checks_requested) for `merge_group` in `on:`."""
    ast_doc = parse_workflow_ast(text)
    on_block = _extract_on_block(ast_doc.data)
    if on_block is None:
        return None
    line = ast_doc.merge_group_line or ast_doc.on_line or 1
    if isinstance(on_block, str):
        return (line, True) if on_block.strip() == "merge_group" else None
    if isinstance(on_block, list):
        events = [str(item).strip() for item in on_block]
        return (line, True) if "merge_group" in events else None
    if isinstance(on_block, dict):
        if "merge_group" not in on_block:
            return None
        mg_cfg = on_block["merge_group"]
        if mg_cfg is None:
            return line, True
        if isinstance(mg_cfg, dict):
            types = mg_cfg.get("types")
            if types is None:
                return line, True
            if isinstance(types, str):
                return line, types.strip() == "checks_requested"
            if isinstance(types, list):
                return line, "checks_requested" in [str(t).strip() for t in types]
            return line, False
        return line, False
    return None


def trigger_path_bypasses(ast_doc: WorkflowAST) -> list[str]:
    """Return trigger names in `on:` that declare `paths` or `paths-ignore`."""
    on_block = _extract_on_block(ast_doc.data)
    if not isinstance(on_block, dict):
        return []
    bypasses: list[str] = []
    for event_name in ("pull_request", "pull_request_target", "merge_group"):
        cfg = on_block.get(event_name)
        if isinstance(cfg, dict) and ("paths" in cfg or "paths-ignore" in cfg):
            bypasses.append(event_name)
    return bypasses


def job_if_conditions(ast_doc: WorkflowAST) -> dict[str, Any]:
    """Map both job id and display name to the job's `if:` expression."""
    conditions: dict[str, Any] = {}
    jobs = ast_doc.data.get("jobs")
    if not isinstance(jobs, dict):
        return conditions
    for job_id, job_cfg in jobs.items():
        if not isinstance(job_cfg, dict):
            continue
        cond = job_cfg.get("if")
        jid = str(job_id)
        conditions[jid] = cond
        if isinstance(job_cfg.get("name"), str) and job_cfg["name"].strip():
            conditions[job_cfg["name"].strip()] = cond
    return conditions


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
    problems: list[str] = []
    ast_doc = parse_workflow_ast(text)
    concurrency = ast_doc.data.get("concurrency")
    start = ast_doc.concurrency_line or 1
    if not isinstance(concurrency, dict):
        return [f"::error::{path}: has no `concurrency:` block"]

    if concurrency.get("cancel-in-progress") is not False:
        problems.append(
            f"::error::{path}:{start}: concurrency must set `cancel-in-progress: false`"
        )

    if "queue" in concurrency:
        problems.append(
            f"::error::{path}:{start}: concurrency must not declare `queue`; "
            "per-PR/event isolation uses the default single-pending behaviour"
        )

    group = str(concurrency.get("group") or "")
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


def main(
    root: Path | None = None,
    protection: list[str] | None = None,
) -> int:
    """Verify merge_group wiring and AST safety for platform-required contexts."""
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
        try:
            protection = fetch_protected_contexts()
        except Exception as error:  # noqa: BLE001
            print(
                "::error::INCOMPLETE: platform required contexts could "
                f"not be read: {type(error).__name__}: {error}",
                file=sys.stderr,
            )
            return 2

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

    produced: dict[
        str,
        list[tuple[str, int, tuple[int, bool] | None, list[str], Any]],
    ] = {}
    violations: list[str] = []

    for path in workflows:
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        try:
            ast_doc = parse_workflow_ast(text)
        except yaml.YAMLError as exc:
            print(
                f"::error::INCOMPLETE: {relative}: YAML parse failure: {exc}",
                file=sys.stderr,
            )
            return 2

        for dup_key, dup_line in ast_doc.duplicate_job_keys:
            violations.append(
                f"::error::{relative}:{dup_line}: duplicate job key `{dup_key}` in `jobs:`"
            )
        for dup_name, dup_line in ast_doc.duplicate_job_names:
            violations.append(
                f"::error::{relative}:{dup_line}: duplicate job display name {dup_name!r} in `jobs:`"
            )

        subscription = merge_group_subscription(text)
        bypasses = trigger_path_bypasses(ast_doc)
        if_map = job_if_conditions(ast_doc)

        for context, line in ast_doc.job_lines.items():
            produced.setdefault(context, []).append(
                (relative, line, subscription, bypasses, if_map.get(context))
            )

        if path.name == ISOLATED_WORKFLOW:
            violations.extend(concurrency_isolation_violations(relative, text))

        declared_here = [
            context
            for context in declared
            if any(source[0] == relative for source in produced.get(context, []))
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
            (
                source
                for source in sources
                if source[2] is not None
                and source[2][1]
                and not source[3]
                and not is_constant_false_if(source[4])
            ),
            None,
        )
        if valid_source is not None:
            continue

        path, line, subscription, bypasses, job_if = sources[0]
        if is_constant_false_if(job_if):
            violations.append(
                f"::error::{path}:{line}: produces platform-required "
                f"context {context!r} (declared at {where}) with constant-false "
                f"`if: {job_if!r}` which silently skips the gate"
            )
        elif bypasses:
            violations.append(
                f"::error::{path}:{line}: produces platform-required "
                f"context {context!r} (declared at {where}) but trigger(s) "
                f"{bypasses} declare `paths:`/`paths-ignore:` bypass filters"
            )
        elif subscription is None:
            violations.append(
                f"::error::{path}:{line}: produces platform-required "
                f"context {context!r} (declared at {where}) but the "
                "`on:` block has no `merge_group` entry; "
                "a merge-group candidate never reports this context"
            )
        else:
            violations.append(
                f"::error::{path}:{subscription[0]}: produces "
                f"platform-required context {context!r} "
                f"(declared at {where}) but its `merge_group` entry "
                "does not request `checks_requested`; "
                "the queue never schedules it"
            )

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
        path, line, subscription, _, _ = next(
            source
            for source in produced[context]
            if source[2] is not None
            and source[2][1]
            and not source[3]
            and not is_constant_false_if(source[4])
        )
        print(
            f"OK  {context}  {path}:{line}  "
            f"merge_group={path}:{subscription[0]} "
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


if __name__ == "__main__":
    sys.exit(main())
