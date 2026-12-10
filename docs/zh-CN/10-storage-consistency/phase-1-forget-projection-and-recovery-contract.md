---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Phase 1 纯逻辑 Forget/Tombstone 投影、崩溃恢复与 fail-closed 处置契约。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 Forget/Tombstone 持久化投影、崩溃恢复、Unknown 保持与 fail-closed 处置矩阵"
    canonical_scope_id: "consistency-recovery/phase-1-forget-projection-and-recovery"
    canonical_scope_keywords:
      - forget-projection
      - tombstone-precedence
      - crash-recovery
      - unknown-preservation
      - fail-closed-matrix
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md"
    en: "docs/en/10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md"
    zh-CN: null
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md)
- Source revision: 88a49b285a11ac375b2fe9bc8f56a48a33cb5dcc

# Phase 1 Forget 投影、崩溃恢复与 Fail-Closed 处置契约

- 规范 ID：STOR-FORGET-REC-001
- 版本：1.0
- 关联 Issue：#3091
- 状态：信息性设计提案，Under-Review，等待正式批准。本文件分类为 `Informative`，在 `Candidate` 期间不具有约束力；下文义务仅在本契约获批并晋升后生效，届时由单独的治理变更将其分类改为 `Normative` 与 `Canonical`。在此之前，此处列出的既有规范文档保持控制力。
- 范围：权威 Forget/Tombstone 持久化投影、崩溃切点恢复、`Unknown` 状态保持与 fail-closed 错误处置。
- 非声明：本文不选型具体存储引擎，不新造公共线协议错误码，不宣称介质级密码学擦除或生产符合性。

## 1. Forget Fence 与 Tombstone 持久化投影

Domain D 仍是逻辑 `ForgetFence` 与 `CanonicalCommitCursor` 权威的唯一签发者；Owner I 仍是独立授权与防回滚权威。存储层仅持久化、校验其权威引用并维护本地投影；存储层不得签发、推进、修补或独立裁定 D 或 I 权威。

界定本契约的 Phase 1 存储权威分工，由 `10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md`（`STOR-AUTH-BOUNDARY-001`）定义。该文档是此分工的 `Candidate` 权威；本契约只细化其在 Forget/Tombstone 投影与恢复上的义务，不得被解读为该分工本身的第二权威。 该文档 §5 将持久化机制委托给 `10-storage-consistency`；本契约仅在获批并单独作出获准的替代裁定后，才表述该机制。在此之前以既有文档为准，机制上的分歧必须向其 fail-closed；本契约既不构成第二份同级权威，也不在 `lifecycle.supersession.supersedes` 中记录任何内容——后者保持为空，因为没有任何文档被替代或撤回。本契约不替代 `02-domain-model/phase-1-sqlite-adapter-contract.md` 或 `04-memory-compiler/phase-1-event-store-contract.md`：`02` 的已批准裁定继续有效，`04` 在其被单独批准或修订前保持现有规范内容。

`STOR-AUTH-BOUNDARY-001` 由 PR #3429 引入，尚未存在于目标分支。因此本契约记录的是落地次序依赖，而非评审门槛：本文本可按原样评审并获批，但不得先于 PR #3429 合入，在该文档进入目标分支前不得晋升为 `Canonical`；若合入时该引用无法解析，本契约必须 fail-closed，而不得自行推定该分工。

持久化义务：

- 每条追加与重放路径在完成 Scope 授权后、返回回执或暴露载荷元数据前，必须校验权威 Forget/Tombstone 投影。
- 任何被覆盖的事件或幂等身份均必须以 `ForgottenTombstone` 拒绝，禁止复活或泄露事件、回执、Outbox、缓存、索引或载荷元数据。
- 本地围栏投影不具权威性；本地更大序号或自洽存储不得视为当前 D/I 权威的证明。
- 启动、恢复与重建流程在放开受影响读、写、发布、索引或投递前，必须将本地投影与权威 D、I 锚点核对对齐。
- 权威证据缺失、过期、冲突、回滚或不可验证时，必须保持受影响操作处于围栏阻断态并 fail-closed。
- Tombstone 保留期必须覆盖适用的重放与备份窗口；清理流程不得移除仍用于阻止复活的标记。
- 逻辑抑制、索引清理、备份清理与介质级不可恢复属于相互独立的结果，彼此不可互相推定。

