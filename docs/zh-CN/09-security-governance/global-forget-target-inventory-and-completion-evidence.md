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
        value: "f55ca547bffa0c5af05e1ad123e1a349efe54af985d858fdfe18f1354d8b3a3a"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Canonical source blob 9100061fa986fb6676656169de3fcf9fc1c72664 on session-i-security-governance-2026-11-16"
        - "AID-2026-109 bilingual source mirror; translation parity not implied"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "English body is preserved; Chinese mirror has a translated summary and retained source text. Full semantic translation parity is NOT_VERIFIED."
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
    canonical_status: Non-Canonical
    canonical_scope: "security-governance/global-forget-target-inventory bilingual mirror"
    canonical_scope_id: "security-governance/global-forget-target-inventory"
    canonical_scope_keywords:
      - security-governance
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/global-forget-target-inventory-and-completion-evidence.md"
---
# 全局 Forget 目标清单与完成证据契约

## 中文镜像状态

本文件定义 I 负责的全局 Forget 目标清单、目标证据与完成判断。它不取代 D 的唯一逻辑 Fence 权威。

**翻译状态：** 本镜像目前提供中文标题与摘要；为防止未经审定的政策译文被误认为权威，下方保留英文 canonical 正文。完整中文逐段译文及语义一致性尚未完成独立审核。本文件为 Informative，不得单独作为中文规范性依据。

---

## 英文源正文（逐字保留）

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

## 全局遗忘完成与证据补充条款 — 候选契约（2026-11-30）

**状态：DECIDED (Phase 1)，范围仅限于业主裁决。** Phase 1 禁止撤销后的静默恢复。任何恢复 MUST 记录为携带新 provenance 的新 append-only Revision/Claim；MUST NOT 静默恢复、重新激活或复用已撤销的 Revision/Claim，使其看起来仿佛从未发生过撤销。强类型 `ActorRef` / `ScopeRef` 语义（`02-domain-model/`）与单调 `PermissionEpoch` / 授权语义（`09-security-governance/`）是 Phase 1 身份、Scope 和 Epoch 语义的权威规范基线（依据 `01-system-architecture/system-boundaries.md` §3.5，`crates/memory-domain` 和 `crates/memory-authorization` 仅为非规范参考实现，不具备架构权威）。D 是唯一逻辑 Fence/Cursor 签发者；本地 SQLite 自增序列 MUST NOT 建立竞争性的 Fence/Cursor 权威。

**CANDIDATE (Phase-2)：** 外部联邦和密钥轮换细节仍属于 Phase 2 候选项，不是 Phase 1 验收的前置条件。本状态声明不表示实现完成、测试完成、全局 Forget 完成或物理擦除证据已经具备。根据单独的存储裁决，FTS5 仍为 `TO_VALIDATE`；本补充条款不会将其升级。

本补充条款仅补充现有架构契约，不覆盖或修改原有 `Draft/Unverified` frontmatter 状态；规范性条文不构成执行证据、实施完成证明或合规验证结论。

1. **全局遗忘范围：** 每项 Forget 请求 MUST 明确目标主体、作用范围、适用的保留边界，以及所有参与模块和存储层的传播义务。

2. **完成语义：** 仅当所有必需模块均已确认执行，且所有必需的删除、失效和传播操作达到契约规定的终态时，Forget 才 MUST 被报告为全局完成。

3. **证据关联：** 每项 Forget 操作 MUST 使用稳定的关联标识符，将原始请求、模块确认、存储操作、重试及最终完成判定关联起来。

4. **失败与部分完成：** 缺失确认、超时、未解决的重试或操作失败 MUST 导致明确的未完成或失败状态；MUST NOT 将部分执行报告为全局成功完成。

5. **幂等与重试：** 参与模块 MUST 实现幂等 Forget 处理，并保留足够的操作标识，防止重试静默重复执行或绕过必要操作。

6. **规范存储（Owner G）：** Owner G（Storage/Context）MUST 为规范记录、派生索引、副本、缓存及其他受治理的持久化对象定义可验证的删除语义，并明确记录所有例外。

7. **派生数据与访问：** Context、Adapters 及下游消费者 MUST 防止已遗忘信息通过过期快照、缓存结果、重建上下文或后续同步重新引入。

8. **审计与证据：** 完成状态 MUST 由可归属、带时间戳且关联标识一致的执行证据支持，同时不得超出授权策略边界继续保留已遗忘内容。

9. **验收边界：** 只有所有跨模块 Owner 接受各自的接口义务，并独立审查所需执行证据后，才能认定全局 Forget 合规；此前状态均为未验证。

### 跨模块接口映射与签署矩阵

