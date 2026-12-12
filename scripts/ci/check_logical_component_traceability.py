#!/usr/bin/env python3
"""Fail-closed traceability check for named logical components (#1181 / D-9).

Ensures every named internal logical component in
`01-system-architecture/component-interactions.md` (§2 Mermaid diagram,
excluding external participants) has:
  1. An explicit accountable Owner (`Owner A`..`Owner I`) in
     `01-system-architecture/responsibility-matrix.md` (`Capability-to-Owner crosswalk`).
  2. An explicit, non-placeholder Input/Output contract row in
     `01-system-architecture/component-interactions.md` (`| Component | Inputs | Outputs | ... |`).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

OWNER_RE = re.compile(r"\bOwner\s+[A-I]\b")
SUBGRAPH_RE = re.compile(r"^\s*subgraph\s+([A-Za-z0-9_-]+)\b")
NODE_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9_]*)\s*\[([^\]]+)\]\s*$")
PLACEHOLDER_VALUES = {"", "-", "—", "n/a", "na", "tbd", "todo", "open", "none", "unassigned", "unowned"}

# Explicit canonical mapping from normalized §2 Mermaid component names to:
#   (normalized_io_matrix_name, responsibility_matrix_capability_column, required_boundary_token_or_None)
COMPONENT_REGISTRY: dict[str, tuple[str, str, str | None]] = {
    "protocol gateway / bmcp": ("protocol gateway / bmcp", "sync", None),
    "event ingestion": ("event ingestion", "ingestion", None),
    "extraction & normalization": ("extraction & normalization", "extraction", None),
    "evidence & provenance": ("evidence & provenance", "evidence", None),
    "consolidation & conflict": ("consolidation & conflict", "consolidation", None),
    "domain model": ("domain model", "domain model", None),
    "canonical store": ("canonical store", "canonical store", None),
    "lifecycle manager": ("lifecycle manager", "lifecycle", None),
    "entity & relation manager": ("entity & relation manager", "entity/relation", None),
    "memory observer": (
        "memory observer",
        "activation",
        None,
    ),
    "memory observer (owner f)": (
        "memory observer (subcomponent of memory runtime / owner f)",
        "activation",
        "memory observer",
    ),
    "retrieval": ("retrieval engine", "retrieval", None),
    "activation policy": ("activation policy", "activation", None),
    "memory context manager": ("mcm", "mcm", None),
    "context synchronization": ("context synchronization", "sync", None),
    "scope / permission / governance": ("governance", "governance", None),
    "storage / index / cache": ("storage/index/cache", "canonical store", None),
    "consistency / recovery / observability": ("consistency/recovery/observability", "consistency", None),
}


@dataclass(frozen=True)
class Finding:
    code: str
    component: str
    detail: str

    def format(self) -> str:
        return f"{self.code}\t{self.component}\t{self.detail}"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


def _is_placeholder(text: str) -> bool:
    return _norm(text) in PLACEHOLDER_VALUES


def parse_mermaid_logical_components(md_text: str) -> list[str]:
    """Extract named internal logical components from §2 Mermaid flowchart."""
    in_mermaid = False
    current_subgraph: str | None = None
    components: list[str] = []
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if line.startswith("```mermaid"):
            in_mermaid = True
            continue
        if in_mermaid and line.startswith("```"):
            break
        if not in_mermaid:
            continue
        m_sub = SUBGRAPH_RE.match(raw_line)
        if m_sub:
            current_subgraph = m_sub.group(1)
            continue
        if line == "end":
            current_subgraph = None
            continue
        if current_subgraph == "External":
            continue
        m_node = NODE_RE.match(raw_line)
        if m_node:
            label = m_node.group(2).strip().strip('"')
            components.append(label)
    return components


def _split_md_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def parse_io_contracts(md_text: str) -> dict[str, tuple[str, str]]:
    """Parse all Markdown tables with Component / Inputs / Outputs columns."""
    lines = md_text.splitlines()
    contracts: dict[str, tuple[str, str]] = {}
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [_norm(h) for h in _split_md_row(line)]
            if "component" in headers and "inputs" in headers and "outputs" in headers:
                c_idx = headers.index("component")
                in_idx = headers.index("inputs")
                out_idx = headers.index("outputs")
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = _split_md_row(lines[i])
                    if len(cells) > max(c_idx, in_idx, out_idx):
                        contracts[_norm(cells[c_idx])] = (cells[in_idx], cells[out_idx])
                    i += 1
                continue
        i += 1
    return contracts


def parse_owner_crosswalk(md_text: str) -> dict[str, tuple[str, str]]:
    """Parse Capability-to-Owner crosswalk rows from responsibility-matrix.md."""
    lines = md_text.splitlines()
    crosswalk: dict[str, tuple[str, str]] = {}
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [_norm(h) for h in _split_md_row(line)]
            if "capability column" in headers and "primary owner(s)" in headers:
                cap_idx = headers.index("capability column")
                own_idx = headers.index("primary owner(s)")
                bnd_idx = headers.index("authority boundary") if "authority boundary" in headers else -1
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = _split_md_row(lines[i])
                    if len(cells) > max(cap_idx, own_idx, bnd_idx):
                        boundary = cells[bnd_idx] if bnd_idx >= 0 else ""
                        crosswalk[_norm(cells[cap_idx])] = (cells[own_idx], boundary)
                    i += 1
                continue
        i += 1
    return crosswalk


def check_traceability(repo_root: Path) -> tuple[list[str], list[Finding]]:
    interactions_path = repo_root / "01-system-architecture/component-interactions.md"
    matrix_path = repo_root / "01-system-architecture/responsibility-matrix.md"

    interactions_text = interactions_path.read_text(encoding="utf-8")
    matrix_text = matrix_path.read_text(encoding="utf-8")

    components = parse_mermaid_logical_components(interactions_text)
    io_contracts = parse_io_contracts(interactions_text)
    crosswalk = parse_owner_crosswalk(matrix_text)

    findings: list[Finding] = []
    if not components:
        findings.append(Finding("NO_COMPONENTS_FOUND", "<diagram>", "No logical components parsed from §2 Mermaid diagram"))
        return components, findings

    for comp in components:
        key = _norm(comp)
        reg = COMPONENT_REGISTRY.get(key)
        io_key = reg[0] if reg else key
        cap_key = reg[1] if reg else key
        req_token = reg[2] if reg else None

        # 1. Input/Output contract verification
        if io_key not in io_contracts:
            findings.append(Finding("MISSING_IO_CONTRACT", comp, f"No input/output contract row matching '{io_key}'"))
        else:
            inputs_val, outputs_val = io_contracts[io_key]
            if _is_placeholder(inputs_val):
                findings.append(Finding("EMPTY_INPUT_CONTRACT", comp, f"Inputs cell is empty or placeholder: '{inputs_val}'"))
            if _is_placeholder(outputs_val):
                findings.append(Finding("EMPTY_OUTPUT_CONTRACT", comp, f"Outputs cell is empty or placeholder: '{outputs_val}'"))

        # 2. Accountable Owner verification
        if cap_key not in crosswalk:
            findings.append(Finding("MISSING_OWNER_MAPPING", comp, f"No Capability-to-Owner crosswalk row for '{cap_key}'"))
        else:
            primary_owner, boundary = crosswalk[cap_key]
            has_owner = bool(OWNER_RE.search(primary_owner)) or (
                "joint" in primary_owner.lower() and bool(OWNER_RE.search(boundary))
            )
            if not has_owner:
                findings.append(
                    Finding(
                        "MISSING_OWNER_MAPPING",
                        comp,
                        f"Crosswalk row '{cap_key}' lacks an explicit Owner A-I assignment: '{primary_owner}'",
                    )
                )
            if req_token and req_token not in _norm(boundary):
                findings.append(
                    Finding(
                        "MISSING_SUBCOMPONENT_OWNERSHIP",
                        comp,
                        f"Crosswalk row '{cap_key}' authority boundary does not explicitly name '{req_token}'",
                    )
                )

    return components, findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify Owner and I/O contract traceability for all named logical components.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args(argv)

    components, findings = check_traceability(args.repo_root)
    if findings:
        for finding in findings:
            print(finding.format(), file=sys.stderr)
        print(
            f"FAIL: {len(findings)} logical component traceability violation(s) across {len(components)} component(s).",
            file=sys.stderr,
        )
        return 1

    print(f"PASS: all {len(components)} named logical components have explicit Owner and I/O contracts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
