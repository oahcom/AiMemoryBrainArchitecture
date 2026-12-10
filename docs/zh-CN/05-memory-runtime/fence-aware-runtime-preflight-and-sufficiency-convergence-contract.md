---
document_metadata:
  steward: "Owner F (Memory Runtime)"
  domain: "memory-runtime"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3121 (Fence-Aware 水位线/检索、缓存读路径、README/双语对齐)"
        - "Issue #3201 (COG-20261209-05: 4x3 预检、Stage-0 转换节流、ATTENTION-COST-001 §2.6、SufficiencyReport v2)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "release/2026-12-09 纯架构规范契约收敛；下游 Rust 实现与运行时一致性测试尚未执行。"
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
    canonical_scope: "感知 Fence 的检索/激活、缓存防复活、Working Set 全序、4x3 预检、Stage-0 转换节流、运行时注意力成本台账与 SufficiencyReport v2 的运行时收敛单一事实来源"
    canonical_scope_id: "memory-runtime/fence-aware-preflight-sufficiency-convergence"
    canonical_scope_keywords:
      - "forget-fence"
      - "watermark"
      - "working-set-cache"
      - "preflight-matrix"
      - "transition-throttling"
      - "attention-cost-ledger"
      - "sufficiency-report-v2"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md"
    en: "docs/en/05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md"
    zh-CN: null
---

# 感知 Fence 的运行时、预检、节流与 SufficiencyReport v2 收敛契约

- 源规范：[规范性原文](../../../05-memory-runtime/fence-aware-runtime-preflight-and-sufficiency-convergence-contract.md)
- 源版本：50bc06f8273d4a1490eea0b79326d27737e4eb1b

> **纯架构收敛 SSOT（`05-memory-runtime`，Owner F）。** 在 `release/2026-12-09` 上收敛 `#3121`（对齐 `#3222`、`#3223`、`#3228`）与 `#3201`（`COG-20261209-05`）。纯文档契约：对 `crates/**`、`scripts/ci/**` 与 `.github/workflows/**` 零修改。

## 1. 权威边界、不变量与跨契约对齐

### 1.1 Owner 权威与非越权边界
- **Owner F（`05-memory-runtime`）** 拥有运行时检索编排、激活策略执行、Working Set 组装、本地缓存强制校验、Stage-0 转换节流以及运行时侧预检/充分性投影。
- **Owner D（`03-memory-brain`）** 是 `CanonicalCommitCursor`、`ForgetFenceGeneration`、`forgetFenceCurrentnessProof` 及规范生命周期状态的唯一权威。Owner F **MUST NOT** 签发、推进、重建或独立认证 ForgetFence 状态。
- **Owner I（`09-security-governance`）** 是 `PermissionEpoch`、范围授权与策略吊销的唯一权威。
- **Owner E（`04-memory-compiler`）** 拥有 Event 接入、编译发件箱与无空洞 `commit_watermark` 交接（`#3120`）。
- **Owner G（`06-memory-context`）** 拥有 `ContextVersion` 规划与压缩（`context-budget-and-sufficiency.md`）。
- **Owner H（`07-agent-integration` / `08-bmcp-protocol`）** 拥有 Adapter 能力层级证明（`adapter-capability-tiers.md`）及 BMCP 传输/会话绑定。
- **关联不变量：** `I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`。
- **元认知非越权规则：** 元认知输出（`SufficiencyReport` v2、`gap_taxonomy[]`、`parametric_confabulation_risk`、`advisory_epistemic_posture`）严格为**只读与建议性**。它们 **MUST NOT** 修改 Claims、提升事实、覆盖 D/I 源权威或授权外部动作。

### 1.2 增量纯架构对齐（`#3222`、`#3223`、`#3228`）
1. **四维权威水位线与局部派生代际分离（`#3222` / A4）：**
   - 运行时 **MUST** 将 `IndexWatermark` 视为四维权威单调元组 `(applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)`，并与第五个局部派生字段 `index_generation` 以及适配器局部 `VectorWatermark.verified_generation` 严格隔离。
   - 运行时 **MUST** 保留 `01-system-architecture/forget-fence-and-completion-contract.md`（`IndexWatermark is not Forget proof`）：推进任意水位线轴或 `index_generation` **MUST NOT** 被视为遗忘完成证明或 D 权威当前性证明。
   - Version 级 Fence 对齐 **MUST** 校验每个候选的规范 `MemoryVersion` 在绑定的 `applied_fence_cursor` 与 `applied_lifecycle_cursor` 下合法；单轴回退或跨域替代 **MUST** 失败关闭（fail closed）。
   - SSOT 边界：`#3120` 治理 E 到 F 无空洞 `commit_watermark` 交接；`#2914` 治理物理 `Prepare-Hidden` 可见性谓词；本契约治理 F 的运行时读取/激活/缓存消费。
2. **H → F → D 线性化原子读快照与 `RESTORE_FENCED` 门控（`#3223` / A3）：**
   - 每次受保护读取 **MUST** 在单一只读事务快照边界内绑定跨域四元组 `(SnapshotId, RestoreGatePhase, PermissionEpoch, FenceGeneration)`，并仅在内存中组装候选响应，在线性化门控确认 `RestoreGatePhase == RestoreActivated` 及当前 D/I 证明之前，**向传输层输出零明文字节**。
   - 若 `RestoreGatePhase != RestoreActivated`（包括 `RESTORE_FENCED`）或线性化失败，运行时 **MUST** 以 `RESTORE_FENCED` 失败关闭，并输出零受保护载荷字节。