## 2. 崩溃恢复与 `Unknown` 状态保持

恢复流程必须复用原始事件身份、幂等身份、请求摘要与操作身份：

| 崩溃切点 | 必需恢复行为 |
|---|---|
| 事务提交前 | 回滚全部变更；零回执、零 Outbox 意图、零水位推进 |
| 提交后、回执送达调用方前 | 按原始幂等身份解析并返回字节等价的原始回执；禁止二次追加 |
| 启动回填期间 | 幂等重跑或保持未就绪；禁止暴露部分回填结果 |
| Outbox 派发期间 | 保留持久化意图并按所属派发器幂等重试契约执行 |
| 水位回读期间 | 将缺失或不一致证据视为 `Unknown`/过期；阻断新鲜度敏感可见性 |
| Forget 投影或恢复期间 | 保持受影响目标受围栏阻断，直至独立验明 D/I 权威与投影覆盖 |

在持久化证据解析同一操作前，`Unknown` 必须保持为 `Unknown`。超时、进程退出、租约到期、缺失确认或缓存未命中均不得视为提交或中止。重试不得新造事件身份、幂等键或摘要。

## 3. Fail-Closed 错误与处置矩阵

既有 Owner 定义的错误码保持权威；下表仅定义持久化层处置：

| 故障条件 | 必需处置 | 禁止降级行为 |
|---|---|---|
| Scope 授权失败 | 在去重查询或回执重放前拒绝 | 暴露事件或幂等键是否存在 |
| 相同幂等键、不同摘要 | `IdempotencyConflict`；零变更 | 替换载荷或签发新回执 |
| 键或时间戳低于保留下限 | `IdempotencyWindowExpired`；禁止追加 | 换新时间戳或新 ID 重发 |
| 权威 Forget Tombstone 覆盖目标 | `ForgottenTombstone`；抑制并拒绝 | 重放、复活或泄露元数据 |
| 写入准入超过 5 秒预算 | `AppendFailed` / `STORAGE_BUSY_RETRYABLE`；回滚 | 部分提交或推进水位 |
| 提交结果无法回读 | 保持 `Unknown`；核对原操作 | 凭超时或退出推定提交/中止 |
| Outbox 回填源/目标不一致 | 保持存储未就绪；要求权威修复 | 跳过、重复创建或改写原事件 |
| 水位空洞或事件/回执/Outbox 不一致 | 阻断新鲜度敏感可见性 | 用合成值或最大值填补空洞 |
| D 或 I 权威不可用或不可验证 | 保持受影响操作受围栏阻断 | 轻信本地投影或备份局部序号 |
| 恢复工件、谱系或锚点不匹配 | 拒绝激活并保持非活跃态 | 部分激活或按本地最大值修复 |

## 4. 规范不变量（`STOR-I07`–`STOR-I10`）与向量

- `STOR-I07`：存储层永不签发 Domain D Fence/Cursor 或 Owner I 授权权威。
- `STOR-I08`：Forget Tombstone 阻断重放、复活与元数据泄露。
- `STOR-I09`：`Unknown` 在同一操作经持久化证据协调前保持未决。
- `STOR-I10`：易失性测试夹具与单进程本地测试不证明断电、介质、恢复、多主机或生产符合性。

| 向量 | 输入 / 故障 | 必需结果 |
|---|---|---|
| `STOR-NEG-05` | Forget Tombstone 覆盖追加或重放 | `ForgottenTombstone`；零复活与零元数据泄露 |
| `STOR-REC-06` | 提交后、回执传输前崩溃 | 解析原提交并返回原回执；禁止二次追加 |
| `STOR-NEG-10` | 启动/恢复时 D/I 锚点缺失、过期或不可验证 | 保持受影响目标围栏阻断并拒绝激活 |
| `STOR-NEG-11` | 超时后无法回读提交结果 | 保持 `Unknown`；核对原操作；禁止替换身份 |

## 5. 变更控制

对 Forget/Tombstone 优先级、崩溃恢复或 fail-closed 处置的任何规范性修改，均必须同步更新中英文镜像。
