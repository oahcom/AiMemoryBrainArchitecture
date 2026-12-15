---
document_metadata:
  steward: "Architecture Governance"
  domain: testing-acceptance
  role: normative-standard
  bilingual_counterpart:
    source: "13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Initial normative contract authored for release/2026-12-10; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Layer-12 three-axis acceptance truth table, provenance envelope, and ADR closure ledger"
    canonical_scope_id: "testing-acceptance/three-axis-provenance-adr-closure"
    canonical_scope_keywords:
      - three-axis-acceptance
      - provenance-envelope
      - adr-closure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# 三轴验收溯源与 ADR 闭环治理契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md](../../../13-engineering-decisions/three-axis-acceptance-provenance-and-adr-closure-contract.md)
- Source revision: 9e62cf67908591fcba2094603ab1c8d60a53683f

- 契约编号：GOV-ACC-001（对应 Issue `#3428` / `PG4-06`）
- 状态：**规范性——零碰撞第一阶段契约**
- 责任人：A — Principal Integration / Architecture Governance
- 上游回链（第二阶段延后折叠）：`00-governance/layer-12-testing-and-acceptance-governance.md`、`13-engineering-decisions/decision-register.md`

## 1. Layer-12 三轴 24 态验收真值表

所有 Layer-12 验收门禁裁决必须（MUST）由三个正交轴组成的三元组表达（共 `2 x 4 x 3 = 24` 种状态）：

- **轴 1（设计成熟度）**：`{TO_VALIDATE, DESIGN_FROZEN}`
- **轴 2（执行裁决）**：`{NOT_RUN, BLOCKED, FAIL, PASS}`
- **轴 3（证据新鲜度）**：`{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}`

**唯一允许发布通过的状态**为 `(DESIGN_FROZEN, PASS, EVIDENCE_FRESH_VERIFIED)`，其余 23 种状态对发布晋升一律必须（MUST）fail-closed。强制执行三条反洗白不变量：

1. **VP-1（禁止未冻结通过）**：`(TO_VALIDATE, PASS, *)` 属非法状态，校验阶段必须（MUST）直接拒绝。
2. **VP-2（禁止过期证据通过）**：`(*, PASS, EVIDENCE_STALE)` 必须（MUST）将有效发布结论降级为 `FAIL`。
3. **VP-3（禁止零执行通过）**：若 `executed_case_count == 0` 或全部用例被跳过，轴 2 必须（MUST）为 `NOT_RUN` 且轴 3 必须（MUST）为 `EVIDENCE_MISSING`（严禁标为 `PASS`）。

严格隔离 Layer-12 四类产物边界：`DOC-TEST-001`（规范测试目录）、`rt-evidence-ledger.md`（人工可审计证据台账）、`scripts/ci/schemas/rt_verdict_v2.schema.json`（机读三轴裁决 Schema）与 `scripts/ci/rt_verdict_v2.py` + `scripts/ci/rt_gates_provenance.py`（替代 `#4131` De-Rust 已移除之 `rt_contract.json`/`rt_gates.json` 的纯架构实时校验器），任何产物不得越权覆盖其他产物的权威域。

## 2. `AcceptanceEvidenceEnvelope` 溯源信封（`aimba.acceptance-envelope.v1`）

每条 `EVIDENCE_FRESH_VERIFIED` 声明必须（MUST）绑定可验证的 `AcceptanceEvidenceEnvelope`，包含以下必填字段：

- `schema_version`：固定字面量 `"aimba.acceptance-envelope.v1"`
- `envelope_id`：全局唯一标识（`ENV-YYYYMMDD-<uuid8>`）
- `gate_id`：目标门禁或 RT 编号
- `subject_commit_sha`：被评估的精确 40 位十六进制提交 SHA
- `evaluated_artifact_digests`：非空 `{path, sha256}` 摘要数组
- `case_counts`：`{total, executed, passed, failed, skipped}`，且 `PASS` 要求 `executed > 0`
- `hardware_workload_profile`：符合 `I-22` 的必填硬件与负载溯源描述
- `verifier_identity`：执行器或审查者身份标识
- `issued_at_utc`：RFC 3339 UTC 时间戳

## 3. `decision-register.md` 闭环台账与 Phase-1 硬阻断

`13-engineering-decisions/decision-register.md` 中的每条登记必须（MUST）声明封闭六值枚举 `current_status`（`{NOT_CREATED, INDEX_ONLY, CANDIDATE, ACCEPTED, WITHDRAWN, SUPERSEDED}`）以及布尔值 `is_blocked`。

当 Phase-1 必需决策满足 `is_blocked == true` 或 `current_status` 处于 `{NOT_CREATED, INDEX_ONLY, CANDIDATE}` 时，必须（MUST）同时补齐四项闭环字段：

1. `blocking_release_phase`（如 `Phase-1`）
2. `target_adr_path`（位于 `13-engineering-decisions/adr/` 下的规范目标 ADR 路径）
3. `unblock_precondition`（可验证的解阻前置条件）
4. `escalation_owner`（实名人类升级责任人）

任何未闭环的 Phase-1 阻断性 ADR 必须（MUST）将 Layer-12 轴 2 置为 `BLOCKED`，在达到 `current_status == ACCEPTED` 且 `is_blocked == false` 前禁止发布放行。

## 4. 机器可验证验收门禁（`GATE-GOV-ACC-01..06`）

| 门禁编号 | 校验规则 | 失败处置 |
| --- | --- | --- |
| `GATE-GOV-ACC-01` | 强制三轴 24 态值域及唯一通过态 `(DESIGN_FROZEN, PASS, EVIDENCE_FRESH_VERIFIED)`。 | 硬失败 |
| `GATE-GOV-ACC-02` | 阻断 VP-1（`TO_VALIDATE + PASS`）与 VP-2（`EVIDENCE_STALE + PASS`）。 | 硬失败 |
| `GATE-GOV-ACC-03` | 强制 VP-3（`executed == 0` 必须为 `NOT_RUN` + `EVIDENCE_MISSING`）。 | 硬失败 |
| `GATE-GOV-ACC-04` | 校验 `AcceptanceEvidenceEnvelope` v1 必填字段及 `I-22` `hardware_workload_profile`。 | 硬失败 |
| `GATE-GOV-ACC-05` | 强制六值 ADR `current_status`、`is_blocked` 与阻断项四项闭环字段。 | 硬失败 |
| `GATE-GOV-ACC-06` | 将未闭环 Phase-1 阻断 ADR 映射至轴 2 `BLOCKED` 并保护四产物边界。 | 硬失败 |

不变量边界：顶层架构不变量严格冻结于 `I-01..I-24`，禁止新增任何未登记的第 25 号不变量。
