---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "153f7af5b38e02a26997b5263cfd5139de8535d6fc4e180b21c99f4fd1608441"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Source branch session-i-security-governance-2026-11-16 @ 8abddf814467b271344a9814613a6b7ca6a446c6; original blob 9100061fa986fb6676656169de3fcf9fc1c72664"
        - "AID-2026-109 — bounded restoration provenance; no Owner approval asserted"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Original source body bytes are preserved after this metadata block. Restoration does not grant normative approval, cross-owner acceptance or implementation conformance."
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Canonical
    canonical_scope: "I-owned global Forget inventory, target evidence and completion evaluation"
    canonical_scope_id: "security-governance/global-forget-target-inventory"
    canonical_scope_keywords:
      - global-forget
      - target-inventory
      - completion-evidence
      - permission-epoch
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/global-forget-target-inventory-and-completion-evidence.md"
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-target-inventory-and-completion-evidence.md"
---
# Global Forget Target Inventory and Completion Evidence Contract

- Owner: Session I — Security, Identity & Governance
- Status: **CANDIDATE global governance contract; C/D/E/F/G/H conformance OPEN**
- Related: CR-P1-05, CR-P0-02, INT-P0-02, INT-P0-03, INT-X-02, INT-X-03, CT-004, CT-009..014, CT-020.
- Companion: `forget-retention-backup-and-erasure-policy.md`

## 1. Purpose and ownership

This document defines the I-owned closed-world inventory and the evidence I requires to evaluate global Forget. It does not implement local suppression, queues, indexes, Context versions, wire messages, Adapter SDKs, backup deletion or storage transactions.

- I owns Producer Domain Inventory Epoch, target registration policy, Target Inventory Seal, global evidence vector, exception policy and global state evaluation.
- D owns canonical ForgetOperation, ForgetFence, canonical dependency inventory, producer registration high-water and per-operation work-item barrier.
- C/E/F/G/H own their respective producer/consumer execution and local evidence.
- Owner G (Memory Context & Storage/Context) owns backup catalog, restore quarantine, expiry and physical-erasure execution (folding legacy standalone Storage/backup operators).
- External recipients own their own deletion actions; I records verifiable evidence only.

## 2. Non-interchangeable epochs and barriers

| Name | Authority | Scope | Question answered | Prohibited substitution |
|---|---|---|---|---|
| ProducerDomainInventoryEpoch | I | Global registered producer/recipient domain catalogue, scoped by governance registry | Have all classes and instances capable of creating/holding/delivering/restoring data been enumerated? | Not a work-item sequence or a D barrier |
| ProducerRegistrationHighWater / WorkItemBarrier | D | One ForgetOperation and its registered concrete work items | Which pre-fence work items must reach terminal disposition? | Not a global domain inventory epoch |
| ForgetFenceGeneration | D | Canonical target/lineage suppression namespace | Which canonical suppression generation applies? | Not PermissionEpoch or index watermark |
| PermissionEpoch | I | Policy domain | Is this actor/operation still authorized under current policy? | Not ForgetFenceGeneration |
| IndexWatermark | F | One index/channel partition | How far has that partition published/processed? | Not a global Forget proof |
| ContextVersion | G | Context aggregate | Which desired Context state is current? | Not a Forget or authorization epoch |
| AdapterCapabilityEpoch | H | Adapter instance/capability profile | Which Adapter capabilities were declared/negotiated? | Not proof that a clear action succeeded |

All references are typed opaque values. A verifier uses the issuing authority's comparison/validation operation. Cross-namespace numeric comparison, conversion or equality is invalid.

## 3. Producer Domain Inventory

Every domain capable of creating, transforming, retaining, copying, serving, applying, restoring or exporting a target or its derivative must register before it processes protected data.

A registry entry contains:
- stable, non-recycled TargetId and target class/domain class;
- owner Principal/issuer and accountable owner team;
- authenticated instance identity or explicitly declared singleton identity;
- exact ScopeRef coverage and scope-binding fingerprint;
- capability set, capability version/epoch and supported actions;
- producer/recipient role and lineage relationship;
- online, offline, disabled, revoked or unknown status;
- evidence profile, required acknowledgements, verifier and endpoint contract version;
- retention class, backup/restore relationship, jurisdiction and onward-recipient obligations;
- first/last observed inventory epoch and audit references.

A payload-supplied producer, recipient, Adapter or owner ID is only a claim. Registration is accepted only after authenticating the issuer/Principal and binding the instance to the declared ScopeRef coverage. Untrusted issuer, ambiguous identity, missing owner or unknown scope is a registry gap.

