#!/usr/bin/env python3
"""Adversarial unit tests for Issue #1146 ContextVersion same-Context parent lineage contract."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_context_parent_lineage_contract import (  # noqa: E402
    AuthoritativeContextStore,
    ContextChangeSet,
    ContextHead,
    ContextVersionRecord,
    ParentLineageError,
    check_contract_docs,
    validate_replay_chain,
)


class TestContextParentLineageContract(unittest.TestCase):
    def test_commit_rejects_parent_from_other_context(self) -> None:
        """Exact red case from Issue #1146: forged ContextHead for B pointing to A's version."""
        store = AuthoritativeContextStore()
        v_a1 = store.commit_change_set(
            ContextHead(context_id="ctx-A", version=None, sequence=0),
            ContextChangeSet(
                context_id="ctx-A",
                base_version=None,
                new_version_id="V-A1",
                idempotency_key="k-a1",
            ),
        )
        self.assertEqual(v_a1.sequence, 1)

        forged_head_b = ContextHead(context_id="ctx-B", version="V-A1", sequence=1)
        forged_cs_b = ContextChangeSet(
            context_id="ctx-B",
            base_version="V-A1",
            new_version_id="V-B2",
            idempotency_key="k-b2",
        )

        with self.assertRaises(ParentLineageError) as ctx:
            store.commit_change_set(forged_head_b, forged_cs_b)

        self.assertEqual(ctx.exception.code, "CROSS_CONTEXT_PARENT_VERSION")
        # Zero side effects: Context B has no head, V-B2 is not persisted, idempotency untouched
        self.assertNotIn("ctx-B", store.heads)
        self.assertNotIn("V-B2", store.versions)
        self.assertNotIn(("ctx-B", "k-b2"), store.idempotency_log)

    def test_valid_genesis_and_same_context_successor_chain(self) -> None:
        store = AuthoritativeContextStore()
        v1 = store.commit_change_set(
            ContextHead(context_id="ctx-A", version=None, sequence=0),
            ContextChangeSet("ctx-A", None, "V-A1", "k1"),
        )
        v2 = store.commit_change_set(
            ContextHead(context_id="ctx-A", version="V-A1", sequence=1),
            ContextChangeSet("ctx-A", "V-A1", "V-A2", "k2"),
        )
        v3 = store.commit_change_set(
            ContextHead(context_id="ctx-A", version="V-A2", sequence=2),
            ContextChangeSet("ctx-A", "V-A2", "V-A3", "k3"),
        )
        self.assertEqual((v1.parent_version_id, v1.sequence), (None, 1))
        self.assertEqual((v2.parent_version_id, v2.sequence), ("V-A1", 2))
        self.assertEqual((v3.parent_version_id, v3.sequence), ("V-A2", 3))
        self.assertEqual(store.heads["ctx-A"].version, "V-A3")

    def test_rejects_missing_parent_version(self) -> None:
        store = AuthoritativeContextStore()
        with self.assertRaises(ParentLineageError) as ctx:
            store.commit_change_set(
                ContextHead(context_id="ctx-A", version="V-MISSING", sequence=1),
                ContextChangeSet("ctx-A", "V-MISSING", "V-A2", "k-missing"),
            )
        self.assertEqual(ctx.exception.code, "PARENT_VERSION_NOT_FOUND")
        self.assertEqual(store.idempotency_log, {})

    def test_rejects_wrong_sequence_and_stale_head(self) -> None:
        store = AuthoritativeContextStore()
        store.commit_change_set(
            ContextHead("ctx-A", None, 0),
            ContextChangeSet("ctx-A", None, "V-A1", "k1"),
        )
        store.commit_change_set(
            ContextHead("ctx-A", "V-A1", 1),
            ContextChangeSet("ctx-A", "V-A1", "V-A2", "k2"),
        )

        # Wrong caller head sequence
        with self.assertRaises(ParentLineageError) as ctx_seq:
            store.commit_change_set(
                ContextHead("ctx-A", "V-A2", 5),
                ContextChangeSet("ctx-A", "V-A2", "V-A3", "k3-badseq"),
            )
        self.assertEqual(ctx_seq.exception.code, "PARENT_SEQUENCE_MISMATCH")

        # Stale head (pointing to V-A1 when authoritative head is V-A2)
        with self.assertRaises(ParentLineageError) as ctx_stale:
            store.commit_change_set(
                ContextHead("ctx-A", "V-A1", 1),
                ContextChangeSet("ctx-A", "V-A1", "V-A3-fork", "k3-stale"),
            )
        self.assertEqual(ctx_stale.exception.code, "STALE_CONTEXT_HEAD")
        self.assertEqual(store.heads["ctx-A"].version, "V-A2")

    def test_rejects_invalid_genesis_and_head_base_mismatch(self) -> None:
        store = AuthoritativeContextStore()
        with self.assertRaises(ParentLineageError) as ctx_gen:
            store.commit_change_set(
                ContextHead("ctx-A", None, 1),
                ContextChangeSet("ctx-A", None, "V-A1", "k1"),
            )
        self.assertEqual(ctx_gen.exception.code, "INVALID_GENESIS_PARENT")

        with self.assertRaises(ParentLineageError) as ctx_mis:
            store.commit_change_set(
                ContextHead("ctx-A", "V-A1", 1),
                ContextChangeSet("ctx-A", "V-A9", "V-A2", "k2"),
            )
        self.assertEqual(ctx_mis.exception.code, "HEAD_BASE_VERSION_MISMATCH")

    def test_replay_enforces_same_context_parent_and_contiguity(self) -> None:
        valid_records = [
            ContextVersionRecord("V-A1", "ctx-A", None, 1),
            ContextVersionRecord("V-B1", "ctx-B", None, 1),
            ContextVersionRecord("V-A2", "ctx-A", "V-A1", 2),
        ]
        heads = validate_replay_chain(valid_records)
        self.assertEqual(heads["ctx-A"].version, "V-A2")
        self.assertEqual(heads["ctx-B"].version, "V-B1")

        # Cross-Context splice during replay after restart MUST fail closed
        spliced = [
            ContextVersionRecord("V-A1", "ctx-A", None, 1),
            ContextVersionRecord("V-B2", "ctx-B", "V-A1", 2),
        ]
        with self.assertRaises(ParentLineageError) as ctx_splice:
            validate_replay_chain(spliced)
        self.assertEqual(ctx_splice.exception.code, "CROSS_CONTEXT_PARENT_VERSION")

        # Non-contiguous sequence during replay MUST fail closed
        gapped = [
            ContextVersionRecord("V-A1", "ctx-A", None, 1),
            ContextVersionRecord("V-A3", "ctx-A", "V-A1", 3),
        ]
        with self.assertRaises(ParentLineageError) as ctx_gap:
            validate_replay_chain(gapped)
        self.assertEqual(ctx_gap.exception.code, "PARENT_SEQUENCE_MISMATCH")

        # Genesis with non-null parent MUST fail closed
        bad_genesis = [
            ContextVersionRecord("V-A1", "ctx-A", "V-OTHER", 1),
        ]
        with self.assertRaises(ParentLineageError) as ctx_bad_gen:
            validate_replay_chain(bad_genesis)
        self.assertEqual(ctx_bad_gen.exception.code, "INVALID_GENESIS_PARENT")

    def test_repository_bilingual_contract_docs_conform(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        self.assertEqual(check_contract_docs(repo_root), [])


if __name__ == "__main__":
    unittest.main()
