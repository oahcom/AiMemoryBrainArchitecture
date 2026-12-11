---
document_metadata:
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
        - "Issue #3603 (SR23-04)：预检召回风险分级与异步预激活陈旧度围栏契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3603（SR23-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "预检召回风险分级（L0-L3）、异步预激活围栏与权限纪元陈旧度边界，以及 L1/L2/L3 严格 Fail-Closed 处置（闭环 DF-06）"
    canonical_scope_id: "memory-runtime/preflight-recall-risk-staleness"
    canonical_scope_keywords:
      - "preflight-recall"
      - "risk-taxonomy"
      - "preactivation-staleness"
      - "df-06"
      - "sr23-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
    en: "docs/en/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md"
    zh-CN: null
  steward: "Owner F（主责：记忆运行时）、Owner A、Owner C、Owner D、Owner G、Owner H、Owner I"
---

# 预检召回风险分级与异步预激活陈旧度围栏契约（`SR23-04` / `DF-06`）

- 源规范：[根级完整规范文档](../../../05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md)
- 源文件版本：172c79ed74a6697505950397c1acfb24e8871176
- 英文对应：[Preflight Recall Risk Taxonomy and Async Preactivation Staleness Contract](../../en/05-memory-runtime/preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3603` / `SR23-04`、同步闭环 `01-system-architecture/data-flows.md` 中 `DF-06` 的 Stage-1 Pure-Arch 规范契约；`CanonicalCommitCursor` 严格绑定 `03-memory-brain/commit-cursor-semantics.md`；绑定 `I-06`、`I-13`、`I-20`、`I-22`、`I-23`、`I-24`，严禁在 `I-24` 之外新增不变量）。

## 1. `PreflightRecallRiskTaxonomyV1`（`I-06`）

- **四级风险分层**：`RISK_L0_READONLY_LOW`、`RISK_L1_MUTATION_REVERSIBLE`、`RISK_L2_CONFLICT_OR_SENSITIVE`、`RISK_L3_IRREVERSIBLE_EXTERNAL`。
- **能力下限与禁止降级规则**：动作的实际能力、敏感性与外部副作用决定其最低风险等级（不可逆/外部副作用 -> `L3`；敏感或冲突 -> `L2`；可逆写操作 -> `L1`；低敏感只读 -> `L0`）；声明风险元数据 MAY 等于或高于该下限，MUST NOT 低于能力下限降级，任何降级尝试 MUST 向上钳制或 Fail-Closed 拒绝（`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`）。
- **未声明动作默认分级与禁跳过规则**：未声明动作 MUST 默认归入 `RISK_L2_CONFLICT_OR_SENSITIVE`（具备写能力动作 MUST 升级至 `RISK_L3_IRREVERSIBLE_EXTERNAL`）；任何试图跳过未声明或 `L2`/`L3` 动作同步预检的行为 MUST Fail-Closed 拒绝（`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`）。
- **`L2`/`L3` 显式召回与 `I-06` 严格隔离**：`L2`/`L3` 强制 `require_explicit_recall: true` 与 `require_commit_cursor_proof: true`。待决预检 MUST 与已确认外部执行严格隔离，且预检放行判定或 `audit_receipt` MUST NOT 断言或暗示外部动作已执行成功（`I-06`）。

## 2. `AsyncPreactivationStalenessAndFenceContractV1`（`I-13`、`I-20`、`I-22`）

- **复合围栏元组与陈旧度上限**：每个异步预激活包 MUST 绑定 `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)` 及 `snapshot_ts`——其中 `commit_cursor` MUST 携带 `03-memory-brain/commit-cursor-semantics.md` 定义的完整 `CanonicalCommitCursor` 五元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`——并设定 `[TO_VALIDATE]` 上限 `l0_max_staleness_ms: 15000` 与 `l1_max_staleness_ms: 3000`（基于 `snapshot_ts` 经过时长）及 `invalidation_propagation_slo_ms <= 50`。
- **围栏与权限纪元即时覆盖 TTL**：`L2`/`L3` 严禁复用异步预激活包。`forget_fence_gen` 推进（`I-20`，返回 `ERR_PREFLIGHT_FENCE_STALE`）或 `permission_epoch` 推进（`I-13`，返回 `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`）无条件立即覆盖剩余 TTL，并触发 `stale_set_rejection: true` 丢弃在途陈旧预取结果。
- **原子线性化点、分区作用域 `CanonicalCommitCursor` 比较域与全四元组租约复验**：`commit_cursor` 为 `CanonicalCommitCursor` 五元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`，与基于 `snapshot_ts` 的时间陈旧度明确区分量纲。依据 `03-memory-brain/commit-cursor-semantics.md` §1 与 §10，`sequence` 单调性严格限定在同一 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区域内：来自不同权威、纪元或分区的游标不可比较且 MUST NOT 被比较或强转为标量，任何跨分区比较 MUST Fail-Closed 拒绝并返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`（跨分区预检切面 MUST 携带不可变 `snapshot_id`、完整参与分区/游标集合及可验证公共切面证明）。同分区内 `sequence` 倒退返回 `ERR_PREFLIGHT_CURSOR_REGRESSION` 并 Fail-Closed 阻断；超出阈值时 MUST NOT 消费；消费前复验与消费授权 MUST 在单一原子线性化点（或等价版本化读保护协议）上完成对完整四元组 `(forget_fence_gen, permission_epoch, commit_cursor, lease_token)`（含 `commit_cursor` 全部 5 项身份字段）的校验，消除 TOCTOU 竞态（在途陈旧预取结果 MUST 丢弃），并 MUST 拒绝过期、已吊销或被重签发替代的 `lease_token`（重签发 MUST 失效旧租约并绑定最新元组）。