### 3.1 Required domain classes

1. D canonical Memory/ForgetFence and canonical dependency inventory.
2. E ingress producers, compiler workers, queues, leases, retries, DLQ, replay, staged outputs and derived artifacts.
3. F indexes per partition, retrieval materializations, caches, Working Sets and rebuild workers.
4. G Context membership/materializations, snapshots, deltas, ChangeSets, delivery intents and delivery ledger.
5. H Adapter instances, each managed region, local buffers, queues and caches according to independently declared capabilities.
6. External recipients: webhooks, exports, sync services, analytics, model/inference providers and onward recipients.
7. Backups, replicas, snapshots, WAL/archive logs, object versions, disaster-recovery stores and restore destinations.
8. Other derived or copied artifacts: summaries, compactions, embeddings, projections, reports, human/admin exports and support bundles.
9. Audit/observability systems: logs, traces, metrics, incident attachments and non-reconstructive tombstones.

Each independent partition/region/instance/capability surface is separately addressable where its action/evidence can differ. An aggregate entry is valid only with an authenticated, complete member enumeration.

## 4. ProducerDomainInventoryEpoch lifecycle

I increments the epoch whenever a registration, retirement, capability change, scope change, owner/issuer change, new recipient, backup path or evidence-contract change can affect closed-world coverage. The epoch is monotonic only within the I registry authority.

For a Forget operation:
1. I snapshots the current registry epoch and computes a canonical inventory digest.
2. I enumerates all target records applicable to the Forget target/lineage and requested Scope.
3. I seals the enumeration with signer, schema, digest, timestamp, epoch, evidence requirements and unresolved-gap list.
4. The seal is referenced by the Forget operation and every completion evaluation.
5. Relevant registry change or late target discovery invalidates the seal and requires Reopened plus a new seal and evidence reconciliation.

A purely descriptive metadata correction may avoid reopening only if an independent reviewer verifies that target membership, scope, capability and evidence obligations are unchanged. The proof is audited.

## 5. Target Inventory Seal schema

Logical model (not wire encoding):

```text
TargetInventorySeal {
  seal_id
  schema_version
  forget_operation_id
  producer_domain_inventory_epoch
  canonical_inventory_digest
  target_records[]
  enumeration_started_at
  sealed_at
  unresolved_registry_gaps[]
  d_forget_fence_ref?                 // opaque D reference
  d_work_item_barrier_ref?             // opaque D reference, separate
  signer_principal_ref
  issuer_ref
  integrity_proof
  supersedes_seal_id?
  audit_correlation_id
}
```

Each target record includes TargetId, category, domain class, authenticated instance identity, OwnerPrincipal, ScopeRef coverage, capability profile/version, required action, evidence profile, current status and verifier. The seal is immutable. Its digest covers canonical ordering and every target field that affects scope or proof.

Seal invalidation conditions:
- relevant ProducerDomainInventoryEpoch change;
- new producer, recipient, replica, derived target or restore path;
- target identity, owner, scope, capability or evidence-contract change;
- unresolved enumeration gap or registry partition loss;
- issuer/signature verification failure;
- evidence that a target was omitted or misclassified.

A seal proves what I enumerated at a point in time. It does not prove D's work queue drained, a target was cleaned, or a backup was erased.

## 6. Per-target state and evidence

Target state is one of:

- **Pending:** registered; action not completed or evidence not yet evaluated.
- **Confirmed:** the exact required action for this target and scope has valid authenticated evidence.
- **Failed:** attempted action definitively failed or owner reported non-compliance.
- **Unknown:** offline, timeout, unsupported capability, ambiguous outcome, missing/invalid evidence or watermark gap.
- **PolicyException:** residual condition is explicitly approved under the exception policy. It is not a technical success.

Evidence must bind ForgetOperationId, TargetId, inventory seal ID/version, exact ScopeRef coverage, action, relevant D ForgetFence reference, capability/evidence-contract version, attempt ID, status, timestamp, authenticated producer/owner identity, integrity proof, verifier and audit correlation. Include PermissionEpoch for permission-sensitive actions; never use it as a replacement for D's fence.

A retry is a new attempt linked to the prior attempt. Timeout remains Unknown. Contradictory ACKs are audited and resolved by the target owner/verifier; a later positive ACK does not erase a prior failure record.

## 7. Completion Evidence Vector

