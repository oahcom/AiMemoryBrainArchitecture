---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3770 (SEC20-03)：Scope DAG 祖先 Deny 天花板与 D/I 联合 TTL 批准契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3770（SEC20-03）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Scope DAG 祖先 Deny 穷举天花板、发射前零侧信道过滤与 D/I 联合 TTL 批准契约"
    canonical_scope_id: "security-governance/scope-dag-ancestor-deny-ceiling-ttl-ratification"
    canonical_scope_keywords:
      - "scope-dag-ancestor-deny"
      - "pre-emission-filter"
      - "tombstone-backup-ttl"
      - "joint-d-i-ratification"
      - "sec20-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    en: "docs/en/09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner B, D, F"
---

# Scope DAG 祖先 Deny 穷举天花板、发射前零侧信道过滤与 D/I 联合 TTL 批准契约（SEC20-03）

> 镜像自 `09-security-governance/scope-dag-ancestor-deny-ceiling-and-ttl-ratification-contract.md` — Source revision: `4c92eac3ed73a3bbdfa7c1405cb69cda2eec537a`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3770` / `SEC20-03`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner B, D, F。

## 1. 目标与非目标

本中文镜像对应规范源契约，冻结多父节点 Scope DAG 祖先 `Deny` 穷举求值算法语义、图展开前零存在性侧信道过滤边界及 Tombstone 与 Backup TTL 防复活安全不等式的 D/I 联合批准契约。

- **范围内**：DAG 求值语义、环检测与深度上限、发射前零泄漏约束、D/I 联合 TTL 批准票据及 `GATE-SEC20-03-01..06`。
- **范围外**：运行时图/存储代码、CI 脚本修改或超出 `I-01..I-24` 的不变量。

## 2. `ScopeDagAncestorDenyEvaluatorContractV1`（DAG 祖先 Deny 穷举求值契约）

- **穷举祖先闭包**：强制 `EXHAUSTIVE_ANCESTOR_CLOSURE` 与 `short_circuit_on_allow: false`。在菱形或多父 DAG（`DAG-TT-07`）中，单条祖先路径返回 `Allow` 严禁短路；任意祖先命中 `Deny` 即全局裁决 `Deny`（forbid-overrides 语义）。
- **环检测与有界遍历**：强制三色标记环检测与上限 `max_dag_depth [TO_VALIDATE]`、`max_ancestor_nodes [TO_VALIDATE]`；命中环路或越界必须 fail-closed 返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。

## 3. `PreEmissionGraphAuthFilterContractV1`（图展开前置鉴权与零侧信道过滤契约）

- **过滤位置**：强制 `PRE_EXPANSION_AND_PRE_RANKING`，在图邻接展开、打分排序与上下文组装之前剔除未授权节点。
- **零存在性侧信道**：严禁向调用方暴露 `filtered_count`、被拒节点 ID 或区分 `NOT_FOUND` 与 `PERMISSION_DENIED` 的差异错误码。

## 4. `JointDITtlRatificationAndRestoreBoundaryV1`（D/I 联合 TTL 批准与恢复边界契约）

- **防复活安全不等式**：
  `tombstone_retention_ttl_sec >= max_backup_retention_ttl_sec + clock_skew_margin_sec + gc_batch_margin_sec`
  （`clock_skew_margin_sec [TO_VALIDATE]` 与 `gc_batch_margin_sec [TO_VALIDATE]` 须待标定）。
- **强制双签批准票据**：生效 TTL 配置必须携带绑定版本的 `Owner D` 与 `Owner I` 联合签署票据。
- **恢复与快照导入门控**：破坏不等式返回 `ERR_TTL_INEQUALITY_VIOLATION`；缺少任一方联合签字返回 `ERR_TTL_RATIFICATION_PENDING`。

## 5. 不变量与可证伪门禁（`GATE-SEC20-03-01..06`）

严格锚定 `I-13`、`I-20`、`I-22`（`[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-03-01` | 菱形 DAG 一侧 `Allow`、另一侧祖先 `Deny`（`DAG-TT-07`） | `100%` 全局裁决 `Deny`（`short_circuit_on_allow: false`）。 |
| `GATE-SEC20-03-02` | 环路或超深/超节点上限注入 | `100%` 终止并返回 `ERR_DAG_CYCLE_OR_DEPTH_EXCEEDED`。 |
| `GATE-SEC20-03-03` | 图展开前置过滤与零 `filtered_count` 泄漏 | 未授权节点 `0` 展开/排序，调用方 `0` 存在性泄漏。 |
| `GATE-SEC20-03-04` | 违反防复活 TTL 不等式时触发恢复/导入 | `100%` 阻断并返回 `ERR_TTL_INEQUALITY_VIOLATION`。 |
| `GATE-SEC20-03-05` | 缺少 `Owner D` 或 `Owner I` 任一方签字的 TTL 配置 | `100%` 阻断并返回 `ERR_TTL_RATIFICATION_PENDING`。 |
| `GATE-SEC20-03-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像字段、错误码与 `[TO_VALIDATE]` 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像。
- **Stage 2（后续收口）**：回链 `scope-and-revocation-policy.md`（§2.1/§2.2）与 `forget-anti-rollback-recovery-addendum.md` 联合批准表。
