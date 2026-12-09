---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "09-security-governance/audit-and-exception-governance.md"
    en: "docs/en/09-security-governance/audit-and-exception-governance.md"
    zh-CN: null
---

# 审计与例外治理规范（Audit and Exception Governance）

- **范围与非声明**：针对 `#3146` 的候选架构规范（`PROPOSED` / `Draft`；父伞议题 `#1872`，交叉引用 `#2915`、`#3101`、`#3064`；由 `security-and-identity-overview.md` §8、`global-forget-target-inventory-and-completion-evidence.md` §11 与 `forget-retention-backup-and-erasure-policy.md` 引用）。规范防篡改审计证据、密钥生命周期与 `PolicyException` 风险接受；**不**声称已获 Owner 批准、规范化定稿或已在 `crates/**` 中实现强制执行。

## 1. 防篡改审计台账契约

所有安全关键决策——授权允许/拒绝、长期记忆特权写入（`TM-01`）、`PermissionEpoch` 演进（`DG-OPEN-01`）、静默恢复拒绝（`DG-OPEN-02`）、Forget 完成判定、密钥轮换/吊销及 `PolicyException` 生命周期事件——必须产出仅追加的结构化审计记录：

| 字段 | 规范要求 |
|---|---|
| `event_id`、`recorded_at_utc` | 单调/唯一标识符与 UTC 时间戳 |
| `actor_ref`、`scope_ref` | 强类型 `ActorRef` / `ScopeRef`（禁止未校验原始字符串） |
| `permission_epoch` / `fence_generation` | 互不相交的强类型命名空间；严禁跨域比较或混用 |
| `decision`、`reason_code` | 显式裁决（`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`）与机器可读原因码 |
| `canonical_digest` | 基于 **RFC 8785 JCS（UTF-16 码元排序）** 载荷计算的 SHA-256 摘要 |
| `signer_key_id`、`signer_key_version` | 绑定至 Phase 1 `TrustedKey` 注册表中的 `ACTIVE` 密钥（见 `threat-model-and-adversarial-test-plan.md` §3） |
| `pii_redaction_invariant` | 严禁记录原始已遗忘记忆明文、凭据或未脱敏用户机密 |

## 2. `PolicyException` 契约、审批矩阵与 Fail-Closed 生命周期

完整保留 `global-forget-target-inventory-and-completion-evidence.md` §11 作为最低规范契约，并扩展审计台账密码学绑定。任一字段缺失或格式非法均触发 fail-closed 失效并强制回退至 `Reopened`：

| # | 必填字段 | 规范要求 |
|---|---|---|
| 1 | `exception_id` | 唯一不可变标识符 |
| 2 | `target_binding` | 精确操作/Forget ID、`TargetId`、`ScopeRef` 及显式残留数据类别（禁止通配符） |
| 3 | `unmet_requirement_and_impossibility` | 未满足的具体动作/证据及技术上无法完成的原因 |
| 4 | `rationale_and_risk_assessment` | 机器可读原因码、法律/法定保留依据及书面风险评估 |
| 5 | `approving_authority_and_independent_reviewer` | 具名的类别审批组合（见下）及独立复核人（`requester != independent_reviewer`；Owner I 单独不得接受法律/隐私风险） |
| 6 | `validity_and_revocation_bounds` | `effective_time`（`issued_at`）、有限 `hard_expiry`（`expires_at > issued_at`）、`review_date` 与 `revocation_condition`（严禁永久或无界例外） |
| 7 | `compensating_controls` | 生效中的隔离、加密、访问限制及禁止派生/投递边界（阻断索引、Context、检索、训练与常规备份传播；或禁用 `UNSUPPORTED` 适配器） |
| 8 | `risk_owner_and_user_disclosure` | 具名可追责的 `risk_owner` 及显式 `user_disclosure` 要求与披露状态 |
| 9 | `signed_audit_record_and_digest` | 经密码学签名的审计记录及关联至审计台账的 RFC 8785 JCS `audit_evidence_digest` |

