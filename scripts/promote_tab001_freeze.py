#!/usr/bin/env python3
"""Evidence-gated TAB-001 / TEC-006 / SC-04..18 promotion.

Default: validate and print proposed changes.
Apply: python scripts/promote_tab001_freeze.py --apply

Requires a complete evidence manifest. Never invents evidence or approvals.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT_DEFAULT = Path("/home/ubuntu/.cache/wt/amba_pillar_bc")
EXPECTED_BASELINE = "32525ce6a"

SC_IDS = [f"SC-{n:02d}" for n in range(4, 19)]
GATE_IDS = [f"TAB-G{n}" for n in range(1, 6)]

CANONICAL_TAB = "13-engineering-decisions/technology-architecture-blueprint.md"
CANONICAL_SC = "10-storage-consistency/storage-physical-consistency-contract.md"

FORBIDDEN_LOCAL_AUTHORITY = (
    "canonical_forget_fences",
    "next_fence_sequence",
)

REQUIRED_IMPLEMENTATION = (
    "crates/memory-storage-sqlite/src/fts5.rs",
    "crates/memory-storage-sqlite/src/authoritative_fence.rs",
    "crates/memory-storage-sqlite/src/lib.rs",
    "crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs",
)


def load_manifest_json(path: Path):
    """Load JSON from a plain .json file or a fenced-json .md file."""
    import json
    import re

    content = read_text(path)
    if path.suffix.lower() == ".md":
        match = re.search(
            r"```json[ \t]*\r?\n(.*?)\r?\n```",
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if match is None:
            raise ValueError(f"{path}: no fenced JSON code block found")
        content = match.group(1)

    return json.loads(content)

class AuditError(RuntimeError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def read_text(path: Path) -> str:
    require(path.is_file(), f"Missing required file: {path}")
    return path.read_text(encoding="utf-8")


def git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def validate_manifest(root: Path, manifest_path: Path) -> dict:
    data = load_manifest_json(manifest_path)

    require(
        data.get("baseline_commit", "").startswith(EXPECTED_BASELINE),
        "Manifest baseline_commit does not match the authorized baseline.",
    )

    head = git_head(root)
    require(
        head.startswith(EXPECTED_BASELINE),
        f"Git HEAD {head} is not the expected baseline "
        f"{EXPECTED_BASELINE}. Rebase and re-audit first.",
    )

    for section, identifiers in (
        ("sc", SC_IDS),
        ("gates", GATE_IDS),
    ):
        records = data.get(section)
        require(isinstance(records, dict), f"Missing manifest section: {section}")

        for identifier in identifiers:
            record = records.get(identifier)
            require(isinstance(record, dict), f"Missing evidence record: {identifier}")

            files = record.get("evidence_files")
            refs = record.get("references")
            owners = record.get("owner_signoffs")

            require(isinstance(files, list) and files, f"{identifier}: evidence_files must be nonempty")
            require(isinstance(refs, list) and refs, f"{identifier}: references must be nonempty")
            require(isinstance(owners, dict) and owners, f"{identifier}: Owner sign-offs are missing")

            for item in files:
                path = (root / item).resolve()
                require(path.is_relative_to(root.resolve()), f"{identifier}: evidence path escapes repository")
                require(path.is_file(), f"{identifier}: missing evidence file {item}")

            for owner, reference in owners.items():
                require(
                    isinstance(owner, str) and owner.strip() and isinstance(reference, str) and reference.strip(),
                    f"{identifier}: invalid Owner sign-off",
                )

    for section in ("tec006", "release"):
        record = data.get(section)
        require(isinstance(record, dict), f"Missing {section} evidence")
        require(record.get("evidence_files"), f"{section}: missing evidence files")
        require(record.get("references"), f"{section}: missing evidence references")
        require(record.get("owner_signoffs"), f"{section}: missing Owner sign-offs")

        for item in record["evidence_files"]:
            path = (root / item).resolve()
            require(path.is_relative_to(root.resolve()), f"{section}: evidence path escapes repository")
            require(path.is_file(), f"{section}: missing {item}")

    return data


def validate_implementation(root: Path) -> None:
    for relative in REQUIRED_IMPLEMENTATION:
        require((root / relative).is_file(), f"Implementation evidence missing: {relative}")


def evidence_refs(record: dict) -> str:
    refs = record["references"]
    return "; ".join(str(item) for item in refs)


def update_tab(text: str, manifest: dict) -> str:
    old_status = "**CANDIDATE SYSTEM-WIDE BLUEPRINT — NOT A TECHNOLOGY FREEZE**"
    if old_status in text:
        text = text.replace(old_status, "**FROZEN — OWNER-ACCEPTED SYSTEM-WIDE BLUEPRINT**", 1)

    if "decision_status: Draft" in text:
        text = text.replace("decision_status: Draft", "decision_status: DECIDED", 1)
    if "verification_status: Unverified" in text:
        text = text.replace("verification_status: Unverified", "verification_status: Verified", 1)

    pattern = re.compile(r"^(\|\s*TEC-006\s*\|[^\n]*?\|)\s*CANDIDATE\s*\|([^\n]*\|)$", re.MULTILINE)
    text, _ = pattern.subn(r"\1 DECIDED / FROZEN |\2", text)

    marker = "**TEC-006 — Initial Index Prototype Qualification:**"
    if marker in text:
        start = text.index(marker)
        end = text.find("\n## ", start)
        if end == -1:
            end = len(text)
        section = text[start:end].replace("**CANDIDATE**", "**DECIDED / FROZEN**")
        record = manifest["tec006"]
        section += "\n\n**Freeze evidence:** " + evidence_refs(record) + "\n"
        text = text[:start] + section + text[end:]

    for gate in GATE_IDS:
        record = manifest["gates"][gate]
        pattern = re.compile(rf"(\*\*{re.escape(gate)}[^*]*\*\*[^\n]*\n)")
        matches = list(pattern.finditer(text))
        if matches:
            insertion = f"\n**Closure: PASS / CLOSED.** Evidence: {evidence_refs(record)}\n"
            position = matches[0].end()
            text = text[:position] + insertion + text[position:]

    return text


def update_sc(text: str, manifest: dict) -> str:
    for identifier in SC_IDS:
        record = manifest["sc"][identifier]
        lines = text.splitlines()
        matches = [
            i for i, line in enumerate(lines)
            if line.startswith("|") and re.match(rf"\|\s*{re.escape(identifier)}\s*\|", line)
        ]
        if len(matches) == 1:
            index = matches[0]
            cells = lines[index].split("|")
            if len(cells) >= 6:
                cells[-3] = " EVIDENCE_CLOSED "
                cells[-2] = " PASS — CLOSED — " + evidence_refs(record) + " "
                lines[index] = "|".join(cells)
                text = "\n".join(lines)

    old_count = "**Count:** 18 checkpoints; 10 `DOCUMENTED_ONLY`; 8 `EVIDENCE_REQUIRED`."
    if old_count in text:
        text = text.replace(
            old_count,
            "**Count:** 18 checkpoints; 3 `DOCUMENTED_ONLY`; 15 `EVIDENCE_CLOSED`. All SC-04..18 checkpoints have independently recorded closure evidence.",
            1,
        )

    return text


def discover_tab_documents(root: Path) -> list[Path]:
    candidates = [
        root / CANONICAL_TAB,
        root / "docs/en/13-engineering-decisions/technology-architecture-overview.md",
        root / "docs/zh-CN/13-engineering-decisions/technology-architecture-overview.md",
        root / "docs/en/13-engineering-decisions/technology-architecture-blueprint.md",
        root / "docs/zh-CN/13-engineering-decisions/technology-architecture-blueprint.md",
    ]
    return [p for p in candidates if p.is_file()]


def discover_sc_documents(root: Path) -> list[Path]:
    candidates = [
        root / CANONICAL_SC,
        root / "docs/en/10-storage-consistency/storage-physical-consistency-contract.md",
        root / "docs/zh-CN/10-storage-consistency/storage-physical-consistency-contract.md",
    ]
    return [p for p in candidates if p.is_file()]


def prepare_changes(root: Path, manifest: dict) -> dict[Path, str]:
    changes = {}
    for path in discover_tab_documents(root):
        original = read_text(path)
        if "TAB-001" in original:
            changes[path] = update_tab(original, manifest)
    for path in discover_sc_documents(root):
        original = read_text(path)
        if "SC-04" in original and "SC-18" in original:
            changes[path] = update_sc(original, manifest)
    return changes


def write_atomically(changes: dict[Path, str]) -> None:
    staged = {}
    try:
        for path, content in changes.items():
            fd, name = tempfile.mkstemp(prefix=".tab001-freeze-", dir=path.parent, text=True)
            temp = Path(name)
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            staged[path] = temp
        for destination, temporary in staged.items():
            os.replace(temporary, destination)
    finally:
        for temporary in staged.values():
            if temporary.exists():
                temporary.unlink()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT_DEFAULT)
    parser.add_argument("--manifest", type=Path, default=Path("14-ai-development/work-items/AID-2026-001/tab-001-evidence-manifest.md"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    manifest_path = (root / args.manifest).resolve()
    try:
        manifest = validate_manifest(root, manifest_path)
        validate_implementation(root)
        changes = prepare_changes(root, manifest)
        print(f"Baseline: {manifest['baseline_commit']}, Documents prepared: {len(changes)}")
        if not args.apply:
            print("DRY RUN: no files modified.")
            return 0
        write_atomically(changes)
        print("PROMOTION APPLIED.")
        return 0
    except (AuditError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
