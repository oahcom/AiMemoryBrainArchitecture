---
document_metadata:
  domain: protocol
  role: design-specification
  steward: "Architecture Governance（PG2-04 候选零碰撞契约；待 Owner H/C/G/D/B 裁决；不声称运行时实现）"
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
        - "Issue #3367 (PG2-04)；源修订 8bf6084d24dda8bc1dc15f9229e8b2f0c59e6f4c；候选零碰撞契约，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "基于 release/2026-12-10 编写的纯架构候选契约；Owner H/C/G/D/B 批准与实现核验尚待完成。"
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
    canonical_scope: "h-c-g-cross-authority-joinproof-and-applied-contract"
    canonical_scope_id: "protocol/h-c-g-cross-authority-joinproof-and-applied-contract"
    canonical_scope_keywords:
      - "h-c-g-join"
      - "h-rj-hw-01-joinproof"
      - "scitt-rfc-9943"
      - "is-full-applied"
      - "forget-fence-currentness"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md"
---
# H–C–G 跨权威 AppliedDeliveryEvidence/CSubmitOutcome 联结与 H-RJ-HW-01 Storage JoinProof 闭环契约（PG2-04）

> **Source revision:** `8d7e6e1f1a9595a5f7eb8732e01e00eb698d728d`  
> **关联 Issue：** `#3367`（`PG2-04`）  
> **不变量锚点：** `I-10`、`I-11`、`I-16`、`I-18`（严格保持已冻结的 24 条架构不变量 `I-01`–`I-24`，不引入任何新不变量）  
> **关联决策：** `DEC-11`、`B-DEC-009`

## 1. 范围、零碰撞边界与在途 PR 顺序依赖

本独立纯架构契约收口 Issue `#3367`（`PG2-04`）追踪的全部跨权威语义缺口——涵盖 `H-RJ-HW-01` Storage `JoinProof` 12 字段闭环、`phase-3.8.25` / `phase-3.8.26` 的 C 不可变账本解析与防崩溃预留语义、G 层 `IsFullApplied` 形式化验证以及 D-owned 4 字段 ForgetFence currentness 载体——且不触碰任何在途 PR 锁定文件或运行时 crate。本文档**不声称** Rust/Cargo 实现完成、CI 脚本改动或 Owner 已批准。

为确保与 `release/2026-12-11` 上所有在途 PR 保持 100% 零文件碰撞并守住 Fail-Closed 核验边界，既有基线文档的回填严格遵循以下顺序门禁：

- `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`：在 Storage Owner 提供同版本 manifest、schema、实现及逐字段直接核验材料前，持续保持 `Disposition: HOLD`、`NOT_SUPPLIED MUST NOT be treated as verified` 与 `Condition 6: BLOCKED / NOT_SUPPLIED`（第 32、56、79 行）；本增补规范文本严禁（MUST NOT）被引用为 Condition 6 已闭合的依据。
- `07-agent-integration/delivery-replay-and-currentness.md`：必须（MUST）后置于在途 PR `#3362` 合入后执行。
- `08-bmcp-protocol/protocol-index.md`：必须（MUST）后置于在途 PR `#3184` 合入后执行。
- `13-engineering-decisions/decision-register.md`（`DEC-11` 与 `B-DEC-009` 解阻）：后置于 Storage 核验完成与上游决策登记表收敛之后执行，严禁记录未经核验的闭合状态。

## 2. 同版本 Manifest 绑定信封与 12 字段 D/H ↔ Storage `JoinProof` Crosswalk

### 2.1 同版本 Manifest 绑定信封（Condition 6 — 待 Storage 核验）

为规范后续 `H-RJ-HW-01` Condition 6 的核验且不依赖历史评论或字段名猜测，每份 Storage `JoinProof` 必须（MUST）封装在携带精确密码学锚点的**同版本 Manifest 绑定信封**中（依据 `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` §1/§11.7–§11.9，在 Storage Owner 提供同版本 manifest、schema、实现及逐字段直接验证证据之前，Condition 6 仍保持 `BLOCKED / NOT_SUPPLIED` 且 Fail-Closed）：

- `storage_manifest_version`（`string`，SemVer）与 `storage_manifest_sha256`（`hex-sha256`）；
- `joinproof_schema_version`（`string`，SemVer）与 `joinproof_schema_sha256`（`hex-sha256`）；
- `d_control_contract_ref`（精确规范文档路径 + 摘要锚点）；
- `h_recovery_join_schema_version`（`string`，如 `1.0.2`）与 `h_recovery_join_schema_sha256`（`hex-sha256`）。

