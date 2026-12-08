#!/usr/bin/env python3
"""Validate Release Train Entry Criteria SSoT against core gate configs and touchpoints (Issue #2828)."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
import yaml

DEFAULT_SSOT = "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.en.md"
YAML_START = "<!-- AIMBA_ENTRY_CRITERIA_SSOT_YAML_START -->"
YAML_END = "<!-- AIMBA_ENTRY_CRITERIA_SSOT_YAML_END -->"


def validate_entry_criteria(root: Path, ssot_rel: str = DEFAULT_SSOT) -> list[str]:
    errors: list[str] = []
    ssot_path = root / ssot_rel
    if not ssot_path.is_file():
        return [f"missing SSoT file: {ssot_rel}"]

    raw_text = ssot_path.read_text(encoding="utf-8")

    # Verify SSoT front-matter authority alignment on both EN and ZH documents
    ssot_zh_path = root / "14-ai-development/RELEASE-TRAIN-ENTRY-CRITERIA-001.zh-CN.md"
    for doc_p in (ssot_path, ssot_zh_path):
        if not doc_p.is_file():
            continue
        doc_txt = doc_p.read_text(encoding="utf-8")
        fm_m = re.match(r"\A---\n(.*?)\n---", doc_txt, re.DOTALL)
        if not fm_m:
            errors.append(f"{doc_p.name}: missing YAML front matter")
            continue
        fm = fm_m.group(1)
        if not re.search(r'(?m)^\s*role:\s*["\']?normative-standard["\']?\s*$', fm):
            errors.append(f"{doc_p.name}: front matter role must be normative-standard")
        if not re.search(r'(?m)^\s*normative_status:\s*["\']?Normative["\']?\s*$', fm):
            errors.append(f"{doc_p.name}: front matter normative_status must be Normative")
    if YAML_START in raw_text and YAML_END in raw_text:
        block = raw_text.split(YAML_START, 1)[1].split(YAML_END, 1)[0]
        lines = [ln for ln in block.strip().splitlines() if not ln.strip().startswith("```")]
        yaml_text = "\n".join(lines)
    else:
        yaml_text = raw_text
    try:
        data = yaml.safe_load(yaml_text)
    except Exception as exc:
        return [f"invalid YAML in {ssot_rel}: {exc}"]

    if not isinstance(data, dict):
        return [f"SSoT root must be a mapping: {ssot_rel}"]

    doc_id = data.get("document_id")
    if not doc_id:
        errors.append("missing document_id in SSoT YAML")

    ci_cfg = data.get("required_ci_checks") or {}
    platform_contexts = ci_cfg.get("platform_required_contexts") or []
    src_rel = ci_cfg.get("platform_required_contexts_source") or ""
    app_id = ci_cfg.get("app_id")
    pure_arch_gates = ci_cfg.get("pure_arch_hard_gates") or []

    # Cross-check against scripts/ci/config/main-required-contexts.json
    src_path = root / src_rel if src_rel else None
    if not src_path or not src_path.is_file():
        errors.append(f"missing platform_required_contexts_source: {src_rel}")
    else:
        try:
            inv_data = json.loads(src_path.read_text(encoding="utf-8"))
            inventories = inv_data.get("inventories") or []
            active = next((i for i in inventories if i.get("effective_until") is None), None)
            if not active:
                errors.append(f"no active inventory (effective_until=null) in {src_rel}")
            else:
                expected_set = set(active.get("contexts") or [])
                actual_set = set(platform_contexts)
                if actual_set != expected_set:
                    errors.append(
                        f"platform_required_contexts drift vs {src_rel}: "
                        f"missing={sorted(expected_set - actual_set)} extra={sorted(actual_set - expected_set)}"
                    )
                if app_id != active.get("expected_app_id"):
                    errors.append(
                        f"app_id mismatch vs {src_rel}: SSoT={app_id} config={active.get('expected_app_id')}"
                    )
        except Exception as exc:
            errors.append(f"failed to parse {src_rel}: {exc}")

    all_ci_names = list(platform_contexts)
    if not pure_arch_gates:
        errors.append("pure_arch_hard_gates must not be empty (missing mandatory 'pure-arch-guard')")
    found_pure_arch = False
    for gate in pure_arch_gates:
        g_name = (gate or {}).get("name")
        g_wf = (gate or {}).get("workflow")
        if not g_name or not g_wf:
            errors.append(f"invalid pure_arch_hard_gates entry: {gate}")
            continue
        if g_name == "pure-arch-guard":
            found_pure_arch = True
        all_ci_names.append(g_name)
        wf_path = root / g_wf
        if not wf_path.is_file():
            errors.append(f"missing hard-gate workflow: {g_wf}")
            continue
        try:
            wf_doc = yaml.safe_load(wf_path.read_text(encoding="utf-8")) or {}
            wf_jobs = wf_doc.get("jobs") or {}
            active_check_names: set[str] = set()
            for k, j in wf_jobs.items():
                if not isinstance(j, dict):
                    continue
                cond = j.get("if")
                if cond is False or (
                    isinstance(cond, str)
                    and cond.strip().lower() in {"false", "${{ false }}"}
                ):
                    continue
                display = j.get("name")
                check_name = display.strip() if isinstance(display, str) and display.strip() else str(k)
                active_check_names.add(check_name)
            if g_name not in active_check_names:
                errors.append(f"workflow {g_wf} does not define active job '{g_name}'")
        except Exception as exc:
            errors.append(f"failed to parse workflow {g_wf}: {exc}")
    if pure_arch_gates and not found_pure_arch:
        errors.append("pure_arch_hard_gates must include mandatory 'pure-arch-guard'")

    labels = data.get("labels") or {}
    req_labels = labels.get("required") or []
    blk_labels = labels.get("blocking") or []
    if "ready-for-release" not in req_labels:
        errors.append("labels.required must include 'ready-for-release'")
    if "hold" not in blk_labels:
        errors.append("labels.blocking must include 'hold'")

    review = data.get("independent_review") or {}
    marker = review.get("evidence_marker") or ""
    verdict_line = review.get("required_verdict_line") or ""
    if marker != "AIMBA_REVIEW_EVIDENCE":
        errors.append("independent_review.evidence_marker must be 'AIMBA_REVIEW_EVIDENCE'")

    canonical_docs = data.get("canonical_docs") or {}
    for lang_key in ("zh_cn", "en"):
        rel = canonical_docs.get(lang_key)
        if not rel:
            errors.append(f"missing canonical_docs.{lang_key}")
            continue
        p = root / rel
        if not p.is_file():
            errors.append(f"missing canonical doc: {rel}")
            continue
        text = p.read_text(encoding="utf-8")
        for ctx in all_ci_names:
            if ctx not in text:
                errors.append(f"{rel} missing required CI check: {ctx}")
        for lbl in list(req_labels) + list(blk_labels):
            if lbl not in text:
                errors.append(f"{rel} missing label: {lbl}")
        if marker and marker not in text:
            errors.append(f"{rel} missing evidence marker: {marker}")
        if verdict_line and verdict_line not in text:
            errors.append(f"{rel} missing verdict line: {verdict_line}")

    touchpoints = data.get("touchpoints") or []
    if not touchpoints:
        errors.append("touchpoints list must not be empty")
    strict_ci_touchpoints = {
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".ai/BASELINE_PROMPT.md",
        ".github/workflows/release-train-entry-reminder.yml",
    }
    for tp in touchpoints:
        tp_path = root / tp
        if not tp_path.is_file():
            errors.append(f"missing touchpoint file: {tp}")
            continue
        tp_text = tp_path.read_text(encoding="utf-8")
        if doc_id and doc_id not in tp_text:
            errors.append(f"touchpoint {tp} does not reference {doc_id}")
        if tp in strict_ci_touchpoints:
            for ctx in all_ci_names:
                if ctx not in tp_text:
                    errors.append(f"touchpoint {tp} missing required CI check: {ctx}")
            if "ready-for-release" not in tp_text:
                errors.append(f"touchpoint {tp} missing label: ready-for-release")
            if marker and marker not in tp_text:
                errors.append(f"touchpoint {tp} missing evidence marker: {marker}")

    max_bytes = (data.get("constraints") or {}).get("baseline_prompt_max_bytes", 4096)
    bp_path = root / ".ai/BASELINE_PROMPT.md"
    if bp_path.is_file():
        bp_size = len(bp_path.read_bytes())
        if bp_size > max_bytes:
            errors.append(f".ai/BASELINE_PROMPT.md exceeds {max_bytes} bytes ({bp_size} bytes)")
    else:
        errors.append("missing .ai/BASELINE_PROMPT.md")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Release Train Entry Criteria SSoT.")
    parser.add_argument("--root", default=".", help="Repository root path")
    args = parser.parse_args()
    errors = validate_entry_criteria(Path(args.root))
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("Release Train Entry Criteria SSoT check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