## 3. `PreflightTimeoutAndFailClosedDispositionV1` 与错误码

- **同步预算与 `L1`/`L2`/`L3` 零副作用 Fail-Closed 保证**：`[TO_VALIDATE]` 同步预算 `L1=150ms`、`L2=300ms`、`L3=500ms`。`L1` 遇超时、后端断连或校验失败 MUST NOT 隐式 Fail-Open（MUST Fail-Closed 阻断写入，仅允许调用方在恢复后显式重试）。`L2`/`L3` 发生超时、后端断连/不可用、同分区游标倒退、跨分区游标不可比（`CROSS_PARTITION_CURSOR_NOT_COMPARABLE`）、围栏/权限纪元不匹配或未决冲突时，MUST 执行 `HARD_FAIL_CLOSED_BLOCK`，确保零放行、零外部副作用，并 MUST 输出不可变 `audit_receipt`（MUST NOT 代表外部执行成功）（`{decision, risk_class, verified_commit_cursor, forget_fence_gen, permission_epoch}`，保留完整 `CanonicalCommitCursor` 五元组或跨分区快照句柄）。
- **7 项显式错误码**：`ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED`、`ERR_PREFLIGHT_BACKEND_UNAVAILABLE`、`ERR_PREFLIGHT_FENCE_STALE`、`ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`、`ERR_PREFLIGHT_UNDECLARED_RISK_CLASS`、`ERR_PREFLIGHT_CONFLICT_UNRESOLVED`、`ERR_PREFLIGHT_CURSOR_REGRESSION`（同分区 `sequence` 倒退；跨分区/权威/纪元比较 MUST Fail-Closed 返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`）。

## 4. 可证伪验收门禁（`GATE-SR23-04-01`..`06`）

- `GATE-SR23-04-01`：未声明动作分类测试验证自动升级至 `RISK_L2`/`RISK_L3`、能力下限禁降级、强制显式召回与游标证明，并拒绝跳过同步预检。
- `GATE-SR23-04-02`：对 `L2`/`L3`（及 `L1` 写动作）注入存储超时或后端断连，验证确定性返回 `ERR_PREFLIGHT_TIMEOUT_FAIL_CLOSED` 或 `ERR_PREFLIGHT_BACKEND_UNAVAILABLE`、`HARD_FAIL_CLOSED_BLOCK`（`L1` 零 Fail-Open）、零放行、零外部副作用并输出不可变 `audit_receipt`。
- `GATE-SR23-04-03`：在异步预激活 TTL 未到期前推进 `forget_fence_gen`，验证即时失效（`<= 50ms [TO_VALIDATE]`）、原子四元组复验拒绝并 `stale_set_rejection: true` 丢弃在途陈旧预取结果，返回 `ERR_PREFLIGHT_FENCE_STALE`（`I-20`）。
- `GATE-SR23-04-04`：在异步预激活 TTL 未到期前推进 `permission_epoch`，验证在原子消费护栏处即时覆盖 TTL 并确定性返回 `ERR_PREFLIGHT_PERMISSION_EPOCH_MISMATCH`（`I-13`）。
- `GATE-SR23-04-05`：验证完整五元组 `CanonicalCommitCursor` 比较域校验（跨分区比较拒绝返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`、同分区倒退返回 `ERR_PREFLIGHT_CURSOR_REGRESSION`），并验证 `audit_receipt` 绝不会将预检放行标记为外部动作执行成功（`I-06`）。
- `GATE-SR23-04-06`：验证 `docs/en/` 与 `docs/zh-CN/` 双语语义对齐（`I-23`/`I-24`）、精确的 `Source revision` blob 指针以及全部未实测数值阈值标注 `[TO_VALIDATE]`（`I-22`）。
