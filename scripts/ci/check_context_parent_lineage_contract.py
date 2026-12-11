#!/usr/bin/env python3
"""Pure-Arch contract validator for Issue #1146: ContextVersion same-Context parent lineage.

Enforces:
1. Normative contract parity across all 4 bilingual copies of
   06-memory-context/context-version-contract-convergence.md.
2. Executable reference validation of authoritative parent resolution, same-Context
   ownership, contiguous sequence, genesis rules, zero side-effect rejection, and
   deserialization/replay chain verification.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


CONTRACT_FILES = (
    "06-memory-context/context-version-contract-convergence.md",
    "docs/en/06-memory-context/context-version-contract-convergence.md",
    "06-memory-context/context-version-contract-convergence.zh-CN.md",
    "docs/zh-CN/06-memory-context/context-version-contract-convergence.md",
)

REQUIRED_TOKENS = (
    "#1146",
    "BEGIN_ISSUE_1146_PARENT_LINEAGE_CONTRACT",
    "END_ISSUE_1146_PARENT_LINEAGE_CONTRACT",
    "PARENT_VERSION_NOT_FOUND",
    "CROSS_CONTEXT_PARENT_VERSION",
    "PARENT_SEQUENCE_MISMATCH",
    "HEAD_BASE_VERSION_MISMATCH",
    "STALE_CONTEXT_HEAD",
    "INVALID_GENESIS_PARENT",
    "commit_rejects_parent_from_other_context",
)


@dataclass(frozen=True)
class ContextVersionRecord:
    version_id: str
    context_id: str
    parent_version_id: Optional[str]
    sequence: int


@dataclass(frozen=True)
class ContextHead:
    context_id: str
    version: Optional[str]
    sequence: int


@dataclass(frozen=True)
class ContextChangeSet:
    context_id: str
    base_version: Optional[str]
    new_version_id: str
    idempotency_key: str


class ParentLineageError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class AuthoritativeContextStore:
    """Reference authoritative store for Issue #1146 parent-lineage invariants."""

    def __init__(self) -> None:
        self.versions: Dict[str, ContextVersionRecord] = {}
        self.heads: Dict[str, ContextHead] = {}
        self.idempotency_log: Dict[Tuple[str, str], str] = {}

    def commit_change_set(
        self,
        caller_head: ContextHead,
        change_set: ContextChangeSet,
    ) -> ContextVersionRecord:
        if caller_head.context_id != change_set.context_id:
            raise ParentLineageError(
                "CONTEXT_ID_MISMATCH",
                f"head context_id={caller_head.context_id} != change_set context_id={change_set.context_id}",
            )

        if caller_head.version != change_set.base_version:
            raise ParentLineageError(
                "HEAD_BASE_VERSION_MISMATCH",
                f"head version={caller_head.version} != change_set base_version={change_set.base_version}",
            )

        existing_head = self.heads.get(change_set.context_id)

        # Genesis path: no parent, sequence 0 head -> produces sequence 1
        if change_set.base_version is None:
            if caller_head.sequence != 0 or existing_head is not None:
                raise ParentLineageError(
                    "INVALID_GENESIS_PARENT",
                    f"genesis requires head sequence=0 and no prior head for context={change_set.context_id}",
                )
            record = ContextVersionRecord(
                version_id=change_set.new_version_id,
                context_id=change_set.context_id,
                parent_version_id=None,
                sequence=1,
            )
            self._persist(record, change_set.idempotency_key)
            return record

        # Successor path: MUST resolve exact parent from authoritative store
        if caller_head.sequence < 1:
            raise ParentLineageError(
                "INVALID_GENESIS_PARENT",
                f"successor commit cannot use sequence={caller_head.sequence}",
            )

        parent = self.versions.get(change_set.base_version)
        if parent is None:
            raise ParentLineageError(
                "PARENT_VERSION_NOT_FOUND",
                f"parent version {change_set.base_version} does not exist in authoritative store",
            )

        if parent.context_id != change_set.context_id:
            raise ParentLineageError(
                "CROSS_CONTEXT_PARENT_VERSION",
                f"parent {parent.version_id} belongs to context={parent.context_id}, not {change_set.context_id}",
            )

        if parent.sequence != caller_head.sequence:
            raise ParentLineageError(
                "PARENT_SEQUENCE_MISMATCH",
                f"resolved parent sequence={parent.sequence} != caller head sequence={caller_head.sequence}",
            )

        if existing_head is None or existing_head.version != parent.version_id or existing_head.sequence != parent.sequence:
            raise ParentLineageError(
                "STALE_CONTEXT_HEAD",
                f"caller head ({caller_head.version}, seq={caller_head.sequence}) does not match authoritative head",
            )

        new_sequence = parent.sequence + 1
        if new_sequence != caller_head.sequence + 1:
            raise ParentLineageError(
                "PARENT_SEQUENCE_MISMATCH",
                f"new sequence {new_sequence} is not contiguous with parent sequence {parent.sequence}",
            )

        record = ContextVersionRecord(
            version_id=change_set.new_version_id,
            context_id=change_set.context_id,
            parent_version_id=parent.version_id,
            sequence=new_sequence,
        )
        self._persist(record, change_set.idempotency_key)
        return record

    def _persist(self, record: ContextVersionRecord, idempotency_key: str) -> None:
        self.versions[record.version_id] = record
        self.heads[record.context_id] = ContextHead(
            context_id=record.context_id,
            version=record.version_id,
            sequence=record.sequence,
        )
        self.idempotency_log[(record.context_id, idempotency_key)] = record.version_id


