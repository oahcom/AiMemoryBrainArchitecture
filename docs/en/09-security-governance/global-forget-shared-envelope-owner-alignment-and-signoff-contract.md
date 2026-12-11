---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I (Primary, Security/Auth/Isolation); Owner A/C/D/E/F/G/H (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-469/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate architecture contract for Issue #3772 (SEC20-05); cross-Owner signoff and runtime conformance verification pending."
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
    canonical_status: Candidate
    canonical_scope: "global-forget-shared-envelope-owner-alignment-and-signoff-contract"
    canonical_scope_id: "security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract"
    canonical_scope_keywords:
      - "sec20-05"
      - "forget-shared-envelope"
      - "owner-alignment"
      - "signoff-receipt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
---
- Source: [09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md](../../../09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md)
- Source revision: 111dd53ab64395497ac7e83ec6b9566d2ade3fd2
# Global Forget Shared Envelope, Ten-Family Canonical Owner Alignment, and Exact-Version Signoff Receipt Contract
- **Owner / Status / Anchors**: Owner I (Primary, Security, Identity & Governance) + Owner A, C, D, E, F, G, H (Required Cross-Domain Signatories). **CANDIDATE (Pure-Architecture Contract)** closing Issue `#3772` (`SEC20-05`), anchored to `I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`, `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (L357–394; Bug-07, `DG-OPEN-04`, `DG-OPEN-05`), and `09-security-governance/forget-retention-backup-and-erasure-policy.md`. Zero `crates/**` edits.
## 1. Scope, Non-Overlap Boundary, and Baseline Contradictions Closed
Governs three orthogonal surfaces (non-overlapping with `SEC12-02` 7-class derived inventory & `GlobalCompletionEnvelope_v2`): (1) strongly typed 5-namespace watermark discrimination & monotonic fencing-token coordination on `(TenantId, PartitionId, ForgetTargetScopeDigest)` (`CanonicalForgetSharedEnvelopeV1`); (2) canonical `Owner A–I` alignment of the ten Bug-07 Forget record families (`FGT_FAM_01`..`FGT_FAM_10`, split into `10A` for `Owner H` and `10B` for `Owner I`), explicitly adding `Owner C` and folding standalone `Storage` into `Owner G` (`TenFamilyOwnerAlignmentMatrixV1`); (3) exact-version 8-party cryptographic signoff receipts modeled on in-toto Statement v1 + DSSE Envelope v1 (`ExactVersionCrossOwnerSignoffReceiptV1`).
- **Baseline contradictions closed (L357–394)**: (1) Role-drift (L361–366 mislabeled `G` as governance/policy, added uncanonical standalone `Storage`, omitted `Owner C` & `Owner A` vs. L375–386); (2) untyped 5 watermark namespaces & missing monotonic fencing-token takeover FSM; (3) unbound `PENDING` signoffs lacking exact-version (`spec_git_sha` + `doc_blob_sha256`) invalidation.
## 2. Production Failure Modes Prevented
- **FM-01 (Cross-namespace bare `uint64` watermark comparison)**: Comparing `ForgetFenceCursor`, `PermissionEpoch`, `IndexWatermark`, `ProducerRegistrationHighWater`, or `ProducerDomainInventoryEpoch` as bare integers causes premature barrier release (`I-20`). **FM-02 (Stale fencing-token zombie overwrite)**: Delayed/partitioned Forget executor committing terminal disposition after lease expiry without monotonic fencing-token verification resurrects suppressed state (`I-16`, `I-20`). **FM-03 (Owner drift & omitted `Owner C` blind spot)**: Uncanonical standalone `Storage` and missing `Owner C` leave Agent Integration staging/cache outside accountability (`DG-OPEN-04`, `I-13`, `I-20`). **FM-04 (Floating-version signoff)**: Signoffs without 40-char `spec_git_sha` + 64-char `doc_blob_sha256` survive normative edits (`DG-OPEN-05`). **FM-05 (Fail-open on unreachable control plane or `< 8`-party quorum)**: Treating unreachable `Owner I` anti-rollback control plane or partial quorum as `Confirmed` violates Fail-Closed safety (`I-20`).
## 3. `CanonicalForgetSharedEnvelopeV1`
Every domain-local Forget record across all ten families MUST carry one shared strongly typed envelope. Domain-specific fields MAY extend additively but MUST NOT redefine, weaken, or contradict any authority field.
### 3.1 Five Mutually Exclusive Watermark Namespaces (`WatermarkNamespaceTag`)
The five watermark namespaces MUST be represented by closed mutually exclusive enum `WatermarkNamespaceTag`; bare `uint64` cross-namespace comparison, coercion, or arithmetic MUST NOT occur:
| `namespace_tag` | Canonical Watermark | Sole Authority | Scope & Prohibited Substitution |
|---|---|---|---|
| `WM_NS_PRODUCER_DOMAIN_INVENTORY_EPOCH` | `ProducerDomainInventoryEpoch` | `Owner I` | Global closed-world producer/recipient registry epoch; MUST NOT substitute for D barrier/fence |
| `WM_NS_PRODUCER_REGISTRATION_HIGH_WATER` | `ProducerRegistrationHighWater` / `WorkItemBarrier` | `Owner D` (consumed by `Owner E`) | Per-operation admitted producer work-item barrier; MUST NOT substitute for inventory epoch/fence |
| `WM_NS_FORGET_FENCE_CURSOR` | `ForgetFenceCursor` / `ForgetFenceGeneration` | `Owner D` | Canonical target/lineage suppression fence generation; MUST NOT be minted by `Owner I` or substituted |
| `WM_NS_PERMISSION_EPOCH` | `PermissionEpoch` | `Owner I` | Policy/authorization domain epoch (`I-13`); MUST NOT substitute for `ForgetFenceCursor` |
| `WM_NS_INDEX_WATERMARK` | `IndexWatermark` | `Owner F` | Per-partition derived-index/FTS5 watermark (disposable view); MUST NOT prove canonical Forget completion |
Each watermark reference MUST use `TypedWatermarkRef { namespace_tag: WatermarkNamespaceTag, authority_owner: CanonicalOwnerId, scope_binding_digest: HexSha256 (64-char lowercase), monotonic_value_u64: uint64, issuer_signature_ref: string }`. **Strict comparison law**: Ordering/equality between `a` and `b` MUST fail closed with `ERR_SEC20_05_NAMESPACE_MISMATCH` unless `a.namespace_tag == b.namespace_tag`, `a.authority_owner == b.authority_owner`, and `a.scope_binding_digest == b.scope_binding_digest`.
### 3.2 Normative Field Schema (`CanonicalForgetSharedEnvelopeV1`)
- **Identity & Ownership (REQUIRED)**: `envelope_schema_version` (MUST equal `"CanonicalForgetSharedEnvelopeV1"`), `forget_operation_id` (issued solely by `Owner D`), `target_family_id` (`FGT_FAM_01`..`FGT_FAM_10B` matching §4), `accountable_owner` (`Owner C`..`Owner I`; for `FGT_FAM_09` MUST equal `Owner G`; standalone `"Storage"` MUST be rejected), `governance_owner_opt` (CONDITIONAL: MUST equal `Owner I` when `target_family_id == FGT_FAM_09`; MUST be `null` for single-owner families), `target_id` (non-recycled unique ID within `ProducerDomainInventoryEpoch`).
- **Scope, Lock & Fence (REQUIRED)**: `scope_ref` (`{tenant_id, partition_id, target_scope_canonical}`, `I-13`), `forget_target_scope_digest` (`HexSha256` = `SHA256(JCS({tenant_id, partition_id, target_scope_canonical, target_set_digest}))`), `shared_lock_key` (`(TenantId, PartitionId, ForgetTargetScopeDigest)`), `fencing_token` (strictly monotonic `uint64 >= 1` incremented on every lease acquisition/takeover), `forget_fence_cursor` (`TypedWatermarkRef` with `WM_NS_FORGET_FENCE_CURSOR` and `Owner D`), `target_set_digest` (`HexSha256` of sealed enumeration), `source_lineage_refs` (non-empty `string[]`).
- **Action, Retry, Watermarks & Attestation**: `domain_action` (`SUPPRESS | BARRIER_DRAIN | PURGE_PROJECTION | RECONCILE_CONTEXT | CLEAR_CACHE | ERASE_MEDIA | RECALL_EXTERNAL`), `attempt_id` (REQUIRED fresh ID; retries MUST link `prior_attempt_id`, `I-16`), `prior_attempt_id` (CONDITIONAL non-null on retry/takeover), `lifecycle_disposition` (`Pending | Confirmed | Failed | Unknown | PolicyException`), `optional_watermarks` (CONDITIONAL `TypedWatermarkRef[]` for domain-applicable tags; duplicates per tag prohibited), `evidence_refs` (REQUIRED non-empty `string[]`), `emitted_at_utc` (REQUIRED RFC 3339 UTC), `issuer_principal_ref` (REQUIRED verified identity bound to `accountable_owner`).
### 3.3 Shared Lock Key & Monotonic Fencing-Token Takeover State Machine
All Forget execution, catch-up, and terminal disposition writes MUST serialize on `shared_lock_key = (TenantId, PartitionId, ForgetTargetScopeDigest)`: `UNLOCKED --[acquire_lease: T=T_prev+1]--> LEASED(T) --[verify D fence + I anchor + catch-up proof]--> CATCHUP_VERIFYING(T) --[zero unresolved & digest match & token==T]--> TERMINAL_COMMITTED(T)`; from `LEASED(T)` or `CATCHUP_VERIFYING(T)` on `lease_expired | holder_crash` -> `TAKEOVER_PENDING(min_next=T+1) --[new holder: T_new>=T+1, invalidates T]--> LEASED(T_new)`; from `CATCHUP_VERIFYING(T)` on `I control plane unreachable | digest mismatch` -> `UNKNOWN_BLOCKED(deny_barrier=ACTIVE)`.
- **Mandatory rules**: (1) Any write/commit with `fencing_token < active_fencing_token` MUST be rejected 100% with `ERR_SEC20_05_STALE_FENCING_TOKEN` and audited (`I-16`, `I-20`). (2) Lease expiry/crash MUST keep deny barrier active; takeover executor MUST acquire strictly higher `fencing_token`, invalidate stale holder, re-read `Owner D` (`ForgetFenceCursor`) & `Owner I` (anti-rollback anchor), and produce `CatchUpProof` covering exact `target_set_digest` with zero unresolved targets before `TERMINAL_COMMITTED`. (3) Unreachable/unverifiable `Owner I` control plane MUST leave targets `Unknown` (`ERR_SEC20_05_CONTROL_PLANE_UNREACHABLE`); reads/rebuilds/restores MUST fail closed. (4) Lease TTL, heartbeat interval, and takeover grace timeout MUST remain `[TO_VALIDATE]` (`I-22`).
## 4. `TenFamilyOwnerAlignmentMatrixV1`
All ten Bug-07 record families MUST map exclusively to canonical `Owner C–I` execution roles (`Owner A` stewards parity & 8-party signoff; standalone `Storage` is retired into `Owner G`; `Owner C` owns `FGT_FAM_05`; `FGT_FAM_10` splits into `10A -> Owner H`, `10B -> Owner I`):
| Family ID | Canonical Record Family | Accountable Owner (`C–I`) | Legacy Bug-07 Crosswalk & Required Additive Evidence |
|---|---|---|---|
| `FGT_FAM_01` | Canonical Forget Operation & Fence | `Owner D` (Memory Brain) | Row #1 (`D`): immutable `ForgetOperationId`/`ForgetFenceCursor`, generation, suppression linearization receipt, lineage |
| `FGT_FAM_02` | Producer Registration & Admitted-Work Barrier | `Owner E` (Memory Compiler, consuming `Owner D`) | Row #2 (`E`): producer class/instance, registration receipt, `WM_NS_PRODUCER_REGISTRATION_HIGH_WATER`, `WorkItemBarrier`, terminal work disposition |
| `FGT_FAM_03` | Derived-Index & Retrieval Projection | `Owner F` (Memory Runtime / Retrieval) | Row #3 (`F`): projection identity/generation, `WM_NS_INDEX_WATERMARK`, purge/rebuild result, lineage; FTS5/indexes remain disposable |
| `FGT_FAM_04` | Context Membership, Snapshot/Delta & Delivery | `Owner G` (Memory Context & Storage/Context) | Row #4 (`G`): context revision/snapshot/delta, delivery intent/receipt, stale-delivery cancellation, reconciliation watermark |
| `FGT_FAM_05` | Agent Integration Cache, Staging & Inference-Assembly | `Owner C` (Agent Integration) | Previously omitted gap (`Owner C`): authenticated runtime identity, local staging/cache purge ACK, inference-assembly invalidation proof (`I-11`, `I-12`) |
| `FGT_FAM_06` | Producer/Recipient Domain Registry & Inventory Seal | `Owner I` (Security, Identity & Governance) | Row #6 (`I`): `WM_NS_PRODUCER_DOMAIN_INVENTORY_EPOCH`, registry version, complete member enumeration, `TargetInventorySeal` |
| `FGT_FAM_07` | Independent Anti-Rollback Control-Plane Anchor | `Owner I` (Security, Identity & Governance) | Row #7 (`I`): control-plane high-water, witnessed checkpoint, external-anchor receipt, D-anchor ref, integrity verification |
| `FGT_FAM_08` | Physical Storage, Replica, WAL & Media Erasure | `Owner G` (folds standalone `Storage`) | Row #8 (`Storage` -> `Owner G`): per-primary/replica/WAL/cache/object/media disposition, NIST SP 800-88 Rev. 2 receipt or retention-exception ref |
| `FGT_FAM_09` | Backup Catalog, Restore Quarantine & Catch-Up | `Owner G` (`accountable_owner`); `governance_owner_opt = Owner I` | Row #10 (`Storage + I` -> `Owner G + Owner I`): backup-set/object-version identity, quarantine/expiry/deletion evidence, restore binding, catch-up proof |
| `FGT_FAM_10A` | Adapter Managed-Region, BMCP Wire & Protocol Recall | `Owner H` (BMCP Protocol & Adapter Layer) | Row #5 (`H`) + protocol part of Row #9: adapter/region identity, capabilities, clear/quarantine ACK, BMCP session/queue & protocol recall |
| `FGT_FAM_10B` | External Recipient Governance, Audit & Credential Revocation | `Owner I` (Security Audit & Credential Layer) | Governance/audit part of Row #9 (`I`): onward-copy recipient/receipt, provider exception record, non-reconstructive audit tombstone, credential/key revocation |
**Non-canonical role rejection**: Any record naming `"Storage"`, `"Storage Owner"`, `"Owner J"`, or any role outside canonical `Owner A–I` MUST be rejected fail-closed with `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE`.
## 5. `ExactVersionCrossOwnerSignoffReceiptV1`
Cross-Owner signoff MUST NOT rely on mutable prose tables alone (`DG-OPEN-05`). Every signatory MUST emit an immutable **in-toto Statement v1** (`_type: "https://in-toto.io/Statement/v1"`, `predicateType: "https://aimba.oahcom.dev/attestations/global-forget-signoff/v1"`, `subject` binding `09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md` with `gitCommit` + `sha256`) wrapped in **DSSE Envelope v1** (`payloadType: "application/vnd.in-toto+json"`, non-empty `signatures` verified via `Owner I` allowlist).
- **Normative Predicate Fields (ALL REQUIRED)**: `receipt_schema_version` (MUST equal `"ExactVersionCrossOwnerSignoffReceiptV1"`), `signoff_scope_id` (MUST equal `"security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract"`), `signatory_owner` (`Owner A | C | D | E | F | G | H | I`), `signatory_principal_ref` (bound to authorized key/issuer), `disposition` (`APPROVED | REJECTED | DEFERRED`), `spec_git_sha` (`^[0-9a-f]{40}$`), `doc_blob_sha256` (`^[0-9a-f]{64}$`), `bilingual_en_blob_sha256` (`^[0-9a-f]{64}$`, `I-23`/`I-24`), `bilingual_zh_blob_sha256` (`^[0-9a-f]{64}$`, `I-23`/`I-24`), `covered_families` (`FGT_FAM_*` or `GOVERNANCE_PARITY` for `Owner A`), `evidence_refs` (non-empty `string[]`), `signed_at_utc` (RFC 3339 UTC within `[TO_VALIDATE]` freshness).
- **8-Party Quorum & Version-Drift Invalidation**: (1) Closure requires valid `APPROVED` receipts from all 8 signatories (`Owner I` Primary + `Owner A, C, D, E, F, G, H`); any missing signatory MUST yield `INCOMPLETE` (`ERR_SEC20_05_SIGNOFF_QUORUM_INCOMPLETE`). (2) Any mismatch in `spec_git_sha`, `doc_blob_sha256`, `bilingual_en_blob_sha256`, or `bilingual_zh_blob_sha256` MUST automatically transition the receipt to `INVALIDATED_VERSION_DRIFT` (`ERR_SEC20_05_SIGNOFF_VERSION_DRIFT`) and MUST NOT count toward quorum. (3) `DEC-12`: `QUORUM_VERIFIED` certifies exact-version spec signoff only and MUST NOT be construed as runtime implementation or erasure completion.
## 6. Fail-Closed Error Codes, Falsifiable Gates, and `[TO_VALIDATE]` Registry
- **Fail-Closed Error Codes**: `ERR_SEC20_05_NAMESPACE_MISMATCH` (cross-namespace comparison/coercion -> reject, target `Unknown`, `I-13`/`I-20`); `ERR_SEC20_05_STALE_FENCING_TOKEN` (`fencing_token < active_fencing_token` -> 100% reject + audit, `I-16`/`I-20`); `ERR_SEC20_05_CONTROL_PLANE_UNREACHABLE` (`Owner I` anchor unreachable -> target `Unknown`, deny barrier active, `I-20`); `ERR_SEC20_05_NON_CANONICAL_OWNER_ROLE` (standalone `"Storage"`/non-`A–I` -> reject, `I-13`/`I-20`); `ERR_SEC20_05_SIGNOFF_VERSION_DRIFT` (`spec_git_sha`/blob SHA-256 mismatch -> auto-invalidate, quorum blocked, `I-22`/`I-23`/`I-24`); `ERR_SEC20_05_SIGNOFF_QUORUM_INCOMPLETE` (`< 8` valid `APPROVED` receipts -> `PENDING`/`INCOMPLETE`, `I-20`/`I-22`).
- **Falsifiable Gates (`GATE-SEC20-05-01`..`06`)**: `01` cross-namespace pairs (e.g., `WM_NS_FORGET_FENCE_CURSOR(42)` vs. `WM_NS_PERMISSION_EPOCH(42)`/`WM_NS_INDEX_WATERMARK(42)`) MUST fail 100% with `ERR_SEC20_05_NAMESPACE_MISMATCH`, same-namespace MUST evaluate deterministically; `02` takeover `T -> T+1` + delayed commit `T` MUST fail 100% with `ERR_SEC20_05_STALE_FENCING_TOKEN`; `03` `FGT_FAM_01`..`10B` MUST yield 100% `Owner C–I` assignment, `Owner C` on `FGT_FAM_05`, 0 standalone `Storage`; `04` missing signatory or 1-byte SHA mutation MUST fail 100% with `QUORUM_INCOMPLETE` / `VERSION_DRIFT`; `05` baseline L357–394 MUST eliminate standalone `Storage` and add `Owner C`/`Owner A` with 0 contradiction; `06` Root/EN/ZH MUST achieve 100% heading, table, error-code, RFC 2119, `Source revision`, and `[TO_VALIDATE]` parity (`I-23`, `I-24`).
- **`[TO_VALIDATE]` Registry (`I-22`)**: `shared_lock_lease_ttl_ms` (Phase 2 chaos/failover), `takeover_grace_timeout_ms` (Phase 2 fencing suite), `control_plane_probe_timeout_ms` (Phase 2 partition injection), `signoff_receipt_max_age_days` (governance freshness calibration).
## 7. External Authoritative References
- [GDPR Article 17 (EUR-Lex)](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02016R0679-20160504) | [EDPB Coordinated Enforcement Action](https://www.edpb.europa.eu/documents/coordinated-enforcement-framework/coordinated-enforcement-action-implementation-of-the-0_en) | [NIST SP 800-88 Rev. 2](https://csrc.nist.gov/pubs/sp/800/88/r2/final) | [in-toto Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md) | [in-toto DSSE Envelope v1](https://github.com/in-toto/attestation/blob/main/spec/v1/envelope.md)
