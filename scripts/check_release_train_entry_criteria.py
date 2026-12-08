#!/usr/bin/env python3
"""Validate Release Train Entry Criteria SSoT and multi-touchpoint consistency (Issue #2828)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
import yaml

DEFAULT_SSOT = "14-ai-development/release-train-entry-criteria.yaml"


def validate_entry_criteria(root: Path, ssot_rel: str = DEFAULT_SSOT) -> list[str]:
    errors: list[str] = []
    ssot_path = root / ssot_rel
    if not ssot_path.is_file():
        return [f"missing SSoT file: {ssot_rel}"]

    try:
        data = yaml.safe_load(ssot_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"invalid YAML in {ssot_rel}: {exc}"]

    if not isinstance(data, dict):
        return [f"SSoT root must be a mapping: {ssot_rel}"]

    doc_id = data.get("document_id")
    if not doc_id:
        errors.append("missing document_id in SSoT YAML")

    contexts = (data.get("required_ci_checks") or {}).get("contexts") or []
    if len(contexts) < 6:
        errors.append(f"required_ci_checks.contexts must list at least 6 checks, found {len(contexts)}")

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
        for ctx in contexts:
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
    for tp in touchpoints:
        tp_path = root / tp
        if not tp_path.is_file():
            errors.append(f"missing touchpoint file: {tp}")
            continue
        tp_text = tp_path.read_text(encoding="utf-8")
        if doc_id and doc_id not in tp_text:
            errors.append(f"touchpoint {tp} does not reference {doc_id}")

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
