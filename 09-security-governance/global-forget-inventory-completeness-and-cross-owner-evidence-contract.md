---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (global inventory and completion policy) with Owner A (architecture co-signature); local evidence remains with Owners D/E/F/G/H and joint storage execution under G/D/I"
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
        - "Issue #3499 / SEC17-04; implementation contract proposal only"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Architecture contract and executable specification tests; no runtime implementation, Owner ratification or production conformance is claimed."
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
    canonical_status: Candidate
    canonical_scope: "SEC17-04 closed-world global Forget target inventory, shadow-consumer quarantine and six-domain evidence acceptance"
    canonical_scope_id: "security-governance/sec17-04-global-forget-completeness"
    canonical_scope_keywords:
      - SEC17-04
      - global-forget
      - shadow-consumer
      - cross-owner-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
---
# SEC17-04 — Global Forget Inventory Completeness, Shadow-Consumer Isolation and Six-Domain Evidence Contract

- **Issue / blocker:** #3499; closes the architectural definition gap for `INT-P0-03` only after independent Owner acceptance and implementation evidence.
- **Authority:** Owner I owns the global registry, completeness verdict and global completion decision. Owner A co-signs the registry contract. Owner D remains the sole issuer/advancer of `ForgetFence`; Owners E/F/G/H own local execution evidence. Canonical storage durability, compaction and cold/backup execution are jointly evidenced under Owners G + D + I. There is no tenth Storage Owner.
- **Status:** Candidate contract. This document does not claim runtime implementation, Owner ratification or production conformance.
- **Related:** `global-forget-target-inventory-and-completion-evidence.md`; `../03-memory-brain/forget-fence-operation-and-publication-gate.md`; `forget-anti-rollback-recovery-addendum.md`; invariants I-05, I-13, I-20, I-23 and I-24. No I-25 is introduced.

## 1. Scope and authority boundaries

This contract closes three specific false-green paths: (1) local D registration is complete while I's global inventory omits a derivative-capable target; (2) an unregistered shadow consumer continues to read, subscribe, export, replay or restore protected material; and (3) a global completion claim is made without six mutually consistent, attributable domain evidence payloads.

The registry is jointly signed by **Owner I and Owner A**. Neither signature substitutes for the other. I owns global target enumeration, inventory versioning, reconciliation and completion evaluation. A provides architecture co-signature and validates that the registry's closed-world scope covers all relevant system boundaries. D owns the canonical ForgetOperation/Fence and its local producer ledger. E, F, G and H provide evidence for their own execution boundaries. Physical storage execution is a role, not an Owner: canonical durability, compaction and cold/backup evidence is jointly accountable to G (storage/context), D (canonical fence and lineage) and I (global retention, witness and completion policy).

## 2. GlobalProducerAndRecipientInventoryRegistry

The registry is an immutable, versioned, closed-world declaration of every producer, recipient, consumer, exporter, replay source, restore source, cache, derived index, context projection, adapter and persistence tier that can create, transform, retain, copy, serve, apply, restore or disclose a forgettable target or derivative.

Required envelope:

- `registry_id`, `target_inventory_version` (strictly increasing positive integer), `previous_registry_digest` (null only for genesis), `issued_at`, `expires_at` (finite), and `registry_status`;
- `inventory_manifest_digest` = SHA-256 of RFC 8785 JCS canonicalized manifest bytes; `d_registry_digest` and `i_global_inventory_digest` are independently computed source digests, not caller assertions;
- `targets[]`, each with stable `caller_inventory_target_id`, owner domain, target class, producer/consumer/recipient role, capability set, scope coverage, lifecycle status, registration evidence and explicit lineage/derivative edges;
- `ReconciliationProof` containing both source snapshots, both source watermarks, canonicalized set digests, set differences, attribute mismatches and the result of the joint signature checks;
- two distinct signatures over the exact same canonical payload digest: Owner I and Owner A. Signature identity, key status, algorithm policy, validity and revocation are verified under the existing authorization contract.

Let `P_I` be the set of active and draining target IDs in the I global manifest and `P_D` the set of corresponding producer/recipient IDs in D's authoritative local registry. The required reconciliation is:

- `delta_missing_in_d = P_I \ P_D`;
- `delta_unattested_in_i = P_D \ P_I`;
- `delta_attribute_mismatch = {id | owner, role, scope, capability, lineage or lifecycle attributes differ}`.

The registry is complete only if all three sets are empty, both source snapshots are current and readable, the two signatures are valid and bind the exact same manifest digest, and the version is strictly greater than the last accepted version. Missing, stale, unreadable, malformed or unverifiable inputs are not empty sets.

**Fail-closed transition:** any non-empty difference, invalid/missing signature, stale source snapshot, version rollback, digest mismatch or indeterminate comparison MUST atomically place both the D publication/admission gate and I global coordinator into `BLOCKED_REGISTRY_INCOMPLETE`. Known targets remain suppressed; no completion or publication permission is inferred from partial reconciliation. Recovery requires a new jointly signed version, complete re-enumeration and successful reconciliation. A local-only repair cannot clear the global block.

## 3. ShadowConsumerDetectionAndQuarantineRule

