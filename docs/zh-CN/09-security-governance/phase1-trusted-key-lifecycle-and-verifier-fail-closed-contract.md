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
        - "Issue #3769 (SEC20-02)：Phase 1 TrustedKey 生命周期与 Fail-Closed 验签契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3769（SEC20-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Phase 1 不可变 TrustedKey 生命周期、算法白名单与验签器 Fail-Closed 裁决契约"
    canonical_scope_id: "security-governance/phase1-trusted-key-lifecycle-verifier-fail-closed"
    canonical_scope_keywords:
      - "trusted-key-lifecycle"
      - "algorithm-allowlist"
      - "fail-closed-verifier"
      - "tm-04"
      - "sec20-02"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    en: "docs/en/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner A, D, H"
---

# Phase 1 不可变 TrustedKey 生命周期、算法白名单与验签器 Fail-Closed 裁决契约（SEC20-02）

> 镜像自 `09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` — Source revision: `d1c2648e024e6380d35b049de8b52e35f0339e1a`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3769` / `SEC20-02`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner A, D, H。

## 1. 目标与非目标

本中文镜像对应规范源契约，补齐 Phase 1 `TrustedKey` 的不可变性、强算法白名单、生命周期状态机、`LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 双场景验签分离及验签器 Fail-Closed 裁决边界。

- **范围内**：密钥不可变主键、算法白名单、生命周期迁移、Fail-Closed 验签映射及 `GATE-SEC20-02-01..06`。
- **范围外**：运行时密码学代码、CI 脚本修改或超出 `I-01..I-24` 的不变量。

## 2. `Phase1TrustedKeyRecordV1`（不可变受信密钥记录）

- **不可变复合主键**：`(key_id, key_version)` 全局不可变，严禁原地覆写公钥材料、算法标识或参数，违规写入必须返回 `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`。
- **严格 `algorithm_allowlist`**：仅允许 `{Ed25519, ECDSA-P256-SHA256}`。
- **显式算法禁令**：`alg: none`、MD5、SHA-1、RSA-PKCS1v15-SHA1 及一切对称 `HS*` 算法混入非对称验签路径必须在进入验签核心前拒止（`ERR_ALGORITHM_NOT_ALLOWED`）。

## 3. `TrustedKeyLifecycleTransitionContractV1`（生命周期迁移与双场景分离）

- **合法状态迁移**：`ACTIVE -> GRACE -> RETIRED | REVOKED`（允许紧急 `ACTIVE -> REVOKED`）；终态 `REVOKED` 不可逆且无条件覆盖未来 `not_after` 时间戳。
- **双场景验签语义分离**：
  - `LIVE_CREDENTIAL`：仅接受处于有效时间窗内的 `ACTIVE` 与受限 `GRACE` 密钥，无条件拒绝 `RETIRED` 与 `REVOKED`（`ERR_KEY_NOT_VALID_FOR_LIVE`）。
  - `HISTORICAL_AUDIT`：允许使用 `RETIRED` 密钥校验位于其有效历史窗口内的审计存证，同时仍须严格遵守吊销时间线。
- **未标定运行参数**：默认 `grace_window_sec [TO_VALIDATE]` 与 `max_clock_skew_sec [TO_VALIDATE]` 须保留未标定标记。

## 4. `FailClosedVerifierOutcomeContractV1`（验签器 Fail-Closed 裁决契约）

任何密钥缺失、算法不匹配、签名编码畸形、时间窗越界或吊销源不可达均须映射为 `UNKNOWN -> FAIL_CLOSED_DENY`（P0 规范错误码 `DENY_VERIFIER_UNKNOWN`），严禁静默降级、跳过验签或模糊布尔回退。

## 5. 不变量与可证伪门禁（`GATE-SEC20-02-01..06`）

严格锚定 `I-13`、`I-22`（`[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-02-01` | 非法算法拒止（`alg: none`、SHA-1、`HS256` 混淆；`ADV-05`） | `100%` 在验签核心前返回 `ERR_ALGORITHM_NOT_ALLOWED`。 |
| `GATE-SEC20-02-02` | `REVOKED` 密钥且 `now < not_after`（`ADV-06`） | `LIVE_CREDENTIAL` 路径 `100%` 拒止。 |
| `GATE-SEC20-02-03` | `RETIRED` 密钥双场景分离 | `LIVE_CREDENTIAL` 拒止；`HISTORICAL_AUDIT` 有效历史窗内放行。 |
| `GATE-SEC20-02-04` | 未知密钥 ID、畸形签名或元数据不可达（`ADV-07`） | `100%` Fail-Closed 返回 `DENY_VERIFIER_UNKNOWN`。 |
| `GATE-SEC20-02-05` | `(key_id, key_version)` 重复写入或公钥篡改 | `100%` 拒止并返回 `ERR_TRUSTED_KEY_IMMUTABLE_CONFLICT`。 |
| `GATE-SEC20-02-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像字段、状态表与错误码 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像。
- **Stage 2（后续收口）**：回链 `09-security-governance/threat-model-and-adversarial-test-plan.md`（收敛 `TM-04` 与 `ADV-05..07`）。
