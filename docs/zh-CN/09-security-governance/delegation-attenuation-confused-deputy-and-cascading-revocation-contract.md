---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
    en: "docs/en/09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
    zh-CN: null
---

- 源规范：[09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md](../../../09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md)
- 源版本：ca15299ee89ec8979665277c62b795ea704a3d2d

# 委托链有界深度/扇出、7 维衰减格、双身份防混淆代理人与级联撤销风暴熔断契约（`SEC15-02`）

- **跟踪 Issue**：`#3447`（`SEC15-02`）
- **Stage 1 零碰撞交付**：独立安全契约，闭合 `09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/scope-and-revocation-policy.md` 的委托授权与级联撤销空洞（Stage 2 最小回链待重叠在途 PR 合入后补齐）。
- **零重叠边界**：不与 `#3381`（`JointEpochVector` 与恢复）、`#3382`（外部联邦）及 `#3231`（BMCP 传输层 AEAD Handle）重叠。
- **关联不变量**：`I-13`、`I-16`、`I-20`、`I-23`、`I-24`。
- **责任人**：主责 `Owner I`；协同 `Owner C`、`Owner E`、`Owner F`、`Owner D`、`Owner G`。

## 1. `DelegationGrant` 与 `DelegationChain` 硬上限契约

- **必填字段**：`grant_id`、`root_grant_id`（支持 $O(1)$ 根撤销校验）、`parent_grant_id`、`grantor_principal_id`、`grantee_principal_id`（规范化 CanonicalPrincipalId）、`chain_depth`、`re_delegation_allowed`（仅允许 `true -> false` 单调收敛，达到最大深度强制 `false`）、`attenuation_vector`、`caller_context_binding { source_tenant_id, source_workspace_id, invoking_agent_ref, session_or_run_id, expected_audience }`、`epoch_watermark`。
- **硬上限**：
  - `max_delegation_depth <= 4`（默认 `3`，交互工具链 `1`），超限返回 `ERR_DELEGATION_DEPTH_EXCEEDED`。
  - 每 `root_grant_id` 活跃后代 `max_fanout_descendants <= 64`（默认 `32`，单跳直接子级 `<= 16`），超限返回 `ERR_DELEGATION_FANOUT_EXCEEDED`。
  - 规范化 `cycle_detection_set` 基数必须严格等于 `k + 2`，任何别名环路立即返回 `ERR_DELEGATION_CYCLE_DETECTED`。

## 2. 7 维单调衰减格（Attenuation Lattice）

- **7 元组**：$A = (\text{actions}, \text{resource\_classes}, \text{ownership\_scope}, \text{applicability\_scopes}, \text{audience}, \text{purpose}, [t_{\text{nbf}}, t_{\text{exp}}])$。
- **零提权铁律**：
  - `chain_depth >= 1` 严禁通配符 `audience = *`。
  - 任一维度交集为空或时间区间倒置坍缩至 $\bot$（无条件 `DENY`）。
  - 签发期违背 $g_i.A \preceq g_{i-1}.A$ 必须返回 `ERR_ATTENUATION_VIOLATION`（严禁静默截断）。
  - 校验期归纳交集：$A_{\text{eff}}(C) = A_{\text{root}} \sqcap \bigsqcap_{i=0}^{k} g_i.A$。

## 3. 双身份防混淆代理人门禁（`I-13`）

- 跨 Agent（`C`）、Compiler（`E`）、Runtime（`F`）、Storage（`G`）边界强制携带三元身份上下文 `(acting_principal, on_behalf_of_principal, invoking_agent_ref)` 与 `caller_context_binding`。
- **权限计算铁律**：$A_{\text{permitted}} = A_{\text{acting}} \sqcap A_{\text{eff}}(C_{\text{obo}}) \sqcap A_{\text{caller\_binding}}$。
- 缺失 `on_behalf_of_principal` 返回 `ERR_CONFUSED_DEPUTY_MISSING_OBO`，上下文不匹配返回 `ERR_CALLER_CONTEXT_MISMATCH`。

## 4. 级联撤销风暴与 Fail-Closed 熔断协议

- **传播 SLA**：`revocation_propagation_sla_ms = 5000 ms`（跨区硬上限 `<= 15000 ms`，高敏/Forget 域 `<= 1000 ms`）；PEP 超时未同步自动失效委托缓存并返回 `ERR_REVOCATION_EPOCH_STALE`。
- **扇出限流与合并**：单租户 `max_epoch_bumps_per_sec = 100`，超限自动合并为租户/根级粗粒度 Epoch 推进，严禁丢弃或无界排队。
- **`REVOCATION_STORM_QUARANTINE`**：传播超 SLA、队列超水位或 `> 5%` PEP 失联时激活；熔断期所有 `chain_depth >= 1` 委托写入/导出及新委托签发一律返回 `ERR_REVOCATION_STORM_QUARANTINE`（仅保留非委托紧急 Forget/撤销管理通道，守 `I-20`）。

## 5. 可证伪红队验收门禁（`GATE-SEC15-DEL-01..06`）

- `GATE-SEC15-DEL-01`：`max_delegation_depth <= 4`、`max_fanout_descendants <= 64`、`re_delegation_allowed` 单调性及别名环路（$A \to B \to A_{\text{alias}}$）稳定返回 `ERR_DELEGATION_CYCLE_DETECTED`。
- `GATE-SEC15-DEL-02`：7 维衰减格反例矩阵中，任一维度越权放大或 `depth >= 1` 使用 `audience = *` 均 100% 返回 `ERR_ATTENUATION_VIOLATION`（零静默截断）。
- `GATE-SEC15-DEL-03`：跨 Agent B / Compiler E 混淆代理人红队测试 100% 阻断环境权限越权。
- `GATE-SEC15-DEL-04`：跨 Audience / 跨 Purpose 令牌重放返回 `ERR_CALLER_CONTEXT_MISMATCH`。
- `GATE-SEC15-DEL-05`：撤销风暴与陈旧缓存 TOCTOU 注入 100% 切入 `REVOCATION_STORM_QUARANTINE`（零 Fail-Open 委托放行）。
- `GATE-SEC15-DEL-06`：与 `#3381`/`#3382`/`#3231` 零重叠，且同变更集双语 100% 对等（`I-23`/`I-24`）。

## 6. 一手规范参考

- [IETF RFC 8693 — OAuth 2.0 Token Exchange](https://datatracker.ietf.org/doc/html/rfc8693)
- [IETF RFC 9396 — OAuth 2.0 Rich Authorization Requests](https://www.rfc-editor.org/info/rfc9396/)
- [IETF RFC 8707 — Resource Indicators for OAuth 2.0](https://www.rfc-editor.org/info/rfc8707/)
- [AWS IAM — The Confused Deputy Problem](https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html)
- [NIST SP 800-207 — Zero Trust Architecture](https://nvlpubs.nist.gov/nistpubs/specialpublications/NIST.SP.800-207.pdf)
