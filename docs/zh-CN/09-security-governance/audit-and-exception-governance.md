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

- **状态**：`PROPOSED` / `Draft`（面向 `#3146` 补建的候选架构规范，不宣称已获 Owner I 或 Architecture Owner 批准、不代表规范冻结或线上代码已实现）。
- **关联单据**：`#3146`（上级伞单 `#1872`；关联 `#2915`、`#3101`、`#3064`）。
- **上游引用**：`09-security-governance/security-and-identity-overview.md`（§8 治理门禁与非宣称边界）、`09-security-governance/global-forget-target-inventory-and-completion-evidence.md`（§11）及 `09-security-governance/forget-retention-backup-and-erasure-policy.md`。

## 1. 目标、权威边界与非宣称声明

本规范定义 `09-security-governance` 域内的防篡改安全审计证据、密码学密钥生命周期治理以及正式 `PolicyException` 风险接受流程。

1. **仅限候选规范**：本文定义规范性治理要求，不证明 `crates/**` 中已实现运行期审计账本、密钥轮换服务或例外审批工作流。
2. **不得替代技术控制**：`PolicyException` 仅记录有界且经独立审批的残余风险，严禁被表述为技术擦除成功、密码学验签通过或无条件合规。

## 2. 防篡改审计账本契约

所有安全关键裁决——授权放行/拒绝、长期记忆特权写入（`TM-01`）、`PermissionEpoch` 变更（`DG-OPEN-01`）、静默复活拦截（`DG-OPEN-02`）、Forget 完成度评估、密钥轮换/撤销以及 `PolicyException` 审批/过期——必须写入结构化、仅追加（append-only）的审计记录：

| 字段 | 规范要求 |
|---|---|
| `event_id` 与 `recorded_at_utc` | 全局唯一/单调标识与 UTC 时间戳 |
| `actor_ref` 与 `scope_ref` | 强类型 `ActorRef` 与 `ScopeRef`（禁止未经校验的裸字符串） |
| `permission_epoch` / `fence_generation` | 严格区分的强类型命名空间，严禁跨语义域比较或互换 |
| `decision` 与 `reason_code` | 显式裁决结果（`ALLOW` \| `DENY` \| `UNKNOWN` \| `POLICY_EXCEPTION`）与机读原因码 |
| `canonical_digest` | 基于 **RFC 8785 JCS（UTF-16 code unit 键排序）** 计算的 SHA-256 摘要 |
| `signer_key_id` 与 `signer_key_version` | 绑定至 Phase 1 `TrustedKey` 注册表中的 `ACTIVE` 密钥（见 `threat-model-and-adversarial-test-plan.md` §4） |
| `pii_redaction_invariant` | 审计记录严禁留存已遗忘记忆原文、明文凭据或未脱敏用户密钥 |

## 3. `PolicyException` 最小审批与生命周期契约

与 `security-and-identity-overview.md`（L176）、`global-forget-target-inventory-and-completion-evidence.md`（§11）及 `forget-retention-backup-and-erasure-policy.md` 严格对齐：

### 3.1 必填字段与按类审批矩阵（完整保留 §11 最小契约）

完整保留 `global-forget-target-inventory-and-completion-evidence.md` §11 作为最小规范契约，并叠加审计账本密码学绑定要求；每条 `PolicyException` 记录必须包含以下全部字段（任何缺失或畸形均使例外失效并强制回退至 `Reopened`）：

1. `exception_id`：唯一不可变标识。
2. `target_binding`：精确的操作/Forget ID、`TargetId` 集合、`ScopeRef` 以及显式**残余数据类别（residual data class）**（禁止通配符或全局永久例外）。
3. `unmet_requirement_and_impossibility`：精确的未满足动作/证据项及无法完成技术擦除的具体原因。
4. `rationale_and_risk_assessment`：机读原因码、法律/法定保全依据与书面风险评估。
5. `approving_authority_and_independent_reviewer`：按残余类别指定的具名审批权威与独立复核人，强制满足**职责分离（SoD）**：
   - **按类审批矩阵（沿用 §11）**：
     - 法定保全（Legal hold）：`Legal + Privacy`
     - 备份延迟（Backup delay）：`Storage owner + Privacy/Security`
     - 外部接收方无响应（External non-response）：`Privacy/Legal + data owner + Security`
     - 监管留存（Regulatory retention）：`Legal/Privacy + audit owner`
     - 可用性例外（Availability exception）：`Service owner + Security`（若涉及留存则须叠加 `Privacy`）
     - 外部提供商留存（Provider retention）：`Legal/Privacy + Security + product/data owner`
   - **硬性禁令**：操作员或请求处理者严禁自审批（`requester != independent_reviewer`）；Owner I（安全架构师）严禁单方面接受法律或隐私风险。