3. **向量分区扫描容量上限（`#3228` / B4）：**
   - 每次向量分区扫描请求 **MUST** 强制执行显式请求级扫描上限 `max_scan_docs`，其中 `default = 4096`、`min = 1`、`hard_max = 16384`。
   - 超出 `max_scan_docs` **MUST** 以 `SCAN_LIMIT_EXCEEDED` 失败关闭（严禁静默截断，静默截断被严格 **PROHIBITED**）。向量二进制编码与扫描边界正交于且 **MUST NOT** 替代 `AuthoritySnapshot` 或 `IndexWatermark`。

### 1.3 跨文档绑定矩阵（零重叠 SSOT 耦合）
本收敛分为两个显式解耦阶段执行，以严格保持与在途治理/收敛 PR（`#3046`、`#3060`、`#3240`、`#3242`）零文件重叠：
- **Phase-A（本 PR — 运行时 SSOT 收敛，`Part of #3121`、`Part of #3201`）：** 确立本契约及其双语镜像（`docs/en/`、`docs/zh-CN/`）为规范性运行时收敛 SSOT，并就地满足 `phase-3.8.1` §1.3 纯文档仓库落地条件。现有运行时与跨层规范（`05-memory-runtime/README.md`、`runtime-overview.md`、`activation-policy-engine.md`、`retrieval-engine.md`、`runtime-scheduling.md`、`working-set-and-cache.md`、`01-system-architecture/data-flows.md`、`component-interactions.md`、`system-overview.md`、`ATTENTION-COST-001`、`06-memory-context/context-budget-and-sufficiency.md`、`07-agent-integration/adapter-capability-tiers.md` 及其双语镜像）在 Phase-A 中刻意保持未改动；**Phase-A 不关闭 `#3121` 或 `#3201`。**
- **Phase-B（合并后配对跨领域同步与下游验收）：** 待 `#3046`、`#3060`、`#3240`、`#3242` 合并后，配对后续 PR **MUST** 完成：（a）`05-memory-runtime/README.md`（及双语镜像）元数据与 10/15 豁免台账对齐（`#3121`），（b）将完全一致的词表与 schema 指针同步至 `data-flows.md`、`component-interactions.md`、`system-overview.md`、`ATTENTION-COST-001`（中英 §2.6）、`activation-policy-engine.md`、`context-budget-and-sufficiency.md` 与 `adapter-capability-tiers.md`（及双语镜像，`GATE-AC-02`），以及（c）执行下游验证测试套件（`GATE-PF-01`、`GATE-PF-02`、`GATE-AC-01`、`GATE-MC-01`），方可宣称 `#3121` 与 `#3201` 完整闭合。

---

## 2. 感知 Fence 的检索与激活状态机（`#3121`）

### 2.1 六状态生命周期与有界重试不变量
运行时检索与激活 **MUST** 严格依次流经六个有序状态：
`REQUEST_ACCEPTED -> FENCE_RESOLVED -> WATERMARK_BOUND -> CANDIDATES_FETCHED -> FENCE_VERIFIED -> WORKING_SET_RETURNED`。

- **有界重试上限：** `max_retries` 默认为 `3`（有效范围 `0..=5`）。每次重试 **MUST** 重新进入 `FENCE_RESOLVED`，并满足严格非回退单调约束：`next.fence_epoch >= prev.fence_epoch`，且四条权威轴按分量满足 `next.watermark >= prev.watermark`。
- **反静默吞噬规则：** 在水位线缺失/不可用、Forget Fence 过期或未验证、`RESTORE_FENCED`、`SCAN_LIMIT_EXCEEDED` 或重试预算耗尽时返回空 Working Set `[]` 被严格 **PROHIBITED**（**MUST NOT**）。所有失败路径 **MUST** 以确定性 `SCREAMING_SNAKE_CASE` 错误码失败关闭。

### 2.2 完整状态迁移表（零未定义单元格）

| 当前状态 | 成功事件 | 水位线缺失 / 滞后 | Fence 推进 / 错配 / `UNKNOWN` | `RESTORE_FENCED` | `SCAN_LIMIT_EXCEEDED` | 重试预算耗尽 | 超时（Deadline） |
|---|---|---|---|---|---|---|---|
| `REQUEST_ACCEPTED` | 范围、授权与预检通过 -> `FENCE_RESOLVED` | 失败关闭 `INVALID_WATERMARK_HINT`（绑定前：拒绝非法/回退的调用方水位线提示） | 失败关闭 `INVALID_FENCE_HINT`（绑定前：拒绝非法/回退的调用方 fence 提示） | 失败关闭 `RESTORE_FENCED` | 失败关闭 `INVALID_SCAN_BOUND`（`max_scan_docs` 超出 `1..=16384`） | 失败关闭 `INVALID_RETRY_CONFIG`（`max_retries` 超出 `0..=5`） | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_RESOLVED` | D 返回 `VALID` `ForgetFenceGeneration` 且 I 返回 `PermissionEpoch` -> `WATERMARK_BOUND` | 失败关闭 `WATERMARK_UNAVAILABLE`（缺少权威水位线不得推进） | 若 `retry < max_retries` 且非回退 -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED`（预检拒绝） | 失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `WATERMARK_BOUND` | 四维 `IndexWatermark` 无空洞绑定至 `SnapshotId` -> `CANDIDATES_FETCHED` | 失败关闭 `WATERMARK_UNAVAILABLE`（不得以 `[]` 或局部 `index_generation` 替代） | 若 `retry < max_retries` 且非回退 -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED` | 失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `CANDIDATES_FETCHED` | 全部分区在 `max_scan_docs` 与 `SnapshotId` 内拉取完成 -> `FENCE_VERIFIED` | 失败关闭 `WATERMARK_UNAVAILABLE`（分区水位线缺失/不完整） | 读中/多页 Fence 推进：丢弃部分批次；若 `retry < max_retries` -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 丢弃部分批次；失败关闭 `RESTORE_FENCED` | 丢弃部分批次；失败关闭 `SCAN_LIMIT_EXCEEDED` | 丢弃部分批次；失败关闭 `STALE_FENCE` | 丢弃部分批次；失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `FENCE_VERIFIED` | D 二次校验 `VALID`、零被围栏/吊销项、确定性排序完成 -> `WORKING_SET_RETURNED` | 失败关闭 `WATERMARK_UNAVAILABLE`（水位线回退或丢失） | Fence 推进或证明 `INVALID`/`UNKNOWN`：丢弃候选；若 `retry < max_retries` -> `FENCE_RESOLVED`（`retry+1`）；否则 `STALE_FENCE` | 丢弃候选；失败关闭 `RESTORE_FENCED` | 失败关闭 `SCAN_LIMIT_EXCEEDED` | 丢弃候选；失败关闭 `STALE_FENCE` | 失败关闭 `RUNTIME_DEADLINE_EXCEEDED` |
| `WORKING_SET_RETURNED` | 终态不可变交接至 Owner G / 调用方 | 终态（不可变；返回后无变更） | 终态（迟到的 Fence 变更仅使缓存与后续读取失效，不篡改已发响应） | 终态（后续读取由 `RESTORE_FENCED` 门控） | 终态 | 终态 | 终态 |

---

## 3. 缓存读路径与回填防复活不变量（`#3121`）

