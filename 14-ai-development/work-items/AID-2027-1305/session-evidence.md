---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1305/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-15"
      last_verification_note: "Records worker-session provenance, 6-question engineering gate, and local validator evidence for Issue #4243 (SSOT-2) under AID-2027-1305; not Owner ratification, independent acceptance, or merge authorization."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Informative worker-session provenance for Issue #4243 (SSOT-2) and AID-2027-1305."
    canonical_scope_id: "ai-development/AID-2027-1305-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4243"
      - "ssot-2"
      - "aid-2027-1305"
      - "crypto-canonical-arbitration"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-1305 — Arbitrate P0 pure-architecture Issue `#4243` (`[P0][Pure-Arch][SSOT-2] 底层密码学验签、密钥宽限期与规范化摘要基座三方硬冲突仲裁`) on `release/2026-12-15` (`43b500941fe155a86f46465fc9dc05131a0f5d68`) across 11 canonical contracts in `06-memory-context`, `07-agent-integration`, and `09-security-governance` and their `docs/en/` and `docs/zh-CN/` mirrors.

## Session role / use case

Pure-RMC delivery worker for Issue `#4243` targeting `release/2026-12-15` (`43b500941fe155a86f46465fc9dc05131a0f5d68`). Claimed Issue `#4243` (`comment_id: 7729344197`) and Work Item ID `AID-2027-1305` (`refs/heads/aid-claims/AID-2027-1305`, commit `2e385e87046790caa709401a356bb96743f65996`), arbitrated all four cross-domain cryptographic/canonicalization hard conflicts with fail-closed boundaries, synchronized all 11 canonical files + 11 `docs/en/` mirrors + 11 `docs/zh-CN/` mirrors with exact canonical blob SHA `Source revision` / `源版本` pins, preserved §8 JSON Schema compatibility for `06-memory-context/reference-model/test_context_delta_retention_contract.py`, and validated locally via `scripts/ci/run_gov_doc_001_step.sh` and governance/hygiene checks.

## 6-Question Engineering Gate (Issue #4243)

