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
      last_verification_note: "面向 Issue #3768 的中文镜像（锁定 Root blob SHA e2e57dd7fb56c74fadb0bcd704cdcbfff165009a）；待 Owner 裁决与运行时核验。"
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
- 源版本: e2e57dd7fb56c74fadb0bcd704cdcbfff165009a
- 责任人：Owner I（主责，Security/Auth/Isolation）；Owner A/B/D/F（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3768`（`SEC20-01`）；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`、`09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/principal-actor-and-authorization-contract.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-11 @ 88ec0983d`（原始追踪基线 `origin/release/2026-12-10 @ acf223d17`；关联不变量 `I-13`、`I-16`、`I-22`、`I-23`、`I-24`）上收口 Issue `#3768`（`SEC20-01`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 SEC16-01（Phase 2 12D 决策缓存与可撤销租约），专攻 Phase 1 请求级无状态授权信封强制执行、N9 披露前强一致复核，以及残留有状态/缓存条款的 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 显式隔离。

### 1.1 精确基线缺口锚点

- `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md`（L54–140，关联 `#3229`）：已裁决 Phase 1 采用无状态请求级授权，但 `N1–N9` 强制门禁当前全量为 `NOT RUN`，且尚无独立契约固化请求级授权信封状态机与 `N9` 披露前强一致复核门控。
- `09-security-governance/scope-and-revocation-policy.md`（当前 `release/2026-12-11`：§4.1 L144/L151、§4.2 L154、§12 L307/L309、§14 L321–325、§15 L329；历史 `#3768`/`#3229` 锚点：L134–137、L141、L279–281、L293–297、L301）与 `09-security-governance/principal-actor-and-authorization-contract.md`（§4 L215、§4.2 L234/L239，关联 `#3054`）：仍残留未标记 `Phase 2` 的有状态会话/缓存授权条款，易引入跨请求授权缓存或复用过期群体成员态（对照 CVE-2026-130838、CVE-2026-133851）。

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

在任何敏感记忆片段被披露或提交前，运行时必须 (MUST) 在原子绑定于披露/提交线性化点（即响应组装完成后、受保护输出/提交前的最终临界点，消除复核后至提交前的无保护窗口）执行一次 `consistency_mode: STRONG_AUTHORITATIVE_LIVE` 实时授权复核，依据 `09-security-governance/phase1-stateless-authorization-ruling-and-adr.md` §3 同步校验三项独立权威信号：（1）当前撤销态、（2）权威 **D Fence（`ForgetFence`）新鲜度**、以及（3）当前 **I `PermissionEpoch`**。

必须 (MUST) 设定 `epoch_delta_tolerance: 0`，在披露/提交线性化点及之前发生的任何撤销、遗忘栅栏（`D Fence`）推进或无法验证/过期的 D Fence 新鲜度、`PermissionEpoch` 变更（`delta != 0`）或权威存储不可达/超时均必须 (MUST) 触发 `FAIL_CLOSED_DENY`（严禁 (MUST NOT) 降级放行或返回部分未复核片段；延迟预算阈值标 `[TO_VALIDATE]`，`I-22`）。

### 3.3 `ResidualPhase2ClauseProhibitionRuleV1`

下表枚举的全部八项残留有状态会话、决策缓存与决策租约条款均必须 (MUST) 标注 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 处置状态，且严禁 (MUST NOT) 在 Phase 1 实现或调用。对 `09-security-governance/scope-and-revocation-policy.md` 与 `09-security-governance/principal-actor-and-authorization-contract.md` 的原文修改延后至 Stage 2 合入折叠（`#3054` 之后）；在 Stage 2 完成前，任何跨文档冲突均必须 (MUST) Fail-Closed 收敛为严格每请求无状态 Phase 1 强制执行（`ERR_SEC20_01_PHASE2_CLAUSE_FORBIDDEN_IN_PHASE1`）。

