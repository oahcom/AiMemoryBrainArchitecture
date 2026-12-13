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
SUBGRAPH_RE = re.compile(r"^\s*subgraph\s+([A-Za-z0-9_-]+)\b(.*)$")
MERMAID_HEADER_RE = re.compile(r"^(?:flowchart|graph)\s+(?:TB|TD|BT|RL|LR)\b", re.IGNORECASE)
MERMAID_DIRECTIVE_RE = re.compile(
    r"^(?:direction\s+(?:TB|TD|BT|RL|LR)|classDef|class|style|linkStyle|click|accTitle|accDescr)\b",
    re.IGNORECASE,
)
NODE_ID_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:-(?![->.ox\s])[A-Za-z0-9_]+)*")
CLASS_SHORTHAND_RE = re.compile(r":::[A-Za-z_][A-Za-z0-9_-]*")
EDGE_OP_RE = re.compile(
    r"(?:<--+>|<==+>|<-+\.-+>|--+>|---+|-+\.+-+>|-\.-+|==+>|===+|o--+o|x--+x|--+[ox]|[ox]--+|~~~+)"
)
INLINE_TEXT_EDGE_RES = (
    re.compile(r"--\s+(.+?)\s+(?:--+>|---+|--+[ox])"),
    re.compile(r"-\.\s+(.+?)\s+\.-+>"),
    re.compile(r"-\.\s+(.+?)\s+\.-"),
    re.compile(r"==\s+(.+?)\s+(?:==+>|===+)"),
)
# Ordered longest-opener-first so multi-character Mermaid node shapes match before single-character ones.
NODE_SHAPE_DELIMITERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("(((", (")))",)),
    ("((", ("))",)),
    ("([", ("])",)),
    ("[(", (")]",)),
    ("[[", ("]]",)),
    ("[/", ("/]", "\\]")),
    ("[\\", ("\\]", "/]")),
    ("{{", ("}}",)),
    ("[", ("]",)),
    ("(", (")",)),
    ("{", ("}",)),
    (">", ("]",)),
)
PLACEHOLDER_VALUES = {"", "-", "—", "n/a", "na", "tbd", "todo", "open", "none", "unassigned", "unowned"}
PLACEHOLDER_TOKEN_RE = re.compile(
    r"(?:^|[\s(\[/,:;—-])(?:tbd|todo|n/a|unassigned|unowned|placeholder|to\s+be\s+(?:defined|determined)|pending\s+(?:design|definition|tbd))(?:$|[\s)\]/,:;—.-])",
    re.IGNORECASE,
)
PLACEHOLDER_PREFIX_RE = re.compile(
    r"^(?:na|none|open|—|-)(?:\s*[—:/(-]|$)",
    re.IGNORECASE,
)
INVALID_OWNER_RE = re.compile(
    r"\b(?:unassigned|unowned|tbd|todo|n/a|none|no\s+owner|not\s+assigned|formerly|pending)\b",
    re.IGNORECASE,
)
PRIMARY_OWNER_DECL_RE = re.compile(
    r"^[`*_\s]*Owner\s+[A-I]\b",
    re.IGNORECASE,
)
JOINT_OWNER_DECL_RE = re.compile(
    r"^[`*_\s]*joint\b",
    re.IGNORECASE,
)
BOUNDARY_OWNER_DECL_RE = re.compile(
    r"\bOwner\s+[A-I]\s+(?:owns|coordinates|governs|retains|holds|manages|enforces|is\s+responsible)\b",
    re.IGNORECASE,
)


class MermaidParseError(ValueError):
    """Raised when §2 Mermaid syntax contains malformed or unparseable node/edge declarations."""


class TraceabilityTableError(ValueError):
    """Raised when Markdown traceability tables contain duplicate tables or duplicate keys."""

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
    norm = _norm(text)
    if norm in PLACEHOLDER_VALUES:
        return True
    if PLACEHOLDER_TOKEN_RE.search(norm):
        return True
    if PLACEHOLDER_PREFIX_RE.match(norm):
        return True
    return False


def _has_valid_owner(primary_owner: str, boundary: str) -> bool:
    """Validate structured accountable Owner assignment, rejecting negated/unassigned bypasses."""
    po = primary_owner.strip()
    bd = boundary.strip()
    if not po or _is_placeholder(po) or INVALID_OWNER_RE.search(po):
        return False
    if PRIMARY_OWNER_DECL_RE.match(po) and bool(OWNER_RE.search(po)):
        return True
    if JOINT_OWNER_DECL_RE.match(po):
        if INVALID_OWNER_RE.search(bd):
            return False
        return bool(OWNER_RE.search(po)) or bool(BOUNDARY_OWNER_DECL_RE.search(bd))
    return False