> **规范对齐（`SEC20-05` / Issue `#3772`）**：本八方签收矩阵与 [`global-forget-shared-envelope-owner-alignment-and-signoff-contract.md`](global-forget-shared-envelope-owner-alignment-and-signoff-contract.md)（`TenFamilyOwnerAlignmentMatrixV1` 与 `ExactVersionCrossOwnerSignoffReceiptV1`）达成单源一致。原非权威孤立 `Storage` 行已收编至 `Owner G`（Memory Context & Storage/Context），显式补齐 `Owner C`（Agent Integration）与 `Owner A`（Architecture Governance），且每次 `验收` 状态推进均须提供覆盖全部 8 个必需签收方（`Owner I` + `Owner A, C, D, E, F, G, H`）的精确版本（`spec_git_sha` + `doc_blob_sha256`）DSSE/in-toto 签收凭据。

| 规范 Owner | 与 Owner I 的接口契约（`FGT_FAM_*` 覆盖） | 签署责任 | 可验证执行证据制品 | 验收 | 执行证明 |
|---|---|---|---|---|---|
| Owner I（主责） | 全局遗忘清单代际、防回滚锚点、下游副本治理、审计与凭证吊销（`FGT_FAM_06`、`FGT_FAM_07`、`FGT_FAM_09` 治理、`FGT_FAM_10B`） | Owner I | 清单封存、防回滚锚点验证与审计/吊销证明 | PENDING | REQUIRED |
| Owner A | 跨域架构治理、双语对等与精确版本八方签收闭环（`I-22`、`I-23`、`I-24`） | Owner A | 精确版本签收法定人数审计与双语/源版本对等记录 | PENDING | REQUIRED |
| Owner C | Agent 集成暂存缓冲、本地缓存与推理上下文装配边界失效（`FGT_FAM_05`；`I-11`、`I-12`） | Owner C | Agent 缓存/暂存清理 ACK 与推理边界失效测试 | PENDING | REQUIRED |
| Owner D | 规范遗忘操作、唯一 `ForgetFenceCursor` / `WorkItemBarrier` 权威与依赖谱系（`FGT_FAM_01`） | Owner D | Fence 线性化回执、请求/确认追踪记录及失败测试 | PENDING | REQUIRED |
| Owner E | Producer 登记、已准入工作屏障排空与编译器生命周期完成报告（`FGT_FAM_02`） | Owner E | Producer 屏障排空追踪、状态转换追踪及生命周期测试 | PENDING | REQUIRED |
| Owner F | 派生索引 / FTS5 可丢弃投影清理、`IndexWatermark` 与检索缓存失效（`FGT_FAM_03`） | Owner F | 分分区清理/重建追踪、水位校验及回归测试 | PENDING | REQUIRED |
| Owner G | Context 成员/交付协调、物理存储/WAL/介质擦除及备份/恢复隔离执行（`FGT_FAM_04`、`FGT_FAM_08`、`FGT_FAM_09` 执行；收编原孤立 `Storage`） | Owner G | Context 协调追踪、删除回执、一致性检查及恢复测试 | PENDING | REQUIRED |
| Owner H | Adapter 托管区域抑制、BMCP 线缆会话/队列覆盖与协议召回（`FGT_FAM_10A`） | Owner H | Adapter 能力/清理 ACK、BMCP 召回追踪及端到端测试 | PENDING | REQUIRED |


## Bug-07 收敛——共享 Forget 元数据与防回滚记录

全部十个域内 Forget 记录 MUST 使用同一类型化公共信封：`ForgetOperationId`、稳定 `TargetId`、精确 `ScopeRef`（租户/分区/目标范围）、D 签发的 `ForgetFenceCursor`/代际引用、`TargetSetDigest`、规范 `SourceLineageRefs`、域/动作及尝试身份、生命周期处置结果、按目标绑定的 `EvidenceRefs`。仅在涉及 Producer Work 时包含 `ProducerRegistrationHighWater`/`WorkItemBarrier`；`IndexWatermark` 仅作为 F 所有的派生投影水位。二者均不得替代或数值冒充 D Fence。域专属字段可以扩展信封，但 MUST NOT 重新定义或矛盾解释权威字段。域记录只是投影/证据项，不是新权威。

十类记录是明确的域内记录族映射，并不表示上文九个宽泛目标类别与记录一一对应。上一段定义的同一公共信封对下表每一行均为强制要求；各行专属字段只能作为附加字段：

