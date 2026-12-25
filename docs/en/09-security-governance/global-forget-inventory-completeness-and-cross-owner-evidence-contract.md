---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md"
---

# Global Forget Inventory Completeness, Shadow Consumer Isolation, and Six-Owner Conformance Evidence Contract (SEC17-04)

- Source: [Normative source specification](../../../09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md)
- Source revision: c6f75968e2781393eb4f44fc2c8ca92f463f23e7
- Chinese counterpart: [全局遗忘清单完备性、影子消费者隔离与六域跨 Owner 符合性证据契约](../../zh-CN/09-security-governance/global-forget-inventory-completeness-and-cross-owner-evidence-contract.md)

- **Scope & Non-Claims**: Candidate pure-architecture specification (`Draft`) for Issue `#3499` (`SEC17-04`, closing `INT-P0-03` and six-owner `Cross-Module Interface Mapping & Sign-off Matrix` evidence gaps on `release/2026-12-10`). Anchors existing invariants `I-05`, `I-13`, `I-20`, `I-23`, and `I-24`; new invariant IDs beyond `I-24` MUST NOT be introduced. Does not modify `crates/**` or CI scripts, and does not claim Owner ratification or deployed runtime enforcement.
- **Authoritative Owner Boundary (Strictly A–I)**: Lead `Owner I` (Security Governance), co-signatory `Owner A` (System Architecture), co-reviewers `Owner C` (Agent Integration, `FGT_FAM_05`), `Owner D` (Memory Brain), `Owner E` (Memory Compiler), `Owner F` (Memory Runtime), `Owner G` (Storage/Context, `FGT_FAM_09`), and `Owner H` (BMCP Protocol). Aligned with `SEC20-05`, implementations and governance records MUST NOT invent a 10th standalone `Storage` Owner; durability/backup/cold sanitization (`FGT_FAM_09`) is unified under `Owner G` with `Owner I` governance.
- **Zero-Overlap Partition**: Does not duplicate `SR20-01` (`Owner D` local 10-state `ProducerWork` DLQ) or PR `#3465` (outer 7-domain DSSE envelope). This contract specifies closed-world D/I inventory reconciliation, shadow-consumer admission quarantine, and the six-domain conformance payloads carried inside the DSSE envelope.

## 1. Standards Alignment & Audit Anchor

