#!/usr/bin/env python3
"""V3 architecture freeze SSOT consistency checker and table renderer.

Verifies zero three-way drift across:
  1. 13-engineering-decisions/v3-freeze-ssot-index.yaml (machine-readable index)
  2. 13-engineering-decisions/architecture-freeze-v3-contract.en.md (.md)
  3. 13-engineering-decisions/decision-register.md (.en.md)
  4. .ai/BASELINE_PROMPT.md
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
from governance_registry import ParseError, parse_yaml_subset  # noqa: E402

INDEX_REL = "13-engineering-decisions/v3-freeze-ssot-index.yaml"
REQUIRED_OWNER_DECISIONS = ("OD-01", "OD-02", "OD-03", "OD-04")
EXPECTED_PATHS = {
    "v3_freeze_contract.normative_ssot": "13-engineering-decisions/architecture-freeze-v3-contract.en.md",
    "v3_freeze_contract.informative_mirror": "13-engineering-decisions/architecture-freeze-v3-contract.md",
    "decision_register.zh_path": "13-engineering-decisions/decision-register.md",
    "decision_register.en_path": "13-engineering-decisions/decision-register.en.md",
    "baseline_prompt.path": ".ai/BASELINE_PROMPT.md",
}


def _resolve_pinned_repo_path(
    root: Path,
    raw_rel: object,
    expected_rel: str,
    field_name: str,
) -> tuple[Path | None, str | None]:
    if not isinstance(raw_rel, str) or not raw_rel:
        return None, f"SSOT_DRIFT: {INDEX_REL} {field_name} must be a non-empty string"
    if "\\" in raw_rel or raw_rel.startswith("/") or ":" in raw_rel:
        return None, f"SSOT_DRIFT: {INDEX_REL} {field_name} rejects absolute or non-POSIX path {raw_rel!r}"
    pure = PurePosixPath(raw_rel)
    if any(part in ("", ".", "..") for part in pure.parts) or pure.as_posix() != raw_rel:
        return None, f"SSOT_DRIFT: {INDEX_REL} {field_name} rejects non-canonical or traversal path {raw_rel!r}"
    if raw_rel != expected_rel:
        return (
            None,
            f"SSOT_DRIFT: {INDEX_REL} {field_name} path rebinding rejected: expected {expected_rel!r}, got {raw_rel!r}",
        )
    root_resolved = root.resolve()
    cur = root
    for part in pure.parts:
        cur = cur / part
        if cur.is_symlink():
            return None, f"SSOT_DRIFT: {INDEX_REL} {field_name} rejects symlink path {raw_rel!r}"
    try:
        resolved = cur.resolve(strict=False)
        resolved.relative_to(root_resolved)
    except ValueError:
        return None, f"SSOT_DRIFT: {INDEX_REL} {field_name} escapes repository root: {raw_rel!r}"
    return cur, None


def load_index(root: Path) -> dict:
    index_path, err = _resolve_pinned_repo_path(root, INDEX_REL, INDEX_REL, "index_path")
    if err is not None or index_path is None:
        raise SystemExit(err or f"SSOT_DRIFT: invalid index {INDEX_REL}")
    if not index_path.is_file():
        raise SystemExit(f"SSOT_DRIFT: missing index {INDEX_REL}")
    try:
        data = parse_yaml_subset(index_path.read_text(encoding="utf-8"))
    except ParseError as exc:
        raise SystemExit(f"SSOT_DRIFT: invalid {INDEX_REL}: {exc}") from exc
    if not isinstance(data, dict) or str(data.get("schema_version")) != "1":
        raise SystemExit(f"SSOT_DRIFT: unsupported schema_version in {INDEX_REL}")
    return data


def render_od_table(index: dict, lang: str) -> str:
    reg = index["decision_register"]
    begin = reg["begin_marker"]
    end = reg["end_marker"]
    decisions = index["v3_freeze_contract"]["owner_signoff_decisions"]
    if lang == "zh":
        header = (
            "| 标识 | 状态 | 分区 | 主题 | 处置 |\n"
            "|---|---|---|---|---|"
        )
        rows = [
            f"| {d['id']} | `{d['status']}` | A–I / V3 Freeze | "
            f"{d['title_zh']}（源：`architecture-freeze-v3-contract.en.md` §2） | `INDEX_ONLY` |"
            for d in decisions
        ]
    else:
        header = (
            "| ID | Status | Partition | Topic | Disposition |\n"
            "|---|---|---|---|---|"
        )
        rows = [
            f"| {d['id']} | `{d['status']}` | A–I / V3 Freeze | "
            f"{d['title_en']} (source: `architecture-freeze-v3-contract.en.md` §2) | `INDEX_ONLY` |"
            for d in decisions
        ]
    return "\n".join([begin, header, *rows, end])


def _extract_block(text: str, begin: str, end: str) -> str | None:
    b_idx = text.find(begin)
    e_idx = text.find(end)
    if b_idx == -1 or e_idx == -1 or e_idx < b_idx:
        return None
    if text.count(begin) != 1 or text.count(end) != 1:
        return None
    return text[b_idx : e_idx + len(end)]


def apply_render(root: Path, index: dict) -> None:
    reg = index["decision_register"]
    planned: list[tuple[Path, str, str]] = []
    for lang, field_key, rel in (
        ("zh", "decision_register.zh_path", reg.get("zh_path")),
        ("en", "decision_register.en_path", reg.get("en_path")),
    ):
        path, err = _resolve_pinned_repo_path(root, rel, EXPECTED_PATHS[field_key], field_key)
        if err is not None or path is None:
            raise SystemExit(err or f"SSOT_DRIFT: invalid {field_key}")
        text = path.read_text(encoding="utf-8")
        rendered = render_od_table(index, lang)
        existing = _extract_block(text, reg["begin_marker"], reg["end_marker"])
        if existing is not None:
            updated = text.replace(existing, rendered, 1)
        else:
            anchor = "## 8."
            idx = text.find(anchor)
            if idx == -1:
                raise SystemExit(f"SSOT_DRIFT: cannot find anchor '{anchor}' in {rel}")
            sec_title = (
                "## 7.2 V3 架构冻结 Owner 裁决（OD-01..OD-04，自动生成）\n\n"
                if lang == "zh"
                else "## 7.2 V3 Architecture Freeze Owner Decisions (OD-01..OD-04, generated)\n\n"
            )
            updated = text[:idx] + sec_title + rendered + "\n\n" + text[idx:]
        planned.append((path, text, updated))

    written: list[tuple[Path, str]] = []
    try:
        for path, orig_text, updated in planned:
            path.write_text(updated, encoding="utf-8", newline="\n")
            written.append((path, orig_text))
    except Exception:
        for w_path, w_orig in reversed(written):
            try:
                w_path.write_text(w_orig, encoding="utf-8", newline="\n")
            except Exception:
                pass
        raise


ANY_CRATE_COUNT_PAT = re.compile(
    r"(?<![A-Za-z0-9_-])(\d+)(?:\s*个)?(?:\s*(?:workspace|physical\s+Cargo|物理\s*Cargo|Rust))?[\s-]+crates?\b",
    re.IGNORECASE,
)


def _find_conflicting_crate_counts(text: str, expected_count: str) -> list[str]:
    return sorted({
        m.group(1)
        for m in ANY_CRATE_COUNT_PAT.finditer(text)
        if m.group(1) != expected_count
    })


ANY_REQUIRED_CI_COUNT_PAT = re.compile(
    r"(?:Required\s+CI\s*\((\d+)\)|(?<![A-Za-z0-9_-])(\d+)\s*(?:项必选|必选)\s*CI|(?<![A-Za-z0-9_-])(\d+)\s+CI\b)",
    re.IGNORECASE,
)


def _find_conflicting_ci_counts(text: str, expected_count: str) -> list[str]:
    found: set[str] = set()
    for m in ANY_REQUIRED_CI_COUNT_PAT.finditer(text):
        num = next(g for g in m.groups() if g is not None)
        if num != expected_count:
            found.add(num)
    return sorted(found)


def check_ssot(root: Path) -> list[str]:
    errors: list[str] = []
    index = load_index(root)
    freeze = index["v3_freeze_contract"]
    reg = index["decision_register"]
    bp = index["baseline_prompt"]

    crate_count = str(freeze["workspace_crate_count"])
    bench_pkg = str(freeze["benchmark_package"])
    bp_crate_count = str(bp["workspace_crate_count"])
    if crate_count != bp_crate_count:
        errors.append(
            f"SSOT_DRIFT: {INDEX_REL} v3_freeze_contract.workspace_crate_count={crate_count} "
            f"does not match baseline_prompt.workspace_crate_count={bp_crate_count}"
        )
    raw_pure_arch_rule = freeze.get("pure_arch_rule")
    pure_arch_rule = (
        str(raw_pure_arch_rule).strip() if raw_pure_arch_rule is not None else ""
    )
    if not pure_arch_rule:
        errors.append(
            f"SSOT_DRIFT: {INDEX_REL} missing or empty v3_freeze_contract.pure_arch_rule"
        )
    decisions = freeze.get("owner_signoff_decisions")
    if not isinstance(decisions, list):
        errors.append(f"SSOT_DRIFT: {INDEX_REL} owner_signoff_decisions must be a list")
        decisions = []
    decision_ids = [d.get("id") for d in decisions if isinstance(d, dict)]
    if (
        len(decision_ids) != len(decisions)
        or len(decision_ids) != len(set(decision_ids))
        or tuple(decision_ids) != REQUIRED_OWNER_DECISIONS
    ):
        errors.append(
            f"SSOT_DRIFT: {INDEX_REL} owner_signoff_decisions IDs must be exactly "
            f"{list(REQUIRED_OWNER_DECISIONS)} without duplicates, got {decision_ids!r}"
        )
    crate_count_pat = re.compile(
        rf"(?<![A-Za-z0-9_-]){re.escape(crate_count)}(?:\s*个)?(?:\s*(?:workspace|physical\s+Cargo|物理\s*Cargo))?[\s-]+crates?\b",
        re.IGNORECASE,
    )


    # 1. Check architecture-freeze-v3-contract.en.md & .md
    for key in ("normative_ssot", "informative_mirror"):
        field_key = f"v3_freeze_contract.{key}"
        rel = freeze.get(key)
        path, path_err = _resolve_pinned_repo_path(root, rel, EXPECTED_PATHS[field_key], field_key)
        if path_err is not None or path is None:
            errors.append(path_err or f"SSOT_DRIFT: invalid {field_key}")
            continue
        if not path.is_file():
            errors.append(f"SSOT_DRIFT: missing freeze contract {rel}")
            continue
        text = path.read_text(encoding="utf-8")
        if not crate_count_pat.search(text) or bench_pkg not in text:
            errors.append(
                f"SSOT_DRIFT: {rel} does not match workspace_crate_count={crate_count} "
                f"and benchmark_package={bench_pkg}"
            )
        conflicting_counts = _find_conflicting_crate_counts(text, crate_count)
        if conflicting_counts:
            errors.append(
                f"SSOT_DRIFT: {rel} contains conflicting crate count claims {conflicting_counts} "
                f"(expected workspace_crate_count={crate_count})"
            )
        for d in decisions:
            did = d["id"]
            status = d["status"]
            title_en = str(d.get("title_en") or "").strip()
            title_zh = str(d.get("title_zh") or "").strip()
            if key == "normative_ssot":
                if not title_en:
                    errors.append(
                        f"SSOT_DRIFT: {INDEX_REL} {did} missing non-empty title_en"
                    )
                else:
                    en_heading_pat = re.compile(
                        rf"^##\s+{re.escape(did)}\s+[—–-]\s+{re.escape(title_en)}\s*$",
                        re.M,
                    )
                    if not en_heading_pat.search(text):
                        errors.append(
                            f"SSOT_DRIFT: {rel} missing {did} heading matching title_en={title_en!r}"
                        )
            elif key == "informative_mirror":
                if not title_zh:
                    errors.append(
                        f"SSOT_DRIFT: {INDEX_REL} {did} missing non-empty title_zh"
                    )
                else:
                    zh_heading_pat = re.compile(
                        rf"^##\s+(?:\d+\.\d+\s+)?{re.escape(did)}\s*[：:—–-]\s*{re.escape(title_zh)}\s*$",
                        re.M,
                    )
                    if not zh_heading_pat.search(text):
                        errors.append(
                            f"SSOT_DRIFT: {rel} missing {did} zh-CN heading matching title_zh={title_zh!r}"
                        )
            # Match section heading followed by Decision: Approved(.) / Owner 状态：Approved / 裁决：Approved
            pat = re.compile(
                rf"^##\s+(?:\d+\.\d+\s+)?{re.escape(did)}\b(?:(?!\n##\s).)*?(?:\*\*Decision:\s*{re.escape(status)}\.?\*\*|Owner\s*状态[：:]\s*{re.escape(status)}|\*\*决定[：:]\s*{re.escape(status)}\.?\*\*|\*\*裁决[：:]\s*{re.escape(status)}\.?\*\*)",
                re.S | re.M,
            )
            if not pat.search(text):
                errors.append(
                    f"SSOT_DRIFT: {rel} missing {did} with status {status}"
                )

    # 2. Check decision-register.md and decision-register.en.md rendered blocks + C-DEC-007
    for lang, field_key, rel in (
        ("zh", "decision_register.zh_path", reg.get("zh_path")),
        ("en", "decision_register.en_path", reg.get("en_path")),
    ):
        path, path_err = _resolve_pinned_repo_path(root, rel, EXPECTED_PATHS[field_key], field_key)
        if path_err is not None or path is None:
            errors.append(path_err or f"SSOT_DRIFT: invalid {field_key}")
            continue
        if not path.is_file():
            errors.append(f"SSOT_DRIFT: missing decision register {rel}")
            continue
        text = path.read_text(encoding="utf-8")
        expected_block = render_od_table(index, lang)
        actual_block = _extract_block(text, reg["begin_marker"], reg["end_marker"])
        if actual_block != expected_block:
            errors.append(
                f"SSOT_DRIFT: {rel} V3-OD-SSOT-TABLE block is missing or out of sync with {INDEX_REL}"
            )
        c_dec_007_lines = [ln for ln in text.splitlines() if "C-DEC-007" in ln]
        if pure_arch_rule and not any(
            crate_count_pat.search(ln) and pure_arch_rule in ln for ln in c_dec_007_lines
        ):
            errors.append(
                f"SSOT_DRIFT: {rel} missing C-DEC-007 {crate_count}-crate / {pure_arch_rule} reference"
            )
        dr_conflicts = _find_conflicting_crate_counts(text, crate_count)
        if dr_conflicts:
            errors.append(
                f"SSOT_DRIFT: {rel} contains conflicting crate count claims {dr_conflicts} "
                f"(expected workspace_crate_count={crate_count})"
            )

    # 3. Check .ai/BASELINE_PROMPT.md
    bp_path, bp_err = _resolve_pinned_repo_path(
        root, bp.get("path"), EXPECTED_PATHS["baseline_prompt.path"], "baseline_prompt.path"
    )
    if bp_err is not None or bp_path is None:
        errors.append(bp_err or "SSOT_DRIFT: invalid baseline_prompt.path")
    elif not bp_path.is_file():
        errors.append(f"SSOT_DRIFT: missing {bp['path']}")
    else:
        bp_text = bp_path.read_text(encoding="utf-8")
        req_ci = str(bp["required_ci_count"])
        bp_crates = str(bp["workspace_crate_count"])
        v3_owners = str(bp["v3_owner_contracts"])
        if f"Required CI ({req_ci})" not in bp_text:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} missing 'Required CI ({req_ci})'"
            )
        if f"{req_ci} 项必选 CI" not in bp_text or f"{req_ci} 必选 CI" not in bp_text:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} missing Chinese required CI count '{req_ci} 项必选 CI' or '{req_ci} 必选 CI'"
            )
        bp_ci_conflicts = _find_conflicting_ci_counts(bp_text, req_ci)
        if bp_ci_conflicts:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} contains conflicting required CI count claims {bp_ci_conflicts} "
                f"(expected required_ci_count={req_ci})"
            )
        if f"{bp_crates} Rust crates" not in bp_text or "zero architecture authority" not in bp_text:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} missing '{bp_crates} Rust crates' or 'zero architecture authority'"
            )
        if v3_owners not in bp_text:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} missing '{v3_owners}'"
            )
        bp_conflicts = _find_conflicting_crate_counts(bp_text, bp_crates)
        if bp_conflicts:
            errors.append(
                f"SSOT_DRIFT: {bp['path']} contains conflicting crate count claims {bp_conflicts} "
                f"(expected workspace_crate_count={bp_crates})"
            )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--render", action="store_true", help="Render OD table into decision-register files")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if args.render:
        index = load_index(root)
        apply_render(root, index)
        print("Rendered V3-OD-SSOT-TABLE into decision-register.md and decision-register.en.md")
        return 0
    errors = check_ssot(root)
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print("PASS: V3 freeze SSOT consistency verified across index, freeze contracts, decision-register, and BASELINE_PROMPT.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