Global completion is a typed vector:

| Component | Owner evidence | Confirmed only when |
|---|---|---|
| ImmediateAccessSuppression | D fence + local boundary suppression | All mandatory protected access/derive/deliver paths are blocked |
| ProducerBarrierCompletion | D barrier + E/F/G/H work disposition | D confirms every pre-fence item terminal, no registry gap, lease or late publication |
| DerivedArtifactCleanup | E lineage/registration and derivative owner evidence | Every registered derivative target is suppressed/cleaned to required policy level |
| RuntimeContextAdapterSuppression | F per-partition/cache, G reconciliation/delivery, H per-region ACK | Every mandatory consumer target is at/after required fence and cannot expose stale state |
| ExternalCopyHandling | recipient request/receipt/ACK or exception | Each external target is Confirmed or has active approved exception |
| BackupRetentionRestore | backup catalog, retention, quarantine and restore evidence | All backups are isolated and restore-safe; required expiry/erasure is complete or excepted |
| PhysicalErasure | storage/recipient media/key evidence | Applicable physical-erasure standard is independently evidenced |

Each component state is `Pending | Confirmed | Failed | Unknown | PolicyException | NotApplicable`. NotApplicable requires proof from the sealed inventory that the category is absent, plus reviewer approval. Component rollups cannot hide missing partition members.

## 8. H Adapter ACK mapping

| H ACK | Target state mapping | Evidence boundary |
|---|---|---|
| SUPPRESSED | Confirmed only for managed-region access suppression | Exact target cannot enter future managed inference requests; no purge claim |
| LOCAL_BUFFER_CLEARED | Confirmed for named volatile buffer action only | Does not cover persistent caches, queues or provider copies |
| LOCAL_CACHE_PURGED | Confirmed for named Adapter-controlled cache(s) only | Not secure media erasure or other cache/region coverage |
| QUEUED_DELIVERY_CANCELLED | Confirmed for enumerated delivery IDs only | Does not cover already submitted requests or unrelated queues |
| FAILED | Failed | Attempted action definitively failed |
| UNKNOWN | Unknown | Outcome not verifiable |
| UNSUPPORTED | Unknown by default; PolicyException only after explicit approval | Capability absence; never Confirmed |

Mandatory binding: ForgetOperationId, TargetId, authenticated AdapterIdentity and issuer, instance ID, managed-region/cache/queue identity, ScopeRef coverage, D fence reference, PermissionEpoch where relevant, capability epoch/version, ACK type, action/attempt ID, G Context/delivery refs where relevant, observed time, evidence profile/version, integrity proof and reason. Missing binding means Unknown/Failed. An ACK for one action does not imply another action is complete.

Offline Adapter is Unknown/Pending until authenticated reconnect, current permission/fence acquisition, managed-region suppression/clear, delivery reconciliation and a valid target-bound ACK. No implicit success.

## 9. Backup, restore and external-copy evidence

A backup target must report catalog identity, snapshot/replica/WAL coverage, retention expiry, encryption/key scope, isolation state, restore destination controls and deletion/crypto-erasure evidence. Restore is quarantine-only. Before serving or indexing, it must replay the current independent Forget/revocation control ledger and prove affected data remains suppressed or removed. The control ledger cannot be rolled back with the data snapshot.

A backup retained until expiry remains BackupPending or PolicyException, not PhysicallyErased. A main-table delete, tombstone, cache invalidation or restore deny alone is not physical-erasure proof. Key destruction is sufficient only if all relevant copies are encrypted solely under that key and no plaintext, escrow, alternate key or recoverable derivative remains.

External recipient delivery receipt proves only receipt of a request. Deletion/withdrawal ACK must identify the recipient, scope, affected copy class, action, time, onward-transfer handling and evidence assurance. Provider-internal copies beyond verifiable control remain Unknown or a narrowly approved exception; Adapter ACK never proves provider erasure.

## 10. Global state machine

```text
Requested
  -> InventorySealed
  -> SuppressionEstablished
  -> BarrierPending
  -> TargetCleanupPending
  -> ExternalCopyPending
  -> BackupPending
  -> CompletionEvaluated
       -> Completed
       -> CompletedWithPolicyException
       -> Failed
       -> Reopened

Any relevant inventory change, late derivative, restore resurrection,
expired exception or invalidated evidence after completion -> Reopened.
```

