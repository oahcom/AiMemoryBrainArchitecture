#!/usr/bin/env python3
"""Pure Python stdlib batch migration tool for v65 stock documentation."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

DEFAULT_STEWARD = "user-authorized operator (delegated by account owner)"
ALLOWED_STEWARDS: Tuple[str, ...] = (
    "user-authorized operator (delegated by account owner)",
    "Architecture Governance",
    "USER-PRINCIPAL-DELEGATED",
)
STATUS_LINE_RE = re.compile(r"^[ \t]*-\s*Status:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
LIFECYCLE_MAP: Dict[str, str] = {
    "active": "active", "approved": "active", "decided": "active", "canonical": "active", "published": "active",
    "draft": "draft", "wip": "draft", "in-progress": "draft", "in progress": "draft", "proposed": "draft",
    "under review": "under-review", "under-review": "under-review", "review": "under-review",
    "deprecated": "deprecated", "superseded": "deprecated", "obsolete": "deprecated",
    "archived": "archived", "archive": "archived", "historical": "archived", "historical-archive": "archived",
}


@dataclass(frozen=True)
class SnapshotEntry:
    path: str
    sha256: str


@dataclass(frozen=True)
class BaselineSnapshot:
    name: str
    baseline_commit_sha: str
    entries: Tuple[SnapshotEntry, ...]

    @property
    def paths(self) -> Set[str]:
        return {entry.path for entry in self.entries}


@dataclass
class GapReport:
    missing_frontmatter_with_status: List[str] = field(default_factory=list)
    missing_steward: List[str] = field(default_factory=list)
    unclassified: List[str] = field(default_factory=list)

    def to_counts(self) -> Dict[str, int]:
        return {
            "missing_frontmatter_with_status": len(self.missing_frontmatter_with_status),
            "missing_steward": len(self.missing_steward),
            "unclassified": len(self.unclassified),
        }

    def total_gaps(self) -> int:
        return len(self.missing_frontmatter_with_status) + len(self.missing_steward) + len(self.unclassified)


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_snapshot(snapshot_path: Path, name: str) -> BaselineSnapshot:
    raw = json.loads(snapshot_path.read_text(encoding="utf-8"))
    commit_sha = raw["baseline_commit_sha"].strip()
    entries = tuple(SnapshotEntry(path=Path(item["path"]).as_posix(), sha256=item["sha256"].lower()) for item in raw["entries"])
    return BaselineSnapshot(name=name, baseline_commit_sha=commit_sha, entries=entries)


def _strip_yaml_quotes(value: str) -> str:
    v = value.strip()
    if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
        return v[1:-1]
    return v


def _format_yaml_scalar(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def split_frontmatter(text: str) -> Tuple[Optional[str], str, str]:
    line_ending = "\r\n" if "\r\n" in text else "\n"
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None, text, line_ending
    return match.group(1), text[match.end():], line_ending


def parse_document_metadata(fm_body: Optional[str]) -> Dict[str, str]:
    if fm_body is None:
        return {}
    lines = fm_body.splitlines()
    in_doc_meta = False
    base_indent: Optional[int] = None
    result: Dict[str, str] = {}
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if not in_doc_meta:
            if indent == 0 and re.match(r"^document_metadata\s*:\s*(#.*)?$", stripped):
                in_doc_meta = True
                base_indent = None
            continue
        if indent == 0:
            break
        if base_indent is None:
            base_indent = indent
        if indent < base_indent:
            break
        if indent > base_indent:
            continue
        kv_match = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", stripped)
        if kv_match:
            key, raw_val = kv_match.group(1), kv_match.group(2)
            if raw_val and not (raw_val.startswith('"') or raw_val.startswith("'")):
                raw_val = raw_val.split(" #", 1)[0].strip()
            result[key] = _strip_yaml_quotes(raw_val)
    return result


def extract_body_status(body: str) -> Optional[str]:
    match = STATUS_LINE_RE.search(body)
    if not match:
        return None
    return match.group(1).strip().strip("`*_ ").strip() or None


def normalize_lifecycle(raw_status: Optional[str], default: str = "active") -> str:
    if not raw_status:
        return default
    cleaned = re.sub(r"\s+", " ", raw_status.strip().lower())
    if cleaned in LIFECYCLE_MAP:
        return LIFECYCLE_MAP[cleaned]
    for token, mapped in LIFECYCLE_MAP.items():
        if token in cleaned:
            return mapped
    return re.sub(r"[^a-z0-9-]+", "-", cleaned).strip("-") or default


def is_valid_steward(steward: Optional[str]) -> bool:
    return bool(steward and steward.strip() in ALLOWED_STEWARDS)


def upsert_frontmatter(text: str, updates: Dict[str, str]) -> str:
    fm_body, body, line_ending = split_frontmatter(text)
    if fm_body is None:
        lines = ["---", "document_metadata:"]
        for k, v in updates.items():
            lines.append(f"  {k}: {_format_yaml_scalar(v)}")
        lines.append("---")
        fm_block = line_ending.join(lines) + line_ending
        stripped_body = body.lstrip("\r\n")
        return f"{fm_block}{line_ending}{stripped_body}" if stripped_body else fm_block
    lines = fm_body.splitlines()
    doc_meta_idx: Optional[int] = None
    doc_meta_end: Optional[int] = None
    child_indent = "  "
    for i, line in enumerate(lines):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        if doc_meta_idx is None:
            if indent == 0 and re.match(r"^document_metadata\s*:\s*(#.*)?$", stripped):
                doc_meta_idx = i
            continue
        if not stripped or stripped.startswith("#"):
            continue
        if indent == 0:
            doc_meta_end = i
            break
        if child_indent == "  " and indent > 0:
            child_indent = " " * indent
    if doc_meta_idx is None:
        new_lines = list(lines) + ["document_metadata:"] + [f"{child_indent}{k}: {_format_yaml_scalar(v)}" for k, v in updates.items()]
        return f"---{line_ending}{line_ending.join(new_lines)}{line_ending}---{line_ending}{body}"
    if doc_meta_end is None:
        doc_meta_end = len(lines)
    existing_keys: Dict[str, int] = {}
    for i in range(doc_meta_idx + 1, doc_meta_end):
        stripped = lines[i].strip()
        if stripped and not stripped.startswith("#"):
            m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", stripped)
            if m:
                existing_keys[m.group(1)] = i
    new_lines = list(lines)
    inserted: List[str] = []
    for k, v in updates.items():
        if k in existing_keys:
            new_lines[existing_keys[k]] = f"{child_indent}{k}: {_format_yaml_scalar(v)}"
        else:
            inserted.append(f"{child_indent}{k}: {_format_yaml_scalar(v)}")
    if inserted:
        insert_at = doc_meta_end
        while insert_at > doc_meta_idx + 1 and not new_lines[insert_at - 1].strip():
            insert_at -= 1
        new_lines = new_lines[:insert_at] + inserted + new_lines[insert_at:]
    return f"---{line_ending}{line_ending.join(new_lines)}{line_ending}---{line_ending}{body}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--status-snapshot", type=Path, required=True)
    parser.add_argument("--missing-steward-snapshot", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.repo_root.resolve()
    s_snap = load_snapshot(args.status_snapshot, "status")
    m_snap = load_snapshot(args.missing_steward_snapshot, "missing_steward")
    status_would_update = 0
    steward_would_update = 0
    for e in s_snap.entries:
        p = root / e.path
        orig = p.read_text(encoding="utf-8")
        fm, body, _ = split_frontmatter(orig)
        if fm is None:
            status_would_update += 1
    for e in m_snap.entries:
        p = root / e.path
        orig = p.read_text(encoding="utf-8")
        fm, _, _ = split_frontmatter(orig)
        meta = parse_document_metadata(fm)
        if not is_valid_steward(meta.get("steward")):
            steward_would_update += 1
    print(json.dumps({"dry_run": args.dry_run, "status_95_candidates": status_would_update, "steward_350_candidates": steward_would_update}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