### 2.2 12 字段权威 D/H ↔ Storage `JoinProof` Crosswalk

下表给出 `H-RJ-HW-01` §11.8 中 12 处 D/H ↔ Storage `JoinProof` 字段的规范目标 1 对 1 映射；由于 Storage Owner 的 manifest、schema 与实现验证材料仍处于 `NOT_SUPPLIED` 状态，表中全部 Storage 字段路径均为待同版本直接核验的规范目标，且在 §11.9 全部交付物提供并验证前，Condition 6 必须（MUST）保持 `BLOCKED / NOT_SUPPLIED`（Fail-Closed）：

| # | Storage `JoinProof` 规范字段路径 | D/H 权威字段 | 类型 | 权威签发方 |
|---|---|---|---|---|
| 1 | `join_proof.admission.producer_reg_high_water` | `producer_registration_high_water` | `ProducerRegistrationHighWater`（`uint64`） | Owner D |
| 2 | `join_proof.admission.producer_reg_ns_ref` | `producer_registration_sequence_namespace_ref` | `NamespaceRef`（URI） | Owner D |
| 3 | `join_proof.fence.generation_high_water` | `forget_fence_generation_high_water` | `ForgetFenceGeneration`（`uint64`） | Owner D |
| 4 | `join_proof.fence.namespace_ref` | `forget_fence_namespace_ref` | `NamespaceRef`（URI） | Owner D |
| 5 | `join_proof.fence.operation_ref` | `forget_operation_ref` | `ForgetOperationRef` | Owner D |
| 6 | `join_proof.fence.target_set_jcs_sha256` | `target_set_digest` | `Digest`（`sha256`，RFC 8785 JCS） | Owner D |
| 7 | `join_proof.lineage.manifest_sha256` | `lineage_manifest_digest` | `Digest`（`sha256`） | Owner D |
| 8 | `join_proof.owner_evidence.fence_generation` | `fence_generation` | `ForgetFenceGeneration`（`uint64`） | Owner H |
| 9 | `join_proof.owner_evidence.snapshot_ref` | `owner_snapshot_ref` | `SnapshotRef` | Owner H |
| 10 | `join_proof.owner_evidence.snapshot_sha256` | `owner_snapshot_digest` | `Digest`（`sha256`） | Owner H |
| 11 | `join_proof.owner_evidence.anti_rollback_anchor_ref` | `anti_rollback_anchor_ref` | `AnchorRef` | Owner H |
| 12 | `join_proof.fence.barrier_generation` | `barrier_generation` | `BarrierGeneration`（`uint64`） | Owner D |

### 2.3 强制三态 `JoinProof` 验证裁决

同版本 Manifest 绑定信封与 12 字段 Crosswalk 的验证结果必须（MUST）返回封闭三态：

- `VALID`：Manifest 锚点匹配、全部 12 字段类型与签发方严格一致且密码学锚点验签通过。
- `INVALID`：任意 Manifest 失配、字段偏差、签名失败或单调性违背。
- `UNKNOWN`：所需 Manifest、锚点或解析服务暂时不可达或无法解析。

**Fail-Closed 铁律：** `UNKNOWN` 严禁（MUST NOT）降级放行或回退缓存接受；消费端必须（MUST）阻断推进或转入权威复核（`I-10`、`I-11`）。

## 3. C 不可变账本解析、SCITT 透明日志收据层与 TrustProfile 准入红线

### 3.1 封闭 4 态 C 账本解析契约

针对权威 C 不可变账本解析 `c_submit_outcome_ref` 必须（MUST）严格返回以下 4 种封闭状态之一：

1. `FOUND_IMMUTABLE`：定位到精确不可变 `CSubmitOutcome` 记录、完成独立验签，并附带有效的只追加 **`IETF SCITT（RFC 9943）` 透明日志包含收据（Transparency Receipt）**。该 SCITT 收据层与 `PG2-03` 制品外层 DSSE 签名信封严格分层正交。
2. `NOT_FOUND`：权威否定证明，确认 `c_submit_outcome_ref` 下不存在已提交记录。
3. `UNAVAILABLE`：账本或透明日志不可达；必须（MUST）Fail-Closed。
4. `EQUIVOCATION_DETECTED`：同一 `c_submit_outcome_ref` 观测到冲突摘要或分叉包含证明；必须（MUST）立即隔离并中止终态推进（`I-18`）。