1. **读路径准入不变量：** 每次 Working Set 或检索缓存命中 **MUST** 同时满足以下四项条件：
   - `entry.fence_epoch >= resolved_fence_epoch`（且具备 D 权威当前性状态 `VALID`，绝不得仅凭数值大小推断当前性）；
   - `entry.permission_epoch == resolved_permission_epoch`；
   - `RestoreGatePhase == RestoreActivated`；
   - `entry.watermark` 按分量 `>=` 请求所需的四维水位线下界。
2. **过期条目驱逐不变量：** 任何不满足 `entry.fence_epoch >= resolved_fence_epoch` 或上述任一条件的缓存条目，**MUST** 视为缓存未命中，**MUST NOT** 返回给调用方，且 **MUST** 立即从本地缓存驱逐/隔离。
3. **回填防复活不变量：** 产自更低 `fence_epoch`（`response.fence_epoch < current_resolved_fence_epoch`），或缺少 `WATERMARK_BOUND` 确认与 `FENCE_VERIFIED`（`VALID`）状态的响应，**MUST NEVER** 回填、写入或刷新本地 Working Set 缓存。
4. **合并隔离不变量：** 在途请求合并（coalescing）**MUST NOT** 在不同的 `(resolved_fence_epoch, resolved_permission_epoch, scope_digest, max_scan_docs)` 元组之间共享结果。

---

## 4. 确定性 Working Set 全序打破平局规则（`#3121`）

在执行 `FENCE_VERIFIED -> WORKING_SET_RETURNED` 转换时，Owner F **MUST** 使用五级字典序确定性全序比较器对所有存活合法候选排序（消除浮点漂移与非确定性哈希表遍历）：

| 优先级 | 排序键 | 方向 | 规范表示与规则 |
|---|---|---|---|
| 1 | `admission_tier` | 升序 | 封闭枚举序：`P0_HARD (0) < P1_CORE (1) < P2_SUPPORTING (2) < P3_OPTIONAL (3)`。 |
| 2 | `quantized_relevance_score_bp` | 降序 | 定点整数基点 `0..=10000`（排序前执行向偶舍入量化；**MUST NOT** 直接使用原始 IEEE-754 浮点数作为排序键）。 |
| 3 | `canonical_commit_seq` | 降序 | Owner D 单调规范提交序列号（同分时较新规范提交优先）。 |
| 4 | `memory_id` | 升序 | 规范 UTF-8 字节序字典比较。 |
| 5 | `memory_version_id` | 升序 | 规范 UTF-8 字节序字典比较（保证严格全序，零剩余平局）。 |

---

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

---

## 6. 正交 4×3 预检决策矩阵（`#3201` / `GATE-PF-01`）

动作风险与 Adapter 能力层级为**严格正交双轴**。当 `action_risk_class`、`adapter_tier`、能力证据或 `enforcement_guarantee` 缺失、非法或未知时，严禁任何默认放行（default-allow）行为。

### 6.1 独立正交轴
- **`action_risk_class`（4 个枚举值）：** `Read-Only-Internal`、`Reversible-Local`、`Policy-Sensitive`、`Irreversible-External`。
- **`adapter_tier`（3 个层级 + 旁路子态）：** `Tier-1`（完整推理边界）、`Tier-2`（`controlled_hook` 与 `bypassed`）、`Tier-3`（事件与主动召回）。
- **`enforcement_guarantee`（封闭枚举）：** `FULL_BOUNDARY`、`CONTROLLED_HOOK_ONLY`、`ADVISORY_ONLY`、`NONE`。

### 6.2 穷举 12 单元格 + 旁路/未知预检矩阵

