---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: guide
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: USER-PRINCIPAL-DELEGATED
      decision_date: "2026-12-03"
      approved_version:
        scheme: content-hash
        value: "520e9b01baa6e3c1c88aea190cfd6f1fdf6a168fbee38d81270e1acbb27650dd"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 14-ai-development/governance-register/GOV-REAPPROVAL-2026-12-03-memory-compiler-context-reapproval.md
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "R53 superseded Issue #564 comment 7074302216 for the Memory Compiler reading-guide scope: the root README structured frontmatter declares normative_status: Normative, so this Non-Canonical English mirror is Normative under governance precedence. The root README's pre-existing verification note and prose at lines 23 and 74 say Informative; they remain unchanged because the root file is outside this PR scope. The mirror classification follows the root frontmatter, not those out-of-scope prose statements. The historical Issue #564 comment is unchanged. Content acceptance, independent semantic review and CI remain pending."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Compiler reading guide: architecture document navigation and source specification index"
    canonical_scope_id: memory-compiler/reading-guide
    canonical_scope_keywords:
      - reading-guide
      - document-navigation
      - source-specification-index
      - bilingual-documentation
      - architecture-reading-order
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/README.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/README.md"
---

# Memory Compiler — Reading Guide

- Document ID: E-READING-GUIDE-001
- Version: 1.2
- Stage A frozen-snapshot base: `c58878fce24528a0842b4f8887c93ddbf465b566`; source Blob: `509ea924217cde1bdd1b4241bc6e710ed7d6f371`.
- Canonical (Normative) root reading-guide source: [`04-memory-compiler/README.md`](../../../04-memory-compiler/README.md); source Blob: `87f0ad2499635b8860642719b5ed5cc3b508ba20`. This is its Non-Canonical English mirror.
- Source revision: 509ea924217cde1bdd1b4241bc6e710ed7d6f371

## Available bilingual source specifications

1. [Compiler Overview](compiler-overview.md) — pipeline, boundaries, deterministic/model-assisted stages and safety invariants.
2. [Accepted Receipt and Idempotency Contract](accepted-receipt-and-idempotency-contract.md) — durable acceptance, independent receipts, retry/replay and evidence boundaries.
3. [Compiler State and D Producer Admission](compiler-state-and-producer-admission.md) — WorkItem/Attempt/Lease identity, D registration, barrier and terminal disposition.
4. [Compiler Stage Contract](compiler-stage-contract.md) — English language mirror only; canonical root is **NOT ESTABLISHED** (E-OPEN-07). The five-stage Rust reference pipeline treats Provenance as cross-cutting, not a sixth stage.
   - Frozen-base bilingual source pins: EN Blob `6d733294232a93aa59123009d2a2801d9b83f459`; ZH-CN Blob `ad386cac5636b4ba3eaf8b93ad93afcb444e8b46` (main `c58878fce24528a0842b4f8887c93ddbf465b566`).

## Remaining core source specifications

The E branch inventory also contains Event Ingestion, Extraction/Normalization, Consolidation/Conflict Resolution, Evidence/Provenance, and Forget Fence/Derived Registration specifications. Their full bilingual companions remain pending and are tracked in [translation status](../../governance/translation-status.md).

## Architecture completion contract

The current [Compiler Overview](compiler-overview.md) §§20–28 records the Candidate IR / Canonical Schema boundary, five-stage topology, cross-cutting Provenance, D/I authority split and the #459 execution-lifecycle overlay with its in-memory recovery limits. Option A + I1 is DECIDED; B schema-freeze/consumer acceptance, D transaction/currentness/compatibility, I attestor/retention/Forget mapping and all cross-owner consumer contracts remain OPEN. The Runtime acceptance matrix is a plan only; Rust reference-crate unit tests do not constitute matrix or production integration evidence.

## Authority and status

E owns source ingestion/compilation orchestration, candidate generation, stage lineage, retries/replay and producer-side derivative evidence. D owns canonical identity/version/lifecycle and D-side Forget Fence semantics. I owns authorization/PermissionEpoch, revocation, retention and global Forget policy/completion. D/I authority checks jointly constrain protected publication. Storage/Consistency owns no semantics by default; its accountable implementation owner must be explicitly assigned.