Every producer, consumer, exporter, replay worker, restore path, cache warmer and snapshot reader MUST present all three admission pins before it receives protected bytes or a usable subscription:

1. `caller_inventory_target_id` resolving to an active registered target;
2. `registry_version_pin` equal to the currently accepted registry version;
3. `registry_manifest_digest_pin` equal to the accepted manifest digest.

Admission rejects missing, unknown, retired, `DECOMMISSIONED_VERIFIED`, stale-version, wrong-digest, scope-mismatched or capability-mismatched identities with `ERR_UNREGISTERED_FORGET_TARGET`. Rejection occurs before payload disclosure, lease issuance, queue admission, subscription activation or export. No compatibility default, cached ALLOW, inferred identity or fallback registry is permitted.

A runtime shadow connection or unpinned data path triggers immediate capability-lease revocation, connection/stream termination and quarantine of the overlapping `scope_id`. The affected Forget operation cannot become `COMPLETE`; any previously emitted completion proof for that scope is superseded and reopened. Re-entry requires (a) registry registration under a new jointly signed version, (b) a complete target/lineage rescan, and (c) fresh evidence for the affected scope; alternatively, an independently verifiable zero-residual attestation may prove that the path is permanently removed. Detection or quarantine is not itself proof of erasure.

## 4. SixOwnerForgetConformanceEvidenceMatrix

All six DSSE payloads bind the identical tuple `(forget_operation_id, target_inventory_version, forget_fence_generation, scope_id)` and the same `inventory_manifest_digest`. Each payload includes `covered_target_ids`, evidence schema/version, producer Owner identity, signer identity, issue/expiry bounds, evidence references and payload digest. The union of `covered_target_ids` MUST equal exactly the current registry's active plus draining target IDs in the operation scope; no missing, extra, retired-only or duplicate-ambiguous coverage is accepted.

| Evidence domain | Accountable Owner | Mandatory machine-verifiable payload fields |
|---|---|---|
| D — Memory Brain / Governance / ForgetFence | D | `d_registry_digest`; `fence_publication_seq`; `acked_producer_count`; `dlq_residual_count == 0`; `wal_tombstone_lsn`; D-issued fence receipt and exact covered IDs |
| E — Memory Compiler | E | `compiler_pipeline_ids[]`; `inflight_compile_fence_gen >= forget_fence_generation`; `candidate_staging_residual_count == 0`; `lineage_tombstone_propagated == true` (I-05) |
| F — Memory Runtime | F | `index_shard_ids[]`; `working_set_cache_invalidation_epoch`; `post_fence_query_probe_hits == 0`; `tombstone_filter_watermark >= forget_fence_generation` |
| G — Storage / Context | G | `context_store_partitions[]`; `replay_buffer_cutoff_generation >= forget_fence_generation`; `derived_context_residual_count == 0`; `policy_boundary_enforcement_digest` |
| H — BMCP Protocol / Integration | H | `notified_adapter_and_recipient_ids[]`; `bmcp_forget_ack_digests[]`; `downstream_export_pause_fence_gen >= forget_fence_generation` |
| Storage execution evidence (not a seventh domain or Owner) | Joint G + D + I | `sanitization_method` (`CRYPTO_ERASE`, `COMPACTION_PURGE` or `PHYSICAL_DESTROY`); `crypto_shred_key_ids[]` when applicable; `compaction_watermark_lsn >= wal_tombstone_lsn`; `backup_tier_retention_fence_gen`; `verification_mode`; attributable G/D/I joint evidence |

The legacy `G` row is corrected to **Owner G — Storage / Context**, not governance/policy. Governance/policy boundaries remain Owner I. The legacy `Storage Owner` row is retired: storage is a physical execution/evidence role jointly governed by G/D/I, not a tenth Owner. The six required evidence domains are D/E/F/G/H plus the separately labeled storage execution payload; the storage payload is counted as the sixth evidence domain in the six-domain matrix, and does not add a new authority.

Storage verification MUST identify which method actually ran and the scope/tier it covered. `CRYPTO_ERASE` requires evidence of key destruction and key-to-data coverage; `COMPACTION_PURGE` requires a compaction watermark and residual scan; `PHYSICAL_DESTROY` requires attributable media custody/destruction evidence. `backup_tier_retention_fence_gen` must prove that every backup tier is fenced or quarantined; unknown/unbounded retention or an unverified tier remains pending. Do not claim that one sanitization method occurred merely because it is configured.

## 5. Global completion predicate and replay resistance

`GlobalForgetStatus = COMPLETE` is permitted only when all of the following are true for one exact operation/scope:

- the current registry is jointly signed, monotonic, unexpired and reconciled with all three differences empty;
- the D Fence is current and valid, and the D producer barrier has no unresolved work or DLQ residual;
- all six domain payloads are present, signature-valid, schema-valid and bound to the same four-tuple and manifest digest;
- their covered-target union equals the active-plus-draining inventory set exactly;
- every numeric watermark is compared only within its own typed namespace and meets the corresponding fence/LSN lower bound;
- all residual counts and query probes are zero; all recipient acknowledgments, context invalidation, backup-tier controls and storage verification are evidenced;
- no shadow consumer, unregistered path, active lease, unresolved exception or stale PermissionEpoch can reintroduce or disclose the target.