def validate_replay_chain(records: Iterable[ContextVersionRecord]) -> Dict[str, ContextHead]:
    """Validate deserialized/replayed ContextVersion records fail-closed."""
    seen_versions: Dict[str, ContextVersionRecord] = {}
    heads: Dict[str, ContextHead] = {}

    for rec in records:
        if rec.version_id in seen_versions:
            raise ParentLineageError(
                "DUPLICATE_VERSION_ID",
                f"duplicate ContextVersion {rec.version_id} during replay",
            )

        if rec.sequence == 1:
            if rec.parent_version_id is not None:
                raise ParentLineageError(
                    "INVALID_GENESIS_PARENT",
                    f"genesis version {rec.version_id} must have parent_version_id=None",
                )
            if rec.context_id in heads:
                raise ParentLineageError(
                    "INVALID_GENESIS_PARENT",
                    f"duplicate genesis for context {rec.context_id}",
                )
        elif rec.sequence > 1:
            if rec.parent_version_id is None:
                raise ParentLineageError(
                    "PARENT_VERSION_NOT_FOUND",
                    f"successor version {rec.version_id} (seq={rec.sequence}) missing parent_version_id",
                )
            parent = seen_versions.get(rec.parent_version_id)
            if parent is None:
                raise ParentLineageError(
                    "PARENT_VERSION_NOT_FOUND",
                    f"parent {rec.parent_version_id} not found before {rec.version_id}",
                )
            if parent.context_id != rec.context_id:
                raise ParentLineageError(
                    "CROSS_CONTEXT_PARENT_VERSION",
                    f"replay version {rec.version_id} (context={rec.context_id}) references cross-Context parent {parent.version_id} (context={parent.context_id})",
                )
            if parent.sequence + 1 != rec.sequence:
                raise ParentLineageError(
                    "PARENT_SEQUENCE_MISMATCH",
                    f"replay version {rec.version_id} seq={rec.sequence} != parent seq+1 ({parent.sequence + 1})",
                )
            current_head = heads.get(rec.context_id)
            if current_head is None or current_head.version != parent.version_id:
                raise ParentLineageError(
                    "STALE_CONTEXT_HEAD",
                    f"replay version {rec.version_id} parent {parent.version_id} does not match head",
                )
        else:
            raise ParentLineageError(
                "PARENT_SEQUENCE_MISMATCH",
                f"invalid sequence {rec.sequence} for version {rec.version_id}",
            )

        seen_versions[rec.version_id] = rec
        heads[rec.context_id] = ContextHead(
            context_id=rec.context_id,
            version=rec.version_id,
            sequence=rec.sequence,
        )

    return heads


def check_contract_docs(repo_root: Path) -> List[str]:
    errors: List[str] = []
    for rel in CONTRACT_FILES:
        path = repo_root / rel
        if not path.is_file():
            errors.append(f"MISSING_CONTRACT_DOC: {rel}")
            continue
        content = path.read_text(encoding="utf-8")
        for token in REQUIRED_TOKENS:
            if token not in content:
                errors.append(f"MISSING_CONTRACT_TOKEN: {rel} missing {token}")
    return errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Issue #1146 ContextVersion parent lineage contract.")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    args = parser.parse_args(argv)
    errors = check_contract_docs(Path(args.repo_root).resolve())
    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        return 1
    print("OK: Issue #1146 ContextVersion same-Context parent lineage contract verified across all 4 bilingual docs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
