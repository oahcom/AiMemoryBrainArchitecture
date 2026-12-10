---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner B/D/F（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-467/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #3770 的中文镜像（锁定 Root blob SHA 7390250bb2f4c606456c451591c2fd115994d422）；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract"
    canonical_scope_keywords:
      - "sec20-03"
      - "scope-dag"
      - "ancestor-deny"
      - "ttl-ratification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    en: "docs/en/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
---

# Scope DAG 祖先 Deny 穷举天花板、发射前过滤与 D/I 联合 TTL 批准契约

- 源规范：[规范性原文](../../../09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md)
- 源版本: 7390250bb2f4c606456c451591c2fd115994d422
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner B/D/F（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3770`（`SEC20-03`）；关联不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/forget-anti-rollback-recovery-addendum.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-11 @ 88ec0983d`（源自 `origin/release/2026-12-10 @ acf223d17`，含提交 `3f63f546a` / `#3463`；关联不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`）上收口 Issue `#3770`（`SEC20-03`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`，严禁引入 `I-25`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件（针对 `scope-and-revocation-policy.md` 与 `forget-anti-rollback-recovery-addendum.md` 的 Stage 2 回链推迟至并发在途 PR 落盘后执行）。

- **严格非重叠边界**：不重复 SEC12-02（全局遗忘衍生目标清单与 `GlobalCompletionEnvelope_v2`），专攻 Scope DAG 祖先 Deny 穷举求值、无存在性侧信道的图展开前过滤，以及墓碑与备份 TTL 防复活不等式的 D/I 联合批准契约。

### 1.1 精确基线缺口锚点

- `09-security-governance/scope-and-revocation-policy.md`（L90–96）：确立了 §2.1 发射前过滤（pre-emission filter）与 §2.2 `DAG-TT-07` 祖先 `Deny` 天花板（单路径与多父节点菱形 DAG 统一返回 `SCOPE_DENIED`），但缺少完整求值算法语义、环检测/深度上限错误码以及防存在性侧信道约束。
- `09-security-governance/forget-anti-rollback-recovery-addendum.md`（L158–175）：关于 `tombstone_retention_ttl > max_backup_retention_ttl` 的跨组件防回滚安全不等式仍处于 `Pending Joint D/I Ratification`，缺乏正式双签批准票据结构与恢复期违规拦截语义。

## 2. 防范的生产故障模式

1. **FM-01（菱形 DAG 在 `Allow` 路径提前短路）**：求值器一旦发现某条父路径 `Allow` 即返回放行，绕过另一条祖先路径上的显式 `Deny`（违背 `DAG-TT-07`/`I-13`）。
2. **FM-02（环路或无界 DAG 遍历引发拒绝服务）**：作用域继承环路导致无限递归或无界栈/CPU 耗尽，未做 Fail-Closed 终止。
3. **FM-03（排序后过滤或 `filtered_count` 存在性侧信道）**：未授权节点参与打分排序，或通过 `filtered_count`/差异错误码泄露目标存在性（违背 `I-13`）。
4. **FM-04（备份恢复复活已过期墓碑）**：在缺少 D/I 联合 TTL 批准的情况下恢复超期备份，导致已遗忘数据复活（违背 `I-20`）。

## 3. 字段级规范契约

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

必须 (MUST) 强制 `EXHAUSTIVE_ANCESTOR_CLOSURE` 与 `short_circuit_on_allow: false`：在菱形或多父 DAG 中，即使某一条祖先路径返回 `Allow`，仍必须 (MUST) 遍历所有祖先闭包，任意祖先命中 `Deny` 即必须 (MUST) 全局裁决 `Deny`（对齐 AWS SCP / Cedar forbid-overrides）。

