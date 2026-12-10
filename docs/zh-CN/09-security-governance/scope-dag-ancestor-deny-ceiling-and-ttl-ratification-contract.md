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
      last_verification_note: "面向 Issue #3770 的中文镜像（锁定 Root blob SHA 4712eac345126ca7f9cab36bbacd95319800c070）；待 Owner 裁决与运行时核验。"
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
- 源版本: 4712eac345126ca7f9cab36bbacd95319800c070
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner B/D/F（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3770`（`SEC20-03`）；关联不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/forget-anti-rollback-recovery-addendum.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3770`（`SEC20-03`，关联不变量 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 SEC12-02（全局遗忘衍生目标清单与 GlobalCompletionEnvelope_v2），专攻 Scope DAG 祖先 Deny 穷举求值、无存在性侧信道的图展开前过滤，以及墓碑与备份 TTL 防复活不等式的 D/I 联合批准契约。

### 1.1 精确基线缺口锚点

- `09-security-governance/scope-and-revocation-policy.md`（L91–103）：确立了 §2.1 发射前过滤（pre-emission filter）与 §2.2 `DAG-TT-07` 祖先 `Deny` 天花板（含单路径与多父节点菱形 DAG），但缺少完整求值算法语义、环检测/深度上限错误码以及防存在性侧信道约束。
- `09-security-governance/forget-anti-rollback-recovery-addendum.md`（L155–177）：关于 `tombstone_retention_ttl > max_backup_retention_ttl` 的跨组件防回滚安全不等式仍处于 `Pending Joint D/I Ratification`，缺乏正式批准票据结构与恢复期违规拦截语义。

## 2. 防范的生产故障模式

1. **FM-01（菱形 DAG 在 `Allow` 路径提前短路）**：求值器一旦发现某条父路径 `Allow` 即返回放行，绕过另一条祖先路径上的显式 `Deny`（违背 `DAG-TT-07`/`I-13`）。
2. **FM-02（环路或无界 DAG 遍历引发拒绝服务）**：作用域继承环路导致无限递归或无界栈/CPU 耗尽，未做 Fail-Closed 终止。
3. **FM-03（排序后过滤或 `filtered_count` 存在性侧信道）**：未授权节点参与打分排序，或通过 `filtered_count`/差异错误码泄露目标存在性（违背 `I-13`）。
4. **FM-04（备份恢复复活已过期墓碑）**：在缺少 D/I 联合 TTL 批准的情况下恢复超期备份，导致已遗忘数据复活（违背 `I-20`）。

## 3. 字段级规范契约

### 3.1 `ScopeDagAncestorDenyEvaluatorContractV1`

必须 (MUST) 强制 `EXHAUSTIVE_ANCESTOR_CLOSURE` 与 `short_circuit_on_allow: false`：在菱形或多父 DAG 中，即使某一条祖先路径返回 `Allow`，仍必须 (MUST) 遍历所有祖先闭包，任意祖先命中 `Deny` 即必须 (MUST) 全局裁决 `Deny`（对齐 AWS SCP / Cedar forbid-overrides）。

必须 (MUST) 强制三色标记环检测与有界遍历：`max_dag_depth [TO_VALIDATE]`、`max_ancestor_nodes [TO_VALIDATE]`（`I-22`）；命中环或越界即必须 (MUST) Fail-Closed 返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。

### 3.2 `PreEmissionGraphAuthFilterContractV1`

必须 (MUST) 强制 `PRE_EXPANSION_AND_PRE_RANKING`：作用域过滤必须 (MUST) 在图邻接展开、打分排序与上下文组装之前执行。

严禁 (MUST NOT) 向调用方暴露 `filtered_count`、被拒节点 ID 或区分「不存在 vs 无权访问」的差异错误码，阻断存在性推断侧信道（`I-13`）。

### 3.3 `JointDITtlRatificationAndRestoreBoundaryV1`

必须 (MUST) 固化防复活安全不等式：`tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`（各 margin 默认值标 `[TO_VALIDATE]`，`I-22`）。

必须 (MUST) 要求双签票据（`Owner D` 与 `Owner I` 联合签署且绑定生效版本）；恢复或快照导入前若不等式破坏必须 (MUST) 返回 `ERR_TTL_INEQUALITY_VIOLATION`，若缺少联合批准票据必须 (MUST) 返回 `ERR_TTL_RATIFICATION_PENDING`（`I-20`）。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`、`ERR_TTL_INEQUALITY_VIOLATION`、`ERR_TTL_RATIFICATION_PENDING`、`ERR_SEC20_03_ANCESTOR_DENY_OVERRIDES`

1. **`GATE-SEC20-03-01`**：菱形 DAG 中一侧父路径 Allow、另一侧祖先 Deny 时，求值器 100% 裁决 Deny（验证 short_circuit_on_allow: false 与 DAG-TT-07）。
2. **`GATE-SEC20-03-02`**：注入环路或超深 DAG 时 100% 终止并返回 ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED。
3. **`GATE-SEC20-03-03`**：验证未授权节点在图展开与排序前被剔除，且响应与日志侧面向调用方零 filtered_count 泄露。
4. **`GATE-SEC20-03-04`**：验证当 tombstone_retention_ttl_sec 违反防复活不等式时恢复入口 100% 返回 ERR_TTL_INEQUALITY_VIOLATION。
5. **`GATE-SEC20-03-05`**：验证缺少 Owner D 或 Owner I 任一方签字的 TTL 配置被阻断并返回 ERR_TTL_RATIFICATION_PENDING。
6. **`GATE-SEC20-03-06`**：验证中英双语规范、错误码与 [TO_VALIDATE] 标注 100% 对等（I-23/I-24）。

## 5. 外部权威参考

- [AWS Organizations: SCP Evaluation](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html)
- [AWS IAM: Policy Evaluation Logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cedar Policy Syntax & Forbid-Overrides Semantics](https://docs.cedarpolicy.com/policies/syntax-policy.html)
- [Cedar (arXiv:2403.04651v2)](https://arxiv.org/html/2403.04651v2)
- [OASIS XACML 3.0 Core Specification](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html)
- [NIST SP 800-162: ABAC Guide](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-162.pdf)
- [Apache Cassandra: Tombstones & Compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html)