| `action_risk_class` | `adapter_tier` | 必需预检项 | 允许执行范围 | `enforcement_guarantee` | 失败/禁止时的失败关闭结果 |
|---|---|---|---|---|---|
| `Read-Only-Internal` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` | 在完整边界证明下放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-2`（`controlled_hook`） | Scope + `PermissionEpoch` + `ForgetFence` + 钩子证明 | 仅在受控钩子上放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Read-Only-Internal` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | 仅作为纯数据主动召回响应放行 | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-1` | Scope + `PermissionEpoch` + `ForgetFence` + 回滚句柄 | 在完整边界证明下放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2`（`controlled_hook`） | Scope + `PermissionEpoch` + `ForgetFence` + 钩子证明 + 回滚句柄 | 仅在受控钩子上放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（钩子未验证时） / `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-3` | Scope + `PermissionEpoch` + `ForgetFence` | 仅放行建议性提案（禁止主动变更） | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-1` | Scope + I 显式策略授权 + `PermissionEpoch` + `ForgetFence` + 边界证明 | 严格在已证明的 Tier-1 边界内放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Policy-Sensitive` | `Tier-2`（`controlled_hook`） | Scope + I 显式策略授权 + `PermissionEpoch` + `ForgetFence` + 已核验非旁路钩子证明 | 仅在非旁路钩子证明通过时放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（旁路或缺少证明） / `FAIL_CLOSED_POLICY_DENIED`（Scope、I 授权或 `PermissionEpoch` 失败） / `STALE_FENCE`（`ForgetFence` 过期或不可验证） |
| `Policy-Sensitive` | `Tier-3` | 预检阶段无条件拒绝 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Irreversible-External` | `Tier-1` | Scope + I 显式授权 + `PermissionEpoch` + `ForgetFence` + 幂等键 + 完整边界证明 | 严格在已证明的 Tier-1 边界内放行 | `FULL_BOUNDARY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Irreversible-External` | `Tier-2`（`controlled_hook`） | Scope + I 显式授权 + `PermissionEpoch` + `ForgetFence` + 幂等键 + 已核验非旁路钩子证明 | 仅在非旁路钩子证明通过时放行 | `CONTROLLED_HOOK_ONLY` | `FAIL_CLOSED_UNSUPPORTED`（旁路或缺少证明） / `FAIL_CLOSED_POLICY_DENIED`（Scope、I 授权、`PermissionEpoch` 或幂等键失败） / `STALE_FENCE`（`ForgetFence` 过期或不可验证） |
| `Irreversible-External` | `Tier-3` | 预检阶段无条件拒绝 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Read-Only-Internal` | `Tier-2`（`bypassed`） | Scope + `PermissionEpoch` + `ForgetFence` + 旁路检测 | 允许作为建议性/纯数据读取（无钩子强制边界） | `ADVISORY_ONLY` | `FAIL_CLOSED_POLICY_DENIED` / `STALE_FENCE` |
| `Reversible-Local` | `Tier-2`（`bypassed`） | 检测到旁路或缺少钩子覆盖证明 | **PROHIBITED**（旁路钩子上禁止未验证的本地变更） | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| `Policy-Sensitive` 或 `Irreversible-External` | `Tier-2`（`bypassed`） | 检测到旁路或缺少钩子覆盖证明 | **PROHIBITED** | `NONE` | `FAIL_CLOSED_UNSUPPORTED` |
| 任意（或 `Unknown`） | `Unknown` / 缺少能力或保障 | 失败关闭能力校验 | **PROHIBITED**（零默认放行） | `NONE` | `FAIL_CLOSED_UNKNOWN_CAPABILITY` |

---

## 7. Stage-0 零 LLM 五类状态转换门控与三层退避台账（`#3201` / `GATE-PF-02`）

在调用任何 LLM 或高成本检索/规划工作之前，所有运行时状态转换 **MUST** 先经过确定性 **Stage-0 零 LLM 转换门控**（Stage-0 内允许 `0` 次 LLM 调用）。

### 7.1 五类确定性状态转换分类

| 类别 | 确定性准入规则 | LLM 调用 | 必需动作 |
|---|---|---|---|
| `NO_OP_EQUIVALENT` | 在相同 `(fence_epoch, permission_epoch)` 下 `requested_state_digest == prior_state_digest` | `0`（禁止） | 幂等丢弃；记录 `DECISION_DROPPED_NOOP`。 |
| `FAST_PATH_DETERMINISTIC` | 满足全部硬门控的机械/元数据转换（如缓存驱逐、心跳、水位线游标更新） | `0`（禁止） | 确定性执行，不消耗慢路径预算。 |
| `BOUNDED_THROTTLED` | 原则上合法，但键当前处于活跃 `rejection_backoff` 或 `slow_path_band` 冷却窗口内 | `0`（禁止） | 携带确定性 `next_eligible_utc` 延迟/拒绝；返回 `TRANSITION_THROTTLED`。 |
| `SLOW_PATH_ELIGIBLE` | 通过全部硬门控、未退役、未处于拒绝退避且 `slow_path_band` 令牌可用的实质状态增量 | 仅允许下游调用 | 准入有界慢路径；计入 `ATTENTION-COST-001` §2.6 台账。 |
| `HARD_REJECT_TERMINAL` | 违反 `one_shot_retirement`、4×3 预检、Fence/Permission 不变量或状态格式非法 | `0`（禁止） | 失败关闭拒绝；更新台账；返回 `TRANSITION_HARD_REJECTED`。 |

### 7.2 三层显式退避机制
1. **`one_shot_retirement`：** 在终态策略/Fence/退役事件后，对键 `(tenant_id, session_id, transition_key)` 永久退役不可重复转换，直至出现显式更高的 `retired_until_epoch`（新的 `PermissionEpoch` 或 `ForgetFenceGeneration`）或运维重置。在纪元推进前的任何重复尝试 **MUST** 归类为 `HARD_REJECT_TERMINAL`。
2. **`rejection_backoff`：** 对连续拒绝施加确定性指数冷却：`backoff_ms = min(max_backoff_ms, base_backoff_ms * 2^(consecutive_rejections - 1))`（默认 `base_backoff_ms = 500`，`max_backoff_ms = 60000`）。早于 `next_eligible_utc` 的尝试 **MUST** 以零 LLM 调用归类为 `BOUNDED_THROTTLED`。
3. **`slow_path_band`：** 按 `(session_id, task_id, window_duration_ms)` 施加滑动窗口准入上限（`max_slow_path_per_window` 与 `max_concurrent_slow_path`）。溢出尝试 **MUST** 归类为 `BOUNDED_THROTTLED`（触及预算上限时以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭）。

