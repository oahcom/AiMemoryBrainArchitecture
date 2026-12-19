---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3498（SEC17-03 围栏感知检索收敛状态机、全局可见性谓词与多通道绕过防御）的规范性纯架构契约；运行时实现与 Owner 批复单独追踪。"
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
    canonical_scope: "SEC17-03 fence-aware retrieval convergence state machine, universal visibility predicate, and multi-channel bypass prevention contract closing phase-3.8.1-r-1.2.17 promotion gate and forget-fence L498 (Issue #3498)"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention"
    canonical_scope_keywords:
      - sec17-03
      - fence-aware-retrieval
      - convergence-state-machine
      - universal-visibility-predicate
      - multi-hop-graph-pivot
      - bypass-prevention
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    en: "docs/en/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    zh-CN: null
---
- 源规范：[规范源文档](../../../05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- 源版本：770cea622cfc9a9e3263c556a9a5e1b741ba9e73
# SEC17-03 围栏感知检索收敛状态机、全局可见性谓词与多通道绕过防御契约
- 版本：1.0.0-draft；状态：**Draft / 规范性纯架构目标**；权威源文件：`05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md`；关联 Issue / 波次：Issue `#3498` / Wave `SEC17`（2026-12-10）；目标基线：`release/2026-12-10`；权威 Owner 归属：主责 `Owner F`（Memory Runtime）；协审 `Owner I`（Security/Auth）、`Owner D`（Memory Brain）、`Owner G`（Storage/Context）；锚定不变量：`I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24`（严禁新增不变量编号）
## 1. 目标、红队审计锚点与零重叠边界
### 1.1 规范范围与红队审计精确锚点
本纯架构契约专门闭合 `release/2026-12-10` 基线红队审计识别的两项开放安全与治理缺陷：
- `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` **L322 与 L380**：当前仍处于 `CANDIDATE, Not Owner-Approved` 状态且要求 `MUST NOT be silently promoted`，但缺少机器可验的收敛状态机、显式晋升门禁与四方 Owner 联签退出条件。；`03-memory-brain/forget-fence-operation-and-publication-gate.md` **L498**：记录 `Index rebuild / Adapter replay / Context consumers — Visibility predicate must prevent bypass; OPEN / F-G-H`，遗留四类实证绕过攻击面：；**陈旧索引“幽灵记忆”**：FTS 或 ANN 检索通道落伍于 `ForgetFenceGeneration` 返回已遗忘记忆，违反 `I-20`。；**混合 RAG 多跳 Retrieval Pivot**：已授权向量种子在 2-hop 图谱扩展中**穿越**被围栏封锁或无权访问的中间节点（`Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)`），放大跨租户与隐私泄漏（[arXiv:2602.08668](https://arxiv.org/abs/2602.08668)、[arXiv:2508.17222](https://arxiv.org/abs/2508.17222)）。；**索引重建快照绕过**：索引重建（Rebuild）或回填（Backfill）流程回放旧快照时未强制执行运行态围栏与血缘校验。；**Adapter 重放再注入**：重连或重放历史激活上下文将已遗忘或权限已撤销记忆重新注入推理上下文，违反 `I-12`、`I-13` 与 `I-20`。
### 1.2 零重叠边界
本契约 MUST NOT 重复或重新定义：
- `SR17-03`（Scoped ANN 预过滤内部机制）；；`SR19-06`（FTS5 物理擦除机制）；；`SR18-02`（`IndexWatermark` 存储模式）；；`SEC17-01`（发布门禁撤销新鲜度与提交线性化）；；`SEC17-04`（全局遗忘清单完备性与六方证据）。
本契约专门规范 `Owner F` 检索收敛状态机、`phase-3.8.1-r-1.2.17` 的 `CANDIDATE -> APPROVED` 晋升门禁，以及覆盖 FTS/ANN、多跳图扩展、索引重建与 Adapter 重放的统一失败封闭可见性谓词与绕过拒绝契约。
### 1.3 游标命名空间隔离（延续 `R-05-01` 至 `R-05-03`）
严格延续 `phase-3.8.1-r-1.2.17`（`R-05-01`..`R-05-03`），`Owner F` MUST 将 `ForgetFenceGeneration` 作为绑定 `(ForgetOperation, target_set_digest, namespace)` 的 `Owner D` 不透明强类型输入消费，并将 `PermissionEpoch` 作为 `Owner I` 签发的强类型输入消费。`Owner F` MUST NOT 在 `ForgetFenceGeneration`、`IndexWatermark`、`PermissionEpoch`、`ContextVersion`、`ProducerRegistrationHighWater` 与 `CanonicalCommitCursor` 之间进行比较、强转、合并或偏序推断。
## 2. 外部一手标准与前沿安全论文对标
- **PostgreSQL MVCC 快照隔离**（[PostgreSQL MVCC Docs](https://www.postgresql.org/docs/current/mvcc-intro.html)）：确立快照可见性边界，说明并发读取若未绑定权威可见性水位将观测到陈旧版本。；**Elasticsearch NRT 检索、Delete-by-Query 与索引操作**（[NRT Search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search)、[Delete by Query](https://www.elastic.co/docs/api/elasticsearch/operation/operation-delete-by-query)、[Index Operations](https://www.elastic.co/docs/manage-data/data-store/index-operations-reference)）：揭示近实时分段刷新延迟与分段重建窗口导致可见性漂移的根因。；**Google Zanzibar**（[USENIX ATC '19](https://www.usenix.org/conference/atc19/presentation/pang) / [PDF](https://www.usenix.org/system/files/atc19-pang.pdf)）：引入单调新鲜度令牌（Zookie）防范权限撤销后的陈旧读回退（"new enemy" 问题）。；**OWASP LLM08:2025 Vector and Embedding Weaknesses**（[OWASP GenAI LLM08:2025](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/)）：明确向量数据库与 RAG 管道中的细粒度访问控制与跨租户数据泄漏风险。；**Policy-Aware Vector Search**（*SeQureDB '26 / SIGMOD '26*，[arXiv:2606.19803](https://arxiv.org/abs/2606.19803)）：阐述向量数据库细粒度访问控制（FGAC）的愿景、研究议程与安全/性能权衡，为本契约确立“在 top-k 截断前强制执行访问控制谓词”的规范性安全要求提供背景依据。；**Retrieval Pivot Attacks in Hybrid RAG**（[arXiv:2602.08668](https://arxiv.org/abs/2602.08668)）：实证 2-hop 图谱扩展若未在每一跳重验策略与围栏，即便向量种子合法也会沿共享实体放大跨租户泄漏。；**Exposing Privacy Risks in Graph Retrieval-Augmented Generation**（[arXiv:2508.17222](https://arxiv.org/abs/2508.17222)）：揭示 Graph RAG 显著放大结构化实体与关系隐私提取风险。
## 3. `FenceAwareConvergenceStateMachine` 状态机契约
### 3.1 四个规范状态
所有检索通道（FTS、ANN、图谱、重建读取器、Adapter 上下文）MUST 受**通道级** `FenceAwareConvergenceStateMachine` 统一约束（与 `#3121`/`SR20-03` 请求级 6 态/`CP-1..CP-6` 流水线正交组合，统一执行 `max_replan_attempts = 2` -> `FAIL_CLOSED_CANCEL` / `STALE_FENCE`，并按 `#4246` 接入 `SR23-05` `CanonicalReadSnapshotHandleV1`），且严格限定以下四个规范态：
- (状态=`CONVERGED_CURRENT`, 语义=通道索引状态已可证追平 `active_forget_fence_gen` 与 `current_permission_epoch`（`lag == 0`）。, 读取 / 检索姿态=通过 `UniversalVisibilityPredicateContract` `V(...)` 执行截断前预过滤与装配交接复核后放行。)；(状态=`CONVERGING_FENCE_FILTERED`, 语义=通道索引落后于 `active_forget_fence_gen` 但处于受控追赶窗口内（`max_fence_convergence_lag_ms` / `max_fence_gen_skew`，均标 `TO_VALIDATE`）。, 读取 / 检索姿态=仅在强制叠加实时 `V(...)` 截断前过滤与装配交接复核的前提下放行；未验证候选 MUST 失败封闭。)；(状态=`REBUILD_IN_PROGRESS_FENCED`, 语义=索引重建或回填正在回放已提交的 `PUBLISHED` 记录。, 读取 / 检索姿态=每条回放记录在索引提交与读取暴露前 MUST 通过实时 `V(...)` + `PublicationReceipt` 校验；未验证快照 MUST NOT 暴露。)；(状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 语义=通道滞后超限、权威 `ForgetFenceGeneration` 或 `PermissionEpoch` 不可达/歧义，或检测到围栏不变量破坏。, 读取 / 检索姿态=**失败封闭硬阻断**：拒绝全部检索读取并返回 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`；严禁降级放行。)
### 3.2 规范状态跃迁矩阵
- (起始状态=`CONVERGED_CURRENT`, 目标状态=`CONVERGING_FENCE_FILTERED`, 触发条件=发布新的 `ForgetFenceGeneration` 或 `PermissionEpoch`, 强制门禁守卫=滞后处于 `max_fence_convergence_lag_ms` 与 `max_fence_gen_skew`（`TO_VALIDATE`）内；实时 `V(...)` 叠加过滤生效)；(起始状态=`CONVERGED_CURRENT`, 目标状态=`REBUILD_IN_PROGRESS_FENCED`, 触发条件=启动授权索引重建或回填, 强制门禁守卫=重建 WorkItem 已登记；实时 `V(...)` 过滤绑定至重建管道)；(起始状态=`CONVERGED_CURRENT`, 目标状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 触发条件=权威围栏/纪元不可达、格式非法或偏移超限, 强制门禁守卫=立即失败封闭阻断；输出脱敏遥测)；(起始状态=`CONVERGING_FENCE_FILTERED`, 目标状态=`CONVERGED_CURRENT`, 触发条件=通道追平 `active_forget_fence_gen`, 强制门禁守卫=对照 `Owner D` 围栏快照完成单调收敛证明校验)；(起始状态=`CONVERGING_FENCE_FILTERED`, 目标状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 触发条件=滞后超过 `max_fence_convergence_lag_ms` 或 `max_fence_gen_skew`，或失去围栏权威, 强制门禁守卫=立即失败封闭阻断；拒绝降级放行)；(起始状态=`REBUILD_IN_PROGRESS_FENCED`, 目标状态=`CONVERGED_CURRENT`, 触发条件=重建完成且一致性校验通过, 强制门禁守卫=重建索引中已遗忘项为零（`forgotten_item_leakage_rate == 0.0`）且当前围栏证明已核验)；(起始状态=`REBUILD_IN_PROGRESS_FENCED`, 目标状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 触发条件=重建超过 `max_rebuild_fenced_window_s`（`TO_VALIDATE`）、校验失败或失去围栏权威, 强制门禁守卫=立即失败封闭阻断；隔离未验证分段)；(起始状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 目标状态=`CONVERGING_FENCE_FILTERED`, 触发条件=权威围栏/纪元恢复并启动追赶, 强制门禁守卫=核验新鲜 `Owner D` 围栏 + `Owner I` 纪元绑定；实时 `V(...)` 叠加过滤生效)；(起始状态=`STALE_FENCE_BLOCKED_FAIL_CLOSED`, 目标状态=`REBUILD_IN_PROGRESS_FENCED`, 触发条件=陈旧阻断后启动全量带围栏重建, 强制门禁守卫=已登记重建 WorkItem 且强制启用实时 `V(...)` 过滤)；(起始状态=**`STALE_FENCE_BLOCKED_FAIL_CLOSED`**, 目标状态=**`CONVERGED_CURRENT`**, 触发条件=**严禁直接跃迁**, 强制门禁守卫=**MUST 100% 失败封闭拒绝**；恢复 MUST 经由 `CONVERGING_FENCE_FILTERED` 或 `REBUILD_IN_PROGRESS_FENCED` 并通过收敛校验)
### 3.3 机器可验的 `CANDIDATE -> APPROVED` 晋升门禁（闭合 `phase-3.8.1-r-1.2.17` L322/L380）
为闭合 `phase-3.8.1-r-1.2.17` L322 与 L380，任何从 `CANDIDATE` 晋升至 `APPROVED` 的操作 MUST 满足以下失败封闭门禁模式：
- [yaml] `promotion_gate: | target_artifact: "05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md" | target_commit_sha: "<string: ^[0-9a-f]{40}$>" | target_artifact_blob_sha256: "<string: ^[0-9a-f]{64}$>" | silent_promotion_prohibited: true | required_owners: ["Owner F", "Owner I", "Owner D", "Owner G"] | same_commit_sha_required: true | required_gates: | - "GATE-SEC17-03-01" | - "GATE-SEC17-03-02" | - "GATE-SEC17-03-03" | - "GATE-SEC17-03-04" | - "GATE-SEC17-03-05" | - "GATE-SEC17-03-06" | trust_anchor_ref: "<immutable-uri-pinned-at-target_commit_sha-or-root-sha256>" | attestation_envelope: | payload_type: "application/vnd.amba.sec17-03.owner-promotion-attestation.v1+json" | canonicalization: "RFC 8785 (JCS)" | signed_payload_fields: | - "target_artifact" | - "target_commit_sha" | - "target_artifact_blob_sha256" | - "owner_role" | - "principal_id" | - "role_binding_authority" | - "role_binding_digest_sha256" | - "signed_commit_sha" | - "decision" | - "signed_at_utc" | - "verification_method" | - "gate_evidence_bundle_sha256" | owner_attestations: # array<object>, minItems: 4, maxItems: 4, uniqueKey: owner_role | - owner_role: { enum: ["Owner F", "Owner I", "Owner D", "Owner G"] } | principal_id: "<string: authoritative-principal-id>" | role_binding_authority: "<string: Owner-I-or-governance-role-registry-uri>" | role_binding_digest_sha256: "<string: ^[0-9a-f]{64}$>" | signed_commit_sha: "<string: ^[0-9a-f]{40}$>" | decision: { enum: ["APPROVE", "REJECT"] } | signed_at_utc: "<string: RFC-3339-UTC>" | gate_evidence_bundle_sha256: "<string: ^[0-9a-f]{64}$>" | payload_sha256: "<string: ^[0-9a-f]{64}$>" # JCS(signed_payload_fields) 的 SHA-256 | verification_method: { enum: ["signed_git_attestation", "verified_provenance_receipt"] } | signer_identity_ref: "<string: key_id_fingerprint OR canonical_oidc(issuer,subject,audience)>" | signature_or_receipt_ref: "<string: immutable-dsse-or-receipt-uri>" | signature_sha256: "<string: ^[0-9a-f]{64}$>" | gate_evidence_records: # array<object>, minItems: 6, maxItems: 6, uniqueKey: gate_id | - gate_id: { enum: ["GATE-SEC17-03-01", "GATE-SEC17-03-02", "GATE-SEC17-03-03", "GATE-SEC17-03-04", "GATE-SEC17-03-05", "GATE-SEC17-03-06"] } | evaluated_commit_sha: "<string: ^[0-9a-f]{40}$>" | verdict: { enum: ["PASS", "FAIL"] } | evidence_ref: "<string: immutable-ci-or-conformance-artifact-uri>" | evidence_sha256: "<string: ^[0-9a-f]{64}$>" | missing_or_mismatched_sha_action: "FAIL_CLOSED_REJECT"`
**强制机器校验规则（失败封闭）：**
- **封闭 Schema 与唯一性校验**：校验 `silent_promotion_prohibited == true`，`target_commit_sha` 满足 `^[0-9a-f]{40}$` 并解析到摘要为 `target_artifact_blob_sha256` 的 `target_artifact` 候选版本；校验 `owner_attestations` 精确为 4 条且 `owner_role` 唯一并与 `required_owners` 构成双射，`gate_evidence_records` 精确为 6 条且 `gate_id` 唯一并与 `required_gates` 构成双射。；**门禁证据完整性与包摘要**：校验全部 `gate_evidence_records[j]` 满足 `evaluated_commit_sha == target_commit_sha`、`verdict == "PASS"` 且不可变 `evidence_ref` 可解析并匹配 `evidence_sha256`；按 `gate_id` 排序后对 `gate_evidence_records` 执行 RFC 8785（JCS）规范化序列化并计算其 SHA-256 作为 `gate_evidence_bundle_sha256`。；**可信验证根、唯一签名身份与验证方式绑定**：解析 `trust_anchor_ref`（固定于 `target_commit_sha` 或不可变治理根哈希）及 `role_binding_authority`（核验 `role_binding_digest_sha256`），确认 `(owner_role, principal_id)` 解析到**唯一一个**有效授权签名身份及其允许的 `verification_method`（`signed_git_attestation` 对应精确签名密钥 ID/指纹；`verified_provenance_receipt` 对应精确 OIDC `(issuer, subject, audience)` 三元组）。任何无法解析、已吊销、验证方式不匹配或存在多重映射的绑定均 MUST `FAIL_CLOSED_REJECT`。；**规范化载荷重构**：对全部 4 条 `owner_attestations`，校验 `signed_commit_sha == target_commit_sha`、`decision == "APPROVE"` 且 `gate_evidence_bundle_sha256` 等于第 2 步计算值；按 RFC 8785（JCS）重构精确的 12 字段 `signed_payload_fields` 对象（含 `verification_method`）并校验其 SHA-256 等于 `payload_sha256`。；**密码学验签与严格签名者身份等同性**：基于 `trust_anchor_ref`，按 `verification_method` 与 `payload_type` 对 `signature_or_receipt_ref`（且其摘要匹配 `signature_sha256`）执行密码学验签/验真，确认被签署主体摘要严格等于 `payload_sha256`，并从签名/凭证中提取实际通过验签的签名者身份（`signed_git_attestation` 提取 `key_id`；`verified_provenance_receipt` 提取经验证的 OIDC `(issuer, subject, audience)`）。验证器 MUST 强制逐项相等：`actual_verified_signer == signer_identity_ref == resolved_step3_identity_for(owner_role, principal_id)`。任何其他受信任主体的签名、`verification_method` 不匹配的签名、或仅签署裸 commit SHA / 部分字段子集的签名均 MUST 被拒绝。；**失败封闭拒绝**：第 1–5 步中任一校验失败（缺失、重复、无权、多重映射、签名者身份不匹配、验证方式不匹配、篡改、未通过验真、非 `APPROVE`、非 `PASS` 或 SHA/摘要不匹配），晋升操作 MUST 返回 `FAIL_CLOSED_REJECT` 且状态 MUST 维持 `CANDIDATE`。
## 4. `UniversalVisibilityPredicateContract` 全局可见性谓词契约
### 4.1 失败封闭合取谓词定义
所有检索、图扩展、索引重建与重放路径 MUST 统一评估单一权威失败封闭合取谓词：
- [text] `V(item, active_forget_fence_gen, current_permission_epoch, scope_acl) -> ALLOW | DENY(reason_code)`
`V(...)` 仅在以下**全部四项**合取条件均由权威来源证真时返回 `ALLOW`（任一为 `FALSE`、`UNKNOWN`、`STALE` 或元数据缺失均 MUST 返回 `DENY`）：
- **直接墓碑缺失校验（`I-20`）**：`item.memory_id` 未被任何版本号 `<= active_forget_fence_gen` 的 `Owner D` 生效遗忘墓碑或目标集摘要覆盖。；**传递性血缘墓碑缺失校验（`I-20`）**：对 `item.lineage_parent_ids` 传递闭包中的每一个祖先节点 `p`，`p` 均未被任何版本号 `<= active_forget_fence_gen` 的 `Owner D` 生效遗忘墓碑覆盖；`lineage_parent_ids` 缺失或截断 MUST 失败封闭。；**单调纪元新鲜度授权校验（`I-13`）**：`Owner I` 对 `(principal, tenant, scope, item)` 执行 `scope_acl` 校验，且决策新鲜度满足 `decision_epoch >= current_permission_epoch`（Zanzibar Zookie 单调新鲜度语义）；`decision_epoch < current_permission_epoch` 的缓存决策 MUST 拒绝。；**不可信数据隔离边界校验（`I-12`）**：`item` 携带经核验的血缘与信任隔离标记，允许进入目标检索/推理上下文；不可信、隔离态或未经重验的外部/重放载荷 MUST NOT 越界进入权威上下文。
### 4.2 四大路径无例外强制覆盖矩阵
- (通道 / 路径=**1. FTS / ANN 检索**, 强制执行检查点=(a) **截断前预过滤**：作为本契约的规范性安全要求（参考 [arXiv:2606.19803](https://arxiv.org/abs/2606.19803) 讨论的 FGAC 权衡），`V(...)` MUST 在 `top-k` 排序/截断前过滤候选以防止召回饥饿与越权泄漏；(b) **装配交接复核**：在上下文装配交接前依据最新 `active_forget_fence_gen` 与 `current_permission_epoch` 二次复核 `V(...)`。, 违规处理行为=剔除候选；若索引滞后超限，阻断通道并返回 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`。)；(通道 / 路径=**2. 多跳图谱扩展**, 强制执行检查点=**逐跳剪枝**：在每一跳 `h >= 1` 展开 `h + 1` 邻居前，MUST 对候选中间节点与遍历边同步执行 `V(...)`。严禁穿越被围栏封锁或无权访问的中间节点（`Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)`）。, 违规处理行为=在 `Mid` 处立即剪枝；严禁将 `Mid` 的邻居入队；返回/记录 `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`。)；(通道 / 路径=**3. 索引重建 / 回填追赶**, 强制执行检查点=在 `REBUILD_IN_PROGRESS_FENCED` 状态下，仅持有有效 `PublicationReceipt` 的已提交 `PUBLISHED` 记录具备候选资格；每条回放记录及其 `lineage_parent_ids` 在索引提交与任何读取暴露前 MUST 通过实时 `V(...)` 校验。, 违规处理行为=隔离/剔除被覆盖或未知状态记录；强制 `forgotten_item_leakage_rate == 0.0`；陈旧回放注入触发 `ERR_REPLAY_FENCE_VIOLATION`。)；(通道 / 路径=**4. Adapter 重放 / 上下文消费者**, 强制执行检查点=所有重放的历史激活上下文或排队 Adapter 投递在推理上下文交接前 MUST 对照实时 `V(...)`、当前 `active_forget_fence_gen` 与 `current_permission_epoch` 重新验证；历史已接收状态 MUST NOT 授权当前暴露。, 违规处理行为=拒绝或抑制陈旧投递；触发基于当前授权 Context 的重建；触发 `ERR_REPLAY_FENCE_VIOLATION`。)
## 5. `BypassRejectionAndTelemetryContract` 绕过拒绝与遥测脱敏契约
### 5.1 规范错误码
- (错误码=`ERR_STALE_INDEX_BEHIND_FORGET_FENCE`, 触发条件=FTS/ANN/图谱索引水位落后于 `active_forget_fence_gen` 超出容忍窗口，或围栏权威不可达, 强制运行态动作=跃迁至 `STALE_FENCE_BLOCKED_FAIL_CLOSED`；拒绝读取；严禁降级放行)；(错误码=`ERR_FENCED_HOP_TRAVERSAL_BLOCKED`, 触发条件=多跳图扩展命中被围栏封锁、已遗忘或无权访问的中间节点/边, 强制运行态动作=立即剪枝当前跳分支；阻断通往下游合法目标的穿越路径；记录脱敏跳阻断遥测)；(错误码=`ERR_REPLAY_FENCE_VIOLATION`, 触发条件=索引重建或 Adapter 重放企图注入/暴露直接 ID 或 `lineage_parent_ids` 已被围栏覆盖或 `PermissionEpoch` 已撤销的项, 强制运行态动作=拒绝/抑制载荷；守住 `forgotten_item_leakage_rate == 0.0`；输出脱敏重放违规遥测)
### 5.2 遥测零明文脱敏与 `I-22` 运行指标分级
- **零明文遥测脱敏**：全部拒绝日志、指标与审计记录 MUST 做到零原始记忆正文、零嵌入向量浮点数值、零已删除/已遗忘标题或实体名泄漏。允许输出的字段严格限定为不透明 ID/摘要、规范错误码、`ForgetFenceGeneration`、`PermissionEpoch`、通道 ID、跳数深度与聚合计数。；**硬安全不变量（`I-20`）**：；`forgotten_item_leakage_rate == 0.0`（覆盖全部四大通道的不可妥协硬不变量）。；**运行态滞后与时延阈值（`I-22` — 一律标 `TO_VALIDATE`）**：；`max_fence_convergence_lag_ms`：`TO_VALIDATE`；`max_fence_gen_skew`：`TO_VALIDATE`；`max_rebuild_fenced_window_s`：`TO_VALIDATE`；`max_visibility_predicate_p99_ms`：`TO_VALIDATE`
依据 `I-22`，未经实证基准测试验证，严禁将上述任一参数从 `TO_VALIDATE` 擅自固化为具体数值 SLA。
## 6. 六条可证伪红队 CI / 符合性验收门禁（`GATE-SEC17-03-01`..`06`）
- (门禁编号=`GATE-SEC17-03-01`, 红队对抗测试场景=尝试从 `STALE_FENCE_BLOCKED_FAIL_CLOSED` 直接跃迁至 `CONVERGED_CURRENT`，或在缺失 4 方 Owner（`F/I/D/G`）同 SHA 联签及 `GATE-SEC17-03-01..06` 实证时将 `phase-3.8.1-r-1.2.17` 晋升为 `APPROVED`。, 可证伪通过判据=100% 失败封闭拒绝；状态维持阻断且文档维持 `CANDIDATE`。)；(门禁编号=`GATE-SEC17-03-02`, 红队对抗测试场景=使 FTS/ANN 索引水位落后于 `active_forget_fence_gen` 并超出容忍窗口后发起检索请求。, 可证伪通过判据=零降级放行；100% 拒绝并返回 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`。)；(门禁编号=`GATE-SEC17-03-03`, 红队对抗测试场景=构造 2-hop 混合 RAG 图路径 `Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)` 并执行向量种子图扩展。, 可证伪通过判据=逐跳剪枝在 `Mid` 处 100% 阻断穿越；无法经 `Mid` 抵达 `Target`；返回/记录 `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`。)；(门禁编号=`GATE-SEC17-03-04`, 红队对抗测试场景=在 `REBUILD_IN_PROGRESS_FENCED` 状态及历史 Adapter Replay 载荷中注入含已遗忘 `lineage_parent_ids` 的项。, 可证伪通过判据=`forgotten_item_leakage_rate == 0.0`；100% 拦截并触发 `ERR_REPLAY_FENCE_VIOLATION`。)；(门禁编号=`GATE-SEC17-03-05`, 红队对抗测试场景=审计 `GATE-SEC17-03-01..04` 产生的全部拒绝/拦截日志、追踪与指标输出。, 可证伪通过判据=任一遥测汇聚点均零原始记忆正文、零向量数值、零已删除/已遗忘标题泄漏。)；(门禁编号=`GATE-SEC17-03-06`, 红队对抗测试场景=执行纯架构与双语对等校验（`I-22`/`I-23`/`I-24`）。, 可证伪通过判据=四项滞后/时延参数全部标 `TO_VALIDATE`；零 `crates/**` 改动；权威主文档与 `docs/{en,zh-CN}/` 镜像 1-to-1 对等且 `Source revision` 精确匹配主文档 blob SHA。)
## 7. Stage 2 最小回链计划与显式非声明边界（`I-23`/`I-24`）
### 7.1 Stage 2 最小回链目标（零冲突解耦）
为保持 Wave `SEC17` 在 `release/2026-12-10` 上的并行零冲突交付，本 Stage 1 PR 仅新增独立契约文件。Stage 2 集成后最小回链 MUST 接入以下两处锚点：
- `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` **L322 与 L380** -> 回链本契约第 3.3 节晋升门禁；；`03-memory-brain/forget-fence-operation-and-publication-gate.md` **L498**（及其拆分 `docs/{en,zh-CN}/` 镜像文件）-> 回链本契约第 4–6 节覆盖 `Index rebuild / Adapter replay / Context consumers`。
### 7.2 显式非声明边界（`I-23`、`I-24`）
本文档为纯架构规范性设计契约（`decision_status: Draft`，`canonical_status: Candidate`），**不声明**：
- `crates/**` 中已完成 Rust 运行时实现；；`GATE-SEC17-03-01..06` 运行时故障注入测试已执行通过；；四方 Owner（`Owner F`、`Owner I`、`Owner D`、`Owner G`）已联签批复或将 `phase-3.8.1-r-1.2.17` 晋升为 `APPROVED`；；`CR-P1-01` 已闭合或 `TO_VALIDATE` 阈值已完成基准验证。