- **Audit Anchor**: Resolves `CANDIDATE` / `INT-P0-03 OPEN` and `Cross-Module Interface Mapping & Sign-off Matrix` (`PENDING | REQUIRED`) in `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (correcting `G` and `Storage` row owner drift) and defines deterministic reconciliation for `BLOCKED_REGISTRY_INCOMPLETE` in `03-memory-brain/forget-fence-operation-and-publication-gate.md` (§3.3 InstallForgetFence, §8 E / Storage / I interface mapping, §10 Decision status and unresolved owners, §7 D / E / Storage OPEN Decision Register). Minimal Stage-2 back-links to those two files are included in this PR.
- **External Standards**: Aligns with NIST Privacy Framework 1.1 (`ID.IM-P1..P8` ecosystem inventory, `GV.DE-P4` verifiable audit), GDPR Art. 17(2) & Art. 19 (CJEU C-129/21) and UK ICO Right to Erasure (downstream erasure propagation and backup/derived evidence), NIST SP 800-88 Rev. 2 (Sept 2025 cryptographic erase & verification), and SLSA v1.0 Provenance / in-toto Attestation (closed-world completeness and monotonic fail-closed parsing).

## 2. Closed-World Inventory Registry (`GlobalProducerAndRecipientInventoryRegistry`)

- **Dual-Signature Authority**: Every registry snapshot MUST carry valid signatures from both `Owner I` and `Owner A`. Any snapshot with a single signature, missing signature, or non-monotonic `target_inventory_version` MUST fail closed and MUST NOT be activated.
- **Required Fields**: `target_inventory_version` (strictly monotonic `u64`), `inventory_manifest_digest` (RFC 8785 JCS SHA-256), `d_registry_digest`, `i_global_inventory_digest`, `targets[]` (each binding `target_id`, `target_role in {PRODUCER, DERIVED_STORE, EXTERNAL_RECIPIENT}`, `owner_id in {A..I}`, `state in {ACTIVE, DRAINING, DECOMMISSIONED_VERIFIED}`, `scope_capability`), and `ReconciliationProof`.
- **Deterministic Set-Difference Reconciliation**: Let $P_I = \{t \in \text{Owner I active/draining targets} \mid t.\text{target\_role} = \text{PRODUCER}\}$ be the producer-scoped subset of `Owner I` global inventory (excluding `EXTERNAL_RECIPIENT` targets governed by `Owner H` onward erasure) and $P_D$ be the registered producer set in `Owner D`. Compute $\Delta_{\text{missing\_in\_d}} = P_I \setminus P_D$ and $\Delta_{\text{unattested\_in\_i}} = P_D \setminus P_I$. If $\Delta_{\text{missing\_in\_d}} \neq \emptyset$, $\Delta_{\text{unattested\_in\_i}} \neq \emptyset$, or any target attribute mismatches, both `Owner D`'s publication gate and `Owner I`'s global coordinator MUST transition immediately to fail-closed `BLOCKED_REGISTRY_INCOMPLETE`. Missing fields MUST NOT relax `DENY` to `ALLOW`.

## 3. Shadow Consumer Admission & Quarantine (`ShadowConsumerDetectionAndQuarantineRule`)

- **Mandatory Admission Pinning**: Every producer, derived index, consumer, or exporter subscribing to canonical streams or reading snapshots MUST present `caller_inventory_target_id`, `registry_version_pin`, and `registry_manifest_digest_pin`.
- **Fail-Closed Rejection**: Any caller that is unregistered, in `DECOMMISSIONED_VERIFIED` state, or presents a stale/mismatched `registry_version_pin` or `registry_manifest_digest_pin` MUST be rejected at admission with `ERR_UNREGISTERED_FORGET_TARGET` and emit a shadow-consumer security alert.
- **Runtime Quarantine**: Upon detecting an unauthorized shadow consumer at runtime, the control plane MUST immediately revoke its capability lease and freeze `GlobalForgetStatus` completion for all overlapping `scope_id` values until the target is registered and rescanned or zero-residual erasure is cryptographically attested.

## 4. Six-Owner Conformance Evidence Matrix (`SixOwnerForgetConformanceEvidenceMatrix`)

All 6 DSSE evidence payloads MUST bind the identical 4-tuple `(forget_operation_id, target_inventory_version, forget_fence_generation, scope_id)`, and the union of `covered_target_ids` across all 6 payloads MUST exactly equal the active and draining target set of `target_inventory_version`. Missing any domain payload or joint signature MUST block `GlobalForgetStatus` from transitioning to `COMPLETE`.

| Domain | Authoritative Owner(s) | Mandatory Machine-Verifiable Evidence Fields |
|---|---|---|
| **D (Memory Brain / ForgetFence)** | `Owner D` | `d_registry_digest`, `fence_publication_seq`, `acked_producer_count`, `dlq_residual_count == 0`, `tombstone_commit_watermark` |
| **E (Memory Compiler)** | `Owner E` | `compiler_pipeline_ids[]`, `inflight_compile_fence_gen >= forget_fence_generation`, `candidate_staging_residual_count == 0`, `lineage_tombstone_propagated == true` (`I-05`) |
| **F (Memory Runtime)** | `Owner F` | `index_shard_ids[]`, `working_set_cache_invalidation_epoch`, `post_fence_query_probe_hits == 0`, `tombstone_filter_watermark >= forget_fence_generation` |
| **C (Agent Integration — `FGT_FAM_05`)** | `Owner C` | `agent_runtime_session_ids[]`, `managed_region_fence_gen >= forget_fence_generation`, `staged_context_residual_count == 0`, `adapter_delivery_cancel_digest` |
| **G (Storage / Context / Durability — `FGT_FAM_09`)** | `Owner G` (governed with `Owner I`; standalone `Storage` row retired per `SEC20-05`) | `context_store_partitions[]`, `replay_buffer_cutoff_generation >= forget_fence_generation`, `derived_context_residual_count == 0`, `policy_boundary_enforcement_digest`, `sanitization_method` (`CRYPTO_ERASE \| COMPACTION_PURGE \| PHYSICAL_DESTROY`, NIST SP 800-88r2), `crypto_shred_key_ids[]`, `compaction_purge_watermark >= tombstone_commit_watermark`, `backup_tier_retention_fence_gen`, `verification_mode` |
| **H (BMCP Protocol / Integration)** | `Owner H` | `notified_adapter_and_recipient_ids[]`, `bmcp_forget_ack_digests[]`, `downstream_export_pause_fence_gen >= forget_fence_generation` |

## 5. Falsifiable Red-Team CI & Conformance Gates

1. **`GATE-SEC17-04-01` (D/I Inventory Drift Block)**: Inject $\Delta_{\text{unattested\_in\_i}} \neq \emptyset$ and $\Delta_{\text{missing\_in\_d}} \neq \emptyset$ separately; both `Owner D` and `Owner I` gates MUST enter `BLOCKED_REGISTRY_INCOMPLETE` in 100% of cases.
2. **`GATE-SEC17-04-02` (Dual-Signature & Monotonicity)**: Submit a single-Owner-signed registry or a rolled-back `target_inventory_version`; admission MUST fail closed in 100% of cases.
3. **`GATE-SEC17-04-03` (Zero Shadow Consumer Pass-Through)**: Attempt snapshot read or stream subscription with an unregistered ID, `DECOMMISSIONED_VERIFIED` ID, or stale `registry_version_pin`; admission MUST reject with `ERR_UNREGISTERED_FORGET_TARGET` and trigger a shadow alert.
4. **`GATE-SEC17-04-04` (6/6 Owner Domain Receipt Completeness)**: Submit 5/6 active Owner domain receipts (`C, D, E, F, G, H` per `SEC20-05`, omitting any Owner domain or `Owner G` `FGT_FAM_09` durability/sanitization evidence governed with `Owner I`); `GlobalForgetStatus` MUST NOT transition to `COMPLETE`.
5. **`GATE-SEC17-04-05` (Cross-Generation / Cross-Scope Replay Block)**: Inject a receipt carrying `forget_fence_generation - 1`, stale `target_inventory_version`, or mismatched `scope_id`; verification MUST reject and preserve non-complete status (`I-13`/`I-20`).
6. **`GATE-SEC17-04-06` (Owner A–I Compliance & Bilingual Parity)**: Verify all owner references stay strictly within `{A..I}` (zero 10th Owner) and root + `docs/{en,zh-CN}/` maintain 1-to-1 structural and RFC 2119 parity (`I-23`/`I-24`).