| State | Entry / exit criteria |
|---|---|
| Requested | Authenticated request; authorize and bind D operation |
| InventorySealed | I has a signed, gap-free inventory snapshot; relevant changes invalidate it |
| SuppressionEstablished | D fence and mandatory immediate suppression evidence are valid |
| BarrierPending | D work-item barrier remains open until all included work reaches durable terminal disposition |
| TargetCleanupPending | E/F/G/H and other internal targets are reconciled; Pending delivery or stale partition keeps it open |
| ExternalCopyPending | All external recipients are confirmed or explicitly excepted |
| BackupPending | Backup retention/restore safety and required erasure are pending |
| CompletionEvaluated | Current seal, D barrier and all typed evidence are verified |
| Completed | All mandatory targets/components Confirmed; no unresolved Unknown/Failed; restore safe; required physical erasure proven |
| CompletedWithPolicyException | Every residual is explicitly scoped, approved, unexpired and disclosed; all other requirements confirmed |
| Failed | Definitive non-compliance or authorization failure; retry only through audited remediation/reopen |
| Reopened | Prior proof superseded by new target, epoch/seal change, late derivative, expired exception, restore issue or invalid evidence |

Transitions are audit-monotonic. Terminal states are never silently edited. Reopened retains the prior completion proof as historical evidence marked superseded.

## 11. PolicyException minimum approval

A PolicyException requires:
- exact operation, TargetId(s), scope and residual data class;
- unmet action/evidence and why it cannot be completed;
- reason code/legal basis and risk assessment;
- named approving authority and independent reviewer;
- effective time, hard expiry, review date and revocation condition;
- isolation, encryption, access restriction and no-derivation/no-delivery controls;
- risk owner, user-disclosure requirement and signed audit record.

Approval is class-specific: Legal + Privacy for legal hold; Owner G (Storage/Context) + Privacy/Security for backup delay; Privacy/Legal + data owner + Security for external non-response; Legal/Privacy + audit owner for regulatory retention; service owner + Security (and Privacy if retention involved) for availability exception; Legal/Privacy + Security + product/data owner for provider retention. Operator/request handler cannot self-approve. I architect alone cannot accept legal/privacy risk.

Expired/revoked exception ceases to satisfy completion and forces Reopened. Unknown is not relabeled Confirmed.

## 12. Required scenario matrix

| ID | Scenario | Allowed state | Forbidden state | Accountable owners | Audit evidence |
|---|---|---|---|---|---|
| I-FGT-01 | Unknown Producer Domain exists | Reopened / Pending Unknown | Completed | I + discovered domain + D | Domain identity, epoch bump, seal invalidation, D barrier reconciliation |
| I-FGT-02 | Fence installed; lease unresolved | BarrierPending | Completed | D + work owner | Work/lease/attempt ID, terminal disposition, barrier proof |
| I-FGT-03 | Inventory changes during Forget | Reopened and resealed | Continue with old seal | I + affected owner | Old/new epoch, inventory diff, new seal |
| I-FGT-04 | H Adapter offline, Clear unconfirmed | Unknown/Pending or approved exception | Confirmed | H + I | Authenticated last-seen, timeout, retry and exception |
| I-FGT-05 | H UNSUPPORTED | Unknown or approved exception | Confirmed | H + I + approver | Capability profile, missing capability, alternative control, approval |
| I-FGT-06 | G Context Delivery Pending | TargetCleanupPending | Completed | G + H | Delivery/Context refs, pending state and reconciliation |
| I-FGT-07 | F watermark behind fence | TargetCleanupPending/Unknown | Confirmed runtime cleanup | F + I | Partition, watermark refs, lag and retry |
| I-FGT-08 | Backup restore contains forgotten target | BackupPending/Failed until quarantined | Visible serving state | G + I + D | Restore job, quarantine, ledger replay, suppression test |
| I-FGT-09 | External recipient no ACK | ExternalCopyPending/Unknown or exception | Confirmed | I + recipient owner | Request receipt, retry/escalation and exception |
| I-FGT-10 | PolicyException expires | Reopened | CompletedWithPolicyException | Approver + I + target owner | Expiry/revocation event and renewed proof |
| I-FGT-11 | Permission revocation concurrent with Forget | Deny stale authority; cleanup only under current service authority | Reuse stale ALLOW or merge epochs | I + D/E/F/G/H | Principal/issuer, PermissionEpoch, D fence, decision and race outcome |
| I-FGT-12 | New derivative target discovered after seal | Reopened | Retain old Completed as current | Discovering owner + I + D | Lineage, discovery time, epoch bump, superseded proof |