6. `validity_and_revocation_bounds`：显式生效时间（`effective_time`/`issued_at`）、有限硬过期时间（`hard_expiry`/`expires_at > issued_at`）、复审日期（`review_date`）与撤销条件（`revocation_condition`），严禁永久或无期限例外。
7. `compensating_controls`：明确落实**隔离（isolation）**、**加密（encryption）**、**访问受限（access restriction）**与**禁止衍生/禁止投递（no-derivation / no-delivery）**控制（阻断索引、上下文、检索、训练与常规备份传播，或禁用 `UNSUPPORTED` 适配器）。
8. `risk_owner_and_user_disclosure`：具名责任人（`risk_owner`）与显式**用户披露要求（user disclosure）**及披露状态。
9. `signed_audit_record_and_digest`：经密码学**签名的审计记录（signed audit record）**及其绑定至不可变审计账本的 RFC 8785 JCS 摘要（`audit_evidence_digest`）。

### 3.2 生命周期状态机

`Requested -> Approved -> Active -> (Resolved | Expired | Revoked)`

- **过期或撤销时原子重开（`I-FGT-10`）**：一旦到达 `now_utc >= expires_at` 或记录 `Revoked` 事件，此前评定为 `CompletedWithPolicyException` 的操作必须原子回退至 `Reopened`（`Pending` / `Unknown`），并要求重新取得技术确认或经重新审批与审计的新例外。

## 4. 严格非等价与互斥规则

1. **`PolicyException` 不等于技术成功**：批准 `PolicyException` 绝不将目标技术状态改写为 `Confirmed` 或 `PhysicallyErased`。
2. **物理擦除结果严格互斥**：
   - `PhysicalErasureComplete` 与 `ApprovedRetentionException` **严格互斥**。
   - 单一目标或 Forget 操作严禁同时携带二者；`ApprovedRetentionException` 不得隐含 `PhysicalErasureComplete`，且仅可计入 `CompletedWithPolicyException`。
3. **不可变/WORM 备份与外部接收方**：
   - 尚未到期的不可变/WORM 备份保持为 `BackupPending` 或经批准的 `PolicyException`，严禁表述为 `PhysicallyErased`。
   - 离线、`UNKNOWN` 或 `UNSUPPORTED` 的 H 适配器回执默认保持 `Unknown`，仅在独立审批并登记补偿控制后方可进入 `PolicyException`。

## 5. 密钥生命周期、轮换、撤销与紧急 Break-Glass 治理

| 治理控制项 | Phase 1 要求（DECIDED 边界） | Phase 2 边界（CANDIDATE） |
|---|---|---|
| 密钥注册与算法固定 | 配置/人工托管的 `TrustedKey` 注册表，强制校验 `key_version`、`public_key_material` 与 `algorithm_allowlist` | 自动化 KMS 调度与外部签发者联邦 |
| 密钥轮换与宽限期 | 新签名强制使用最新 `ACTIVE` 密钥；旧密钥进入有限 `GRACE` 窗口仅用于历史在途验签，状态切换写入审计事件 | 自动化零停机多区域轮换编排 |
| 密钥撤销 | 标记 `REVOKED` 立即失效，无视 `not_after`；撤销事件记入不可变审计账本 | 实时联邦 CRL/OCSP 分发 |
| 紧急 Break-Glass | 必须限时（`expires_at`）、双人审批，且 24 小时内强制事后审计复盘；严禁借此关闭 `Forget` 抑制或跨租户隔离 | 自动化 Break-Glass 工作流集成 |

## 6. 验收标准（`NOT RUN` — 架构验收目标）

| 核验编号 | 验证目标 | 预期结果 | 执行状态 |
|---|---|---|---|
| `AUD-EXC-01` | 提交缺失任一必填字段（`expires_at`、`risk_owner`、`compensating_controls` 或 `independent_approver`）的 `PolicyException` | Fail-Closed 拒绝；操作保持 `Pending` / `Unknown` | `NOT RUN` |
| `AUD-EXC-02` | `requester == independent_approver` 的自审批尝试 | 拒绝（`DENY_SOD_VIOLATION`） | `NOT RUN` |
| `AUD-EXC-03` | `PolicyException` 到达 `expires_at`（`I-FGT-10`） | `CompletedWithPolicyException` 原子重开为 `Reopened` | `NOT RUN` |
| `AUD-EXC-04` | 企图将 `ApprovedRetentionException` 目标同时标记为 `PhysicalErasureComplete` 或无条件 `Completed` | 拒绝（`DENY_MUTUALLY_EXCLUSIVE_OUTCOME`） | `NOT RUN` |
| `AUD-EXC-05` | 适配器返回 `UNSUPPORTED` 或 `UNKNOWN` 且无有效 `PolicyException` | 目标保持 `Unknown`，阻断完成态 | `NOT RUN` |
| `AUD-EXC-06` | Forget / 权限撤销 / 拒绝裁决产出的审计记录 | 含 RFC 8785 JCS 摘要、`signer_key_id`、`key_version`，零已遗忘明文/密钥泄漏 | `NOT RUN` |

## 7. 责任归属

| 领域 | 责任 Owner | 当前状态 |
|---|---|---|
| 审计与 `PolicyException` 治理策略 | Owner I / Architecture Owner | `PROPOSED` / `Draft` |
| 审计账本密码学签名与密钥撤销强制 | `CRATES/memory-authorization` | `OPEN`（阻塞 `MO-2`） |
| 法定保全/留存例外审批 | 法务/隐私官与 Risk Owner | 治理角色边界 |
