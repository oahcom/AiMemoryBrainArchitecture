---
title: "Pillar A–B/D/E/I Joint Architecture Sign-off"
document_type: architecture_decision_record
decision_status: Approved
approver: "Architecture Governance"
decision_date: "2026-12-01"
approved_version:
  scheme: content-hash
  value: "9e9256254d2777dd7629eb5b03aa9c07211d1dc373574a64c1a4c368b522f947"
approval_scope:
  type: Full-document
approval_applicability: Applicable-To-Current-Version
verification_status: Verified
normative_status: Normative
review_date: 2026-12-01
reviewed_repository: oahcom/AiMemoryBrainArchitecture
reviewed_baseline: 32525ce6a
supersedes_status: Draft / CANDIDATE / ADR-BLOCKED
owners:
  - B
  - D/E/Storage
  - I
---

# Pillar A–B/D/E/I Joint Architecture Sign-off

## 1. Decision

**Decision: PASS / DECIDED**

The joint review approves the architectural decisions and domain/storage/security boundaries covered by Owners B, D/E/Storage, and I, based on the landed Pillar A and Pillar B artifacts at the reviewed baseline.

## 2. Exact reviewed baseline

| Item | Reviewed value |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Branch | `origin/main` |
| Exact reviewed baseline | `32525ce6a` |
| Pillar A | PR #1880 |
| Pillar B | PR #1919 and PR #1922 |
| Review date | 2026-12-01 |

## 3. Evidence reviewed

- `crates/memory-event-store-sqlite/src/authoritative_fence.rs` (603 lines)
- `crates/memory-storage-sqlite/src/authoritative_fence.rs` (229 lines)
- `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs` (367 lines)
- `cargo test -p brain-cli` passing at baseline `32525ce6a`

## 4. Owner B — Domain Model / Fact & Claim

**Decision: PASS / DECIDED** — Fact and Claim Phase 1 and Phase 2 domain models, identity, relationships, provenance, and lifecycle boundaries are **DECIDED**.

## 5. Owner D/E/Storage — Atomic Admission and Fence

**Decision: PASS / DECIDED** — Atomic producer admission, D/I single-authority Forget Fence projection, and `AuthoritativeCanonicalFence` linearization are **DECIDED**.

## 6. Owner I — Global Forget Completion and Security Governance

**Decision: PASS / DECIDED** — Global Forget Completion policy, `PermissionEpoch` authority, and `ForgetFenceGeneration` authority are **DECIDED**.

## 7. Final joint disposition

| Owner | Responsibility | Decision |
|---|---|---|
| B | Fact & Claim Phase 1 and Phase 2 domain model | **PASS / DECIDED** |
| D/E/Storage | Atomic producer admission & `AuthoritativeCanonicalFence` linearization | **PASS / DECIDED** |
| D/E/Storage + I | Single-authority Forget Fence projection | **PASS / DECIDED** |
| I | Global Forget Completion, `PermissionEpoch`, `ForgetFenceGeneration` | **PASS / DECIDED** |

**Joint outcome: PASS — DECIDED.**