1. **Problem & Root Cause**: Across `06-memory-context`, `07-agent-integration`, and `09-security-governance`, four mutually exclusive low-level contracts existed: (1) `GRACE` live-request allowance, 3-way algorithm allowlist split, and 2-way key-state enum split; (2) 3-way cross-process signing framing split (`AIMBA-SIGNED-PAYLOAD` vs `0x2E` dot vs DSSE PAE) and opposite Unicode NFC rules; (3) dual-track context snapshot SHA-256 (`ContextSnapshotCanonicalization-V1` vs `aimba-ctx-snap-sha256-jcs-v1`); and (4) profile ID collision on `agent-integration/managed-region/v1+sha-256`. Without SSOT-2 arbitration, Rust/Python/JS verifiers reject each other 100%.
2. **Scope & Non-Overlap Boundary**: Pure-architecture docs only across the 11 directly conflicting contracts (+ 22 EN/ZH mirrors) and `AID-2027-1305` work-item package (36 files total). Strictly `0 crates/**`, `0 benchmarks/**`, `0 *.rs`, `0 Cargo.*`, and zero modifications to `phase1-stateless-authorization-ruling-and-adr.md`, `scope-and-revocation-policy.md`, `principal-actor-and-authorization-contract.md`, or `09-security-governance/README.md`.
3. **Key Arbitration Decisions & Fail-Closed Boundaries**:
   - **Conflict 1 (Owner I)**: Sole Phase 1 `GRACE` policy = `ACTIVE`-only on `LIVE_CREDENTIAL` (`GRACE` rejected via `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `V6`; `GRACE` permitted solely on offline historical archive/recovery replay under all 3 `V7` conditions); sole algorithm allowlist = `{Ed25519, ECDSA-P256-SHA256}` (superseding `EdDSA`/`ES256`/`PS256`/`EcdsaP256Fixed`); sole key-state enum = `{ACTIVE, GRACE, RETIRED, REVOKED}` (superseding `GRACE_VERIFY_ONLY`/`EMERGENCY_REVOKED`).
   - **Conflict 2 (Owner I)**: Layer A (`AIMBA-TRUST-CHAIN`, `v: 1`) = sole binary length-prefixed frame `AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload` (superseding `SEC20-06` `0x2E` dot framing); Layer B (DSSE PAE + in-toto `Statement/v1`) = strictly scoped to `SEC13-04` Forget attestations, disjoint from Layer A; zero implicit Unicode normalization on all signing inputs and canonical digests, confining NFC strictly to ephemeral retrieval coalescing keys (`#3880`).
   - **Conflict 3 (Owner G)**: `ContextSnapshotCanonicalization-V1` frozen as sole Phase 1 Local-First MVCC Snapshot Integrity Digest (31-slot binary frame, 819-byte vector `2c4c3b70f418555d8a3671d7ce0e065c3fac4e4274f0a8c41770f4eb08a27c7a`; Forget-fence via `ContextReadFence.forget_fence_cursor`); `aimba-ctx-snap-sha256-jcs-v1` strictly scoped as Cross-Runtime Delta-Fallback & Forget-Fence Projection Digest (`CANDIDATE / NON-GRADUATED`); cross-profile substitution fails closed.
   - **Conflict 4 (Owner C)**: `applied-evidence-contract.md` §AE-02-01A retains sole exclusive ownership of `agent-integration/managed-region/v1+sha-256`; `PG4-03` (`managed-region-canonical-stream-and-boundary-lease-contract.md`) upgraded to `agent-integration/managed-region/v2-jcs-framed+sha-256` with prior `v1+sha-256` reuse marked `SUPERSEDED`.
4. **Invariants & Test Coupling Preserved**: Preserves `I-01`–`I-24` without introducing new invariant IDs; preserves §8 JSON Schema in `context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` so `06-memory-context/reference-model/test_context_delta_retention_contract.py` passes unmodified; every modified/new file strictly `< 1,000` lines.
5. **Verification & Evidence Plan**: Run `bash scripts/ci/run_gov_doc_001_step.sh`, `check_work_item_manifest_schema.py`, `check_work_item_registry.py`, `check_manifest_blob_pins.py`, `check_manifest_base_pointers.py`, `check_prompt_commit_trace.py`, `check_bilingual_docs.py`, `check_approved_status_provenance.py`, and `check_repository_hygiene.py`, plus GitHub Actions `app_id=15368` technical CI on the PR.
6. **Residual Risks & Downstream Handoff**: Candidate contracts remain `Draft / Unverified` pending Owner C/G/I formal ratification and downstream runtime implementation (`NOT RUN`, `rust-impl-out-of-scope`).

## Session identity

implementing_ai_session: NOT_AVAILABLE

- `session_reference_status`: `NOT_RECORDED`.
- The execution interface did not expose a stable session identifier; no unrelated identifier is substituted.

## Actual AI input

The exact task prompt supplied for this worker session is preserved verbatim in `14-ai-development/work-items/AID-2027-1305/prompt-v1.md` and below.

```text
Arbitrate P0 pure-architecture Issue #4243 ([P0][Pure-Arch][SSOT-2] 底层密码学验签、密钥宽限期与规范化摘要基座三方硬冲突仲裁) on oahcom/AiMemoryBrainArchitecture against origin/release/2026-12-15 (7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22) on branch docs/iss4243-ssot2-crypto-canonical-arbitration with strictly 0 crates/**, 0 benchmarks/**, 0 *.rs, 0 Cargo.*, every modified/new file strictly < 1,000 lines, and full EN/ZH bilingual parity. Arbitrate all four hard conflicts across 06-memory-context, 07-agent-integration, and 09-security-governance (and their docs/en and docs/zh-CN mirrors with exact canonical blob SHA Source revision pins): (1) freeze sole Phase 1 GRACE policy (ACTIVE-only on LIVE_CREDENTIAL, GRACE restricted to offline historical archive/recovery replay under V7), sole algorithm allowlist {Ed25519, ECDSA-P256-SHA256}, and sole key-state enum {ACTIVE, GRACE, RETIRED, REVOKED}; (2) freeze Layer A AIMBA-TRUST-CHAIN binary length-prefixed framing AIMBA-SIGNED-PAYLOAD || 0x00 || u32_be(len(hdr)) || hdr || u64_be(len(payload)) || payload (superseding SEC20-06 0x2E dot framing) strictly disjoint from Layer B DSSE PAE + in-toto Statement/v1 Forget attestations, and freeze zero implicit Unicode normalization on signing inputs and canonical digests while confining NFC strictly to ephemeral retrieval coalescing keys; (3) freeze layered role separation between ContextSnapshotCanonicalization-V1 (Phase 1 Local-First MVCC Snapshot Integrity Digest, immutable 31-slot binary frame and 819-byte test vector) and aimba-ctx-snap-sha256-jcs-v1 (Cross-Runtime Delta-Fallback & Forget-Fence Projection Digest, CANDIDATE / NON-GRADUATED); and (4) retain exclusive ownership of agent-integration/managed-region/v1+sha-256 in applied-evidence-contract.md §AE-02-01A and upgrade PG4-03 managed-region-canonical-stream-and-boundary-lease-contract.md to agent-integration/managed-region/v2-jcs-framed+sha-256 (marking prior v1+sha-256 reuse SUPERSEDED). Claim #4243 and AID-2027-1305, archive prompt-v1.md, session-evidence.md (with 6-question engineering gate), and manifest.yaml, pass local GOV-DOC-001 and governance validators, and open a non-Draft PR targeting release/2026-12-15 with Closes #4243 and exact 40-char base/head SHAs.
```

## AI-visible output

- Arbitrated all four SSOT-2 hard conflicts across 11 canonical contracts and their 22 `docs/en/` and `docs/zh-CN/` mirrors (`06-memory-context`: 2 contracts; `07-agent-integration`: 2 contracts; `09-security-governance`: 7 contracts), pinning exact 40-char canonical blob SHAs in every mirror's `Source revision` / `源版本` header.
- Claimed Issue `#4243` (`comment_id: 7729344197`) and `AID-2027-1305` (`refs/heads/aid-claims/AID-2027-1305`), and created `14-ai-development/work-items/AID-2027-1305/{manifest.yaml,prompt-v1.md,session-evidence.md}`.
- Verified every modified/created file is strictly `< 1,000` lines with `0 crates/**`, `0 benchmarks/**`, `0 *.rs`, and `0 Cargo.*`.

## Verification boundary

Covers the 11 canonical contracts, 22 bilingual mirrors, and `AID-2027-1305` work-item package targeting `release/2026-12-15` (`43b500941fe155a86f46465fc9dc05131a0f5d68`). Does not touch `crates/**`, `benchmarks/**`, `*.rs`, `Cargo.*`, `main`, or `oahcom/aimba-release-train`.

## Acceptance and authority

Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent review, or merge authorization.

## Final disposition

- Tracking issue: `Closes #4243`.
- Work item: `AID-2027-1305`.
- Reviewer identity: `NOT_ASSIGNED`.
- Owner approval: `NOT_RECORDED`.
