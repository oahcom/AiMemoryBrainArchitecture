---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Owner I（主责，Security/Auth/Isolation）；Owner A/B/D/F（跨域联审）"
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
        - "14-ai-development/work-items/AID-2027-465/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #3768 的中文镜像（锁定 Root blob SHA 19e58ece4103fc19acfc3fc13fab00be892629ab）；待 Owner 裁决与运行时核验。"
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
    canonical_scope: "phase1-stateless-authorization-enforcement-and-conformance-contract"
    canonical_scope_id: "security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract"
    canonical_scope_keywords:
      - "sec20-01"
      - "stateless-authorization"
      - "n9-recheck"
      - "phase-2-isolation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    en: "docs/en/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
---

# Phase 1 无状态请求级授权信封、N9 披露前复核与 Phase-2 条款隔离契约

- 源规范：[规范性原文](../../../09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md)
- 源版本: 19e58ece4103fc19acfc3fc13fab00be892629ab
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner A/B/D/F（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3768`（`SEC20-01`）；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`、`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/principal-actor-and-authorization-contract.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3768`（`SEC20-01`，关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 SEC16-01（Phase 2 12D 决策缓存与可撤销租约），专攻 Phase 1 请求级无状态授权信封强制执行、N9 披露前强一致复核，以及残留有状态/缓存条款的 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 显式隔离。

### 1.1 精确基线缺口锚点

- `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（L54–140，关联 `#3229`）：已裁决 Phase 1 采用无状态请求级授权，但 `N1–N9` 强制门禁当前全量为 `NOT RUN`，且尚无独立契约固化请求级授权信封状态机与 `N9` 披露前强一致复核门控。
- `09-security-governance/scope-and-revocation-policy.md`（L134–137、L141、L279–281、L293–297、L301）与 `09-security-governance/principal-actor-and-authorization-contract.md`（L215、L234、L239，关联 `#3054`）：仍残留未标记 `Phase 2` 的有状态会话/缓存授权条款，易引入跨请求授权缓存或复用过期群体成员态（对照 CVE-2026-130838、CVE-2026-133851）。

## 2. 防范的生产故障模式

1. **FM-01（连接池跨请求授权态泄露）**：从上一请求线程局部存储、连接池上下文或内存缓存继承 `principal_id`、`actor_claims` 或 `scope_grants`（违背 `I-13`）。
2. **FM-02（检索后撤销引发 N9 TOCTOU 越权披露）**：敏感片段在检索后、响应组装前权限被撤销，未做披露前强一致复核即输出（违背 `I-13`/`N9`）。
3. **FM-03（权威策略源不可达时降级放行）**：权威策略/撤销存储超时或不可达时回退旧快照或返回部分未复核片段（违背 `I-13`/`I-16`）。
4. **FM-04（Phase-2 有状态缓存条款误入 Phase 1）**：基线文档未标注 `Phase 2` 的有状态会话/缓存条款误导 Phase 1 实现层引入正向权限缓存（违背 `I-13`）。

## 3. 字段级规范契约

### 3.1 `Phase1StatelessRequestAuthEnvelopeV1`

请求级无状态授权信封必须 (MUST) 遵循单向不可逆有限状态机：`UNBOUND -> VALIDATED | REJECTED`，严禁 (MUST NOT) 跨请求复用或状态回退。

强制字段约束：`forbid_serialization: true`、`destroy_on_request_terminal: true`、`positive_auth_cache_ttl_ms: 0`（Phase 1 严禁 (MUST NOT) 任何正向权限缓存）。

严禁 (MUST NOT) 从上一请求线程局部存储、连接池上下文或内存缓存继承 `principal_id`、`actor_claims` 或 `scope_grants`（`I-13`）。

### 3.2 `PreCommitDisclosureRecheckGuardV1`（`N9` 披露前强一致复核守卫）

在任何敏感记忆片段被披露或提交前，运行时必须 (MUST) 在原子绑定于披露/提交线性化点（即响应组装完成后、受保护输出/提交前的最终临界点，消除复核后至提交前的无保护窗口）执行一次 `consistency_mode: STRONG_AUTHORITATIVE_LIVE` 实时授权与撤销态复核。

必须 (MUST) 设定 `epoch_delta_tolerance: 0`，在披露/提交线性化点及之前发生的任何撤销、域权限变更或存储不可达/超时均必须 (MUST) 触发 `FAIL_CLOSED_DENY`（严禁 (MUST NOT) 降级放行或返回部分未复核片段；延迟预算阈值标 `[TO_VALIDATE]`，`I-22`）。

### 3.3 `ResidualPhase2ClauseProhibitionRuleV1`

必须枚举并锁定 `scope-and-revocation-policy.md` 与 `principal-actor-and-authorization-contract.md` 中所有非 Phase-1 有状态会话/缓存条款，要求在 Stage 2 显式标注 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 并与 `N1–N9` 映射闭环。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`FAIL_CLOSED_DENY`、`ERR_SEC20_01_ENVELOPE_REUSE_FORBIDDEN`、`ERR_SEC20_01_SERIALIZATION_FORBIDDEN`、`ERR_SEC20_01_POSITIVE_CACHE_FORBIDDEN`、`ERR_SEC20_01_N9_RECHECK_EPOCH_MISMATCH`、`ERR_SEC20_01_PHASE2_CLAUSE_FORBIDDEN_IN_PHASE1`

1. **`GATE-SEC20-01-01`**：验证 Phase1StatelessRequestAuthEnvelopeV1 在连续两笔不同主体请求复用同一连接时 0% 状态泄漏（映射 N1–N4）。
2. **`GATE-SEC20-01-02`**：验证序列化或跨请求持久化尝试被规范层显式判定为违规（forbid_serialization: true）。
3. **`GATE-SEC20-01-03`**：验证 N9 披露前复核在两类对抗性竞态窗口下均 100% 拒绝输出——包括检索/组装后撤销，以及早期守卫通过后但在披露/提交线性化点之前注入的撤销（`epoch_delta_tolerance: 0`，消除复核后至提交前无保护披露）。
4. **`GATE-SEC20-01-04`**：验证权威策略源不可达或超时时严格 FAIL_CLOSED_DENY，不得回退旧快照。
5. **`GATE-SEC20-01-05`**：验证 scope-and-revocation-policy.md 与 principal-actor-and-authorization-contract.md 残留条款 100% 完成 Phase-2 隔离标注与 N1–N9 索引对齐。
6. **`GATE-SEC20-01-06`**：验证中英双语文件章节、字段名、错误码与 [TO_VALIDATE] 标注 100% 对等（I-23/I-24）。

## 5. 外部权威参考

- [NIST SP 800-207: Zero Trust Architecture](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf)
- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/info/rfc9700/)
- [Zanzibar: Google's Consistent, Global Authorization System (USENIX ATC '19)](https://www.usenix.org/system/files/atc19-pang.pdf)
- [AuthZed: Consistency Is the Key to Performance and Safety](https://authzed.com/blog/consistency-is-the-key-to-performance-and-safety)
- [NVD CVE-2026-130838: Radicale Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-130838)
- [NVD CVE-2026-133851: FlowIntel Alerting Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-133851)