These are design tests, not executed tests. PASS requires reproducible fixture, test version/environment, expected and actual results, owner sign-off and non-sensitive evidence.

## 13. Completion hard stops

Completed is prohibited while any of the following holds:
- unknown producer/recipient domain or inventory gap;
- relevant inventory seal invalid or superseded;
- D barrier open, lease unresolved, producer registration gap or late derivative;
- missing/stale E/F/G/H evidence, incomplete partition watermark or pending delivery;
- H Adapter offline/Unknown/UNSUPPORTED without valid exception;
- external recipient lacks required ACK/exception;
- backup restore not quarantined or current Forget ledger not replayed;
- physical-erasure claim lacks exact system/media/key-scope proof;
- PolicyException expired/revoked;
- identity, issuer, ScopeRef or PermissionEpoch evidence cannot be verified.

## 14. Relationship to cross-module findings

- **CR-P1-05:** I-side target/evidence/ACK mapping is specified here as a candidate governance contract. D/E/F/G/H implementation evidence remains required.
- **CR-P0-02 / INT-P0-02:** identity semantics are clarified in the I identity contracts; B still owns ActorRef/ScopeRef types and H transport binding. Joint approval is OPEN.
- **INT-P0-03:** remains OPEN. D/E/G (Storage/Context) atomic registration/publication conformance and C/F/G/H target evidence are not proven by this policy document.
- **B Fact/Claim ADR:** remains ADR-BLOCKED. No schema decision is made here.

## 15. Non-claims

This contract does not prove deployed code, runtime suppression, physical media erasure, recipient compliance, backup expiry, restore safety or security test success. It does not define D's atomic fence implementation, E's scheduling, F's IndexWatermark, G's ContextVersion or H's wire/Adapter implementation.


---

## Phase 3.5 reconciliation addendum

The detailed I-owned identity and producer-inventory mapping is not restored from the unsubmitted historical draft. This inventory contract does not rely on that absent artifact; current authorization semantics remain in the maintained Principal/Authorization and Scope/Revocation contracts.

1. I's `ProducerDomainInventoryEpoch` covers the global catalogue of producer/recipient classes and instances. D's `ProducerRegistrationHighWater` / per-operation `WorkItemBarrier` covers concrete admitted work for one ForgetOperation. They are separate mandatory evidence references; neither substitutes for the other.
2. A target inventory entry is not valid merely because a payload or module reports its own ID. Issuer, Principal, instance, ScopeRef coverage and owner must be authenticated and resolved.
3. Required/optional/NotApplicable status is determined by an approved policy taxonomy and the sealed inventory. A target cannot be downgraded to optional after it fails or becomes Unknown. NotApplicable requires positive evidence of absence and independent review.
4. H ACK evidence must bind the authenticated Adapter identity and instance, capability epoch/profile, session-at-ACK, exact ScopeRef coverage, managed region/buffer/cache/queue, operation, target, D fence, action and integrity proof. Evidence validity is action-specific; no universal TTL is assumed.
5. `UNSUPPORTED` remains Unknown unless a valid independent PolicyException exists. It is not a successful clear or purge.
6. Global evaluation must explicitly include ProducerDomainInventoryEpoch, D barrier reference, late-derivative state, external recipient/onward-copy state, backup restore-control state and physical-erasure state. Missing mandatory evidence blocks Completed.
7. Any relevant inventory epoch change, late derivative/recipient/backup route, restore resurrection or expired exception invalidates the prior completion evaluation and requires Reopened/resealed evidence.

No new implementation or runtime test result is asserted by this addendum.

## Global Forget Completion & Evidence Addendum — Candidate Contract (2026-11-30)

**Status: DECIDED (Phase 1), scope-limited to the Owner ruling.** Silent reinstatement after revocation is prohibited. Any reinstatement MUST be recorded as a new append-only Revision/Claim with new provenance; it MUST NOT silently restore, reactivate, or reuse the revoked Revision/Claim as though no revocation had occurred. The strong-type `ActorRef` / `ScopeRef` semantics (`02-domain-model/`) and monotonic `PermissionEpoch` / authorization semantics (`09-security-governance/`) are the authoritative Phase 1 baseline for actor identity, scope identity, and epoch semantics (per `01-system-architecture/system-boundaries.md` §3.5, `crates/memory-domain` and `crates/memory-authorization` are non-normative reference implementations with zero architecture authority). D is the sole logical Fence/Cursor issuer; local SQLite auto-increment sequences MUST NOT create a competing Fence/Cursor authority.