CANDIDATE descriptions are not approved schemas. E emits neutral CandidateProposition/ExtractionIR only; it does not mint ClaimRef/ClaimRevisionRef/FactRef/FactRevisionRef or infer Fact from confidence. D owns canonical identity/revision/currentness/lifecycle and D ForgetFence; I owns authorization/PermissionEpoch, attestor authorization, retention and global Forget policy/completion. Exact B/D/I/H/Storage consumer contracts and transaction/compatibility evidence remain OPEN. No schema, DDL, public API, wire or Runtime freeze is authorized.

**Source/mirror status:** this is the Non-Canonical / Normative English mirror of the Canonical / Normative root reading guide `04-memory-compiler/README.md`; the ZH-CN file is its Non-Canonical / Normative sibling language mirror. The root file's structured frontmatter declares `normative_status: Normative`, which governs the mirror classification by governance precedence. The root README's pre-existing verification note and prose at lines 23 and 74 say Informative; those statements remain unchanged because the root file is outside this PR's authorized scope. This follow-up aligns only the mirrors and does not claim to edit or reconcile the root prose. R53 superseded the contrary reading-guide classification in Issue #564 comment 7074302216; that historical comment remains unchanged. The normative specifications have separate canonical root sources.

## Phase 3.* Per-File Authority Tiered Index (32 Files / 16 EN-ZH Pairs)

All 32 `phase-3.*` files (16 EN `.md` + 16 `.zh-CN.md`) reside exclusively under `04-memory-compiler/`; no copies exist under `docs/en/04-memory-compiler/` or `docs/zh-CN/04-memory-compiler/`. No historical file is deleted, no blanket downgrade is applied, and no Phase 5/6 normative layer is introduced.

- **Normative Root (controlling core specifications, non-`phase-3.*`):** `04-memory-compiler/compiler-overview.md`, `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`, `04-memory-compiler/compiler-state-and-producer-admission.md`, `04-memory-compiler/extraction-and-normalization.md`, `04-memory-compiler/forget-fence-and-derived-registration.md`, `04-memory-compiler/module-baseline-and-redlines.md`, and `04-memory-compiler/phase-1-event-store-contract.md`. None of the 32 `phase-3.*` files override these Normative Roots or establish runtime/production integration evidence.
- **Mirror-Only / Pending Canonical Root (E-OPEN-07):** canonical root `04-memory-compiler/compiler-stage-contract.md` is **NOT ESTABLISHED**. The following language mirrors are informational only and do not establish or replace the canonical root: [English mirror](compiler-stage-contract.md), [Simplified Chinese mirror](../../zh-CN/04-memory-compiler/compiler-stage-contract.md). The root-source gap remains registered under `E-DEV-05` / `E-OPEN-07`.
- **Active Candidate (6 pairs / 12 files):** Engineering proposals, reference-model mappings, and convergence contracts that remain open for cross-owner/Owner ratification or unverified in runtime.
- **Historical Decision Record (2 pairs / 4 files):** Recorded joint architecture and defect-closure decisions preserved for audit traceability; normative state transitions defer to current Normative Roots.
- **Pending Owner Acceptance (8 pairs / 16 files):** Delegated or role-simulated E-boundary acceptance and exact review records awaiting independent human Owner acceptance and canonical placement.
- **Superseded Scope (clause-level only; 0 files wholesale-superseded or deleted):**
  1. Earlier Phase 3.5 candidate wording is superseded where `phase-3.6-*` E-owned publication/dependency protocols tighten enforcement (recorded in `04-memory-compiler/decision-change-log.md` §Phase 3.6).
  2. Split Phase-B/Phase-C wording in JF-10 candidate v1 is superseded by `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` (JF-10 v2 single I policy domain).
  3. Earlier §3.7 EventRef-only ingress wording is superseded inside `phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.md` in favor of D's controlling §3.2 admission rule.
  4. Historical state labels referenced in `phase-3.6-joint-producer-publication-decision.md` are superseded for normative state transitions by `04-memory-compiler/compiler-state-and-producer-admission.md` §2.

