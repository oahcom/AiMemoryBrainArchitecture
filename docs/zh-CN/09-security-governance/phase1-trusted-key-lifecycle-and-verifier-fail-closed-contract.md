---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner A/D/H（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-466/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #3769 的中文镜像（锁定 Root blob SHA 616a7e7c14c0150a270227d7e2494635c3a403b8）；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_id: "security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract"
    canonical_scope_keywords:
      - "sec20-02"
      - "trusted-key"
      - "algorithm-allowlist"
      - "fail-closed-verifier"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
    en: "docs/en/09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md"
---

# Phase 1 TrustedKey 不可变生命周期、算法白名单与 Fail-Closed 验签器契约

- 源规范：[规范性原文](../../../09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md)
- 源版本: 616a7e7c14c0150a270227d7e2494635c3a403b8
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner A/D/H（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3769`（`SEC20-02`）；关联不变量 `I-13`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/threat-model-and-adversarial-test-plan.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3769`（`SEC20-02`，关联不变量 `I-13`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 SEC12-05（KeyDestructionReceipt 密码学擦除）或 SEC20-06（JCS UTF-16 规范化），专攻 Phase 1 `TrustedKey` 复合主键不可变性、严格非对称算法白名单、`LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 生命周期分离，以及 `UNKNOWN -> FAIL_CLOSED_DENY` 验签器裁决语义。

### 1.1 精确基线缺口锚点

- `09-security-governance/threat-model-and-adversarial-test-plan.md`（L25、L40 `TM-04`、L46–60 Phase 1 `TrustedKey` 结构、L75–77 `ADV-05..07` `NOT RUN`、L90 `OPEN` 阻塞 `MO-2`）。
- 现有文档仅勾勒基础字段，尚未在独立规范契约中定义不可变 `(key_id, key_version)` 与强算法白名单、`LIVE_CREDENTIAL` 与 `HISTORICAL_AUDIT` 验签语义分离，以及 `UNKNOWN -> FAIL_CLOSED_DENY` 强制裁决边界。

## 2. 防范的生产故障模式

1. **FM-01（算法混淆 / `alg: none` / 弱哈希绕过）**：验签器在非对称验签路径接受 `alg: none`、SHA-1 或对称 `HS*` 算法（对照 RFC 8725、GHSA-c7hr-j4mj-j2w6）。
2. **FM-02（已吊销密钥在 `not_after` 前仍被放行）**：仅检查过期时间窗而未强制不可逆 `REVOKED` 终态（违背 `I-13`）。
3. **FM-03（原地覆写 `(key_id, key_version)` 公钥材料）**：复用或篡改公钥材料破坏审计归因并引入密钥替换风险。
4. **FM-04（未知/畸形输入下验签器 Fail-Open）**：未知密钥 ID、畸形签名或吊销源不可达时退化为模糊布尔放行，而非 `DENY_VERIFIER_UNKNOWN`。

## 3. 字段级规范契约

### 3.1 `Phase1TrustedKeyRecordV1`

复合主键 `(key_id, key_version)` 必须 (MUST) 全局不可变，严禁 (MUST NOT) 原地覆写公钥材料或算法参数。

`algorithm_allowlist` 必须 (MUST) 严格限定为 `{Ed25519, ECDSA-P256-SHA256}`；必须 (MUST) 显式禁止 `none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1` 及一切对称 `HS*` 算法混入非对称验签路径（对照 RFC 8725 与 CVE-2022-21449）。

### 3.2 `TrustedKeyLifecycleTransitionContractV1`

合法状态迁移必须 (MUST) 为 `ACTIVE -> GRACE -> RETIRED | REVOKED`；终态 `REVOKED` 必须 (MUST) 不可逆且必须 (MUST) 无条件覆盖未来 `not_after` 时间戳。

必须 (MUST) 显式分离两种验签用途：`LIVE_CREDENTIAL`（仅接受 `ACTIVE` 与受限 `GRACE` 窗口，必须 (MUST) 拒绝 `RETIRED`/`REVOKED`）与 `HISTORICAL_AUDIT`（允许 (MAY) 在有效历史时间窗内使用 `RETIRED` 密钥校验审计存证，但仍必须 (MUST) 遵守吊销时间线）。未标定的 `GRACE` 默认时长与时钟偏斜容忍上限必须 (MUST) 标注 `[TO_VALIDATE]`（`I-22`）。

### 3.3 `FailClosedVerifierOutcomeContractV1`

任何密钥缺失、算法不匹配、签名编码畸形、时间窗越界或吊销源不可达，均必须 (MUST) 映射到 `UNKNOWN -> FAIL_CLOSED_DENY`（P0 规范错误码 `DENY_VERIFIER_UNKNOWN`）。

严禁 (MUST NOT) 静默降级、跳过验签或返回模糊布尔值。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`DENY_VERIFIER_UNKNOWN`、`ERR_SEC20_02_KEY_IMMUTABLE_CONFLICT`、`ERR_SEC20_02_ALGORITHM_FORBIDDEN`、`ERR_SEC20_02_KEY_REVOKED`、`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`

1. **`GATE-SEC20-02-01`**：验证非法算法（alg: none、SHA-1、HS256 混淆）在进入验签核心前 100% 拒绝（对应 ADV-05）。
2. **`GATE-SEC20-02-02`**：验证 REVOKED 密钥即使 now < not_after 仍被 LIVE_CREDENTIAL 路径 100% 拒绝（对应 ADV-06）。
3. **`GATE-SEC20-02-03`**：验证 RETIRED 密钥在 LIVE_CREDENTIAL 被拒、但在 HISTORICAL_AUDIT 有效历史时间窗内可正常验签。
4. **`GATE-SEC20-02-04`**：验证验签器遭遇未知密钥 ID、畸形签名或元数据不可达时严格输出 DENY_VERIFIER_UNKNOWN（对应 ADV-07）。
5. **`GATE-SEC20-02-05`**：验证同一 (key_id, key_version) 的重复写入或公钥篡改尝试被契约判定为非法冲突。
6. **`GATE-SEC20-02-06`**：验证中英双语规范字段、状态机转换表、错误码与 [TO_VALIDATE] 标注 100% 对等（I-23/I-24）。

## 5. 外部权威参考

- [RFC 8725: JSON Web Token Best Current Practices](https://www.rfc-editor.org/info/rfc8725/)
- [RFC 8032: Edwards-Curve Digital Signature Algorithm (EdDSA)](https://www.rfc-editor.org/info/rfc8032/)
- [NIST SP 800-57 Part 1 Rev. 5](https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final)
- [The Update Framework (TUF) Specification](https://theupdateframework.github.io/specification/latest/)
- [NVD CVE-2022-21449: Java ECDSA Psychic Signatures](https://nvd.nist.gov/vuln/detail/cve-2022-21449)
- [GHSA-c7hr-j4mj-j2w6: PyJWT Algorithm Confusion](https://github.com/advisories/GHSA-c7hr-j4mj-j2w6)
