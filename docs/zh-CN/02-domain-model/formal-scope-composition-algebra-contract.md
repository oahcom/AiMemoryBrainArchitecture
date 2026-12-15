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
  steward: "Architecture Governance"
---

# 形式化 Scope 组合半格代数与共享作用域 `I-20` 隔离契约（`CM17-03`）

- 源规范：[根级完整规范文档](../../../02-domain-model/formal-scope-composition-algebra-contract.md)
- 源文件版本：1fe4aa18a9dbfdf1688373e710a0ef20ad8881e7
- 英文对应：[Formal Scope Composition Meet-Semilattice Algebra and Shared-Scope I-20 Quarantine Contract](../../en/02-domain-model/formal-scope-composition-algebra-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3539` / `CM17-03` 的 Stage-1 Pure-Arch 规范契约；绑定 `I-13`、`I-20`、`I-22`、`I-23`、`I-24`，不引入新不变量）。

## 1. `FormalScopeLatticeAndHierarchyContract`（`I-13`、`I-22`）

- **有界交半格（对齐 `02-domain-model/scope-and-permission-model.md` §3–§4 多父菱形 DAG）**：在 `ScopeTuple { scope_id, scope_kind, owner_ids, parent_scope_ids（多父 DAG 权威字段；单父简写别名 parent_scope_id 可选）, ancestry_dag_refs, environment_scope { environment_kind, environment_identity, tenant_or_project_scope_id, environment_version }, lifecycle_status ∈ {ACTIVE, QUARANTINED, REVOKED, TOMBSTONED} }` 上定义 `(S, <=, meet, bottom)`。与 `scope-and-permission-model.md` §3–§4 严格一致：`Tenant` 不是独立 `ScopeKind`，租户标识由 `environment_scope.tenant_or_project_scope_id` 承载；`Environment` 为开放式可扩展域（`environment_kind` + `environment_identity`，`prod`/`staging`/`dev`/`sandbox` 仅为示例而非封闭四值枚举）；`environment_version` 为必选非空版本锚点（缺失、为空或未版本化必须（MUST）以 `UNVERSIONED_ENVIRONMENT_SCOPE` Fail-Closed 拒绝）。
- **所有权作用域基数边界（Phase 1 单一所有权 vs. Phase 2 多所有权扩展边界）**：
  - **Phase 1（`Candidate` 契约与既有单一所有权基线对齐）**：锚定于 `02-domain-model/scope-and-permission-model.md` §5.1、§14 已决定的资产级单一所有权基线（本形式化 `ScopeTuple` 代数契约本身——含 `|owner_ids| == 1`、仅收窄交半格组合 `⊓` 及必选 `environment_version`——在正式冻结与 ADR 签批前仍保持 `Under-Review` / `Candidate`，且 `02-domain-model/phase-1-domain-model-freeze.md` §7 保持 `Scope algebra：OPEN`），每条规范 Memory 资产在其声明的 Scope 引用中必须（MUST）显式指定**且仅指定一个**所有权 Scope。另行定义，`ScopeTuple` 上的 `owner_ids` 表示绑定于该所有权指定 Scope 的共有人集合：缺失所有权指定 Scope 引用或 `owner_ids` 为空（`|owner_ids| == 0`）时必须（MUST）以 `UNRESOLVED_SCOPE` Fail-Closed 拒绝；声明多个所有权指定 Scope 引用（`> 1`）或 Phase 1 多所有者 `ScopeTuple`（`|owner_ids| > 1`）时必须（MUST）以 `FORBIDDEN_CROSS_SCOPE_REFERENCE` Fail-Closed 拒绝；Phase 1 跨方协作必须通过 `09-security-governance` 显式授权。
  - **Phase 2（`CANDIDATE`，多所有权扩展边界）**：多所有者共享作用域（`2 <= |owner_ids| <= max_co_owners_per_shared_scope [TO_VALIDATE]`）严格限定于 Phase 2 的 §2（`MultiOwnerSharedScopeCompositionContract`），强制仅交集语义（`CONST_INTERSECTION_ONLY`）、不可变 `provenance_origin_owners` 及单所有者 `I-20` 隔离。
- **仅收窄组合（Phase 1 目标 `Candidate` 规范；正式冻结/ADR 签批前保持 `Scope algebra: OPEN`）**：在本 `Under-Review` / `Candidate` 契约的 Phase 1 目标候选规范下，作用域组合仅支持交运算（`⊓`，收窄）；严禁隐式并集扩权（`⊔`）且 MUST Fail-Closed。因本契约尚未正式冻结或经 ADR 签批（`decision_status: Under-Review`、`verification_status: Unverified`、`canonical_status: Candidate`），`02-domain-model/phase-1-domain-model-freeze.md` §7（第 373 行）在正式冻结批准前仍保持 `Scope algebra：OPEN`（涵盖本 Phase 1 目标子集以及更广泛的 Phase 2/广义作用域代数扩展）。
- **第 02/09 层规范错误码对齐（7 项代数子码）**：外部线缆/门禁拒绝必须（MUST）返回 `scope-and-permission-model.md` 与 `09-security-governance` 的规范错误码，并将 7 项代数诊断子码 1:1 映射为结构化子原因：`SCOPE_INVALID`（`UNRESOLVED_SCOPE`、`INCOMPATIBLE_PARENT`、`MISSING_ENVIRONMENT_SCOPE`、`INVALID_SCOPE_STATUS`）、`SCOPE_CYCLE_DETECTED`（`CYCLE_IN_SCOPE_ANCESTRY`）、`UNVERSIONED_ENVIRONMENT_SCOPE`（`UNVERSIONED_ENVIRONMENT_SCOPE`）及 `SCOPE_DENIED`（`FORBIDDEN_CROSS_SCOPE_REFERENCE`）。
- **边界上限（`I-22`）**：`max_co_owners_per_shared_scope [TO_VALIDATE]` 与 `max_ancestry_depth [TO_VALIDATE]`。

## 2. `MultiOwnerSharedScopeCompositionContract`（`I-20`）

- **仅交集语义**：在多共有人之间强制 `CONST_INTERSECTION_ONLY`；粘性 `provenance_origin_owners` 随每条派生记录不可变传递。
- **单所有者撤销与 `I-20` 遗忘围栏**：任一单一共有人撤销或 `I-20` ForgetFence 触发时，共享作用域及全部后代作用域 MUST 在 `propagation_sla_ms [TO_VALIDATE]` 内立即转入 `SHARED_SCOPE_QUARANTINED`，严禁通过共享作用域持久化绕过单所有者 `I-20` 擦除。

## 3. `CrossScopeReferenceAndInheritanceBoundaryContract`（`I-13`）

- **显式白名单边**：`CrossScopeReferenceAllowlistEdge` 强制 `CONST_UNIDIRECTIONAL`、`CONST_EXACT_ENV_MATCH_ONLY`、`transitive_inheritance: CONST_FALSE` 与强制全体共有人批准。
- **Owner B ↔ Owner I 边界（`ScopeRef ≠ Grant`）**：`OwnerIAuthzHandoffEnvelope` 将 Owner B 领域作用域适用性与 Owner I 策略 DSL 求值、`PermissionEpoch` 围栏及祖先 Deny 上限（`DAG-TT-07`）清晰隔离。

## 4. 可证伪验收门禁（`GATE-CM17-03-01`..`06`）

- `GATE-CM17-03-01`：半格运算满足结合律、交换律、幂等律及仅收窄（`⊓`）；隐式扩权（`⊔`）Fail-Closed。
- `GATE-CM17-03-02`：全部 7 项 Fail-Closed 错误码以严格互斥的确定性条件触发：未知/缺失/不可解析 `scope_id` 或零所有权（`|owner_ids| == 0` 或缺失所有权指定 Scope 引用）触发 `UNRESOLVED_SCOPE`；已解析 `ScopeTuple` 的不兼容 `parent_scope_id` 或父子不匹配触发 `INCOMPATIBLE_PARENT`；循环 `ancestry_path` 或自环父级触发 `CYCLE_IN_SCOPE_ANCESTRY`；缺失必选 `environment_id` 触发 `MISSING_ENVIRONMENT_SCOPE`；缺失/为空/未版本化 `environment_version` 触发 `UNVERSIONED_ENVIRONMENT_SCOPE`；越界跨作用域引用（非白名单、传递跳、跨环境、多个所有权指定 Scope 引用 `> 1` 或 Phase 1 多所有者 `|owner_ids| > 1`）触发 `FORBIDDEN_CROSS_SCOPE_REFERENCE`；已解析 `ScopeTuple` 的非 `ACTIVE` 或未识别 `lifecycle_status`（`QUARANTINED`、`REVOKED`、`TOMBSTONED` 或未知状态）触发 `INVALID_SCOPE_STATUS`（与 `UNRESOLVED_SCOPE` 严格互斥）。
- `GATE-CM17-03-03`：单共有人撤销或 `I-20` ForgetFence 将共享作用域及后代转入 `SHARED_SCOPE_QUARANTINED`，零绕过。
- `GATE-CM17-03-04`：`CrossScopeReferenceAllowlistEdge` 拒绝传递跳（`A->B->C`）与跨环境（`prod <-> staging/dev/sandbox`）引用。
- `GATE-CM17-03-05`：`OwnerIAuthzHandoffEnvelope` 保持严格 `ScopeRef ≠ Grant` 分离并将策略/Deny 上限执行委托给 Owner I（`I-13`）。
- `GATE-CM17-03-06`：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及 `TO_VALIDATE` 数值上限（`I-22`）通过验证。
