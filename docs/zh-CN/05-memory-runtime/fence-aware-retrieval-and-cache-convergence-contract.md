---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3121 (Fence-Aware retrieval/activation, cache anti-resurrection, Working Set total-order, 10/15 bilingual exemption register)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-architecture normative contract convergence for #3121 on release/2026-12-10; downstream Rust implementation and conformance tests remain unexecuted."
    usage_status: "Active"
    modification_status: "Unchanged"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Runtime convergence SSOT for Fence-aware retrieval/activation, cache anti-resurrection, Working Set total ordering, and 10/15 Phase 1 bilingual exemption register (#3121)"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-cache-convergence"
    canonical_scope_keywords:
      - "forget-fence"
      - "watermark"
      - "working-set-cache"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md"
    en: "docs/en/05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md"
    zh-CN: null
---
# 感知 Fence 的检索、激活与缓存收敛契约
- 源规范：[规范性原文](../../../05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md)
- 源版本：c48aa8d9d03e851f6105586fc622896d699f99ca
> **纯架构收敛 SSOT（`05-memory-runtime`，Owner F）。** 在 `release/2026-12-10` 上收敛 `#3121`（对齐 `#3222`、`#3223`、`#3228`）。纯文档契约：对 `crates/**`、`scripts/ci/**` 与 `.github/workflows/**` 零修改。
## 1. 权威边界与跨契约对齐（`#3121`）
- **Owner F（`05-memory-runtime`）** 拥有运行时检索编排、激活策略执行、Working Set 组装与本地缓存强制校验；**Owner D（`03-memory-brain`）** 是 `CanonicalCommitCursor`、`ForgetFenceGeneration`、`forgetFenceCurrentnessProof` 与规范生命周期状态的唯一权威；**Owner I（`09-security-governance`）** 拥有 `PermissionEpoch` 与吊销；**Owner E（`04-memory-compiler`）** 拥有无空洞 `commit_watermark` 交接（`#3120`）；**Owner G（`06-memory-context`）** 拥有 `ContextVersion`；**Owner H（`08-bmcp-protocol`）** 拥有传输/会话绑定。关联不变量：`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`。
- **四维权威水位线（`#3222`）：** `IndexWatermark` 为四维权威单调元组 `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)`，与本地 `index_generation` / `VectorWatermark.verified_generation` 严格隔离；推进任一水位轴 **MUST NOT** 视作 Forget 证明。候选 `MemoryVersion` 必须按绑定 `applied_fence_cursor` 与 `applied_lifecycle_cursor` 校验，单轴回退失败关闭。
- **线性化原子快照与 `RESTORE_FENCED`（`#3223`）：** 受保护读取 **MUST** 在单一读事务快照边界内绑定 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)`，在确认 `RestoreGatePhase == RestoreActivated` 及最新 D/I 证明前 **0 明文字节** 输出；否则以 `RESTORE_FENCED` 失败关闭。
- **向量分区扫描上限（`#3228`）：** 每次向量分区扫描 **MUST** 强制执行 `max_scan_docs`（`default = 4096`、`min = 1`、`hard_max = 16384`）；超限 **MUST** 以 `SCAN_LIMIT_EXCEEDED` 失败关闭（禁止静默截断）。
- **Phase-A / Phase-B 解耦：** 本 PR 交付 Phase-A 运行时 SSOT 收敛（`Part of #3121`）与 `phase-3.8.1` §1.3 纯文档落地闭合，不修改 `05-memory-runtime/README.md`（`PENDING_PHASE_B`，待 `#3046` 合入后同步）。完整闭合 `#3121` 仍需 Phase-B README 对齐与下游可执行验收（`NOT RUN`）。
## 2. 感知 Fence 的检索与激活状态机（`#3121`）
### 2.1 六状态生命周期与有界重试不变量
运行时检索与激活 **MUST** 严格依次流经六个有序状态： `REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`。
- **统一有界重规划上限与新快照重获取（SSOT-5 / `#4246`）：** 与 `SR20-03`（`CP-1..CP-6`）及 `SEC17-03`（正交 4 态通道状态机）对齐，并绑定 `SR23-05`（`CanonicalReadSnapshotHandleV1`，`30s` 不可续约上限），唯一统一重试/重规划上限为 **`max_replan_attempts = 2`**（有效范围 `0..=2`，取代原 `max_retries = 3` / `0..=5`）。已中止或过期的 `CanonicalReadSnapshotHandleV1` 严禁复用：每次 `SUPPRESS_AND_REPLAN` 重试均 **MUST** 丢弃旧句柄、以严格非回退单调约束（`next.fence_epoch >= prev.fence_epoch` 且四条权威轴按分量 `next.watermark >= prev.watermark`）重新进入 `FENCE_RESOLVED` 并重新获取有效 `CanonicalReadSnapshotHandleV1`；耗尽后 MUST 以处置 `FAIL_CLOSED_CANCEL` 终止并返回规范错误码 `STALE_FENCE`（适用时携带 `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` 或 `ERR_SNAP_FENCE_ADVANCE_ABORT` / `ERR_SNAP_PERM_EPOCH_REVOKED`）。
- **反静默吞噬规则：** 在水位线缺失/不可用、Forget Fence 过期或未验证、`RESTORE_FENCED`、`SCAN_LIMIT_EXCEEDED` 或重试预算耗尽时返回空 Working Set `[]` 被严格 **PROHIBITED**（**MUST NOT**）。所有失败路径 **MUST** 以确定性 `SCREAMING_SNAKE_CASE` 错误码失败关闭。
### 2.2 完整状态迁移表（零未定义单元格）
| 当前状态 | 成功事件 | 水位线缺失 / 滞后 | Fence 推进 / 错配 / `UNKNOWN` | `RESTORE_FENCED` | `SCAN_LIMIT_EXCEEDED` | 重试预算耗尽 | 超时（Deadline） |
|---|---|---|---|---|---|---|---|
| `REQUEST_ACCEPTED` | 范围、授权与预检通过 -> `FENCE_RESOLVED` | 失败关闭 `INVALID_WATERMARK_HINT`（绑定前：拒绝非法/回退的调用方水位线提示） | 失败关闭 `INVALID_FENCE_HINT`（绑定前：拒绝非法/回退的调用方 fence 提示） | 失败关闭 `RESTORE_FENCED` | 失败关闭 `INVALID_SCAN_BOUND`（`max_scan_docs` 超出 `1..=16384`） | 失败关闭 `INVALID_RETRY_CONFIG`（`max_replan_attempts` 超出 `0..=2`） | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_RESOLVED` | D 返回 `VALID` `ForgetFenceGeneration` 且 I 返回 `PermissionEpoch` -> `WATERMARK_BOUND` | 失败关闭 `WATERMARK_UNAVAILABLE`（缺少权威水位线不得推进） | 若 `retry < max_replan_attempts` 且非回退 -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED`（预检拒绝） | 失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `WATERMARK_BOUND` | 四维 `IndexWatermark` 无空洞绑定至 `SnapshotId` -> `CANDIDATES_FETCHED` | 失败关闭 `WATERMARK_UNAVAILABLE`（不得以 `[]` 或局部 `index_generation` 替代） | 若 `retry < max_replan_attempts` 且非回退 -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED` | 失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `CANDIDATES_FETCHED` | 全部分区在 `max_scan_docs` 与 `SnapshotId` 内拉取完成 -> `FENCE_VERIFIED` | 失败关闭 `WATERMARK_UNAVAILABLE`（分区水位线缺失/不完整） | 读中/多页 Fence 推进：丢弃部分批次；若 `retry < max_replan_attempts` -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 丢弃部分批次；失败关闭 `RESTORE_FENCED` | 丢弃部分批次；失败关闭 `SCAN_LIMIT_EXCEEDED` | 丢弃部分批次；失败关闭 `STALE_FENCE` | 丢弃部分批次；失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_VERIFIED` | D 二次校验 `VALID`、零被围栏/吊销项、确定性排序完成 -> `WORKING_SET_RETURNED` | 失败关闭 `WATERMARK_UNAVAILABLE`（水位线回退或丢失） | Fence 推进或证明 `INVALID`/`UNKNOWN`：丢弃候选；若 `retry < max_replan_attempts` -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 丢弃候选；失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED` | 丢弃候选；失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `WORKING_SET_RETURNED` | 终态不可变交接至 Owner G / 调用方 | 终态（不可变；返回后无变更） | 终态（迟到的 Fence 变更仅使缓存与后续读取失效，不篡改已发响应） | 终态（后续读取由 `RESTORE_FENCED` 门控） | 终态 | 终态 | 终态 |
## 3. 缓存读路径与回填防复活不变量（`#3121`）
1. **读路径准入不变量：** 每次 Working Set 或检索缓存命中 **MUST** 同时满足以下四项条件： (a) `entry.fence_epoch >= resolved_fence_epoch`（且具备 D 权威当前性状态 `VALID`，绝不得仅凭数值大小推断当前性）； (b) `entry.permission_epoch == resolved_permission_epoch`； (c) `RestoreGatePhase == RestoreActivated`； (d) `entry.watermark` 按分量 `>=` 请求所需的四维水位线下界。
2. **过期条目驱逐不变量：** 任何不满足 `entry.fence_epoch >= resolved_fence_epoch` 或上述任一条件的缓存条目，**MUST** 视为缓存未命中，**MUST NOT** 返回给调用方，且 **MUST** 立即从本地缓存驱逐/隔离。
3. **回填防复活不变量：** 产自更低 `fence_epoch`（`response.fence_epoch < current_resolved_fence_epoch`），或缺少 `WATERMARK_BOUND` 确认与 `FENCE_VERIFIED`（`VALID`）状态的响应，**MUST NOT** 回填、写入或刷新本地 Working Set 缓存。
4. **合并隔离不变量：** 在途请求合并（coalescing）**MUST NOT** 在不同的 `(resolved_fence_epoch, resolved_permission_epoch, scope_digest, max_scan_docs)` 元组之间共享结果。
## 4. 确定性 Working Set 全序打破平局规则（`#3121`）
在执行 `FENCE_VERIFIED -> WORKING_SET_RETURNED` 转换时，Owner F **MUST** 使用五级字典序确定性全序比较器对所有存活合法候选排序（消除浮点漂移与非确定性哈希表遍历）：
| 优先级 | 排序键 | 方向 | 规范表示与规则 |
|---|---|---|---|
| 1 | `admission_tier` | 升序 | 封闭枚举序：`P0_HARD (0) < P1_CORE (1) < P2_SUPPORTING (2) < P3_OPTIONAL (3)`。 |
| 2 | `quantized_relevance_score_bp` | 降序 | 定点整数基点 `0..=10000`（排序前执行向偶舍入量化；**MUST NOT** 直接使用原始 IEEE-754 浮点数作为排序键）。 |
| 3 | `canonical_commit_seq` | 降序 | Owner D 单调规范提交序列号（同分时较新规范提交优先）。 |
| 4 | `memory_id` | 升序 | 规范 UTF-8 字节序字典比较。 |
| 5 | `memory_version_id` | 升序 | 规范 UTF-8 字节序字典比较（保证严格全序，零剩余平局）。 |
## 5. 诚实元数据对齐、`phase-3.8.1` §1.3 闭合与 10/15 双语豁免台账（`#3121`）
### 5.1 元数据矛盾对齐（`#3116` 封闭枚举对齐）
`05-memory-runtime/README.md` 当前同时记录了 `decision_status: "Approved"` + `normative_status: "Normative"` 与 `verification_status: "Unverified"` + `canonical_status: "Candidate"` + `AUTHORED_INDEX`。依据 `#3116` 封闭枚举治理规则：
- 目录导航索引 **MUST** 归类为 `role: "index"`、`normative_status: "Informative"`、`canonical_status: "Non-Canonical"`，且在缺少经核验的当前版本审批溯源时 **MUST NOT** 携带机器盖章的 `decision_status: "Approved"`。
- 鉴于 `05-memory-runtime/README.md` 当前由在途 PR `#3046` 独占锁定，**本 PR 不修改 `05-memory-runtime/README.md`**；仅在此登记权威 Phase-B 对齐目标，同时显式保留 `#3121` 的 README 元数据与 10/15 豁免验收项为 **未闭合（`PENDING_PHASE_B`，待 `#3046` 合并后配对落地）**，并就地记录 `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`（及 `.zh-CN.md`）§1.3 的纯文档仓库落地闭合。
### 5.2 10/15 未导入历史候选逐文件审计表（Phase 1 双语豁免）
`05-memory-runtime/README.md:88` 记录了 `5/15 source-backed root candidates`（即 5 份已恢复双语核心文档：`activation-policy-engine.md`、`retrieval-engine.md`、`runtime-overview.md`、`runtime-scheduling.md`、`working-set-and-cache.md`）。依据 `14-ai-development/work-items/AID-2026-107/evidence.md`（源分支 `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`），其余 10 份精确历史文件从未导入 `release/2026-12-09` 的 `05-memory-runtime/`。以下逐文件审计确认其在活跃目录树中存在 **0 条残余规范性条款**，并登记为 `Non-Normative` Phase 1 双语豁免：
| 豁免 ID | 历史文件（`session-f-memory-runtime@1908ce4d...`） | 源 Blob SHA | `AID-2026-107` 分类 | 活跃树（`release/2026-12-09`）与残余条款 | Phase 1 处置 |
|---|---|---|---|---|---|
| `MR-EX-01` | `05-memory-runtime/module-baseline-and-redlines.md` | `d4756cabda3151999cbe1ddde0adb554458004a1` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-02` | `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` | `99f950f9fabe97969b5ad580c9c80e52930a1423` | `UNDECIDED` (`U-OWNER-DECISION`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-03` | `05-memory-runtime/phase-3.5-reprocessing-change-log.md` | `69df00d94cd66789c84ad91d4948a26666965922` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-04` | `05-memory-runtime/phase-3.6-anti-resurrection-reference-model-evidence.md` | `15049d448ace5ad24a6c02eba3fc906fcac149f6` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-05` | `05-memory-runtime/phase-3.6-runtime-forget-suppression-and-invalidation.md` | `ce59252dbbdc5d10d016704797e9ba12d5a941bd` | `UNDECIDED` (`U-OWNER-DECISION`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-06` | `05-memory-runtime/phase-3.6.4-f-prepared-participant-gid-index-boundary-acceptance.md` | `67e77f783a275727eb444cefca280a27a0f095ef` | `UNDECIDED` (`U-OWNER-DECISION`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-07` | `05-memory-runtime/phase-3.6.5-f-restore-reconciliation-consumer-acceptance.md` | `d630933a2aa70b9bc182fdeab47856dd8bbec386` | `UNDECIDED` (`U-OWNER-DECISION`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-08` | `05-memory-runtime/phase-3.7-f-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `29e9504c75d737c2dd200ebc3306eda555f0b0ac` | `UNDECIDED` (`U-OWNER-DECISION`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-09` | `05-memory-runtime/phase-3.8.5-f-storage-logical-serialization-topology-impact-review.md` | `9dae404993d3006e59d2dae88a0a97a3c0998d58` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
| `MR-EX-10` | `05-memory-runtime/phase-3.8.6-f-review-storage-serialization-anchor.md` | `122238146830db6188f00a9788e018a82bfb3f90` | `HISTORICAL_PHASE_RECORD` (`H-PHASE-RECORD`) | 不存在（`0` 条残余条款） | `Non-Normative` Phase 1 双语豁免 |
## 6. 可证伪验证矩阵（`#3121`）
> **执行状态（`Phase-A 纯文档`）：** `V-3121-01..08` 的可执行测试在本 PR 中为 **`NOT RUN`**，仍为 `#3121` 闭合前的强制下游验收门禁。
| 向量 / 门禁 ID | 场景 / 输入 | 预期确定性结果 |
|---|---|---|
| `V-3121-01` | `WATERMARK_BOUND` 阶段四维水位线缺失或滞后 | 失败关闭 `WATERMARK_UNAVAILABLE`；**MUST NOT** 返回 `[]`。 |
| `V-3121-02` | 读中/多页期间 ForgetFence 推进且未达 `max_replan_attempts` | 丢弃部分批次；以非回退 `(fence_epoch, watermark)` 从 `FENCE_RESOLVED` 重试。 |
| `V-3121-03` | ForgetFence 连续推进直至 `retry == max_replan_attempts` | 失败关闭 `STALE_FENCE`；**MUST NOT** 返回 `[]` 或部分数据。 |
| `V-3121-04` | 缓存条目满足 `entry.fence_epoch < resolved_fence_epoch` | 视为缓存未命中，立即驱逐/隔离条目，绝不返回过期载荷。 |
| `V-3121-05` | 迟到/低纪元响应尝试回填 Working Set 缓存 | 无条件拒绝回填（零缓存投毒/复活）。 |
| `V-3121-06` | 读快照期间 `RestoreGatePhase == RESTORE_FENCED` | 失败关闭 `RESTORE_FENCED`；向传输层输出 0 明文字节。 |
| `V-3121-07` | 向量分区扫描超出 `max_scan_docs`（`default 4096`、`hard_max 16384`） | 失败关闭 `SCAN_LIMIT_EXCEEDED`；零静默截断。 |
| `V-3121-08` | Working Set 中存在同层级同分候选 | 按 `(admission_tier, quantized_relevance_score_bp, canonical_commit_seq, memory_id, memory_version_id)` 输出确定性全序。 |