**CANDIDATE (Phase-2):** External federation and key-rotation details remain Phase 2 candidates and are not Phase 1 acceptance prerequisites. This status declaration does not assert implementation completion, test completion, global Forget completion, or physical-erasure evidence. FTS5 remains `TO_VALIDATE` under the separate storage ruling and is not promoted by this addendum.

This addendum supplements the existing architecture contract without superseding or modifying its `Draft/Unverified` frontmatter status; normative statements herein do not constitute execution evidence, implementation completion, or verified compliance.

1. **Global Forget Scope:** A Forget request MUST identify its target subject, scope, applicable retention boundaries, and propagation obligations across all participating modules and storage layers.

2. **Completion Semantics:** Forget MUST NOT be reported as globally complete until every required module has acknowledged execution and all required deletion, invalidation, and propagation operations have reached their contractually defined terminal states.

3. **Evidence Correlation:** Every Forget operation MUST carry a stable correlation identifier linking the original request, module acknowledgments, storage operations, retries, and final completion decision.

4. **Failure and Partial Completion:** Missing acknowledgments, timeouts, unresolved retries, or failed operations MUST produce an explicitly incomplete or failed outcome; partial execution MUST NOT be represented as successful global completion.

5. **Idempotency and Retry:** Participating modules MUST implement idempotent Forget handling and preserve sufficient operation identity to prevent retries from silently duplicating or bypassing required effects.

6. **Canonical Storage (Owner G):** Owner G (Storage/Context) MUST define verifiable deletion semantics for canonical records, derived indexes, replicas, caches, and other governed persistence surfaces, including any explicitly documented exceptions.

7. **Derived Data and Access:** Context, adapters, and downstream consumers MUST prevent forgotten information from being reintroduced through stale snapshots, cached results, reconstructed context, or subsequent synchronization.

8. **Audit and Evidence:** Completion MUST be supported by attributable, timestamped, correlation-linked execution evidence without retaining the forgotten content itself beyond authorized policy boundaries.

9. **Acceptance Boundary:** Global Forget compliance remains unverified until all cross-module owners accept their respective interface obligations and independently review the required execution evidence.

### Cross-Module Interface Mapping & Sign-off Matrix

> **Canonical Alignment (`SEC20-05` / Issue `#3772`)**: This 8-party sign-off matrix is single-source aligned with [`global-forget-shared-envelope-owner-alignment-and-signoff-contract.md`](global-forget-shared-envelope-owner-alignment-and-signoff-contract.md) (`TenFamilyOwnerAlignmentMatrixV1` & `ExactVersionCrossOwnerSignoffReceiptV1`). The uncanonical standalone `Storage` row is folded into `Owner G` (Memory Context & Storage/Context), `Owner C` (Agent Integration) and `Owner A` (Architecture Governance) are explicitly included, and every `Acceptance` transition requires an exact-version (`spec_git_sha` + `doc_blob_sha256`) DSSE/in-toto signoff receipt covering all 8 required signatories (`Owner I` + `Owner A, C, D, E, F, G, H`).

| Canonical Owner | Interface Contract with Owner I (`FGT_FAM_*` Coverage) | Sign-off Responsibility | Verifiable Execution Evidence Artifact | Acceptance | Execution Proof |
|---|---|---|---|---|---|
| Owner I (Primary) | Global Forget inventory epoch, anti-rollback anchor, onward-copy governance, audit/credential revocation (`FGT_FAM_06`, `FGT_FAM_07`, `FGT_FAM_09` governance, `FGT_FAM_10B`) | Owner I | Inventory seal, anti-rollback anchor verification, audit/revocation proofs | PENDING | REQUIRED |
| Owner A | Cross-domain architecture governance, bilingual parity, and exact-version 8-party signoff closure (`I-22`, `I-23`, `I-24`) | Owner A | Exact-version signoff quorum audit and bilingual/source-revision parity record | PENDING | REQUIRED |
| Owner C | Agent Integration staging buffers, local caches, and inference-context assembly boundary invalidation (`FGT_FAM_05`; `I-11`, `I-12`) | Owner C | Agent cache/staging purge ACKs and inference-boundary invalidation tests | PENDING | REQUIRED |
| Owner D | Canonical Forget operation, sole `ForgetFenceCursor` / `WorkItemBarrier` authority, and dependency lineage (`FGT_FAM_01`) | Owner D | Fence linearization receipt, request/acknowledgment trace, and failure tests | PENDING | REQUIRED |
| Owner E | Producer registration, admitted-work barrier drain, and compiler lifecycle completion reporting (`FGT_FAM_02`) | Owner E | Producer barrier drain trace, state-transition trace, and lifecycle tests | PENDING | REQUIRED |
| Owner F | Derived-index / FTS5 disposable projection purge, `IndexWatermark`, and retrieval cache invalidation (`FGT_FAM_03`) | Owner F | Per-partition purge/rebuild trace, watermark verification, and regression tests | PENDING | REQUIRED |
| Owner G | Context membership/delivery reconciliation, physical storage/WAL/media erasure, and backup/restore quarantine execution (`FGT_FAM_04`, `FGT_FAM_08`, `FGT_FAM_09` execution; folds prior standalone `Storage`) | Owner G | Context reconciliation trace, deletion receipts, consistency checks, and recovery tests | PENDING | REQUIRED |
| Owner H | Adapter managed-region suppression, BMCP wire session/queue coverage, and protocol recall (`FGT_FAM_10A`) | Owner H | Adapter capability/clear ACKs, BMCP recall trace, and E2E tests | PENDING | REQUIRED |