Any missing domain, 5/6 receipt set, invalid storage joint evidence, mixed generation, old inventory version, different `scope_id`, duplicate conflicting target coverage, digest mismatch, signature failure, stale/expired evidence, unknown field required by the schema, nonzero residual or indeterminate check MUST remain non-COMPLETE (normally `BLOCKED_REGISTRY_INCOMPLETE` for inventory faults or `TargetCleanupPending` for cleanup/evidence faults). `COMPLETE` is never inferred from receipt count alone.

Replay prevention is exact tuple equality, not numeric proximity: a receipt from `forget_fence_generation - 1`, an earlier `target_inventory_version`, a different operation ID or another scope is rejected. `ForgetFenceGeneration`, registry version, `PermissionEpoch`, LSN and domain-local watermarks are distinct typed namespaces; never compare or cast them as interchangeable integers. A changed target set requires a new inventory version and reopens the operation.

## 6. Adversarial acceptance gates

| Gate | Adversarial fixture | Required result |
|---|---|---|
| `GATE-SEC17-04-01` D/I drift | Inject non-empty `delta_unattested_in_i`, then separately `delta_missing_in_d` | Both D and I gates enter `BLOCKED_REGISTRY_INCOMPLETE`; no publish/complete |
| `GATE-SEC17-04-02` dual signature and monotonic version | Remove either I or A signature; then replay a lower `target_inventory_version` | Reject; retain prior accepted registry; both gates fail closed |
| `GATE-SEC17-04-03` shadow consumer | Attempt admission with unknown ID, retired ID and stale/wrong digest pin | Reject before bytes/lease/subscription; return `ERR_UNREGISTERED_FORGET_TARGET`; emit alert and quarantine scope |
| `GATE-SEC17-04-04` six-domain completeness | Omit each evidence domain in turn; omit G/D/I joint storage evidence | `GlobalForgetStatus` never becomes `COMPLETE` |
| `GATE-SEC17-04-05` replay and scope binding | Mix prior fence generation, old inventory version, another operation or another `scope_id` | Reject every mixed receipt; preserve pending/blocked state (I-13, I-20) |
| `GATE-SEC17-04-06` Owner map and bilingual parity | Inject tenth Owner, map G to governance, or remove EN/ZH counterpart | Reject; only Owners A–I exist; I-23/I-24 parity gate fails |

The pytest suite in `tests/test_sec17_04_global_forget_contract.py` is an executable structural contract: it checks that the canonical text contains each gate, exact owner boundary, required field and fail-closed predicate. It does not simulate cryptography or claim production enforcement. Independent owner tests must additionally validate actual signature verification, admission ordering, storage erasure and race behavior before the blocker can be marked closed.

## 7. External standards alignment and non-claims

This contract uses the following primary frameworks as design references, not as claims of certification or legal advice:

- [NIST Privacy Framework 1.1 (NIST.CSWP.40)](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.40.pdf) and its [v1.1 Core](https://www.nist.gov/document/privacy-framework-11-core-pdf): ecosystem/system/role inventory and auditable governance obligations inform the closed-world registry and reconciliation proof.
- [GDPR Article 17(2) and Article 19](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504), [CJEU C-129/21](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62021CC0129), and [UK ICO Right to Erasure guidance](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/individual-rights/individual-rights/right-to-erasure/): downstream-recipient propagation and evidence for backup/derived-system handling inform target coverage and completion evidence.
- [NIST SP 800-88 Rev. 2 (September 2025)](https://csrc.nist.gov/pubs/sp/800/88/r2/final): sanitization method, verification mode and auditable media-clearing evidence inform the joint Storage execution payload.
- [SLSA v1.0 Provenance](https://slsa.dev/spec/v1.0/provenance) and [in-toto Link Predicate](https://github.com/in-toto/attestation/blob/main/spec/predicates/link.md): closed-world attestation and fail-closed parsing principles inform the exact target coverage, payload binding and rejection of missing/indeterminate evidence.

These references do not imply that a framework mandates this exact schema, that this repository is certified, or that a particular sanitization action has run. Applicability and legal interpretation remain subject to the responsible governance and legal review.

## 8. Cross-document authority and closure boundary

This contract specializes, and does not replace, `global-forget-target-inventory-and-completion-evidence.md` (I global inventory and completion) or `forget-fence-operation-and-publication-gate.md` (D local Fence, registration and publication). The former's legacy G/Storage sign-off rows are corrected by this matrix. The latter MUST treat global registry incompleteness and shadow-consumer findings as publication blockers while preserving D as sole Fence issuer. `forget-anti-rollback-recovery-addendum.md` continues to govern I's independent anti-rollback Witness and restore adjudication.

This contract closes the **architectural-definition gap** for `INT-P0-03`. Runtime implementation/conformance remains **OPEN** until Owners A, D, E, F, G, H and I independently accept their assigned obligations and the required execution evidence is reviewed. This document does not manufacture approvals, runtime evidence or release authorization.