必须 (MUST) 强制三色标记环检测（`WHITE`/`GRAY`/`BLACK`）与有界遍历：`max_dag_depth [TO_VALIDATE]`、`max_ancestor_nodes [TO_VALIDATE]`（`I-22`）；命中环或越界即必须 (MUST) Fail-Closed 返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `evaluation_mode` | `EXHAUSTIVE_ANCESTOR_CLOSURE` | 固定值；求值器必须 (MUST) 遍历 `target_scope_id` 的完整祖先闭包。 |
| `short_circuit_on_allow` | `false` | 固定值；求值器严禁 (MUST NOT) 在命中单条 `Allow` 路径后提前终止。 |
| `cycle_detection` | `THREE_COLOR_DFS`（`WHITE`/`GRAY`/`BLACK`） | 命中 `GRAY` 祖先边时必须 (MUST) 立即中止并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `max_dag_depth` | `u32 [TO_VALIDATE]` | 深度严格超过上限时必须 (MUST) Fail-Closed 返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `max_ancestor_nodes` | `u32 [TO_VALIDATE]` | 已访问祖先节点数严格超过上限时必须 (MUST) Fail-Closed 返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `internal_reason_code` | `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` / `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | 仅限内部审计原因码；直连点操作将祖先拒绝映射为 `SCOPE_DENIED`（`DAG-TT-07`），图发射前过滤按 §3.2 静默剔除。 |

### 3.2 `PreEmissionGraphAuthFilterContractV1`

必须 (MUST) 强制 `PRE_EXPANSION_AND_PRE_RANKING`：作用域过滤必须 (MUST) 在图邻接展开、打分排序与上下文组装之前执行，并对边、端点对象、展开的证据/溯源引用及衍生聚合逐一独立鉴权。

严禁 (MUST NOT) 向调用方暴露 `filtered_count`、被拒节点 ID 或区分「不存在 vs 无权访问」的差异错误码，阻断存在性推断侧信道（`I-13`）。内部诊断计数仅可以 (MAY) 记录在调用方不可见的特权审计遥测通道中。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `filter_stage` | `PRE_EXPANSION_AND_PRE_RANKING` | 固定值；未授权节点与边必须 (MUST) 在展开、打分或上下文组装前剔除。 |
| `expose_filtered_count` | `false` | 固定值；调用方响应与调用方可见日志严禁 (MUST NOT) 包含 `filtered_count`。 |
| `expose_denied_ids` | `false` | 固定值；调用方响应严禁 (MUST NOT) 包含被拒节点/边 ID 或祖先拒绝诊断细节。 |
| `caller_error_uniformity` | `OPAQUE_NOT_FOUND_OR_EMPTY` | 固定值；不存在目标与未授权目标必须 (MUST) 产生不可区分的调用方响应。 |

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

必须 (MUST) 固化防复活安全不等式：`tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`，其中 `clock_skew_margin_sec > 0 [TO_VALIDATE]` 且 `gc_batch_margin_sec > 0 [TO_VALIDATE]`（`I-22`），从而保证严格满足 `tombstone_retention_ttl_sec > max_backup_retention_ttl_sec`（`forget-anti-rollback-recovery-addendum.md` L162）。

必须 (MUST) 要求双签票据（`Owner D` 与 `Owner I` 联合签署且绑定生效 `effective_version` 与 `policy_digest_sha256`）；恢复或快照导入前，若出现非正/无界值或不等式破坏必须 (MUST) 返回 `ERR_TTL_INEQUALITY_VIOLATION`，若缺少联合批准票据、仅单方签字或版本不匹配必须 (MUST) 返回 `ERR_TTL_RATIFICATION_PENDING`（`I-20`）。

| 字段 | 类型 / 取值 | 规范要求 |
| --- | --- | --- |
| `ratification_id` | `string`（不可变 UUID/ID） | D/I 联合批准票据的唯一标识。 |
| `effective_version` | `string` | 双方签字绑定的生效策略版本；版本不匹配时必须 (MUST) 返回 `ERR_TTL_RATIFICATION_PENDING`。 |
| `tombstone_retention_ttl_sec` | `u64`（`> 0`） | 有限正整数墓碑保留期；零/缺失/无界值必须 (MUST) 返回 `ERR_TTL_INEQUALITY_VIOLATION`。 |
| `max_backup_retention_ttl_sec` | `u64`（`> 0`） | 有限正整数备份保留上限；零/缺失/无界值必须 (MUST) 返回 `ERR_TTL_INEQUALITY_VIOLATION`。 |
| `clock_skew_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | 正整数时钟偏移安全余量（`I-22`）。 |
| `gc_batch_margin_sec` | `u64 (> 0) [TO_VALIDATE]` | 正整数墓碑 GC/压缩批次余量（`I-22`）。 |
| `owner_d_signature` | `string`（非空） | 强制 `Owner D` 联署签名；缺失必须 (MUST) 返回 `ERR_TTL_RATIFICATION_PENDING`。 |
| `owner_i_signature` | `string`（非空） | 强制 `Owner I` 联署签名；缺失必须 (MUST) 返回 `ERR_TTL_RATIFICATION_PENDING`。 |
| `policy_digest_sha256` | `hex64` | `Owner D` 与 `Owner I` 共同签署的规范化 TTL 策略载荷摘要。 |

## 4. Fail-Closed 错误码与可证伪验收门禁

| 错误码 | 边界 | 触发条件 |
| --- | --- | --- |
| `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED` | 求值器 / 直连与图检索 | 检测到环路（`GRAY` 边）或超出 `max_dag_depth` / `max_ancestor_nodes`。 |
| `ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES` | 内部求值审计 | Scope DAG 任意祖先路径命中显式 `Deny`；直连映射为 `SCOPE_DENIED`（`DAG-TT-07`），图检索按 §3.2 静默剔除。 |
| `ERR_TTL_INEQUALITY_VIOLATION` | 恢复 / 快照导入 | 非正/无界 TTL 或 `tombstone_retention_ttl_sec < max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`。 |
| `ERR_TTL_RATIFICATION_PENDING` | 恢复 / 快照导入 | 缺失、单方、无效或版本不匹配的 `Owner D` / `Owner I` 联合批准票据。 |

1. **`GATE-SEC20-03-01`**：菱形 DAG 中一侧父路径 `Allow`、另一侧祖先 `Deny` 时，求值器 100% 裁决 `Deny`（验证 `short_circuit_on_allow: false` 与 `DAG-TT-07`）。
2. **`GATE-SEC20-03-02`**：注入环路或超深/超节点数 DAG 时 100% Fail-Closed 终止并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。
3. **`GATE-SEC20-03-03`**：验证未授权节点在图展开与排序前被剔除，且调用方响应与调用方可见日志零 `filtered_count`、零被拒 ID 与零差异错误码泄露。
4. **`GATE-SEC20-03-04`**：验证当 `tombstone_retention_ttl_sec` 违反防复活不等式（含等于 `<= max_backup_retention_ttl_sec` 或非正边界）时恢复入口 100% 返回 `ERR_TTL_INEQUALITY_VIOLATION`。
5. **`GATE-SEC20-03-05`**：验证缺少 `Owner D` 或 `Owner I` 任一方签字（或绑定过期 `effective_version`）的 TTL 配置被阻断并返回 `ERR_TTL_RATIFICATION_PENDING`。
6. **`GATE-SEC20-03-06`**：验证 Root、EN 与 ZH-CN 规范、RFC 2119 词元、错误码与 `[TO_VALIDATE]` 标注 100% 对等（`I-23`/`I-24`）。

## 5. 外部权威参考

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