当返回 `FOUND_IMMUTABLE` 时，H 必须（MUST）执行与 `08-bmcp-protocol/phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` 一致的精确字段相等性核验：`c_outcome_record_ref == record_ref`、`c_outcome_record_sequence == record_sequence`、`c_outcome_payload_digest == payload_digest`、`final_request_boundary_id == FinalRequestBoundaryRef`，以及（若存在）`ActualInferenceRequestId == inference_request_id`。

### 3.2 `TrustProfileRegistryEntry` 生产准入红线

生产环境跨权威联结必须（MUST）仅准入注册状态为 `REGISTERED_ACTIVE` 的信任画像。任何处于 `PROPOSED_NOT_REGISTERED`、`REVOKED` 或 `EXPIRED` 状态的条目必须（MUST）在验签或联结求值前 Fail-Closed 拒绝。

## 4. 防崩溃 4 态预留账本与 `PG2-01` 副作用安全联锁

### 4.1 防崩溃预留状态机

为消除预留与提交之间崩溃窗口引发的脑裂（`I-16`、`I-18`），持久化重放/预留账本必须（MUST）强制执行 4 态机：

- `ABSENT` → `RESERVED_IN_FLIGHT`（在任何外部派发前完成原子持久预留）→ `COMMITTED_TERMINAL`（携带 `c_submit_outcome_ref` 的不可变终态），以及显式重复请求分支 `SAME_DIGEST_REPLAY`（幂等键与规范声明摘要完全相同）。

### 4.2 `SAME_DIGEST_REPLAY × SIDE_EFFECT_UNKNOWN` 安全互锁真值表

严格对齐 `PG2-01`（`C-DEC-003`）：当先序尝试被归类为 `SIDE_EFFECT_UNKNOWN` 时，严格禁止经由 `SAME_DIGEST_REPLAY` 盲目重新触发外部副作用：

| 预留账本状态 | 先序 `SideEffectStatus` | C 账本解析结果 | I/D 双回调门禁 | 强制处置动作 |
|---|---|---|---|---|
| `COMMITTED_TERMINAL` | 任意 | `FOUND_IMMUTABLE` | 双 `True` | 返回原已提交结果引用（`SAME_DIGEST_REPLAY`） |
| `COMMITTED_TERMINAL` | 任意 | `FOUND_IMMUTABLE` | 任一 `False` 或 `Unknown` | Fail-Closed；禁止披露原结果（`I-10`、`I-11`） |
| `RESERVED_IN_FLIGHT` | `SIDE_EFFECT_UNKNOWN` | `FOUND_IMMUTABLE` | 双 `True` | 直接收敛至 `COMMITTED_TERMINAL`；严禁（MUST NOT）重新执行 |
| `RESERVED_IN_FLIGHT` | `SIDE_EFFECT_UNKNOWN` | `NOT_FOUND` | 任意 | **阻断重新执行**；隔离转入对账（`SIDE_EFFECT_UNKNOWN` 禁止盲目重放） |
| `RESERVED_IN_FLIGHT` | `PROVEN_NONE` | `NOT_FOUND` | 双 `True` | 允许在全新尝试令牌下重新执行 |
| 任意 | 任意 | `UNAVAILABLE` 或 `EQUIVOCATION_DETECTED` | 任意 | Fail-Closed；严禁（MUST NOT）执行或推进终态 |

任何结果披露或终态推进必须（MUST）通过 **I/D 双回调门禁**（`verify_current_i_replay_authorization` 与 `verify_current_d_forget_fence` 在各自权威域内同时返回 `True`）。

## 5. G 层 `IsFullApplied` 五合取形式化谓词

为在不新增任何模糊的 `Accepted` 中间终态的前提下严格守卫 `I-10`、`I-11` 与 `I-18`，G 层将 `IsFullApplied(d)` 定义为严格五合取布尔谓词：

$$
\text{IsFullApplied}(d) \iff C_1(d) \land C_2(d) \land C_3(d) \land C_4(d) \land C_5(d)
$$

1. **$C_1(d)$ — 有效 `AppliedDeliveryEvidence`**：通过防重复键 JSON 解析（`object_pairs_hook`）、封闭 Schema 校验及 `REGISTERED_ACTIVE` 信任画像验签。
2. **$C_2(d)$ — 不可变 `CSubmitOutcome` 匹配**：C 账本解析返回 `FOUND_IMMUTABLE`，附带验签通过的 `RFC 9943` SCITT 包含收据且满足 5 字段精确相等。
3. **$C_3(d)$ — `JoinProof == VALID`**：同版本 Manifest 绑定信封与全部 12 个 D/H ↔ Storage 字段验证为 `VALID`（`INVALID` 与 `UNKNOWN` 均求值为 `False`）。
4. **$C_4(d)$ — ForgetFence Currentness 通过**：4 个 D-owned currentness 载体字段全部核验为 `CURRENT`，且 `RFC 8785 JCS` `target_set_digest` 与操作精确目标集一致。
5. **$C_5(d)$ — I/D 双回调确认**：`verify_current_i_replay_authorization` 与 `verify_current_d_forget_fence` 同时返回 `True`。