| 条款编号 | 基线原文锚点（`release/2026-12-11`；历史 `#3768`/`#3229`） | 残留条款摘要 | Phase 1 处置 | Phase 1 禁止行为 | `N1–N9` 门禁映射 |
|---|---|---|---|---|---|
| `R2C-01` | `scope-and-revocation-policy.md` §4.1（L144、L151；历史 L134–137） | Epoch 传播期间的本地决策/缓存/租约失效与 TTL 非证明措辞 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 维护或查询本地授权决策缓存/租约，或依赖未过期 TTL | `N1`、`N2`、`N3` |
| `R2C-02` | `scope-and-revocation-policy.md` §4.2（L154；历史 L141） | 决策租约绑定与有界陈旧离线模式 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 签发/接受决策租约或在有界陈旧离线模式下放行受保护操作 | `N2`、`N5` |
| `R2C-03` | `scope-and-revocation-policy.md` §12（L307、L309；历史 L279–281） | 面向缓存读写与租约复用的高水位线复核点 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 读取缓存 `ALLOW` 决策、发布授权缓存条目或跨请求复用租约 | `N1`、`N2`、`N5`、`N8` |
| `R2C-04` | `scope-and-revocation-policy.md` §14（L321–325；历史 L293–297） | 12 维决策缓存键、8 类失效事件及缓存读写 TTL 上界 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 在 Phase 1 启用 12D 决策缓存或租约存储/查询（延后至 Phase 2 / SEC16-01） | `N1`、`N2`、`N3`、`N4`、`N8` |
| `R2C-05` | `scope-and-revocation-policy.md` §15（L329；历史 L301） | 能力传播期间对旧 Epoch 决策/租约与缓存条目的失效处理 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 跨能力或 Epoch 传播保留跨请求决策/租约/缓存条目 | `N2`、`N3`、`N4`、`N9` |
| `R2C-06` | `principal-actor-and-authorization-contract.md` §4（L215；历史 L215） | 包含全部绑定维度与过期上界的决策缓存条目 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 缓存授权响应或在后续请求中复用已绑定决策条目 | `N1`、`N2`、`N6`、`N8` |
| `R2C-07` | `principal-actor-and-authorization-contract.md` §4.2（L234；历史 L234） | 涉及缓存 `ALLOW` 刷新的陈旧 Epoch 规则 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 在 Epoch 陈旧或不可验证时持有或刷新任何缓存 `ALLOW` 条目 | `N1`、`N3`、`N5` |
| `R2C-08` | `principal-actor-and-authorization-contract.md` §4.2（L239；历史 L239） | 面向既往 `ALLOW` 决策的短期可撤销租约 | `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` | 在 Phase 1 签发、持有或重放短期可撤销授权租约 | `N2`、`N7`、`N8` |

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`FAIL_CLOSED_DENY`、`ERR_SEC20_01_ENVELOPE_REUSE_FORBIDDEN`、`ERR_SEC20_01_SERIALIZATION_FORBIDDEN`、`ERR_SEC20_01_POSITIVE_CACHE_FORBIDDEN`、`ERR_SEC20_01_N9_RECHECK_EPOCH_MISMATCH`、`ERR_SEC20_01_PHASE2_CLAUSE_FORBIDDEN_IN_PHASE1`

1. **`GATE-SEC20-01-01`**：验证 Phase1StatelessRequestAuthEnvelopeV1 在连续两笔不同主体请求复用同一连接时 0% 状态泄漏（映射 N1–N4）。
2. **`GATE-SEC20-01-02`**：验证序列化或跨请求持久化尝试被规范层显式判定为违规（forbid_serialization: true）。
3. **`GATE-SEC20-01-03`**：验证 N9 披露前复核在两类对抗性竞态窗口下均 100% 拒绝输出——包括检索/组装后以及早期守卫通过后但在披露/提交线性化点之前注入的权限撤销、`PermissionEpoch` 推进或遗忘栅栏（`D Fence`）推进（`epoch_delta_tolerance: 0`，消除复核后至提交前无保护披露）。
4. **`GATE-SEC20-01-04`**：验证权威策略源不可达或超时时严格 FAIL_CLOSED_DENY，不得回退旧快照。
5. **`GATE-SEC20-01-05`**：验证 `scope-and-revocation-policy.md` 与 `principal-actor-and-authorization-contract.md` 中枚举的全部八项残留条款（`R2C-01`–`R2C-08`）100% 完成 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 隔离标注与 `N1–N9` 索引对齐。
6. **`GATE-SEC20-01-06`**：验证中英双语文件章节、字段名、错误码与 [TO_VALIDATE] 标注 100% 对等（I-23/I-24）。

## 5. 外部权威参考

- [NIST SP 800-207: Zero Trust Architecture](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf)
- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://www.rfc-editor.org/info/rfc9700/)
- [Zanzibar: Google's Consistent, Global Authorization System (USENIX ATC '19)](https://www.usenix.org/system/files/atc19-pang.pdf)
- [AuthZed: Consistency Is the Key to Performance and Safety](https://authzed.com/blog/consistency-is-the-key-to-performance-and-safety)
- [NVD CVE-2026-130838: Radicale Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-130838)
- [NVD CVE-2026-133851: FlowIntel Alerting Authorization Bypass](https://nvd.nist.gov/vuln/detail/CVE-2026-133851)
