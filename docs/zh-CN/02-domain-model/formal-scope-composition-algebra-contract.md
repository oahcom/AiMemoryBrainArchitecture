---
document_metadata:
  domain: "domain-model"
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
        - "Issue #3539 (CM17-03)：形式化 Scope 组合半格代数与共享作用域 I-20 隔离契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3539（CM17-03）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "有界仅收窄交半格 ScopeTuple 代数、多所有者交集共享与 I-20 隔离，以及严格 ScopeRef != Grant 边界分离"
    canonical_scope_id: "domain-model/formal-scope-composition-algebra"
    canonical_scope_keywords:
      - "scope-algebra"
      - "meet-semilattice"
      - "shared-scope-quarantine"
      - "cm17-03"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/formal-scope-composition-algebra-contract.md"
    en: "docs/en/02-domain-model/formal-scope-composition-algebra-contract.md"
    zh-CN: null
  steward: "Owner B（主责：领域模型）、Owner I、Owner D、Owner E、Owner F、Owner G、Owner H"
---

# 形式化 Scope 组合半格代数与共享作用域 `I-20` 隔离契约（`CM17-03`）

- 源规范：[根级完整规范文档](../../../02-domain-model/formal-scope-composition-algebra-contract.md)
- 源文件版本：82b9a642bb712987d4313d47e143898cf5a668ed
- 英文对应：[Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope I-20 Quarantine Contract](../../en/02-domain-model/formal-scope-composition-algebra-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3539` / `CM17-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`，不引入新不变量）。

## 1. 交半格 Scope 代数与多所有者 `I-20` 隔离

- 在 `ScopeTuple`（`environment_id ∈ {prod, staging, dev, sandbox}`、`lifecycle_status ∈ {ACTIVE, QUARANTINED, REVOKED, TOMBSTONED}`）上定义有界交半格：仅允许收窄交运算（`⊓`），严禁隐式并集扩权（`⊔`）且 MUST Fail-Closed，定义 6 项 Fail-Closed 错误码（`UNRESOLVED_SCOPE`、`INCOMPATIBLE_PARENT`、`CYCLE_IN_SCOPE_ANCESTRY`、`MISSING_ENVIRONMENT_SCOPE`、`FORBIDDEN_CROSS_SCOPE_REFERENCE`、`INVALID_SCOPE_STATUS`），数值上限标 `TO_VALIDATE`（`I-22`）。
- 多所有者强制 `CONST_INTERSECTION_ONLY` 并保留不可变 `provenance_origin_owners`；任一共有人撤销或 `I-20` 遗忘围栏触发时，共享作用域及所有后代在 `propagation_sla_ms [TO_VALIDATE]` 内转入 `SHARED_SCOPE_QUARANTINED`。

## 2. 跨 Scope 白名单、`ScopeRef ≠ Grant` 与门禁（`GATE-CM17-03-01`..`06`）

- `CrossScopeReferenceAllowlistEdge` 强制单向（`CONST_UNIDIRECTIONAL`）、同环境精确匹配（`CONST_EXACT_ENV_MATCH_ONLY`）、禁传递继承（`transitive_inheritance: CONST_FALSE`）与全共有人批准；`OwnerIAuthzHandoffEnvelope` 严格分离 `ScopeRef ≠ Grant`（`DAG-TT-07`）。
- `GATE-CM17-03-01..06` 验证半格律与仅收窄、6 项错误码、`SHARED_SCOPE_QUARANTINED`、禁传递跨环境引用、`ScopeRef ≠ Grant` 交接及 `I-23`/`I-24` + `TO_VALIDATE`。
