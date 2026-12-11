---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责）；Owner C / E / H / A / D（联审）"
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
        - "14-ai-development/work-items/AID-2027-144/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3408 的 Stage 1 候选安全契约；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "security-conformance-evidence-and-accepted-receipt-contract"
    canonical_scope_id: "security-governance/security-conformance-evidence-and-accepted-receipt-contract"
    canonical_scope_keywords:
      - "conformance-evidence"
      - "version-pinned-acceptance"
      - "accepted-receipt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md"
    en: "docs/en/09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md"
---

# 安全合规证据包、版本钉扎 Owner 签收、跨层身份绑定与可加密碎纸持久化回执契约

- 源规范：[规范性原文](../../../09-security-governance/security-conformance-evidence-and-accepted-receipt-contract.md)
- 源版本：044ffae0d1d8c52cb288f9907e8cf627f55ccf90
- 责任人：Owner I（主责）；Owner C / E / H / A / D（联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3408`（`SEC14-05`）；同域政策前伞单 `#1872`；不变量 `I-05`、`I-12`、`I-13`、`I-20`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/README.md`（第 116–117 行：`DG-OPEN-04/05`）与 `09-security-governance/principal-actor-and-authorization-contract.md`（第 265–266 行：`INT-P1-03/04`）。

## 1. 范围与 Phase 1 边界

本契约通过定义机器可验的安全合规证据包、Blob 版本钉扎 Owner 签收、8 字段跨层事件身份绑定（`C -> H -> I -> E`）以及可加密碎纸的持久化回执，收口 `DG-OPEN-04/05` 与 `INT-P1-03/04`。对 `README.md` 与 `principal-actor-and-authorization-contract.md` 的阶段 2 指针回填滞后至独立后续 PR。运行时 Rust 类型与存储引擎不在本规范范围内（`rust-impl-out-of-scope`）。

## 2. `SecurityConformanceEvidenceBundle` 与 `VersionPinnedOwnerAcceptance`

合规证据包必须（MUST）组合 **OSCAL v1.1.2 + in-toto Statement/v1 + SLSA Verification Summary Attestation (VSA)** 语义，覆盖全部 5 份已恢复核心安全规范（`security-and-identity-overview.md`、`principal-actor-and-authorization-contract.md`、`scope-and-revocation-policy.md`、`forget-retention-backup-and-erasure-policy.md`、`audit-and-exception-governance.md`）。

- `VersionPinnedOwnerAcceptance` 必须（MUST）钉扎每份覆盖规范的 40 位 `git_blob_sha`、签署 Owner 角色、UTC 签发时间与验收门禁摘要。
- 签收状态机：`PENDING -> VALID_PINNED -> STALE_INVALIDATED`。任意覆盖规范变动 1 字节导致 `git_blob_sha` 不匹配时，签收必须（MUST）自动翻转为 `STALE_INVALIDATED` 并 Fail-Closed 阻断发布。严禁（MUST NOT）允许未钉扎口头签收或陈旧签收通过发布门禁。

## 3. `ProducerEventIdentityBinding`（`C -> H -> I -> E` 8 字段强锁）

每个经由 Agent 集成（`C`）-> BMCP（`H`）-> 安全治理（`I`）-> 编译器（`E`）流转的跨层事件必须（MUST）不可变携带并逐跳校验以下 8 字段（`I-05`）：

| # | 字段 | 规范契约与 Fail-Closed 规则 |
|---|---|---|
| 1 | `event_id` | 全局唯一 `UUIDv7`；缺失或畸形标识必须（MUST）被拒绝。 |
| 2 | `origin_principal_id` | 经认证的发起主体；中间节点严禁（MUST NOT）覆盖改写。 |
| 3 | `acting_producer_id` | 当前跳次经认证的直接生产者/适配器标识。 |
| 4 | `delegation_chain` | 有序委托链，硬上限 `len <= 4`；`len > 4` 必须（MUST）Fail-Closed 拒绝。 |
| 5 | `effective_scope_digest` | 入口绑定的当前有效 `ScopeRef` 密码学摘要。 |
| 6 | `taint_labels` | 严格单调集合包含（`taint_in ⊆ taint_out`）；下游跳次严禁（MUST NOT）剥离或洗白任何标签，任意移除均触发 Fail-Closed 拒绝（`I-12`）。 |
| 7 | `env_tier` | 严格偏序 `PROD > STAGING > DEV`；严禁（MUST NOT）将高环境事件降级至低环境策略，任意 `env_tier_out < env_tier_in` 跨跳均触发 Fail-Closed 拒绝（`I-13`）。 |
| 8 | `binding_signature` | 覆盖字段 1–7 之 RFC 8785 JCS 规范化编码并绑定签发方 `key_id` 与 `alg` 的分离签名；验签失败、信任根未知或密钥已吊销时，下游摄取前必须（MUST）Fail-Closed 拒绝。 |