## Bug-07 convergence — shared Forget metadata and anti-rollback record

All ten domain-local Forget records MUST use one shared typed envelope: `ForgetOperationId`, stable `TargetId`, exact `ScopeRef` (tenant/partition/target scope), D-issued `ForgetFenceCursor`/generation reference, `TargetSetDigest`, canonical `SourceLineageRefs`, domain/action and attempt identity, lifecycle disposition, and target-bound `EvidenceRefs`. Include `ProducerRegistrationHighWater`/`WorkItemBarrier` only where producer work applies; include `IndexWatermark` only as an F-owned derived-projection watermark. Neither replaces or numerically substitutes for D's fence. Domain-specific fields may extend this envelope but MUST NOT redefine or contradict its authority fields. Each domain record is a projection/evidence item, never a new authority.

The ten records are an explicit record-family mapping, not a claim that the nine broad target classes above are one-to-one with records. The same shared envelope in the preceding paragraph is mandatory on every row; row-specific fields are additive only:

| # | Domain-local record family | Accountable canonical owner (`Owner C–I`) | Record-specific evidence carried in addition to the shared envelope |
|---:|---|---|---|
| 1 | Canonical Forget operation and fence record (`FGT_FAM_01`) | Owner D | Immutable operation/fence reference, generation, suppression linearization receipt and canonical dependency lineage |
| 2 | Producer registration and admitted-work barrier record (`FGT_FAM_02`) | Owner E (consuming Owner D authority) | Producer class/instance, registration receipt, `ProducerRegistrationHighWater`, `WorkItemBarrier`, work/attempt terminal disposition |
| 3 | Derived-index and retrieval-projection record (`FGT_FAM_03`) | Owner F | Projection identity/generation, `IndexWatermark`, purge/rebuild result and source lineage; indexes remain disposable views |
| 4 | Context membership and delivery record (`FGT_FAM_04`) | Owner G | Context revision/snapshot/delta, delivery intent/receipt, stale-delivery cancellation and reconciliation watermark |
| 5 | Adapter managed-region record (`FGT_FAM_10A`; Agent staging/cache aligned to Owner C `FGT_FAM_05`) | Owner H (with Owner C for Agent staging/cache `FGT_FAM_05`) | Authenticated adapter/region identity, declared capabilities, clear/quarantine ACK, session/queue coverage, and Owner C inference-boundary purge proof |
| 6 | Producer/recipient domain registry record (`FGT_FAM_06`) | Owner I | `ProducerDomainInventoryEpoch`, registry version, complete authenticated member enumeration, scope/capability coverage and inventory seal |
| 7 | Independent anti-rollback control-plane anchor record (`FGT_FAM_07`) | Owner I | I control-plane high-water, independently witnessed checkpoint, external-anchor receipt, D-anchor reference and integrity/audit verification |
| 8 | Physical storage/media erasure record (`FGT_FAM_08`) | Owner G (Storage/Context; folds standalone `Storage`) | Per-primary/replica/WAL/cache/object/media disposition, deletion receipt, physical postcondition or separately approved retention-exception reference |
| 9 | External recipient, onward-copy, and security audit/credential record (`FGT_FAM_10A` protocol / `FGT_FAM_10B` audit) | Owner H (BMCP recall) / Owner I (governance, audit & credential revocation) | Recipient identity, onward-copy scope, delivery/recall/deletion receipt, provider limitation, audit tombstone, credential revocation, and unresolved status |
| 10 | Backup/replica/restore-path record (`FGT_FAM_09`) | Owner G (`accountable_owner`, Storage/Context execution) + Owner I (`governance_owner_opt`, control-plane governance) | Backup-set/object-version identity, quarantine/expiry/deletion evidence, restore-path binding and post-restore catch-up proof |