### 7.3 转换节流台账 Schema 与确定性过期/重置规则
每次 Stage-0 评估 **MUST** 记录或更新包含以下必需字段的 `TransitionThrottlingLedger` 条目：
- `ledger_key`：规范元组 `(tenant_id, session_id, task_id, transition_key)`
- `prior_state` / `requested_state`：强类型状态枚举与规范摘要
- `transition_class`：§7.1 中五类之一
- `reason_code`：确定性 `SCREAMING_SNAKE_CASE` 原因码
- `attempt_count`（uint64）与 `consecutive_rejections`（uint32）
- `window_start_utc`（RFC-3339）、`window_duration_ms`（uint64）、`next_eligible_utc`（RFC-3339 或 `null`）
- `decision`：`ADMIT_FAST` | `ADMIT_SLOW` | `DROP_NOOP` | `THROTTLE_DEFER` | `REJECT_TERMINAL`
- `backoff_layer`：`NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND`
- `retired_until_epoch`：`(permission_epoch, fence_epoch)` 元组或 `null`
- `audit_provenance_ref`：不可变请求/链路关联 ID

**确定性过期与重置规则：**
- `rejection_backoff` 仅在一次经验证的 `ADMIT_FAST`/`ADMIT_SLOW` 成功后，或超过 `window_start_utc + expiry_ttl_ms` 无新拒绝时重置 `consecutive_rejections = 0`。
- `slow_path_band` 计数器在 `window_start_utc + window_duration_ms` 边界确定性滚动。
- `one_shot_retirement` **MUST NOT** 仅凭墙钟 TTL 过期；仅在权威纪元显式超过 `retired_until_epoch` 或经审计运维重置时清除。

---

## 8. 运行时注意力成本台账 — `ATTENTION-COST-001` §2.6 绑定（`#3201` / `GATE-AC-01`、`GATE-AC-02`）

本节定义绑定至 `01-system-architecture/ATTENTION-COST-001.en.md` §2.6 的规范性运行时台账扩展（保持中英双语语义等价）：

### 8.1 逐转换/逐动作必需计量字段
每次准入或拒绝的运行时转换/动作 **MUST** 输出结构化 §2.6 台账记录，包含：
- `entry_id`、`timestamp_utc`、`session_id`、`task_id`、`transition_key`；
- `action_risk_class`（§6.1）与 `adapter_tier`（§6.1）；
- `gate_class`（§7.1）与 `backoff_layer`（§7.2）显式归因字段；
- `budget_unit`：字面量 `"attention_budget_units"`（所有窗口预算记账的统一规范整数单位）；
- `compute_units`（uint64）、`token_budget_spent`（uint64）、`latency_ms`（uint64）（原始遥测维度）；
- `estimated_cost`（uint64，单位 `attention_budget_units`）：由 Owner F 运行时依据生效的 `ATTENTION-COST-001` §2.6 策略权重三元组 `(w_compute_bp, w_token_bp, w_latency_bp)`（均为 `uint64` 整数基点，`10000 bp = 1.0`）在服务端权威计算的准入前成本上界，采用精确宽整数（`uint128`）中间算术且**严禁中间饱和**：`raw_u128 = u128(compute_units_est) * u128(w_compute_bp) + u128(tokens_est) * u128(w_token_bp) + u128(latency_ms_est) * u128(w_latency_bp)` 且 `estimated_cost = ceil_div_u128(raw_u128, 10000)`（严格向上取整以杜绝成本低估；若 `raw_u128` 发生 `uint128` 溢出或 `estimated_cost > uint64::MAX`，运行时 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝；客户端传入的成本值 **MUST** 被忽略）；
- `window_budget_ceiling`（uint64）、`window_budget_spent`（uint64，当前窗口内预留额度内已结算实际成本与活跃预留的累计 `attention_budget_units`）、`window_overrun_debt`（`uint128`，严格单调不减、不可释放的精确超额债务，单位 `attention_budget_units`，在不可抢占步骤完成且 `actual_cost > reserved_total` 时通过 `checked_add_u128` 累算；窗口滚动后历史关闭窗口内的债务不可变保留，新窗口从 `0` 起算）与 `window_budget_remaining`（`uint64`，基于精确 `uint128` 总量 `total_used_u128 = u128(window_budget_spent) + window_overrun_debt` 计算：当 `total_used_u128 >= u128(window_budget_ceiling)` 时为 `0`，否则为 `u64(u128(window_budget_ceiling) - total_used_u128)`），满足 `window_budget_spent <= window_budget_ceiling`；
- `accounting_status`：`ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`。