def _strip_mermaid_comment(line: str) -> str:
    """Strip trailing %% comments outside quoted strings."""
    in_quotes = False
    escaped = False
    for idx, ch in enumerate(line):
        if in_quotes:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_quotes = False
            continue
        if ch == '"':
            in_quotes = True
        elif ch == "%" and idx + 1 < len(line) and line[idx + 1] == "%":
            return line[:idx]
    return line


def _validate_subgraph_tail(tail: str, line_no: int) -> None:
    """Ensure optional subgraph title brackets/quotes are balanced."""
    stripped = tail.strip()
    if not stripped:
        return
    if stripped.startswith("["):
        if not stripped.endswith("]"):
            raise MermaidParseError(f"Line {line_no}: unclosed subgraph title bracket: {stripped!r}")
        inner = stripped[1:-1].strip()
        if inner.startswith('"') and (len(inner) < 2 or not inner.endswith('"')):
            raise MermaidParseError(f"Line {line_no}: unclosed quote in subgraph title: {stripped!r}")
    elif stripped.startswith('"') and (len(stripped) < 2 or not stripped.endswith('"')):
        raise MermaidParseError(f"Line {line_no}: unclosed quote in subgraph title: {stripped!r}")


def _parse_node_expr(text: str, pos: int, line_no: int) -> tuple[str, str | None, int]:
    """Parse one Mermaid node reference or node declaration starting at `pos`."""
    n = len(text)
    while pos < n and text[pos] in " \t":
        pos += 1
    m_id = NODE_ID_RE.match(text, pos)
    if not m_id:
        raise MermaidParseError(f"Line {line_no}: expected node identifier near {text[pos:pos + 24]!r}")
    node_id = m_id.group(0)
    pos = m_id.end()

    ws_end = pos
    while ws_end < n and text[ws_end] in " \t":
        ws_end += 1

    matched_opener: str | None = None
    matched_closers: tuple[str, ...] = ()
    shape_start = ws_end
    for opener, closers in NODE_SHAPE_DELIMITERS:
        if opener == ">" and ws_end != pos:
            continue
        if text.startswith(opener, shape_start):
            matched_opener = opener
            matched_closers = closers
            break

    label: str | None = None
    if matched_opener is not None:
        i = shape_start + len(matched_opener)
        if i < n and text[i] == '"':
            i += 1
            buf: list[str] = []
            closed_quote = False
            while i < n:
                ch = text[i]
                if ch == "\\" and i + 1 < n and text[i + 1] in ('"', "\\"):
                    buf.append(text[i + 1])
                    i += 2
                    continue
                if ch == '"':
                    closed_quote = True
                    i += 1
                    break
                buf.append(ch)
                i += 1
            if not closed_quote:
                raise MermaidParseError(f"Line {line_no}: unclosed quoted label for node '{node_id}'")
            closer_used = next((c for c in matched_closers if text.startswith(c, i)), None)
            if closer_used is None:
                raise MermaidParseError(
                    f"Line {line_no}: expected closing delimiter {matched_closers} after quoted label for node '{node_id}'"
                )
            pos = i + len(closer_used)
            label = "".join(buf).strip()
        else:
            opener_family = matched_opener[0]
            forbidden_in_unquoted = {'"'}
            if opener_family in ("[", "(", "{"):
                forbidden_in_unquoted.add(opener_family)
            label_start = i
            closer_used = None
            while i < n:
                closer_used = next((c for c in matched_closers if text.startswith(c, i)), None)
                if closer_used is not None:
                    break
                if text[i] in forbidden_in_unquoted:
                    raise MermaidParseError(
                        f"Line {line_no}: malformed unquoted label character {text[i]!r} in node '{node_id}'"
                    )
                i += 1
            if closer_used is None:
                raise MermaidParseError(
                    f"Line {line_no}: unclosed node shape {matched_opener!r} for node '{node_id}'"
                )
            label = text[label_start:i].strip()
            pos = i + len(closer_used)

        if not label:
            raise MermaidParseError(f"Line {line_no}: empty label for node '{node_id}'")

    m_cls = CLASS_SHORTHAND_RE.match(text, pos)
    if m_cls:
        pos = m_cls.end()

    return node_id, label, pos


def _consume_edge_connector(text: str, pos: int, line_no: int) -> int | None:
    """Consume one Mermaid edge connector (including optional edge label) at `pos`."""
    n = len(text)
    while pos < n and text[pos] in " \t":
        pos += 1

    for pat in INLINE_TEXT_EDGE_RES:
        m = pat.match(text, pos)
        if m:
            return m.end()

    m_op = EDGE_OP_RE.match(text, pos)
    if not m_op:
        return None
    pos = m_op.end()

    while pos < n and text[pos] in " \t":
        pos += 1
    if pos < n and text[pos] == "|":
        end_pipe = text.find("|", pos + 1)
        if end_pipe == -1:
            raise MermaidParseError(f"Line {line_no}: unclosed edge label '|...'")
        pos = end_pipe + 1
    return pos