**类别审批矩阵（§11）**：法律保留（`Legal + Privacy`）· 备份延迟（`Storage owner + Privacy/Security`）· 外部无响应（`Privacy/Legal + data owner + Security`）· 合规留存（`Legal/Privacy + audit owner`）· 可用性例外（`Service owner + Security`，涉及留存加 `Privacy`）· 外部提供方留存（`Legal/Privacy + Security + product/data owner`）。

**最小状态机与 Fail-Closed 不变量**：
- **状态迁移**：`Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`；当 `Active` 例外进入 `Expired` 或 `Revoked` 时，绑定的 Forget 操作原子进入 `Reopened`，仅可通过技术确认（`Resolved`）或经重新审批的 `Requested -> Approved -> Active` 新例外闭环。
- **到期/吊销原子重开（`I-FGT-10`）**：一旦 `now_utc >= expires_at` 或记录 `Revoked`，`CompletedWithPolicyException` 必须原子回退为 `Reopened`（`Pending` / `Unknown`），需重新获得技术确认或新审批并审计的例外。
- **严格不等价与互斥规则**：`PolicyException` 永不等价于技术 `Confirmed` 或 `PhysicallyErased`。`PhysicalErasureComplete` 与 `ApprovedRetentionException` 严格互斥（`XOR`）；后者仅可计入 `CompletedWithPolicyException`。不可变/WORM 备份在验证到期或加密擦除前维持 `BackupPending` 或已批 `PolicyException`；离线/`UNKNOWN`/`UNSUPPORTED` 的 H 适配器回执默认保持 `Unknown`，仅在独立审批并登记补偿控制后方可转入 `PolicyException`。

## 3. 密钥生命周期与 Break-Glass 治理

| 治理控制 | Phase 1 要求（`DECIDED` 边界） | Phase 2 边界（`CANDIDATE`） |
|---|---|---|
| 注册与算法固定 | 人工/配置管理 `TrustedKey` 注册表（`key_version`、`public_key_material`、`algorithm_allowlist`） | 自动化 KMS 与外部签发方联邦 |
| 轮换与宽限窗口 | 新签名使用最新 `ACTIVE` 密钥；旧密钥进入有限 `GRACE`（仅验签）；状态转换写入审计事件 | 多区域零停机自动轮换 |
| 密钥吊销 | 标记 `REVOKED` 后立即失效（无视 `not_after`）并写入审计台账 | 实时联邦 CRL/OCSP 分发 |
| 紧急 Break-Glass | 有界 `expires_at`、双人审批、24 小时内事后审计；严禁绕过 Forget 抑制或租户隔离 | 自动化 Break-Glass 工作流 |

## 4. 验收标准（`NOT RUN`）与责任 Owner

| 检查 ID | 验证目标 | 预期 Fail-Closed 结果 | 状态 |
|---|---|---|---|
| `AUD-EXC-01` | 提交缺失任一必填字段（`expires_at`、`risk_owner`、`compensating_controls`、`independent_approver`）的 `PolicyException` | Fail-closed 拒绝；操作保持 `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | 自批尝试（`requester == independent_approver`） | 拒绝（`DENY_SOD_VIOLATION`） | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` 到达 `expires_at`（`I-FGT-10`） | `CompletedWithPolicyException` 原子重开为 `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | 将 `ApprovedRetentionException` 目标标记为 `PhysicalErasureComplete` 或无条件 `Completed` | 拒绝（`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`） | `NOT RUN` |
| `AUD-EXC-05` | 适配器返回 `UNSUPPORTED` 或 `UNKNOWN` 且无有效 `PolicyException` | 目标保持 `Unknown`；阻断完成判定 | `NOT RUN` |
| `AUD-EXC-06` | 为 Forget / 吊销 / 拒绝产出审计记录 | 含 RFC 8785 JCS 摘要、`signer_key_id`、`key_version`，且零已遗忘明文/机密 | `NOT RUN` |

**责任 Owner**：审计与 `PolicyException` 策略 -> Owner I / Architecture Owner（`PROPOSED` / `Draft`）；审计签名与密钥吊销执行 -> `CRATES/memory-authorization`（`OPEN`，阻塞 `MO-2`）；法律保留/留存审批 -> Legal / Privacy Officer 与 Risk Owner。
