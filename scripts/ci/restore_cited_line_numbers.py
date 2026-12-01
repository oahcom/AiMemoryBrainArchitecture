#!/usr/bin/env python3
"""Restore cited Markdown line numbers to their origin/main line counts."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.check_document_management import body_hash


CARRIER_DATA = Path(
    "14-ai-development/work-items/AID-2026-345/carrier-data.yaml"
)
RISK_REPORTS = (
    Path("reviews/architecture/SYS-RISK-001.en.md"),
    Path("reviews/architecture/SYS-RISK-001.zh-CN.md"),
)
APPLIED_EVIDENCE_CONTRACT = Path(
    "07-agent-integration/applied-evidence-contract.md"
)


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def collect_carrier_paths() -> set[str]:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError(
            "PyYAML is required to parse carrier-data.yaml"
        ) from exc

    data: Any = yaml.safe_load(
        (ROOT / CARRIER_DATA).read_text(encoding="utf-8")
    )
    paths: set[str] = set()

    if not isinstance(data, dict):
        return paths

    modules = data.get("modules", [])
    if isinstance(modules, list):
        for module in modules:
            if not isinstance(module, dict):
                continue
            evidence = module.get("evidence", [])
            if isinstance(evidence, list):
                for item in evidence:
                    if isinstance(item, dict):
                        path_line = item.get("path_line")
                        if isinstance(path_line, str):
                            name = path_line.split(":", 1)[0]
                            if name.endswith(".md"):
                                paths.add(name)

    risks = data.get("risks", [])
    if isinstance(risks, list):
        for risk in risks:
            if isinstance(risk, dict):
                path_line = risk.get("path_line")
                if isinstance(path_line, str):
                    name = path_line.split(":", 1)[0]
                    if name.endswith(".md"):
                        paths.add(name)

    return paths


def collect_report_paths() -> set[str]:
    paths: set[str] = set()
    pattern = re.compile(r"(\d{2}-[^:\s`]+\.md):(\d+)")

    for relative_path in RISK_REPORTS:
        report = ROOT / relative_path
        if not report.is_file():
            continue
        paths.update(
            match.group(1)
            for match in pattern.finditer(
                report.read_text(encoding="utf-8")
            )
        )

    return paths


def split_frontmatter(text: str) -> tuple[str, str]:
    match = re.match(
        r"\A---[ \t]*\n.*?\n---[ \t]*(?:\n|\Z)",
        text,
        flags=re.DOTALL,
    )
    if match is None:
        return "", text
    return text[:match.end()], text[match.end():]


def update_approved_hash(text: str) -> tuple[str, bool]:
    frontmatter, _ = split_frontmatter(text)
    if not frontmatter:
        return text, False

    if not re.search(
        r"^[ \t]*decision_status:[ \t]*Approved[ \t]*$",
        frontmatter,
        flags=re.MULTILINE,
    ):
        return text, False

    if not re.search(
        r"^[ \t]*approved_version[ \t]*:",
        frontmatter,
        flags=re.MULTILINE,
    ):
        return text, False

    value_pattern = re.compile(
        r'(^[ \t]*value:[ \t]*)"(?:[0-9a-fA-F]{64})"([ \t]*$)',
        flags=re.MULTILINE,
    )
    if value_pattern.search(frontmatter) is None:
        return text, False

    digest = body_hash(text)
    updated_frontmatter, count = value_pattern.subn(
        rf'\g<1>"{digest}"\g<2>',
        frontmatter,
        count=1,
    )
    if count != 1:
        return text, False

    return updated_frontmatter + text[len(frontmatter):], True


def remove_applied_evidence_scope_line(text: str) -> tuple[str, bool]:
    frontmatter, body = split_frontmatter(text)
    if not frontmatter:
        return text, False

    scope_line = re.compile(
        r"^[ \t]*-[ \t]*agent-integration[ \t]*\n",
        flags=re.MULTILINE,
    )
    updated_frontmatter, count = scope_line.subn(
        "",
        frontmatter,
        count=1,
    )
    if count == 0:
        return text, False

    return updated_frontmatter + body, True


def restore_file(name: str) -> tuple[bool, bool]:
    path = ROOT / name
    if not path.is_file() or path.suffix.lower() != ".md":
        return False, False

    current_text = path.read_text(encoding="utf-8")
    baseline_text = git("show", f"origin/main:{name}")

    current_lines = len(current_text.splitlines())
    baseline_lines = len(baseline_text.splitlines())
    delta = current_lines - baseline_lines

    if delta <= 0:
        return False, False

    frontmatter, body = split_frontmatter(current_text)
    blank_line_pattern = re.compile(r"(?m)^[ \t]*\n")
    body, removed = blank_line_pattern.subn("", body, count=delta)

    if removed != delta:
        raise RuntimeError(
            f"{name}: needed to remove {delta} blank lines, "
            f"but found only {removed} in the Markdown body"
        )

    updated_text = frontmatter + body
    if len(updated_text.splitlines()) != baseline_lines:
        raise RuntimeError(
            f"{name}: line count after restoration does not match origin/main"
        )

    updated_text, hash_updated = update_approved_hash(updated_text)
    path.write_text(updated_text, encoding="utf-8", newline="")
    return True, hash_updated


def restore_applied_evidence_contract() -> bool:
    path = ROOT / APPLIED_EVIDENCE_CONTRACT
    if not path.is_file():
        return False

    text = path.read_text(encoding="utf-8")
    updated_text, removed = remove_applied_evidence_scope_line(text)
    if not removed:
        return False

    updated_text, _ = update_approved_hash(updated_text)
    path.write_text(updated_text, encoding="utf-8", newline="")
    return True


def main() -> int:
    cited_paths = collect_carrier_paths() | collect_report_paths()
    restored = 0
    hashes_updated = 0

    for name in sorted(cited_paths):
        was_restored, hash_updated = restore_file(name)
        if was_restored:
            restored += 1
        if hash_updated:
            hashes_updated += 1

    if restore_applied_evidence_contract():
        hashes_updated += 1

    print(f"restored={restored} hashes_updated={hashes_updated}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
