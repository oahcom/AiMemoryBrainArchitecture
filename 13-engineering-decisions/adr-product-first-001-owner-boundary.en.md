---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# ADR-PRODUCT-FIRST-001: Product Research Domain Owner Boundary, Disposition Inventory & Conformance Gate (CF-016)

- **Tracking Issue:** `#3106` (Refs `#1865`, `CF-016` in `docs/architecture-convergence/ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md`)
- **Chinese counterpart:** [adr-product-first-001-owner-boundary.md](adr-product-first-001-owner-boundary.md)
- **Decision Status:** **Candidate / Draft — Pending Joint Product Owners & Architecture Governance Ratification** (does not approve any external product for production architecture)
- **Scope:** Pure architecture governance (`0 crates/**`, `0 scripts/ci/**`). Inventories all 7 documents under `docs/research/product-first/` and defines the fail-closed admission boundary between product research and normative Brain architecture.

## 1. Non-Delegable Authority & Applicability Boundary

1. **Product research is strictly non-normative:** All 7 files under `docs/research/product-first/` (Sessions 01–06 and `PRODUCT-FIRST-001-INTEGRATION-REVIEW.md`), merged non-normative historical research PRs `#74`–`#79` (merged 2026-11-17), and non-normative report PR `#89` are desk-research inputs only. They MUST NOT be cited as approved architecture, frozen technology choices, or Brain authority.
2. **Brain semantic authorities remain non-delegable:** Canonical Truth, Fact/Claim provenance, Lifecycle/Forget governance, monotonic Fence authority (Owner D), and security/authorization adjudication (Owner I) MUST remain Brain-owned regardless of any external product wrapped behind an adapter.
3. **Fail-closed product admission rule:** No external product, library, or managed service may advance from `CANDIDATE` / `DEFERRED` to `APPROVED` unless BOTH conditions are satisfied:
   - An explicitly ratified Owner ADR pinning exact product/crate version, deployment profile applicability (`Phase 1 Local-first` vs `Phase 2+ Server`), narrow replaceable adapter boundary, fallback/exit path, and rationale; AND
   - Reproducible conformance evidence bound to a 40-character Git commit SHA (see §3).

## 2. Complete Disposition Inventory of `docs/research/product-first/` (7 Files)

| Source Document | Core Research Topic | Architecture Disposition | Target Boundary & Ratification Status |
|---|---|---|---|
| `PRODUCT-FIRST-001-INTEGRATION-REVIEW.md` | Unified build-vs-buy synthesis across Sessions 01–06 | **Converted to Candidate Boundary (this ADR) / Non-Normative Input** | Retains modular monolith + narrow adapter principle; no technology approved here (`Pending Ratification`). |
| `PRODUCT-FIRST-001-SESSION-01-MEMORY-PRODUCTS.md` | External AI memory products & temporal graphs (e.g., Graphiti) | **Archived as Non-Normative Reference / External Graph Deferred to Phase 2+** | External memory tools restricted to candidate generators or optional derived projections; never canonical truth. |
| `PRODUCT-FIRST-001-SESSION-02-DURABLE-EXECUTION.md` | Durable execution engines (SQL outbox vs Temporal / Restate / DBOS) | **Phase 1: SQL Outbox Boundary / Phase 2+: External Engines Deferred** | Phase 1 uses single-engine SQL durable work queue; Temporal/Restate/DBOS deferred until multi-host long-running orchestration is measured. |
| `PRODUCT-FIRST-001-SESSION-03-STORAGE-SEARCH.md` | Primary DB (SQLite vs PostgreSQL), lexical search (FTS5/PG FTS), vector search (pgvector/Qdrant) | **Phase 1 Aligned to Candidate `SQLiteDurabilityProfile-V1`; PostgreSQL & Vector Clusters Deferred to Phase 2+** | Storage L4 engine selection remains governed by `10-storage-consistency/storage-physical-consistency-contract.md` (`CF-007`/`CF-014`); Session 03 grants no production DB approval. |
| `PRODUCT-FIRST-001-SESSION-04-SECURITY-GOVERNANCE.md` | Policy engines (Cedar / OPA / OpenFGA) and governance controls | **Candidate (Cedar) / Deferred (OPA, OpenFGA) — Pending Security Owner I Conformance** | No PDP adoption without fail-closed wrapper, `PermissionEpoch`/Forget conformance tests, and Owner I ADR (`CF-013`). |
| `PRODUCT-FIRST-001-SESSION-05-AGENT-RUNTIME.md` | Agent runtimes (LangGraph) & MCP protocol edge | **Agent Runtime Deferred / MCP Selective Edge Only** | No Brain-owned Agent framework; MCP is edge transport only while BMCP semantics remain Owner H authority (`08-bmcp-protocol/`). |
| `PRODUCT-FIRST-001-SESSION-06-SIMPLIFICATION.md` | Deployment simplification & build-vs-buy red lines | **Converted to Candidate Boundary (this ADR)** | Zero mandatory external cache/broker/graph/vector/workflow services in Phase 1 Local-first deployment. |

## 3. Reproducible Conformance Evidence Contract

To close `CF-016` for any specific candidate product, the proposing Owner MUST attach a reproducible evidence bundle satisfying ALL five criteria:

1. **Exact Version & Commit Pinning:** Record exact upstream product/crate version, repository 40-character Git SHA, target deployment profile (`Phase 1 Local-first` or `Phase 2+ Server`), and deterministic build/test command.
2. **Normative Gate Coverage:** Demonstrate passing results against applicable repository hard gates (`rust-workspace-test`, `BMCP conformance suite (hard gate)`, `rt-gates` `RT-01`–`RT-20`, and `crate-layering`), never substituting desk research or happy-path demos.
3. **Fail-Closed & Fault-Injection Verification:** Verify fail-closed behavior under crash, timeout, unavailable dependency, stale version/epoch, and Forget suppression/reconciliation scenarios without weakening `00-governance/architecture-invariants.md`.
4. **Adapter Replaceability Proof:** Verify that domain semantics and canonical truth stay behind narrow ports so removing or swapping the external product does not alter canonical data contracts.
5. **Joint Owner Ratification Record:** Record explicit approval from affected Module Owner(s) and Architecture Governance before transitioning `CF-016` from `BLOCKED` to `CLOSED` in `ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md`.

## 4. Non-Claims

- This ADR does **not** approve Cedar, SQLite, PostgreSQL, Qdrant, Graphiti, Temporal, Restate, DBOS, OPA, OpenFGA, LangGraph, or any other external product for production deployment.
- `CF-016` remains `BLOCKED` in `ARCH-CONVERGENCE-001-CONFLICT-REGISTER.md` until human Product Owners and Architecture Governance ratify this ADR and record measured conformance runs for each adopted product.