| EN File (`04-memory-compiler/`) | ZH-CN Mirror (`04-memory-compiler/`) | Authority Tier | Empirical Status & Scope | EN/ZH Single Canonical Source Mapping |
|---|---|---|---|---|
| [`phase-3.6-producer-publication-conformance.md`](../../../04-memory-compiler/phase-3.6-producer-publication-conformance.md) | [`phase-3.6-producer-publication-conformance.zh-CN.md`](../../../04-memory-compiler/phase-3.6-producer-publication-conformance.zh-CN.md) | Active Candidate | DESIGN CONTRACT COMPLETE / IMPLEMENTATION NOT VERIFIED (E producer work, staging, dependency registration, publish, receipts, F handoff) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.2-jf10-cross-authority-recovery-protocol.md`](../../../04-memory-compiler/phase-3.6.2-jf10-cross-authority-recovery-protocol.md) | [`phase-3.6.2-jf10-cross-authority-recovery-protocol.zh-CN.md`](../../../04-memory-compiler/phase-3.6.2-jf10-cross-authority-recovery-protocol.zh-CN.md) | Active Candidate | DE-S ENGINEERING PROPOSAL / CANDIDATE (JF-10 v2 single I policy domain; supersedes split Phase-B/Phase-C wording in JF-10 candidate v1) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.2-jf10-reference-model-consumption.md`](../../../04-memory-compiler/phase-3.6.2-jf10-reference-model-consumption.md) | [`phase-3.6.2-jf10-reference-model-consumption.zh-CN.md`](../../../04-memory-compiler/phase-3.6.2-jf10-reference-model-consumption.zh-CN.md) | Active Candidate | REFERENCE-MODEL MAPPING / OWNER REVIEW REQUIRED (logical stable identity and retry semantics only; not production E implementation) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.md`](../../../04-memory-compiler/phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.md) | [`phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.zh-CN.md`](../../../04-memory-compiler/phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.zh-CN.md) | Active Candidate | E-local semantic proposal (D/E/Storage publication gate and cross-owner schemas OPEN / NOT VERIFIED; internal clause supersedes earlier §3.7 EventRef-only ingress wording in favor of D §3.2) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.8-e-publication-orchestration-retry-recovery-contract.md`](../../../04-memory-compiler/phase-3.8-e-publication-orchestration-retry-recovery-contract.md) | [`phase-3.8-e-publication-orchestration-retry-recovery-contract.zh-CN.md`](../../../04-memory-compiler/phase-3.8-e-publication-orchestration-retry-recovery-contract.zh-CN.md) | Active Candidate | E-role proposal (D/I/Storage exact APIs and independent Owner approval OPEN) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md`](../../../04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md) | [`phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.zh-CN.md`](../../../04-memory-compiler/phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.zh-CN.md) | Active Candidate | Approved (Normative Design) / Unverified / Non-Canonical convergence contract aligned to BMCP 1.2.17 (does not replace module `08-bmcp-protocol` authority) | Both EN and ZH-CN are Non-Canonical and Unverified (`08-bmcp-protocol` retains the authoritative DECIDED Phase 1 baseline for BMCP Unified 1.2.17; canonical-current remains NOT DECLARED); EN = primary E-domain source, ZH-CN = Non-Canonical mirror |
| [`phase-3.6-joint-producer-publication-decision.md`](../../../04-memory-compiler/phase-3.6-joint-producer-publication-decision.md) | [`phase-3.6-joint-producer-publication-decision.zh-CN.md`](../../../04-memory-compiler/phase-3.6-joint-producer-publication-decision.zh-CN.md) | Historical Decision Record | JOINT ARCHITECTURE DECISION RECORDED / IMPLEMENTATION NOT VERIFIED (2026-11-16 delegated DE-S Joint Architect; normative work/publication transitions defer to `compiler-state-and-producer-admission.md` §2) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.1-joint-defect-closure-e-addendum.md`](../../../04-memory-compiler/phase-3.6.1-joint-defect-closure-e-addendum.md) | [`phase-3.6.1-joint-defect-closure-e-addendum.zh-CN.md`](../../../04-memory-compiler/phase-3.6.1-joint-defect-closure-e-addendum.zh-CN.md) | Historical Decision Record | JOINT SEMANTIC DECISIONS RECORDED / IMPLEMENTATION NOT VERIFIED (E producer registration, frozen `OutputManifestVersion`, inventory-seal addendum) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6-bih-identity-consumer-acceptance.md`](../../../04-memory-compiler/phase-3.6-bih-identity-consumer-acceptance.md) | [`phase-3.6-bih-identity-consumer-acceptance.zh-CN.md`](../../../04-memory-compiler/phase-3.6-bih-identity-consumer-acceptance.zh-CN.md) | Pending Owner Acceptance | DESIGN-LEVEL ACCEPTANCE RECORDED / RUNTIME CONFORMANCE NOT VERIFIED (BIH36-JD-01..17; I governance approvals remain GOVERNANCE-BLOCKED) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.md`](../../../04-memory-compiler/phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.md) | [`phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.zh-CN.md`](../../../04-memory-compiler/phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH ENUMERATED CONDITIONS — E PRODUCER LIFECYCLE ONLY (2026-11-17 delegated E-boundary review; independent Owner acceptance pending) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.3-e-coc-durable-protocol-acceptance.md`](../../../04-memory-compiler/phase-3.6.3-e-coc-durable-protocol-acceptance.md) | [`phase-3.6.3-e-coc-durable-protocol-acceptance.zh-CN.md`](../../../04-memory-compiler/phase-3.6.3-e-coc-durable-protocol-acceptance.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH E-OWNED PRODUCER LIFECYCLE CONDITIONS (delegated E-boundary acceptance; independent Owner acceptance pending) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.4-e-prepared-participant-gid-producer-acceptance.md`](../../../04-memory-compiler/phase-3.6.4-e-prepared-participant-gid-producer-acceptance.md) | [`phase-3.6.4-e-prepared-participant-gid-producer-acceptance.zh-CN.md`](../../../04-memory-compiler/phase-3.6.4-e-prepared-participant-gid-producer-acceptance.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH E-OWNED PRODUCER LIFECYCLE CONDITIONS (JF-10 prepared participant / GID producer boundary; Owner acceptance pending) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.6.5-e-restore-reconciliation-consumer-acceptance.md`](../../../04-memory-compiler/phase-3.6.5-e-restore-reconciliation-consumer-acceptance.md) | [`phase-3.6.5-e-restore-reconciliation-consumer-acceptance.zh-CN.md`](../../../04-memory-compiler/phase-3.6.5-e-restore-reconciliation-consumer-acceptance.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH E PRODUCER / PUBLICATION RESTORE GATES (restore reconciliation consumer boundary; Owner acceptance pending) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.8.2-e-recovery-join-orchestration-exact-review.md`](../../../04-memory-compiler/phase-3.8.2-e-recovery-join-orchestration-exact-review.md) | [`phase-3.8.2-e-recovery-join-orchestration-exact-review.zh-CN.md`](../../../04-memory-compiler/phase-3.8.2-e-recovery-join-orchestration-exact-review.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH ENUMERATED AMENDMENTS (role simulation in integration session; not an independent E Owner signature) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.8.5-e-storage-logical-serialization-topology-review.md`](../../../04-memory-compiler/phase-3.8.5-e-storage-logical-serialization-topology-review.md) | [`phase-3.8.5-e-storage-logical-serialization-topology-review.zh-CN.md`](../../../04-memory-compiler/phase-3.8.5-e-storage-logical-serialization-topology-review.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH ENUMERATED E-OWNED CONDITIONS — L1/L2 COMPOSITION (Owner acceptance and canonical placement pending) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |
| [`phase-3.8.6-e-review-storage-serialization-anchor.md`](../../../04-memory-compiler/phase-3.8.6-e-review-storage-serialization-anchor.md) | [`phase-3.8.6-e-review-storage-serialization-anchor.zh-CN.md`](../../../04-memory-compiler/phase-3.8.6-e-review-storage-serialization-anchor.zh-CN.md) | Pending Owner Acceptance | ACCEPT WITH E-OWNED LIFECYCLE CONDITIONS (delegated E-role review; not independent human E Owner approval) | EN = Sole Canonical root (placement pending Owner acceptance); ZH-CN = Non-Canonical mirror |

## Implementation Mapping

| Implementation location | Evidence | Status |
|---|---|---|
| `04-memory-compiler/README.md` | Canonical / Normative reading guide for the E — Memory Compiler module. | ASSET PRESENT |
| `docs/en/04-memory-compiler/README.md` | Non-Canonical / Normative English language mirror of the root reading guide. | ASSET PRESENT |
| `docs/zh-CN/04-memory-compiler/README.md` | Non-Canonical / Normative Simplified Chinese language mirror of the root reading guide. | ASSET PRESENT |
| `crates/memory-compiler/src/lib.rs` | Defines the compiler's core types and contracts, including `StageName`, `StageExecution`, `IngestedEvent`, `ExtractionIR`, `NormalizedIR`, `StagingInput`, `StagedDerivative`, `PublishedDerivative`, `PublicationDisposition`, `WorkerLease`, `PublicationProof`, `PublicationGate`, `MemoryCompiler`, `Provenance`, and `Identity`; also provides `canonical_subject_digest` and `accepted_event_from`. | ASSET PRESENT |
| `crates/memory-compiler/src/admission.rs` | Implements the WorkItem / Attempt / Lease admission state machine and Retry / Replay decisions. | ASSET PRESENT |
| `crates/memory-compiler/src/pipeline.rs` | Implements partition-scoped `deduplicate`, `invalidate_superseded`, `trim_to_budget`, and `run_minimal_pipeline` reference operations; bounded to `(tenant_id, policy_domain, scope_id)` (non-transitive, `required: true` + highest revision + auditable lineage before `trim_to_budget`, no global cross-partition dedup) per [`compiler-deduplication-ssot-and-partition-isolation-contract.md`](compiler-deduplication-ssot-and-partition-isolation-contract.md) and [`decision-change-log.md`](decision-change-log.md) §4. | ASSET PRESENT |
| `crates/memory-compiler/src/producer_admission.rs` | Implements `decide_producer_admission` for producer-side admission decisions. | ASSET PRESENT |
| `crates/memory-compiler/src/publication_authority.rs` | Implements `PublicationAuthority` and publication-gate checks. | ASSET PRESENT |
| `crates/memory-compiler/src/authoritative_fence.rs` | Implements producer-side suppression by the authoritative Forget Fence. | ASSET PRESENT |
| `crates/memory-compiler/src/evidence.rs` | Implements Evidence recording and scope validation. | ASSET PRESENT |
| `crates/memory-compiler/tests/minimal_pipeline.rs` | Contains 22 tests covering the minimal reference pipeline. | ASSET PRESENT |
| `crates/memory-compiler/tests/feature_matrix.rs` | Contains 10 tests, including `all_five_stages_run_end_to_end_without_an_admission_ledger` and `a_stale_generation_is_suppressed_and_never_reaches_visible`. | ASSET PRESENT |
| `crates/memory-compiler/tests/evidence.rs` | Contains 40 tests covering Evidence behavior. | ASSET PRESENT |
| `crates/memory-compiler/tests/authorization_authority.rs` | Contains 7 tests covering authorization authority behavior. | ASSET PRESENT |
| `crates/memory-compiler/tests/authoritative_fence_suppression.rs` | Contains 15 tests covering authoritative fence suppression. | ASSET PRESENT |
| `crates/memory-compiler/tests/event_store_digest_compat.rs` | Contains 2 tests covering event-store digest compatibility. | ASSET PRESENT |
| `04-memory-compiler/compiler-overview.md` | Documents the compiler overview and its architectural scope. | DOCUMENTED |
| `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` | Documents accepted receipts and idempotency requirements. | DOCUMENTED |
| `04-memory-compiler/compiler-state-and-producer-admission.md` | Documents compiler state and producer admission contracts. | DOCUMENTED |
| `04-memory-compiler/extraction-and-normalization.md` | Documents extraction and normalization requirements. | DOCUMENTED |
| `04-memory-compiler/consolidation-and-conflict-resolution.md` | Documents the consolidation and conflict-resolution requirements; a corresponding implementation has not been established. | DOCUMENTED |
| `04-memory-compiler/forget-fence-and-derived-registration.md` | Documents Forget Fence and derived-registration requirements. | DOCUMENTED |
| `04-memory-compiler/module-baseline-and-redlines.md` | Documents the module baseline and architectural redlines. | DOCUMENTED |
| `04-memory-compiler/` `phase-3.*` documents (32 files / 16 EN-ZH pairs) | Indexed per file by authority tier and EN/ZH canonical-source mapping in the `Phase 3.* Per-File Authority Tiered Index` above; none establish production integration or Runtime acceptance completion. | DOCUMENTED |
| `docs/en/04-memory-compiler/compiler-stage-contract.md` | English stage-contract document exists only in the language mirror; no corresponding root canonical source file exists. | DOCUMENTED |
| `docs/zh-CN/04-memory-compiler/compiler-stage-contract.md` | Simplified Chinese stage-contract document exists only in the language mirror; no corresponding root canonical source file exists. | DOCUMENTED |
| `docs/governance/translation-status.md` | Records that 7 of 8 core specifications have bilingual pairs and Forget Fence and Derived Registration remains IN PROGRESS. | DOCUMENTED |
| Runtime acceptance matrix | A Runtime acceptance matrix is planned, but its completed acceptance evidence has not been established. | NOT ESTABLISHED |
| Production integration | No production integration evidence has been established for the reference compiler crate. | NOT ESTABLISHED |
| Schema / DDL / public API / wire / Runtime freeze authorization | No authorization establishing these as frozen or approved interfaces has been established. | NOT ESTABLISHED |

## Deviation Register

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| E-DEV-01 | Every documented compiler stage must have an identifiable implementation or an explicitly recorded implementation gap. | `04-memory-compiler/consolidation-and-conflict-resolution.md` specifies consolidation and conflict resolution, but the crate contains no consolidation-stage implementation; source search for `consolidat` returns zero matches. | NOT ESTABLISHED |
| E-DEV-02 | The five-stage reference pipeline and the admission ledger must have an integrated end-to-end verification path. | `crates/memory-compiler/tests/feature_matrix.rs` explicitly identifies `all_five_stages_run_end_to_end_without_an_admission_ledger`; the five-stage pipeline and admission ledger have not been demonstrated together in the tests. | NOT ESTABLISHED |
| E-DEV-03 | Schema, DDL, public API, wire contracts, and Runtime interfaces must not be treated as authorized or frozen without explicit authorization. | No corresponding authorization has been established. The Runtime acceptance matrix remains planned, and Rust reference-crate tests do not establish production integration. | NOT ESTABLISHED |
| E-DEV-04 | Global Forget completion semantics must remain owned by I, while E is limited to producer-side suppression until cross-owner consumer contracts are established. | `crates/memory-compiler/src/authoritative_fence.rs` implements producer-side suppression. The cross-owner consumer contract involving B/D/I/H/Storage remains OPEN. | NOT ESTABLISHED |
| E-DEV-05 | The canonical root documentation must contain the source document for every stage contract linked by the root reading guide. | `compiler-stage-contract.md` exists in `docs/en/04-memory-compiler/` and `docs/zh-CN/04-memory-compiler/`, but no corresponding root source exists under `04-memory-compiler/`. The root README links directly to the English mirror. | NOT ESTABLISHED |
| E-DEV-06 | All eight core specifications must have completed bilingual pairing before translation status is considered complete. | `docs/governance/translation-status.md` records 7 of 8 specifications paired; Forget Fence and Derived Registration remains IN PROGRESS. | DOCUMENTED |
| E-DEV-07 | Runtime acceptance and production integration claims must be supported by their respective acceptance evidence rather than inferred from reference-crate tests. | Existing Rust reference-crate tests establish crate-level behavior only. The Runtime acceptance matrix remains planned, and production integration evidence is absent. | NOT ESTABLISHED |

## Unimplemented Items

| ID | Item | Closure condition |
|---|---|---|
| E-OPEN-01 | Consolidation and conflict-resolution stage implementation is absent from `crates/memory-compiler`. | Implement the consolidation and conflict-resolution behavior specified in `04-memory-compiler/consolidation-and-conflict-resolution.md`, with corresponding verification evidence. |
| E-OPEN-02 | An integrated five-stage pipeline and admission-ledger end-to-end test is absent. | Add an end-to-end verification path that runs all five stages together with the admission ledger and demonstrates their integrated behavior. |
| E-OPEN-03 | Authorized schema / DDL / public API / wire / Runtime freeze decisions are absent. | Obtain explicit authorization for each applicable interface and record its scope, ownership, and frozen contract. |
| E-OPEN-04 | Runtime acceptance matrix completion evidence is absent. | Complete the planned Runtime acceptance matrix and record verifiable acceptance results. |
| E-OPEN-05 | Production integration evidence for the compiler reference crate is absent. | Establish and document production integration, including evidence that the integrated behavior satisfies the applicable acceptance requirements. |
| E-OPEN-06 | Cross-owner Forget consumer contracts involving B/D/I/H/Storage are absent. | Establish and approve the consumer-side contracts, ownership boundaries, and verification evidence; preserve I ownership of global Forget completion semantics and E ownership of producer-side suppression. |
| E-OPEN-07 | The canonical root source file `04-memory-compiler/compiler-stage-contract.md` is absent. | Create the root canonical source, reconcile its English and Simplified Chinese mirrors, and update the root reading guide to reference the canonical source. |
| E-OPEN-08 | The canonical root source `04-memory-compiler/forget-fence-and-derived-registration.md` exists, but both its EN and ZH-CN mirror files are absent (HTTP 404); detailed-spec bilingual coverage remains 7/8 paired, with this as the one remaining pair. | Add both language mirrors, reconcile them to the canonical root source, and complete bilingual semantic acceptance and canonical-counterpart approval; update the translation-status register through its owning workstream. |
| E-OPEN-09 | Human ownership assignments for the E module and its cross-module responsibility boundaries are absent. | Obtain explicit human Owner assignments for every responsibility row and record the assignments in the authoritative ownership documentation. |

## Responsibility and Ownership

| Responsibility | Role | Human assignment |
|---|---|---|
| Upstream architectural requirements and input-contract boundary consumed by the Memory Compiler. | A — Architecture | NEEDS-HUMAN |
| Admission and Brain-side contract boundary, including the interaction between admission decisions and compiler execution. | B — Domain Model | NEEDS-HUMAN |
| D-side derivation and consumer-contract boundary for compiler-produced derivatives. | D — Memory Brain | NEEDS-HUMAN |
| Compiler pipeline, extraction and normalization, admission state machine, producer admission, publication authority, Evidence recording, and producer-side Forget Fence suppression. | E — Compiler | NEEDS-HUMAN |
| Context/ContextVersion-side consumption boundary for derivatives produced by the Memory Compiler. | G — Context | NEEDS-HUMAN |
| BMCP wire/protocol contract boundary for derived-memory and Forget-related behavior. | H — BMCP | NEEDS-HUMAN |
| Global Forget completion semantics and authoritative Forget ownership; E does not own global completion. | I — Security Governance | NEEDS-HUMAN |
| Persistence contract, storage integration, and cross-owner storage behavior required by compiler consumers. | Storage — Storage/Consistency | NEEDS-HUMAN |
| Cross-owner consistency, lifecycle coordination, and consistency guarantees spanning admission, publication, Forget, and storage. | Storage — Storage/Consistency | NEEDS-HUMAN |

## BMCP protocol-version lifecycle compatibility

BMCP producer admission and publication MUST consult [the lifecycle state machine](../../../08-bmcp-protocol/version-lifecycle-state-machine.md) and [the machine registry](../../../08-bmcp-protocol/version-release-policy.yaml). Emit new requests only under the Phase 1 Baseline or a formally declared Canonical Current; when Canonical Current is NOT_DECLARED, the valid Phase 1 Baseline remains admissible. All new requests for a `Deprecated` version MUST currently fail closed (be rejected): no approved `legacy_compat_grant` schema, independent validator, or runtime execution path exists. Only after the grant schema, validation rules, and runtime execution path are all formally approved and enabled may a new `Deprecated` request be admitted under authorization within a controlled compatibility window. Candidate, Superseded, Archived, and formally retired versions fail closed. Never infer supersession from version ordering. This is a documentation obligation, not evidence of implementation.
