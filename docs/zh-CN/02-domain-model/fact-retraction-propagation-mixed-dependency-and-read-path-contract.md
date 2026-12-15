---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      last_verification_note: "02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md 的中文双语镜像（Issue #3761 / CM19-01）。"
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
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    en: "docs/en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md"
    zh-CN: null
---
# FactRevision 撤回传播、混合依赖语义与读路径行为契约（Wave CM19-01）
- 文档 ID：DOMAIN-CM19-01
- 状态：Draft / Candidate（Issue #3761 的 Stage 1 独立规范）
- 源规范: [02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md](../../../02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- 源版本: 27c9831c59c250174d144d446413e244add20957
- 对应英文：[FactRevision Retraction Propagation, Mixed-Dependency Semantics & Read-Path Behavior Contract (Wave CM19-01)](../../en/02-domain-model/fact-retraction-propagation-mixed-dependency-and-read-path-contract.md)
- 主责 Owner：Owner B（Domain Model）
- 协同 Owner：Owner D（Memory Brain / Governance / ForgetFence）、Owner F（Memory Runtime）、Owner G（Storage / Context）、Owner I（Security / Auth / Isolation）
- 关联不变量：`I-04`、`I-05`、`I-13`、`I-14`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`
## 1. 作用域、基线锚点与故障模式
### 1.1 基线锚点（`origin/release/2026-12-11 @ acf223d17`）
- `02-domain-model/phase-2-domain-extension.md` §3.2、§3.16、§8（`B-P2-XO-01`）与 §9（`B-P2-XO-02`）：`OWNER-DECISION-FACT-RETRACTION-001` 选定方案 3（追加 `FactOutcome::Revoked` 后继修订），但显式留下四项未定义语义（Trigger、Scope、Mixed Dependencies、Read-Path Behavior），并在 `D`/`I` 交接边界遗留 `pending_i()` / `pending_d()` 占位窗口。
- `02-domain-model/domain-model-overview.md` §3.15、§3.16 与 §8.1：合取（conjunctive）共享 Fact 可见性规则当前仅针对 `Forget` 写成，缺失「固定 `ClaimRevision` 已 `Retracted` 但撤回后继尚未提交」的读路径隔离语义。
- 严格非重叠边界：本契约不重复 `CM18-02`（`#3657` Claim 恢复与置信度校准）或 `SEC19-06`（`#3586` 静默恢复安全），专攻收口 `OWNER-DECISION-FACT-RETRACTION-001` 四项语义及 `D`/`I` 交接边界，零 `crates/**` 修改。
### 1.2 解决的生产故障模式
1. **FM-01（陈旧 Fact 持续可服务）**：固定 `ClaimRevision` 已 `Retracted`，但因缺乏受权传播与合取读路径隔离，导致 `F`/`G` 继续对外返回已失支撑的 `FactRevision`（`I-04`、`I-14`）。
2. **FM-02（混合依赖部分撤回泄露）**：`FactRevision` 固定多条 `ClaimRevisionRef` 仅部分撤回时，缺乏 `ANY_PINNED_RETRACTED` / `ATTESTATION_REQUIRED_SUBSET` / `ALL_PINNED_RETRACTED` 策略导致实现自行放行或原地删引脚（`I-05`、`I-14`）。
3. **FM-03（无鉴权自动传播绕过 `I`/`D`）**：后台监听器直接写入 `Revoked` 或沿用 `pending_i()` / `pending_d()` 占位符，绕过 Owner I 授权权威与 Owner D 规范提交（`I-13`、`I-16`）。
4. **FM-04（混淆 `Retraction` 与 `Forget`）**：物理清除 `Revoked` 修订会摧毁历史审计链（`I-05`、`I-14`），而将 `Forget` 降级为 `Revoked` 会在历史审计路径泄露已遗忘数据（`I-20`）。
---
## 2. `FactRevocationPropagationEnvelope`（触发器与 `D`/`I` 交接）
### 2.1 受权触发器分类
- 每次撤回传播请求必须（MUST）携带显式 `FactRevocationPropagationEnvelope`，包含：
  - `trigger_kind` ∈ `{EXPLICIT_ATTESTOR_CALL, GOVERNED_STEWARD_WORKFLOW, SCHEDULED_RECONCILIATION_AGENT}`。
  - `trigger_actor_ref`：经校验的类型化主体/代理身份。
  - `triggering_claim_revisions[]`：非空的已撤回 `ClaimRevisionRef` 列表。
- 任何无鉴权自动推理或监听器直接变更必须（MUST）Fail-Closed 拒绝（`ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`）。
### 2.2 强制 Owner I 与 Owner D 绑定
- `authority_binding.authorization_decision_ref`：必须（MUST）指向有效的非占位 Owner I `AuthorizationDecisionRef`；任何 `pending_i()` 占位符必须（MUST）Fail-Closed 拒绝（`ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`）。
- `canonical_commit_binding`：
  - `canonical_commit_ref`：必须（MUST）指向有效的 Owner D 规范提交（拒绝 `pending_d()`）。
  - `expected_aggregate_revision`：针对可变 `Fact` 聚合单调 `aggregate_revision` 的乐观 CAS 校验（与 `phase-1-domain-model-freeze.md` §Bug-03 及 `ADR-001` 对齐；严禁将 `FactRevisionRef` 用作 CAS Token，其仅可作为只读血缘指针 `superseded_fact_revision_ref` 携带）；不匹配必须（MUST）返回 `ERR_FACT_REV_HEAD_CAS_CONFLICT`。
  - `operation_id`：幂等键；同载荷重试必须（MUST）幂等返回已提交后继，同 `operation_id` 异载荷必须（MUST）Fail-Closed 拒绝。
- 依据 `epistemic-and-temporal-semantics.md` §2.1，后续 `ReinstatementLink` 严禁（MUST NOT）自动复活已提交的 `FactOutcome::Revoked` `FactRevision`；重建需发布新的受证 `FactRevision`。
---
## 3. `FactMixedDependencyDispositionContract`（作用域与混合依赖）
### 3.1 不可变性与互斥子集划分
- 撤回后继 `FactRevision` 必须（MUST）字节级完整保留原 `pinned_claim_revision_refs`。
- 严禁添加可变 `retracted: bool` 字段或原地删除 `pinned_claim_revision_refs` 条目（`ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`）。
- 后继必须（MUST）将 `pinned_claim_revision_refs` 划分为互斥且并集全覆盖的两个子集：
  - `retracted_dependency_subset_refs`
  - `surviving_dependency_subset_refs`
- 若交集非空或并集不等于原 `pinned_claim_revision_refs`，必须（MUST）Fail-Closed 拒绝（`ERR_FACT_REV_SUBSET_PARTITION_INVALID`）。
### 3.2 处置策略
上述三类策略均具体落位 `phase-1-domain-model-freeze.md` §Bug-03 与 `ADR-001` §2.3 规则（满足 Attestation 要求的剩余独立有效支撑归零 -> `UNSUPPORTED`；仍保留 `>= 1` 条满足 Attestation 要求的独立有效支撑 -> `REASSESSMENT_REQUIRED`）：
1. `ANY_PINNED_RETRACTED`（默认 Fail-Closed 合取依赖）：全部固定 `ClaimRevisionRef` 构成单一合取支撑前提；任一固定 `ClaimRevisionRef` 撤回即导致满足 Attestation 要求的剩余独立有效支撑归零，必须（MUST）将可变 `Fact` 聚合退出 `ACTIVE` 可见性并转入 `UNSUPPORTED`（不可见）；随后仅经单独显式授权的治理撤回决策可将 `UNSUPPORTED -> INVALIDATED` 并追加 `FactOutcome::Revoked`。
2. `ATTESTATION_REQUIRED_SUBSET`：要求原 Attestation 预声明 `required_subset_refs`。任一必需成员撤回即导致满足 Attestation 要求的剩余独立有效支撑归零，必须（MUST）将可变 `Fact` 聚合转入 `UNSUPPORTED`（经显式治理撤回方转 `INVALIDATED` 并追加 `FactOutcome::Revoked`）；仅辅助引脚撤回仍保留 `>= 1` 条满足 Attestation 要求的独立有效支撑，必须（MUST）将可变 `Fact` 聚合生命周期状态置为 `REASSESSMENT_REQUIRED`（仅属聚合状态；严禁在不可变 `FactRevision` 上引入 `FactOutcome::ReassessmentRequired`）。
3. `ALL_PINNED_RETRACTED`（仅限析取独立证据组）：部分撤回仍保留 `>= 1` 条独立有效支撑 `ClaimRevisionRef`，必须（MUST）将可变 `Fact` 聚合生命周期状态置为 `REASSESSMENT_REQUIRED`（绝不静默维持 `ACTIVE`，且不引入 `FactOutcome::ReassessmentRequired`）；全部撤回（独立有效支撑归零）必须（MUST）将可变 `Fact` 聚合转入 `UNSUPPORTED`，再经显式治理撤回决策转入 `INVALIDATED` 并追加 `FactOutcome::Revoked`。
---
## 4. `FactReadPathEvaluationContract`（读路径隔离）
### 4.1 读模式分离
- `ACTIVE_SERVING`：必须（MUST）仅返回 `SERVABLE_ACTIVE` 修订。任何判定为 `SUPPRESSED_REVOKED`、`QUARANTINED_REASSESSMENT_REQUIRED`、`PENDING_PROPAGATION_QUARANTINED`、`SUPPRESSED_FORGOTTEN` 或 `DENIED_UNAUTHORIZED` 的修订必须（MUST）排除。
- `HISTORICAL_AUDIT`（仅限受权审计主体）：可（MAY）返回 `SUPPRESSED_REVOKED`（含原修订、后继及撤回理由）、`QUARANTINED_REASSESSMENT_REQUIRED` 与 `PENDING_PROPAGATION_QUARANTINED`，但严禁（MUST NEVER）返回 `SUPPRESSED_FORGOTTEN` 或 `DENIED_UNAUTHORIZED`（`ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`，守卫 `I-20` 与 `I-13`）。
### 4.2 传播待决隔离与版本固定
- 在传播待决窗口内（后继 `FactRevision` 提交前），`ACTIVE_SERVING` 必须（MUST）对固定 `ClaimRevisionRef` 执行实时合取校验：若任一必需固定 `ClaimRevision` 已 `Retracted`，读路径必须（MUST）将其裁定为 `PENDING_PROPAGATION_QUARANTINED` 并屏蔽，但不得私自写回 `Revoked`。
- Owner G 按精确 `FactRevisionRef` 读取历史 `ContextVersion` 时，读路径严禁（MUST NOT）静默漂移至最新头。
- 未校准的实时合取校验 P99 延迟开销与传播待决窗口上限均显式标记 `[TO_VALIDATE]`（`I-22`）。
---
## 5. Fail-Closed 错误码与可证伪验收门禁
### 5.1 核心错误码
- `ERR_FACT_REV_UNAUTHENTICATED_AUTO_PROPAGATION`
- `ERR_FACT_REV_PLACEHOLDER_AUTHORITY_REJECTED`
- `ERR_FACT_REV_INPLACE_MUTATION_FORBIDDEN`
- `ERR_FACT_REV_SUBSET_PARTITION_INVALID`
- `ERR_FACT_REV_HEAD_CAS_CONFLICT`
- `ERR_FACT_REV_FORGOTTEN_AUDIT_LEAK_BLOCKED`
### 5.2 六条可证伪验收门禁
- `GATE-CM19-01-01`：无鉴权自动触发及携带 `pending_i()` / `pending_d()` 占位符的撤回传播 100% Fail-Closed 拒绝。
- `GATE-CM19-01-02`：三类混合依赖策略（`ANY_PINNED_RETRACTED`、`ATTESTATION_REQUIRED_SUBSET`、`ALL_PINNED_RETRACTED`）正负向量全通过，`pinned_claim_revision_refs` 字节级不可变且零 `retracted: bool` 变更。
- `GATE-CM19-01-03`：传播待决窗口内，`ACTIVE_SERVING` 对已撤回固定依赖 100% 返回 `PENDING_PROPAGATION_QUARANTINED` 屏蔽，零陈旧泄露。
- `GATE-CM19-01-04`：`HISTORICAL_AUDIT` 完整可读 `SUPPRESSED_REVOKED`（含完整溯源），而 `SUPPRESSED_FORGOTTEN` 100% 不可读（`Retraction != Forget`）。
- `GATE-CM19-01-05`：重复 `operation_id` 同载荷重试幂等返回原后继，异载荷触发冲突拒绝；`ReinstatementLink` 永不自动复活 `Revoked`。
- `GATE-CM19-01-06`：Stage 1 独立规范及 `docs/{en,zh-CN}/` 双语镜像满足 `I-23`/`I-24` 对等，未校准延迟/窗口阈值均标 `[TO_VALIDATE]`（`I-22`）。