def _parse_mermaid_statement_line(line: str, line_no: int) -> list[tuple[str, str | None]]:
    """Parse a Mermaid node/edge statement line (including inline node+edge chains and `;` splits)."""
    parsed: list[tuple[str, str | None]] = []
    n = len(line)
    pos = 0
    while True:
        while pos < n and line[pos] in " \t":
            pos += 1
        if pos >= n:
            break
        node_id, label, pos = _parse_node_expr(line, pos, line_no)
        parsed.append((node_id, label))

        while True:
            while pos < n and line[pos] in " \t":
                pos += 1
            if pos >= n:
                return parsed
            if line[pos] == ";":
                pos += 1
                break
            if line[pos] == "&":
                pos += 1
                node_id, label, pos = _parse_node_expr(line, pos, line_no)
                parsed.append((node_id, label))
                continue
            next_pos = _consume_edge_connector(line, pos, line_no)
            if next_pos is not None:
                pos = next_pos
                while pos < n and line[pos] in " \t":
                    pos += 1
                if pos >= n or line[pos] == ";":
                    raise MermaidParseError(f"Line {line_no}: dangling edge operator with no target node")
                node_id, label, pos = _parse_node_expr(line, pos, line_no)
                parsed.append((node_id, label))
                continue
            raise MermaidParseError(f"Line {line_no}: unexpected syntax near {line[pos:pos + 24]!r}")
    return parsed


def parse_mermaid_diagram(md_text: str) -> tuple[list[str], list[Finding]]:
    """Extract named internal logical components and syntax findings from §2 Mermaid flowchart."""
    in_mermaid = False
    subgraph_stack: list[str] = []
    components: list[str] = []
    seen_keys: set[tuple[str, str]] = set()
    findings: list[Finding] = []

    for line_no, raw_line in enumerate(md_text.splitlines(), start=1):
        line = raw_line.strip()
        if line.startswith("```mermaid"):
            in_mermaid = True
            continue
        if in_mermaid and line.startswith("```"):
            in_mermaid = False
            break
        if not in_mermaid:
            continue
        cleaned = _strip_mermaid_comment(raw_line).strip()
        if not cleaned:
            continue
        if MERMAID_HEADER_RE.match(cleaned) or MERMAID_DIRECTIVE_RE.match(cleaned):
            continue
        m_sub = SUBGRAPH_RE.match(cleaned)
        if m_sub:
            try:
                _validate_subgraph_tail(m_sub.group(2), line_no)
            except MermaidParseError as exc:
                findings.append(Finding("MALFORMED_MERMAID_NODE", f"line:{line_no}", str(exc)))
            subgraph_stack.append(m_sub.group(1))
            continue
        if cleaned == "end":
            if not subgraph_stack:
                findings.append(
                    Finding("MALFORMED_MERMAID_SYNTAX", f"line:{line_no}", f"Line {line_no}: unmatched 'end' outside subgraph")
                )
            else:
                subgraph_stack.pop()
            continue

        try:
            nodes = _parse_mermaid_statement_line(cleaned, line_no)
        except MermaidParseError as exc:
            findings.append(Finding("MALFORMED_MERMAID_NODE", f"line:{line_no}", str(exc)))
            continue

        if "External" in subgraph_stack:
            continue
        for node_id, label in nodes:
            if label is None:
                continue
            dedup_key = (node_id, _norm(label))
            if dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                components.append(label)

    if in_mermaid:
        findings.append(Finding("MALFORMED_MERMAID_SYNTAX", "<diagram>", "Unclosed ```mermaid code fence"))
    if subgraph_stack:
        findings.append(
            Finding(
                "MALFORMED_MERMAID_SYNTAX",
                "<diagram>",
                f"Unclosed subgraph block(s): {', '.join(subgraph_stack)}",
            )
        )
    return components, findings


def parse_mermaid_logical_components(md_text: str) -> list[str]:
    """Extract named internal logical components from §2 Mermaid flowchart; fail closed on syntax errors."""
    components, parse_findings = parse_mermaid_diagram(md_text)
    if parse_findings:
        raise MermaidParseError("; ".join(f.detail for f in parse_findings))
    return components