The nine broad inventory classes in §3.1 are coverage categories, not the record count. Derived/copied artifacts are represented under F or their owning recipient/storage record; audit/observability references are evidence attached to the relevant record. The ten rows above are the exhaustive domain-local record-family mapping for the shared envelope. A missing row, owner, member enumeration or evidence binding is an inventory gap and blocks a sealed/complete result.

D alone creates/advances Forget operation and fence fields. I alone governs the independent anti-rollback control plane and audits D-issued anchors; I does not mint/repair fences. Each effective D fence anchor is durably recorded outside the protected local database/backup set, bound to authenticated D issuer/lineage, tenant, partition, exact target scope, target-set digest, D fence reference, integrity and audit time. I's record is independent evidence of D's fence, not a second fence generation. `ProducerDomainInventoryEpoch`, `ProducerRegistrationHighWater`, `ForgetFenceCursor`, `PermissionEpoch` and `IndexWatermark` remain distinct typed namespaces.

Every domain consumer preserves the shared envelope when registering, projecting, purging, restoring or reporting a target. Missing, ambiguous, stale or mismatched fields yield `Unknown`/blocked, never `Confirmed`. FTS5 and all search indexes are one-way disposable projections; they MUST NOT decide canonical existence, Forget completion or restore safety. Rebuilds consult current D fence and I anchor before an item becomes queryable.

The shared lock key is `(TenantId, PartitionId, ForgetTargetScopeDigest)`. Lease expiry/process death does not close a target: takeover invalidates the stale holder, rereads both authorities, reconciles registered work and keeps the deny barrier until a catch-up proof covers the same target-set digest. The proof binds both high-water references, applied operations, projection coverage, zero unresolved targets, verifier and time. If I control plane is unreachable/unverifiable, affected targets remain `Unknown`; reads, rebuilds and restore activation fail closed.
## SSOT-6 Arbitration Addendum — Unified Topology & Phase 1 Minimal Memory Poisoning Defense Subset (Issue #4247)

1. **Unified 7-Domain Operational / 8-Party Signoff Topology Closure**: `SEC13-04` (`forget-cross-domain-attestation-and-inventory-seal-contract.md`) and `SEC12-02` (`global-forget-legal-hold-and-completion-envelope-v2-contract.md`) are reconciled with `SEC20-05` and this matrix onto the single canonical `Owner A–I` topology (`Owner I` governance/verifier + 6 execution domains `Owner C/D/E/F/G/H`, with `Owner A` governance parity for 8-party signoff; standalone `"Storage"` is retired into `Owner G` and rejected fail-closed with `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE`).
2. **Phase 1 Minimal Mandatory Memory Poisoning Defense Subset (`I-12`)**: To resolve the three unmapped taint models (`SEC12-03` 1D 5-level `taint_class`, `#3880` 2D FIDES dual-lattice, and `SEC20-06` `T0..T4`), Phase 1 freezes **one minimal mandatory subset**:
   - **Canonical Phase 1 Taint Lattice**: Adopt `SEC12-03`'s 1D totally ordered 5-level `taint_class` (`verified_internal < user_direct < tool_untrusted < external_untrusted < quarantined`), mapped 1-to-1 to `SEC20-06` tiers (`T0 = verified_internal`, `T1 = user_direct`, `T2 = tool_untrusted`, `T3 = external_untrusted`, `T4 = quarantined`), enforcing monotonic `output.taint_class >= max_risk(inputs)` (`I-12a`), compaction anti-laundering (`I-12b`), and Spotlighting inference-boundary isolation with zero automatic external URL/image exfiltration on `>= tool_untrusted` (`I-12c`).
   - **Phase 2 Deferrals (Stripped from Phase 1 Critical Path)**: Heavy dual-LLM cross-verification, multi-path consensus classifiers, and 2D FIDES confidentiality/integrity extensions (`#3880`, whose future integrity axis MUST preserve monotonic alignment with `taint_class` without reversing partial order) are explicitly deferred to Phase 2.
