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
        - "Issue #3772 (SEC20-05)：全局遗忘共享信封与权威 Owner 对齐契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3772（SEC20-05）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "全局遗忘共享信封、10 类目标族权威 Owner A-I 对齐与精确版本多方签收凭据契约"
    canonical_scope_id: "security-governance/global-forget-shared-envelope-owner-alignment-signoff"
    canonical_scope_keywords:
      - "global-forget-envelope"
      - "ten-family-owner-alignment"
      - "exact-version-signoff"
      - "fencing-token"
      - "sec20-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    en: "docs/en/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner A, C, D, E, F, G, H"
---

# 全局遗忘共享信封、10 类目标族权威 Owner A-I 对齐与精确版本多方签收凭据契约（SEC20-05）

> 镜像自 `09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md` — Source revision: `cb75217e6406f42e3c98ebf0d28c175f7c4d3e9a`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3772` / `SEC20-05`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner A, C, D, E, F, G, H。

## 1. 目标与非目标

本中文镜像对应规范源契约，收敛全局遗忘目标清单中的角色漂移矛盾（消除非权威孤立 `Storage` 行并纳入 `Owner C`），冻结强类型遗忘共享信封、Fencing Token 接管语义及精确版本 8 方签收凭据契约。

- **范围内**：判别水位命名空间信封、共享锁与 Fencing 契约、权威 `Owner A–I` 对齐矩阵、精确版本签收凭据及 `GATE-SEC20-05-01..06`。
- **范围外**：运行时擦除执行代码、CI 脚本修改或超出 `I-01..I-24` 的不变量。

## 2. `CanonicalForgetSharedEnvelopeV1`（强类型遗忘共享信封与 Fencing 接管契约）

- **互斥判别水位命名空间**：5 类水位命名空间必须固化为判别枚举 `namespace_tag`（`WAL_LSN`、`EVENT_SEQ`、`INDEX_EPOCH`、`CACHE_GEN`、`AUDIT_CURSOR`），严禁跨命名空间比较裸 `uint64`（违规返回 `ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`）。
- **共享锁键与单调 Fencing**：并发执行者共享锁键 `(TenantId, PartitionId, ForgetTargetScopeDigest)` 并受单调 `fencing_token` 保护，持旧令牌写入完成态必须拒止（`ERR_FORGET_STALE_FENCING_TOKEN`）。
- **未标定租约**：执行者租约时长 `forget_lease_ttl_sec [TO_VALIDATE]` 须在上线前实测标定。

## 3. `TenFamilyOwnerAlignmentMatrixV1`（10 类目标族权威 Owner A–I 对齐矩阵）

| 目标族 | 权威范围 | 责任 Owner |
| :--- | :--- | :--- |
| `FGT_FAM_01..02` | 主持久化存储、WAL、快照与备份池（合并原孤立 `Storage` 行） | `Owner G` |
| `FGT_FAM_03..04` | 记忆大脑权威记录、冲突集与巩固队列 | `Owner D` |
| `FGT_FAM_05..06` | 运行时索引、向量/图投影与派生嵌入 | `Owner E` / `Owner F` |
| `FGT_FAM_07..08` | 代理集成暂存区、适配器缓存与工具上下文镜像 | `Owner C` |
| `FGT_FAM_09` | 跨运行时摄取/事件重放队列与死信流 | `Owner D` / `Owner G` |
| `FGT_FAM_10A` | BMCP 协议线级记录与传输会话缓冲 | `Owner H` |
| `FGT_FAM_10B` | 安全审计存证、凭证缓存与撤销墓碑 | `Owner I` |

## 4. `ExactVersionCrossOwnerSignoffReceiptV1`（精确版本多方签收凭据契约）

参照 in-toto Statement / DSSE Envelope 模型，每份签收凭据必须绑定精确 40 位 `spec_git_sha` 与 `doc_blob_sha256`，覆盖全部 8 个必需签收方（`Owner A, C, D, E, F, G, H, I`）；任一方缺失或版本偏移自动失效（`ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`）。

## 5. 不变量与可证伪门禁（`GATE-SEC20-05-01..06`）

严格锚定 `I-13`、`I-16`、`I-20`、`I-22`（`[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-05-01` | 跨命名空间裸 `uint64` 水位比较 | `100%` 返回 `ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`。 |
| `GATE-SEC20-05-02` | 旧 `fencing_token` 覆盖共享锁键完成态 | `100%` 返回 `ERR_FORGET_STALE_FENCING_TOKEN`。 |
| `GATE-SEC20-05-03` | `FGT_FAM_01..10`（含 `10A`/`10B`）映射校验 | `100%` 对齐权威 `Owner C–I`，`0` 孤立 `Storage` 行残留。 |
| `GATE-SEC20-05-04` | 签收凭据缺方或 `spec_git_sha`/`doc_blob_sha256` 偏移 | `100%` 返回 `ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`。 |
| `GATE-SEC20-05-05` | Stage 2 上游清单内部表格矛盾收敛 | `global-forget-target-inventory-and-completion-evidence.md` 单源一致。 |
| `GATE-SEC20-05-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像矩阵与错误码 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像。
- **Stage 2（后续收口）**：修正并回链 `global-forget-target-inventory-and-completion-evidence.md`（收敛 `DG-OPEN-04` / `DG-OPEN-05`）。