def _split_md_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def parse_io_contracts_with_findings(md_text: str) -> tuple[dict[str, tuple[str, str]], list[Finding]]:
    """Parse Component/Inputs/Outputs table and fail closed on duplicate tables or duplicate keys."""
    lines = md_text.splitlines()
    contracts: dict[str, tuple[str, str]] = {}
    findings: list[Finding] = []
    table_count = 0
    in_code_fence = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("```"):
            in_code_fence = not in_code_fence
            i += 1
            continue
        if in_code_fence:
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [_norm(h) for h in _split_md_row(line)]
            if "component" in headers and "inputs" in headers and "outputs" in headers:
                table_count += 1
                if table_count > 1:
                    findings.append(
                        Finding(
                            "DUPLICATE_IO_CONTRACT_TABLE",
                            f"line:{i + 1}",
                            f"Line {i + 1}: duplicate Component/Inputs/Outputs table (#{table_count}) is forbidden",
                        )
                    )
                c_idx = headers.index("component")
                in_idx = headers.index("inputs")
                out_idx = headers.index("outputs")
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = _split_md_row(lines[i])
                    if len(cells) > max(c_idx, in_idx, out_idx):
                        key = _norm(cells[c_idx])
                        if key in contracts:
                            findings.append(
                                Finding(
                                    "DUPLICATE_IO_CONTRACT_KEY",
                                    cells[c_idx],
                                    f"Line {i + 1}: duplicate Component I/O contract key '{key}'",
                                )
                            )
                        else:
                            contracts[key] = (cells[in_idx], cells[out_idx])
                    i += 1
                continue
        i += 1
    return contracts, findings


def parse_io_contracts(md_text: str) -> dict[str, tuple[str, str]]:
    """Parse Component/Inputs/Outputs Markdown table; fail closed on duplicate tables or keys."""
    contracts, findings = parse_io_contracts_with_findings(md_text)
    if findings:
        raise TraceabilityTableError("; ".join(f.detail for f in findings))
    return contracts


def parse_owner_crosswalk_with_findings(md_text: str) -> tuple[dict[str, tuple[str, str]], list[Finding]]:
    """Parse Capability-to-Owner crosswalk table and fail closed on duplicate tables or duplicate keys."""
    lines = md_text.splitlines()
    crosswalk: dict[str, tuple[str, str]] = {}
    findings: list[Finding] = []
    table_count = 0
    in_code_fence = False
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith("```"):
            in_code_fence = not in_code_fence
            i += 1
            continue
        if in_code_fence:
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [_norm(h) for h in _split_md_row(line)]
            if "capability column" in headers and "primary owner(s)" in headers:
                table_count += 1
                if table_count > 1:
                    findings.append(
                        Finding(
                            "DUPLICATE_OWNER_CROSSWALK_TABLE",
                            f"line:{i + 1}",
                            f"Line {i + 1}: duplicate Capability-to-Owner crosswalk table (#{table_count}) is forbidden",
                        )
                    )
                cap_idx = headers.index("capability column")
                own_idx = headers.index("primary owner(s)")
                bnd_idx = headers.index("authority boundary") if "authority boundary" in headers else -1
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = _split_md_row(lines[i])
                    if len(cells) > max(cap_idx, own_idx, bnd_idx):
                        key = _norm(cells[cap_idx])
                        if key in crosswalk:
                            findings.append(
                                Finding(
                                    "DUPLICATE_OWNER_CROSSWALK_KEY",
                                    cells[cap_idx],
                                    f"Line {i + 1}: duplicate Capability-to-Owner crosswalk key '{key}'",
                                )
                            )
                        else:
                            boundary = cells[bnd_idx] if bnd_idx >= 0 else ""
                            crosswalk[key] = (cells[own_idx], boundary)
                    i += 1
                continue
        i += 1
    return crosswalk, findings


def parse_owner_crosswalk(md_text: str) -> dict[str, tuple[str, str]]:
    """Parse Capability-to-Owner crosswalk table; fail closed on duplicate tables or keys."""
    crosswalk, findings = parse_owner_crosswalk_with_findings(md_text)
    if findings:
        raise TraceabilityTableError("; ".join(f.detail for f in findings))
    return crosswalk


def check_traceability(repo_root: Path) -> tuple[list[str], list[Finding]]:
    interactions_path = repo_root / "01-system-architecture/component-interactions.md"
    matrix_path = repo_root / "01-system-architecture/responsibility-matrix.md"

    interactions_text = interactions_path.read_text(encoding="utf-8")
    matrix_text = matrix_path.read_text(encoding="utf-8")

    components, parse_findings = parse_mermaid_diagram(interactions_text)
    io_contracts, io_table_findings = parse_io_contracts_with_findings(interactions_text)
    crosswalk, crosswalk_table_findings = parse_owner_crosswalk_with_findings(matrix_text)

    findings: list[Finding] = list(parse_findings) + io_table_findings + crosswalk_table_findings
    if not components and not parse_findings:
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
            has_owner = _has_valid_owner(primary_owner, boundary)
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
