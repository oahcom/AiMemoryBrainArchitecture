Track CJ56 domain-model convergence for Issue #1159 ([DOMAIN MODEL] Define immutable Relation revision identity and exact historical references) on oahcom/AiMemoryBrainArchitecture targeting release/2026-12-12:

1. Branch from latest origin/release/2026-12-12 (6981b9e68e08f44008cd4b823d2a2f4e0d14cde4) in isolated worktree /home/ubuntu/.worktrees/wt-cj56-1159.
2. Author standalone domain-model specification and synchronized bilingual mirrors with 0 cross-PR file overlap against all active release/2026-12-12 OPEN PRs:
   - 02-domain-model/relation-revision-identity-and-historical-reference-contract.md
   - docs/en/02-domain-model/relation-revision-identity-and-historical-reference-contract.md
   - docs/zh-CN/02-domain-model/relation-revision-identity-and-historical-reference-contract.md
3. Capture all 5 points of Owner Decision D-1 (stable RelationRef vs immutable RelationRevision/RelationRevisionRef, identity vs immutable state split, parent_revision_ref + expected-version concurrency + no in-place reinstatement, exact RelationRevisionRef pinning in MemoryVersion vs separate live-head field, canonical versioned object reconciliation for Entity/Relation/Provenance/ConflictSet), provenance/authorization/Forget traversal integration, and binding conformance invariants including relation_revision_rejects_stale_expected_head.
4. Claim independent 1-to-1 Work Item AID-2027-1062 via scripts/ci/claim_work_item.py and add its 3-file bundle (manifest.yaml, prompt-v1.md, session-evidence.md).
5. Strictly preserve 0 changes to crates/** and 14-ai-development/work-items/INDEX.md.
6. Verify all local CI gates pass with 0 self-violations, push via SSH remote, open non-Draft PR targeting release/2026-12-12, and bind PR_BOUND via scripts/ci/bind_claim_to_pull_request.py.