### 8.2 失败关闭预算与归因规则
1. **零未入账转换与缺失成本失败关闭：** 任何缺少有效 §2.6 台账条目、缺少 `(gate_class, backoff_layer)` 归因、或缺少有效服务端权威成本输入/策略权重（含缺失、负值、非有限值或溢出操作数）的转换 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝。
2. **有界预算强制执行、原子预留与单调超额债务：** 每笔预留均不可变绑定 `(reservation_id, origin_window_id)`（`window_id = (window_start_utc, window_seq)`），维护不可变逐窗口切片账本 `reserved_slices: OrderedMap<window_id, uint64>`（`reserved_current = reserved_slices.get(current_window_id).unwrap_or(0)`，`reserved_prior_u128 = sum_{w < current_window_id} u128(reserved_slices[w])`），并以精确 `uint128` 聚合总预留（`reserved_total_u128 = reserved_prior_u128 + u128(reserved_current)`，**严禁静默回绕或饱和**；若任一准入或追加预留导致 `reserved_total_u128 > uint64::MAX` 或 `reserved_current`/`window_budget_spent` 发生 `checked_add` 溢出，运行时 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭拒绝且不产生任何部分切片变更；合法时 `reserved_total: uint64 = u64(reserved_total_u128)`），且至多结算一次（重复终态结算为严格幂等 no-op，所有窗口账本保持不变）。准入阶段 **MUST** 通过 CAS 或串行窗口锁原子校验 `checked_add_u128(checked_add_u128(u128(window_budget_spent), window_overrun_debt), u128(estimated_cost)) <= u128(window_budget_ceiling)`（任何 `uint128` 溢出或超限 **MUST** 在慢路径检索/模型执行前以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭；精确边界 `== window_budget_ceiling` 允许准入），初始化 `reserved_slices = {current_window_id: estimated_cost}` 并执行 `window_budget_spent' = window_budget_spent + estimated_cost`。执行过程 **MUST NOT** 无条件超出 `reserved_total`：在任何需要 `needed_cost > reserved_total` 的步骤之前，运行时 **MUST** 在 `current_window_id` 原子追加预留 `delta = needed_cost - reserved_total`，同时满足 `reserved_total_u128 <= uint64::MAX` 聚合校验（溢出返回 `UNACCOUNTED_TRANSITION_REJECTED`）与溢出检查上限规则（额度不足返回 `ATTENTION_BUDGET_EXCEEDED`），并更新 `window_budget_spent' = window_budget_spent + delta` 与 `reserved_slices[current_window_id] += delta`。窗口滚动（`W_k -> W_{k+1}`）时，`reserved_slices[W_k]` 冻结为**不可变关闭窗口切片**（计入 `reserved_prior_u128`），新窗口 `reserved_slices[W_{k+1}]` 从 `0` 起算。**关闭窗口不可退终态（Closed-Window Non-Refundable Finality）：** 窗口 `w < current_window_id` 一旦关闭即不可逆写（永不回退扣减历史窗口 `window_budget_spent(w)`）；关闭窗口切片仍计入 `reserved_total` 以抵扣 `actual_cost`（防止在 `current_window_id` 重复计费），但正常完成或执行前中止后未被消耗的历史窗口切片明确归类为不可退的 `forfeited_closed_reservation(w)`。终态结算迁移严格确定并在每个窗口 `w` 上保持精确 `uint128` 逐窗口守恒（`u128(window_budget_spent(w)) + window_overrun_debt(w) == total_committed_actual_u128(w) + total_forfeited_closed_reservation_u128(w) + total_active_reserved_u128(w)`，其中开放窗口 `total_forfeited_closed_reservation_u128(w) == 0`，关闭窗口不可变保留其 `window_budget_spent(w)` 与 `window_overrun_debt(w)`），杜绝饱和丢失、重复计费与下溢：（a）执行完成且 `actual_cost <= reserved_total` 时，运行时按 **`window_id` 升序 FIFO 顺序** 在 `reserved_slices` 上确定性分摊 `actual_cost`（令 `remaining = actual_cost`；按 `w` 升序逐窗计算 `alloc(w) = min(remaining, reserved_slices[w])`、`remaining -= alloc(w)`，并将 `alloc(w)` 计入 `total_committed_actual_u128(w)`）：每个关闭窗口 `w < current_window_id` 将 `forfeited(w) = reserved_slices[w] - alloc(w)` 确定性计入 `total_forfeited_closed_reservation_u128(w)`（永不修改关闭窗口 `window_budget_spent(w)` 或 `window_overrun_debt(w)`），`current_window_id` 仅从 `current_window.window_budget_spent` 原子释放 `release_current = reserved_current - alloc(current_window_id) == min(reserved_total - actual_cost, reserved_current)`（`window_budget_spent' = window_budget_spent - release_current`，`window_overrun_debt` 保持不变）；（b）执行前中止时，仅从 `current_window.window_budget_spent` 原子释放 `reserved_current`（跨窗口滚动后无当前窗口切片时为 `0`），所有关闭窗口切片 `reserved_slices[w]`（`w < current_window_id`）均记为对应关闭窗口的不可退 `forfeited_closed_reservation`，`window_overrun_debt` 保持不变；（c）若不可抢占计量步骤完成且 `actual_cost > reserved_total`，`reserved_slices` 中全部切片保留在各自所属窗口已结算账目中，**仅将未被预留覆盖的超额部分** `excess = actual_cost - reserved_total` 通过 `checked_add_u128` 原子记入 `current_window.window_overrun_debt`（若 `checked_add_u128` 发生 `uint128` 溢出，运行时 **MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭、零部分变更并中止该窗口后续准入），并输出携带 `origin_window_id` 的 `OVERRUN_DEBT_RECORDED`。因 `window_budget_remaining` 始终基于精确 `uint128` 总量 `u128(window_budget_spent) + window_overrun_debt` 与 `u128(window_budget_ceiling)` 重新计算，释放 `release_current` 永不洗白超额债务，仅当已结算 + 活跃预留 + 单调超额债务总和严格低于 `window_budget_ceiling` 时才会增加 `window_budget_remaining`。
3. **跨文档一致性（`GATE-AC-02`，Phase-A 定义 / Phase-B 同步）：** 本契约锁定权威 Phase-A 词表（`action_risk_class`、`adapter_tier`、`enforcement_guarantee` 与 §2.6 台账字段名）。待在途 PR（`#3046`、`#3060`、`#3240`、`#3242`）合并后，Phase-B 配对跨文档指针同步 **MUST** 在 `01-system-architecture/data-flows.md`、`component-interactions.md`、`system-overview.md`、`ATTENTION-COST-001`（中英）、`05-memory-runtime/activation-policy-engine.md`、`06-memory-context/context-budget-and-sufficiency.md` 与 `07-agent-integration/adapter-capability-tiers.md`（及受维护双语镜像）间保持完全一致的字段与枚举定义（在此之前 `GATE-AC-02` 保持 `PENDING_PHASE_B`）。

