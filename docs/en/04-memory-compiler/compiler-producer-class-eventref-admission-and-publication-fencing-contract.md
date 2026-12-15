---
document_metadata:
  domain: memory-compiler
  role: design-specification
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-458/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 candidate architecture contract for Issue #3763 (CM19-03); Owner adjudication and runtime verification pending (pinned Root blob d46549c60caf3692dbf08bc3c343bf620757ff97)."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "compiler-producer-class-eventref-admission-and-publication-fencing-contract"
    canonical_scope_id: "memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract"
    canonical_scope_keywords:
      - "cm19-03"
      - "producer-class"
      - "eventref-only"
      - "publication-fencing"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md"
    zh-CN: "docs/zh-CN/04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md"
---
# Compiler ProducerClass Registration (OPEN-D-CLASS-01), EventRef-Only Admission, and Publication Fencing Contract
- Source: [Normative Source](../../../04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md)
- Source revision: d46549c60caf3692dbf08bc3c343bf620757ff97
- Owner: Owner E (Primary, Memory Compiler); Owner D/G/H/I (Cross-Domain Co-Review)
- Status: **CANDIDATE (Stage 1 Architecture Contract)** — Tracks Issue `#3763` (`CM19-03`); invariants `I-05`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`.
- Baseline anchors: `04-memory-compiler/compiler-state-and-producer-admission.md`, `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`.
## 1. Scope, Non-Overlap Boundary, and Baseline Anchors
This Stage 1 pure-architecture contract closes the `CM19-03` normative gaps for Issue `#3763` on baseline `origin/release/2026-12-10 @ acf223d17` (carried forward cleanly onto `origin/release/2026-12-11`; invariants `I-05`, `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`). It strictly preserves the 24 canonical invariants (`I-01`–`I-24`) and does not modify runtime code (`rust-impl-out-of-scope`) or contested upstream files touched by concurrent open PRs.
- **Non-overlap boundary**: Does not duplicate CM16-03 (#3492 recompilation work-item ID & E/I receipt preservation), CM18-03 (#3658 ExtractionIR modality/I-12), CM18-04 (#3659 Stage Journal), or SR20-01 (#3468 D-side ProducerWork barrier registry & DLQ). Focuses exclusively on E-side OPEN-D-CLASS-01 closed-world ProducerClass registration consumption (preserving Owner D's authoritative registry enum without redefining D-side state transitions), EventRef-only pre-canonical admission & promotion binding, and E->D/Storage final publication gate atomic visibility & PublicationReceipt ownership.
### 1.1 Exact Baseline Gap Anchors
- `04-memory-compiler/compiler-state-and-producer-admission.md` §4.1 L144–L159 (`OPEN`: EventRef-only pre-canonical admission registration), §4.3 L167–L173 (`OPEN`: final publication gate visibility flip vs single-use Fencing Token + Storage CAS), Phase 3.5 §A L217–L220 & L265/L277–L296 (`OPEN-D-CLASS-01`).
- `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` §1 L66, Phase 3.5 L189, Phase 3.6 L334 (`PublicationReceipt` schema ownership between D and Storage remains `OPEN`) and §3.1 (canonical 6-tuple `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` bound to `ProducerClass` and `EventRef`-only pre-canonical envelope).
## 2. Production Failure Modes Prevented
1. **FM-01 (Unregistered Worker / Shadow Outbox bypassing Forget Fence)**: Owner E admits producers via local allowlist not registered in Owner D's closed registry, causing `InstallForgetFence` to miss in-flight derivatives (violates `I-13`/`I-20`).
2. **FM-02 (`EventRef`-only pre-canonical admission deadlock or lineage break)**: Rejecting valid streaming compilation when `MemoryRef` is absent, or permitting empty lineage that breaks downstream Forget ancestor tracking (violates `I-05`/`I-20`).
3. **FM-03 (Uncoordinated Token-then-Write TOCTOU Forget resurrection)**: Gate issues ordinary token and E performs separate write to flip Storage visibility, allowing concurrent Forget within GC/network delay window to be breached (violates `I-20`).
4. **FM-04 (Ambiguous `PublicationReceipt` ownership causing E/D terminal split-brain)**: On lost ACK, E fabricates completion receipt from local Storage row, permanently diverging from D barrier state (violates `I-16`/`I-20`).
## 3. Normative Field-Level Contracts
### 3.1 `ProducerClassRegistrationContract` (Closes `OPEN-D-CLASS-01`)
Closed-world registration MUST bind `producer_class_id`, `class_version`, `owning_module`, `authenticated_producer_identity_class` (from H/I auth context, never self-reported), `allowed_source_kinds`, `scope_coverage`, and `d_registry_binding` (`d_registration_receipt_id`, `producer_registry_version`).
Owner E's consumer-side admission lifecycle MUST be strictly tri-state and MUST map cleanly onto Owner D's authoritative `RegisterProducerClass` state machine (`UNREGISTERED -> ENABLED -> DISABLED | QUARANTINED`, per `SR20-01` `#3468`) without inventing a new D-side registry enum:
- `ACTIVE`: maps to Owner D `ENABLED` (normal admission and in-flight execution permitted).
- `DRAINING`: E-side consumer-local drain substate while Owner D remains `ENABLED` (or is transitioning toward `DISABLED`); Owner E MUST reject all new admissions with `ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED` while allowing lawful finalization of already-registered in-flight items.
- `DISABLED`: maps to Owner D `DISABLED` or `QUARANTINED` (fail-closed rejection of all new admissions and leases; existing non-terminal items MUST NOT be silently deleted and remain subject to Owner D barrier tracking and terminalization).
### 3.2 `EventRefPreCanonicalAdmissionEnvelope` (Closes §4.1)
`admission_mode: EVENT_REF_ONLY_PRE_CANONICAL` MAY carry `canonical_memory_refs: []`, but MUST require non-empty `source_event_refs[]`, `source_lineage_digest`, `admission_canonical_commit_cursor` (explicit `D_GENESIS_ZERO` when uncommitted; `SourceEventCursor` MUST NOT be substituted), and the canonical 6-tuple `HIdempotencyIdentity` `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (`#3324` / `#4244` SSOT; `key_profile` is a Stage-2 validation profile, not a tuple dimension).
To close the §3 namespace-binding gap, `operation_type` MUST bind `producer_class_id`, `class_version`, and `admission_mode` (`EVENT_REF_ONLY_PRE_CANONICAL`), and the gateway-authenticated `owner_id` / producer principal MUST match `ProducerClassRegistrationContract.authenticated_producer_identity_class`. The canonical semantic request digest MUST include `producer_class_id`, `class_version`, `admission_mode`, canonically ordered `source_event_refs[]`, `source_lineage_digest`, and `admission_canonical_commit_cursor` so same-key/same-digest retries idempotently reuse the same `producer_work_item_id` while same-key/different-digest replays fail closed with an idempotency conflict.
Before dependency registration or publication, `lineage_promotion_links[]` MUST backfill exact `canonical_memory_ref` + `canonical_memory_version_ref` + `canonical_commit_cursor` (or explicitly declare `EVENT_ONLY_NO_CANONICAL_MEMORY`).
### 3.3 `FinalPublicationGateAndReceiptContract` (Closes §4.3 & `PublicationReceipt` Ownership)
Visibility flip MUST use **Mode A (`DIRECT_GATE_TX`)** within a single DB transaction domain; across physical stores, the sole lawful equivalent MUST be **Mode B (`SINGLE_USE_FENCING_TOKEN_CAS`)** (`PREPARE_HIDDEN` + single-use non-replayable token + Storage atomic CAS checking hidden state, `active_forget_fence_generation == verified_forget_fence_generation`, and unconsumed `token_nonce`). Uncoordinated token-then-write MUST NOT be permitted (`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`).
**Owner D** MUST be the sole schema owner and issuer of `PublicationReceipt` (`issuer_authority: OWNER_D`); Storage MUST only emit unforgeable `visibility_commit_proof`, and Owner E MUST only consume and reconcile read-only (`ResolveProducerWork` on lost ACK). Four namespaces (`verified_forget_fence_generation`, `verified_permission_epoch`, `canonical_commit_cursor`, `producer_registration_sequence`) MUST NOT be compared across namespaces; token TTL and CAS retry caps are marked `[TO_VALIDATE]` (`I-22`).
## 4. Fail-Closed Error Codes and Falsifiable Acceptance Gates
- **Canonical error codes**: `ERR_CM19_PRODUCER_CLASS_UNREGISTERED`, `ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED`, `ERR_CM19_EVENTREF_EMPTY_LINEAGE`, `ERR_CM19_PROMOTION_LINKAGE_MISSING`, `ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`, `ERR_CM19_FENCING_TOKEN_REPLAY_OR_STALE_FENCE`, `ERR_CM19_FORGED_PUBLICATION_RECEIPT`
1. **`GATE-CM19-03-01`**: Unregistered/DRAINING/DISABLED ProducerClass new admissions 100% rejected; DISABLED does not silently clear existing barrier members.
2. **`GATE-CM19-03-02`**: EventRef-only pre-canonical admission with empty source_event_refs or SourceEventCursor substituting D_GENESIS_ZERO 100% rejected; canonical 6-tuple retry reuses same producer_work_item_id.
3. **`GATE-CM19-03-03`**: Derivatives lacking EventRef -> MemoryRef promotion backfill (and not declaring EVENT_ONLY_NO_CANONICAL_MEMORY) blocked at publication gate.
4. **`GATE-CM19-03-04`**: Concurrent chaos injection (InstallForgetFence after Fencing Token issuance, before Storage CAS) 100% causes CAS failure and preserves PREPARE_HIDDEN with zero phantom visibility.
5. **`GATE-CM19-03-05`**: Replaying consumed PublicationFencingToken or E-forged PublicationReceipt without OWNER_D signature 100% rejected; lost ACK read-only reconciliation converges.
6. **`GATE-CM19-03-06`**: Stage 1 spec & docs/{en,zh-CN}/ mirrors satisfy I-23/I-24; uncalibrated TTL/retry thresholds marked [TO_VALIDATE] per I-22.
## 5. External Authoritative References
- [Martin Kleppmann: How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
- [The Chubby lock service for loosely-coupled distributed systems (OSDI 2006)](https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/)
- [Apache Kafka 4.0 Protocol (producer_epoch)](https://kafka.apache.org/40/design/protocol/)
- [Apache Kafka KIP-890 Server-Side Defense](https://kafka.apache.org/40/getting-started/upgrade/)
- [Google Cloud Spanner Transactions](https://docs.cloud.google.com/spanner/docs/transactions)
- [CockroachDB Transaction Layer](https://docs.cockroachlabs.com/docs/stable/architecture/transaction-layer)
- [AWS DynamoDB TransactWriteItems](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TransactWriteItems.html)