| # | 域内记录族 | 负责规范 Owner（`Owner C–I`） | 除公共信封外必须携带的记录专属证据 |
|---:|---|---|---|
| 1 | 规范 Forget 操作与 Fence 记录（`FGT_FAM_01`） | Owner D | 不可变操作/Fence 引用、代际、抑制线性化回执及规范依赖 Lineage |
| 2 | Producer 登记与准入工作屏障记录（`FGT_FAM_02`） | Owner E（消费 Owner D 权威） | Producer 类别/实例、登记回执、`ProducerRegistrationHighWater`、`WorkItemBarrier`、工作/尝试终态处置 |
| 3 | 派生索引与检索投影记录（`FGT_FAM_03`） | Owner F | 投影身份/代际、`IndexWatermark`、清理/重建结果及源 Lineage；索引始终是可丢弃视图 |
| 4 | Context 成员关系与交付记录（`FGT_FAM_04`） | Owner G | Context 修订/快照/增量、交付意图/回执、陈旧交付取消及协调水位 |
| 5 | Adapter 托管区域记录（`FGT_FAM_10A`；Agent 暂存/缓存对齐 Owner C `FGT_FAM_05`） | Owner H（含 Owner C 负责 Agent 暂存/缓存 `FGT_FAM_05`） | 经认证的 Adapter/区域身份、声明能力、清理/隔离 ACK、会话/队列覆盖及 Owner C 推理边界清理证明 |
| 6 | Producer/Recipient 域注册表记录（`FGT_FAM_06`） | Owner I | `ProducerDomainInventoryEpoch`、注册表版本、完整且经认证的成员枚举、范围/能力覆盖及 Inventory Seal |
| 7 | 独立防回滚控制面锚定记录（`FGT_FAM_07`） | Owner I | I 控制面高水位、独立见证检查点、外部锚定回执、D Anchor 引用及完整性/审计验证 |
| 8 | 物理 Storage/介质擦除记录（`FGT_FAM_08`） | Owner G（Storage/Context；收编孤立 `Storage`） | 按主存储/副本/WAL/缓存/对象/介质记录处置、删除回执、物理后置条件或单独批准的保留例外引用 |
| 9 | 外部 Recipient、下游副本与安全审计/凭证记录（`FGT_FAM_10A` 协议 / `FGT_FAM_10B` 审计） | Owner H（BMCP 召回）/ Owner I（治理、审计与凭证吊销） | Recipient 身份、下游副本范围、交付/召回/删除回执、提供方限制、审计墓碑、凭证吊销及未解决状态 |
| 10 | Backup/副本/Restore 路径记录（`FGT_FAM_09`） | Owner G（`accountable_owner`，Storage/Context 执行）+ Owner I（`governance_owner_opt`，控制面治理） | Backup 集合/对象版本身份、隔离/到期/删除证据、Restore 路径绑定及恢复后追平证明 |

§3.1 的九个宽泛清单类别是覆盖分类，不是记录数量。派生/复制产物归入 F 或其所属 Recipient/Storage 记录；审计/可观测性引用作为证据附着于相关记录。以上十行是公共信封的完整域内记录族映射。任何记录行、Owner、成员枚举或证据绑定缺失，均构成清单缺口并阻断 Seal/Complete。

D 单独创建/推进 Forget 操作及 Fence 字段。I 单独治理独立防回滚控制面并审计 D 签发的 Anchor；I 不签发/修复 Fence。每条生效 D Fence Anchor 必须持久记录在受保护本地数据库/Backup 集合之外，并绑定经认证的 D 签发者/Lineage、租户、分区、精确目标范围、目标集摘要、D Fence 引用、完整性及审计时间。I 记录是 D Fence 的独立证据，不是第二个 Fence 代际。`ProducerDomainInventoryEpoch`、`ProducerRegistrationHighWater`、`ForgetFenceCursor`、`PermissionEpoch` 与 `IndexWatermark` 始终属于不同类型化命名空间。

各域消费者在登记、投影、清理、恢复或报告目标时均保留公共信封。字段缺失、歧义、陈旧或不匹配时结果为 `Unknown`/阻断，不得为 `Confirmed`。FTS5 及所有搜索索引都是单向可丢弃投影，MUST NOT 裁决规范存在性、Forget 完成或恢复安全性。条目可查询前，重建必须校验当前 D Fence 与 I Anchor。

共享锁键为 `(TenantId, PartitionId, ForgetTargetScopeDigest)`。租约到期/进程死亡不代表目标已关闭：接管必须使陈旧持有者失效，重新读取两个权威，协调已登记工作，并保持拒绝屏障，直到追平证明覆盖同一目标集摘要。证明绑定两个高水位引用、已应用操作、投影覆盖、零未解决目标、验证者及时间。I 控制面不可达/不可验证时，受影响目标保持 `Unknown`；读取、重建及 Restore 激活均 fail closed。