---

## 9. `SufficiencyReport` v2 只读元认知契约（`#3201` / `GATE-MC-01`）

`SufficiencyReport` v2（`schema_version: "2.0"`）扩展 `06-memory-context/context-budget-and-sufficiency.md` §6.1 / §9.4，引入由 Runtime/Context 协作生成的共享只读 `metacognitive_signals` 块。

### 9.1 版本化 Schema 结构
- `schema_version`：字面量 `"2.0"`
- `context_version_ref`、`requirement_profile_version`、`watermark_vector[]`（按分区四维水位线）
- `sufficiency_outcome`：`SUFFICIENT` | `CONDITIONALLY_SUFFICIENT` | `INSUFFICIENT` | `UNKNOWN`
- `metacognitive_signals`：
  - `gap_taxonomy[]`：强类型缺口描述符数组（`gap_class`、`severity`、`detection_evidence`、`affected_dimension`、`policy_safe_summary`）
  - `parametric_confabulation_risk`：`{ score_bp: 0..=10000, normalized_score: 0.0..=1.0, band: LOW | MODERATE | HIGH | CRITICAL, uncertainty_state: MEASURED | INDETERMINATE }`
  - `advisory_epistemic_posture`：`GROUNDED_SUFFICIENT` | `GROUNDED_WITH_GAPS` | `CONTESTED_UNCERTAIN` | `INSUFFICIENT_ABSTAIN` | `UNKNOWN_FAIL_CLOSED`
  - `read_only_attestation`：字面量 `true`（强制执行不可变更/不可授权不变量）

### 9.2 七类具名 `gap_taxonomy[]` 与检测证据

| # | 缺口类别 | 必需检测证据 |
|---|---|---|
| 1 | `COVERAGE_OMISSION` | 必需任务/画像维度在 `WORKING_SET_RETURNED` 中缺失。 |
| 2 | `FRESHNESS_LAG` | 一条或多条四维水位线分量落后于请求的新鲜度下界。 |
| 3 | `FENCE_OR_AUTH_SUPPRESSION` | 策略安全且不泄露信息的指示，表明 D ForgetFence 或 I `PermissionEpoch` 限制了可见性（MUST NOT 泄露被抑制 ID、数量或分数）。 |
| 4 | `CONFLICT_UNRESOLVED` | 范围内两条及以上活跃 Claims 携带未解决冲突标记。 |
| 5 | `PROVENANCE_INCOMPLETE` | 缺失、断裂或未经核验的规范来源/证据血缘引用。 |
| 6 | `CAPACITY_TRUNCATION` | 预算向量上限或 `max_scan_docs` 边界阻断了穷举评估。 |
| 7 | `ENVIRONMENT_OR_SCOPE_MISMATCH` | 缺失、过期或错配的 `EnvironmentRef` / Scope 绑定。 |

### 9.3 `parametric_confabulation_risk` 分档与失败关闭不确定性
- **分档：** `LOW`（`[0.00, 0.25)` / `0..2499 bp`）、`MODERATE`（`[0.25, 0.50)` / `2500..4999 bp`）、`HIGH`（`[0.50, 0.75)` / `5000..7499 bp`）、`CRITICAL`（`[0.75, 1.00]` / `7500..10000 bp`）。
- **失败关闭不确定性：** 若必需输入缺失或 `uncertainty_state == INDETERMINATE`，运行时 **MUST** 输出 `band = CRITICAL`（绝不得默认为 `0.0` / `LOW`），并将 `advisory_epistemic_posture` 置为 `UNKNOWN_FAIL_CLOSED`。

### 9.4 只读非越权不变量（`I-05, I-07, I-14, I-20, I-23, I-24`）
`SufficiencyReport` v2 与 `advisory_epistemic_posture` **MUST NOT**：
1. 修改、撤回或创建任何规范 Claim 或 MemoryVersion；
2. 将转述/推断声明提升为已核验事实；
3. 覆盖 Owner D ForgetFence/生命周期或 Owner I `PermissionEpoch` 权威；
4. 授权或执行任何外部动作（动作授权专属于预检与 Owner I 策略）。

---

## 10. 可证伪验证矩阵与负向失败关闭向量

> **执行状态（`Phase-A 纯文档`）：** 下表定义规范性验证向量与门禁判据。`V-3121-01..08`、`GATE-PF-01`、`GATE-PF-02`、`GATE-AC-01`、`GATE-AC-02` 与 `GATE-MC-01` 的可执行测试套件在本纯文档 PR 中均为 **`NOT RUN`**，仍属于 `#3121` 与 `#3201` 完整闭合前的强制 Phase-B / 下游实现验收门禁。

