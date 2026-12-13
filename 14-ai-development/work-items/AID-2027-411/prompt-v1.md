# Prompt Snapshot v1 (AID-2027-411)

Deliver Issue #3725 (`[Wave PG7-02][Owner C] Context Staging Atomic context_version Publication, S3 Notification Dedup Key Canonicalization & OD-03 Cache Economics Measurement Contract`) as a zero-collision Stage 1 standalone pure-architecture specification targeting `release/2026-12-10`.

Requirements:
1. Allocate unique `AID-2027-411` atomically on `refs/heads/aid-claims/AID-2027-411` and `refs/heads/work-item-claims`.
2. Create `07-agent-integration/context-staging-atomic-publication-and-cache-economics-contract.md` and 1:1 `docs/en/` and `docs/zh-CN/` mirrors with exact `Source revision` pinned to the Root blob SHA.
3. Enforce zero `crates/**`, zero `INDEX.md`, strictly `I-01..I-24` (zero invariants beyond I-01..I-24), and 1:1:1 Root/EN/ZH heading and RFC 2119 parity.
4. Pass all local CI gates (`check_line_endings.py`, `check_bilingual_docs.py`, `check_repository_hygiene.py`, `check_source_revision_pointers.py`, `check_document_management.py`, `pure_arch_policy`, `session_evidence.validate`, `check_pr_body_path_claims.py`).