**无 `Accepted` 状态证明：** 由于 `IsFullApplied(d)` 是 `{C_1..C_5}` 上的全定义布尔谓词，任一合取项不满足即保持非终态（`PENDING_OR_BLOCKED` / `REJECTED_FAIL_CLOSED`）。不存在也不得（MAY）引入任何模糊的 `Accepted` 中间终态。

## 6. D-owned 4 字段 ForgetFence Currentness 载体与 RFC 8785 JCS 目标集摘要

收口 `07-agent-integration/delivery-replay-and-currentness.md` §3，所有投递载荷与产出的 Applied 实证必须（MUST）原样透传以下 4 个 D-owned ForgetFence currentness 引用（投递层严禁（MUST NOT）自行签发或篡改）：

1. `forget_fence_currentness_proof_ref`（`URI`）：指向 D 签发的不可变 currentness 证明对象引用。
2. `forget_fence_currentness_proof_digest`（`hex-sha256`）：规范证明对象的精确 SHA-256 摘要。
3. `forget_fence_namespace_ref`（`URI`）：匹配操作范围的 D 权威 ForgetFence 命名空间标识。
4. `forget_fence_generation_high_water`（`uint64`）：证明签发时的单调 ForgetFence 代际高水位。

**规范目标集摘要（`RFC 8785 JCS`）：** 操作精确影响的目标集必须（MUST）表示为去重后的规范目标标识符字符串 JSON 数组，按 `UTF-8` 字节字典序（无符号字节序列直接比较；实现严禁〔MUST NOT〕使用 UTF-16 码元序或本地化排序规则）严格升序排列，依据 **`RFC 8785`（JSON Canonicalization Scheme, JCS）** 序列化后计算 `SHA-256` 产出 `target_set_digest`。消费端必须（MUST）比对操作计算的 `target_set_digest` 与证明中的 `target_set_digest`；`lineage_manifest_digest` 严禁（MUST NOT）替代 `target_set_digest`。

## 7. 可证伪验收清单与外部一手标准

- [ ] `H-RJ-HW-01` Condition 6 保持 `BLOCKED / NOT_SUPPLIED`（Fail-Closed，待核验），直至 Storage Owner 提供同版本 manifest、`JoinProof` schema、实现/一致性夹具及全部 12 处 `NOT_SUPPLIED` D/H ↔ Storage `JoinProof` 字段的可复现验证结果（配合同版本 Manifest 锚点与三态 `VALID` / `INVALID` / `UNKNOWN` Fail-Closed 语义）。
- [ ] C 不可变账本 4 态解析（`FOUND_IMMUTABLE` / `NOT_FOUND` / `UNAVAILABLE` / `EQUIVOCATION_DETECTED`）、`RFC 9943` SCITT 透明收据层（与 `PG2-03` DSSE 分层）及 `TrustProfileRegistryEntry`（仅允许 `REGISTERED_ACTIVE`）逐条可核验。
- [ ] 防崩溃 4 态预留账本与 `SAME_DIGEST_REPLAY × SIDE_EFFECT_UNKNOWN` 互锁真值表与 `PG2-01`（`C-DEC-003`）零矛盾。
- [ ] G 层 `IsFullApplied` 五合取谓词显式证明不引入 `Accepted` 中间终态。
- [ ] D-owned 4 字段 ForgetFence currentness 载体与 `RFC 8785 JCS` `target_set_digest` 规则完全闭合。
- [ ] 零触碰在途 PR 锁定文件（已显式标注 `#3354`、`#3362`、`#3184`、`#3240` 前置顺序门禁）。

**外部一手标准依据：** IETF SCITT Architecture（`RFC 9943`，`https://www.rfc-editor.org/info/rfc9943/`）、IETF RATS Architecture（`RFC 9334`，`https://www.rfc-editor.org/info/rfc9334/`）、W3C PROV-DM（`https://www.w3.org/TR/prov-dm/`）、JSON Canonicalization Scheme（`RFC 8785`，`https://www.rfc-editor.org/info/rfc8785/`）以及 IETF Idempotency-Key HTTP Header Field（`https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header`）。