## 4. `DurableAcceptedReceipt` 与 `ReceiptRetentionHorizonPolicy`

- **fsync-before-ACK**：服务端必须（MUST）先抵达持久提交点（单机模式为本地 WAL `fsync` 完成；副本模式为多数派 Quorum 确认 `fsync` 落盘）后方可返回 `AcceptedReceipt`；提交点前发生崩溃严禁（MUST NOT）向调用方返回伪造成功回执。
- **零 PII 与加密碎纸（`I-20`）**：回执严禁（MUST NOT）存储任何明文 PII 或无盐内容哈希。主体关联必须（MUST）采用 `HMAC-SHA256(K_subject, canonical_subject_id)` 并记录 `subject_salt_key_id`；遗忘时销毁 `subject_salt_key_id` 所指向的密码学密钥材料 `K_subject`（含全部备份/副本）即完成不可逆去标识化。
- **分层留存周期（`ReceiptRetentionHorizonPolicy`）**：`T0 = 90d`（常规操作回执）、`T1 = 365d`（高敏安全变更回执）、`T2 = Statutory Hold`（受最小谓词法定留存约束）。运维方在策略边界内可（MAY）缩短 `T0`，但在任何层级下严禁（MUST NOT）留存明文 PII。
- **Merkle 透明日志委托**：防篡改 Merkle 账本锚定直接委托既有 `SEC13-05` 契约，本规范不重复定义。

## 5. 红队可证伪验收门禁（`GATE-SEC-EVD-01..06`）

| 门禁编号 | 可证伪断言 |
|---|---|
| `GATE-SEC-EVD-01` | 篡改任一覆盖安全规范 1 字节，验证 `VersionPinnedOwnerAcceptance` 100% 翻转为 `STALE_INVALIDATED` 并阻断发布。 |
| `GATE-SEC-EVD-02` | 构造 `len(delegation_chain) == 5` 的跨层事件，100% 在入口边界被拒绝。 |
| `GATE-SEC-EVD-03` | 下游尝试移除任一 `taint_labels` 标签或将 `env_tier` 从 `PROD` 降级至 `DEV`，100% 被拒绝。 |
| `GATE-SEC-EVD-04` | 在 WAL/Quorum `fsync` 落盘前注入故障，验证调用方绝不收到伪造 `AcceptedReceipt`。 |
| `GATE-SEC-EVD-05` | 载荷扫描确认零 PII 与零无盐内容哈希；销毁 `subject_salt_key_id` 所指向的密码学密钥材料 `K_subject`（含全部备份/副本）后无法关联原主体（`I-20`）。 |
| `GATE-SEC-EVD-06` | 阶段 1 PR 零文件碰撞，且 `docs/{en,zh-CN}` 100% 对齐（`I-23`/`I-24`）。 |

## 6. 权威参考与验证边界

参考文献：[NIST OSCAL v1.1.2 Component Definition](https://pages.nist.gov/OSCAL-Reference/models/v1.1.2/component-definition/json-definitions/)、[OSCAL Assessment Results](https://pages.nist.gov/OSCAL-Reference/models/v1.1.2/assessment-results/json-reference/)、[in-toto Attestation v1](https://github.com/in-toto/attestation/blob/main/spec/README.md)、[SLSA VSA](https://slsa.dev/verification_summary)、[SLSA v1.1](https://slsa.dev/spec/v1.1/)、[W3C VC Data Integrity](https://www.w3.org/TR/vc-data-integrity/)、[IETF SCITT SCRAPI](https://datatracker.ietf.org/doc/draft-ietf-scitt-scrapi/)、[RFC 9162](https://datatracker.ietf.org/doc/html/rfc9162)、[NIST SP 800-53 Rev 5 Upd 1](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)、[EU GDPR 2016/679](https://eur-lex.europa.eu/legal-content/en/ALL/?uri=CELEX%3A32016R0679)。运行时强制验证测试：`NOT RUN`（`rust-impl-out-of-scope`）。