| 向量 / 门禁 ID | 场景 / 输入 | 预期确定性结果 |
|---|---|---|
| `V-3121-01` | `WATERMARK_BOUND` 阶段四维水位线缺失或滞后 | 失败关闭 `WATERMARK_UNAVAILABLE`；**MUST NOT** 返回 `[]`。 |
| `V-3121-02` | 读中/多页期间 ForgetFence 推进且未达 `max_retries` | 丢弃部分批次；以非回退 `(fence_epoch, watermark)` 从 `FENCE_RESOLVED` 重试。 |
| `V-3121-03` | ForgetFence 连续推进直至 `retry == max_retries` | 失败关闭 `STALE_FENCE`；**MUST NOT** 返回 `[]` 或部分数据。 |
| `V-3121-04` | 缓存条目满足 `entry.fence_epoch < resolved_fence_epoch` | 视为缓存未命中，立即驱逐/隔离条目，绝不返回过期载荷。 |
| `V-3121-05` | 迟到/低纪元响应尝试回填 Working Set 缓存 | 无条件拒绝回填（零缓存投毒/复活）。 |
| `V-3121-06` | 读快照期间 `RestoreGatePhase == RESTORE_FENCED` | 失败关闭 `RESTORE_FENCED`；向传输层输出 0 明文字节。 |
| `V-3121-07` | 向量分区扫描超出 `max_scan_docs`（`default 4096`、`hard_max 16384`） | 失败关闭 `SCAN_LIMIT_EXCEEDED`；零静默截断。 |
| `V-3121-08` | Working Set 中存在同层级同分候选 | 按 `(admission_tier, quantized_relevance_score_bp, canonical_commit_seq, memory_id, memory_version_id)` 输出确定性全序。 |
| `GATE-PF-01` | 全部 12 组 `(action_risk_class x adapter_tier)` + 旁路 Tier-2 + 未知能力 | 穷举矩阵一致；Tier-3 与旁路 Tier-2 对 `Policy-Sensitive` / `Irreversible-External` 返回 `FAIL_CLOSED_UNSUPPORTED` / `NONE`；旁路 Tier-2 对 `Reversible-Local` 亦返回 `FAIL_CLOSED_UNSUPPORTED` / `NONE`，对 `Read-Only-Internal` 降级为 `ADVISORY_ONLY`；Tier-2 `controlled_hook` 高风险操作（`Policy-Sensitive` / `Irreversible-External`）严格区分能力/钩子缺失（`FAIL_CLOSED_UNSUPPORTED`）、策略/Scope/纪元/幂等键拒绝（`FAIL_CLOSED_POLICY_DENIED`）与 Fence 失效（`STALE_FENCE`），三类失败均阻断执行；未知能力以 `FAIL_CLOSED_UNKNOWN_CAPABILITY` 失败关闭。 |
| `GATE-PF-02` | 覆盖 5 类 Stage-0 转换与 3 层退避的重复转换 | Stage-0 内 `0` 次 LLM 调用；`one_shot_retirement` 阻断至纪元推进；`rejection_backoff` 强制指数冷却；`slow_path_band` 限制窗口准入。 |
| `GATE-AC-01` | 预算精确边界（`== ceiling` 与 `+1`）、并发预留/追加竞争、多窗口滚动（`reserved_slices`）+ `reserved_total_u128 > uint64::MAX` 溢出 + 精确/`actual_cost < reserved_prior_u128`/超额/滚动后中止/重复结算、缺失/溢出 `uint128`/`uint64` 成本输入或未入账转换 | 精确触顶仅允许一次准入；`+1`、并发落败或追加预留额度不足以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭；缺失/非法成本输入、缺失归因或 `reserved_total_u128 > uint64::MAX` 聚合溢出以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭（零部分变更）；滚动后执行前中止仅释放 `reserved_current` 并将关闭窗口切片记为不可退 `forfeited_closed_reservation`；跨至少 2 个关闭窗口（`W1 < W2 < W3`）且 `actual_cost < reserved_prior_u128` 的正常结算按 `window_id` 升序 FIFO 确定性分摊 `actual_cost`（`alloc(w)` 计入 `total_committed_actual_u128(w)`、关闭窗口 `reserved_slices[w] - alloc(w)` 计入 `total_forfeited_closed_reservation_u128(w)`）并释放 `reserved_current`；不可抢占超额仅将 `actual_cost - reserved_total` 通过 `checked_add_u128` 记入精确 `uint128` 单调 `window_overrun_debt`（跨 `uint64::MAX` 边界无饱和丢失，`uint128` 溢出以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭且零部分变更，历史关闭窗口债务不可变保留）；重复终态结算为幂等 no-op 且所有窗口账本不变；精确 `uint128` 逐窗口守恒等式（`u128(window_budget_spent) + window_overrun_debt == total_committed_actual_u128 + total_forfeited_closed_reservation_u128 + total_active_reserved_u128`）零饱和丢失、零重复计费成立且输出完整 §2.6 台账字段。 |
| `GATE-AC-02` | Phase-A 词表锁定与 Phase-B 跨文档同步检查（`PENDING_PHASE_B`） | Phase-A 在本 SSOT 锁定规范风险/层级/保障/§2.6 台账词表；Phase-B 合并后同步强制 `data-flows.md`、`component-interactions.md`、`system-overview.md`、`ATTENTION-COST-001`、`activation-policy-engine.md`、`context-budget-and-sufficiency.md` 与 `adapter-capability-tiers.md`（及双语镜像）术语完全一致。 |
| `GATE-MC-01` | 缺失证据或尝试变更时的 `SufficiencyReport` v2 生成 | 校验全部 7 类 `gap_taxonomy[]`、`[0.0, 1.0]` 臆测风险（不确定时为 `CRITICAL`）、`read_only_attestation == true`，并拒绝任何 Claim 变更或外部动作授权。 |
