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
      last_verification_note: "Stage-2 folded companion contract arbitrated under #4242 (SSOT-1) for release/2026-12-15; awaiting owner ratification."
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
    canonical_scope: "Layer-12 freshness precondition, acceptance provenance envelope profile, and ADR closure ledger (folded into PG2-06)"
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
- Source revision: 5e46e29e72ad3cdb65820e7f38e32cb7cd436c6f

- 契约编号：GOV-ACC-001（对应 Issue `#3428` / `PG4-06`）
- 状态：**规范性——已折叠至 `PG2-06` 的第二阶段配套契约（经 `#4242` SSOT-1 仲裁）**
- 责任人：A — Principal Integration / Architecture Governance
- 上游权威（经 `#4242` 第二阶段折叠）：`13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`（`PG2-06`，唯一规范 Layer-12 三轴状态机，Axis 3 = 证明深度）、`00-governance/schemas/verification-evidence-envelope.schema.yaml`（规范外层 `in-toto v1 + SLSA v1.0 + DSSE-v1` 信封，内嵌 `layer12_evidence.acceptance_envelope`）与 `13-engineering-decisions/decision-register.md`。

## 1. Layer-12 证据新鲜度前置条件与反洗白守卫（折叠入 `PG2-06`）

`PG2-06`（`13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}`）是 **唯一规范 Layer-12 三轴状态机**：

- **轴 1（设计成熟度 / 规范就绪度）**：`{TO_VALIDATE, DESIGN_FROZEN}`
- **轴 2（执行与证据完整性）**：`{NOT_RUN, BLOCKED, FAIL, PASS}`
- **轴 3（证明深度）**：`{UNVERIFIED, TESTED, DST_CHECKED, PROVEN}`

本配套契约**不再**定义独立第三轴或独立 24 态真值表。相反，**证据新鲜度**（`{EVIDENCE_MISSING, EVIDENCE_STALE, EVIDENCE_FRESH_VERIFIED}`）作为门控 `Axis 2 == PASS` 与 `Axis 3` 晋升的强制**前置条件**，与 `PG2-06` `AV-01..AV-06` 及 `scripts/ci/rt_verdict_v2.py`（`{FRESH, STALE}`）保持唯一一对一映射：

| 证据新鲜度前置条件 | `rt_verdict_v2` / `AV-01..AV-06` 唯一映射 | 对 `PG2-06` 三轴的 Fail-Closed 约束 |
| --- | --- | --- |
| `EVIDENCE_FRESH_VERIFIED` | `FRESH`（`AV-01..AV-06 == true`、`spec_sha_fresh == true` 且 `acceptance_envelope` 校验通过） | 满足 `Axis 2 == PASS` 与 `Axis 3` 晋升的新鲜度前置条件 |
| `EVIDENCE_STALE` | `STALE`（`AV-06 == false` 或 `spec_sha_fresh == false`） | 强制发布门禁 `BLOCKED`/`BLOCK_RELEASE`，并将 `Axis 3` 降级为 `UNVERIFIED` |
| `EVIDENCE_MISSING` | 未触发执行或证据缺失/空洞（`AV-01`、`AV-02` 或 `AV-03 == false`） | 强制 `Axis 2 == BLOCKED`（仅未触发执行时为 `NOT_RUN`）且 `Axis 3 == UNVERIFIED` |

**唯一允许发布通过的状态**为 `PG2-06` 的 `(DESIGN_FROZEN, PASS, PROVEN)` 并同时满足新鲜度前置条件 `EVIDENCE_FRESH_VERIFIED`（`AV-01..AV-06 == true`、`rt_verdict_v2 == FRESH`）；其余一切状态对发布晋升一律必须（MUST）fail-closed。强制执行三条反洗白不变量：

1. **VP-1（禁止未冻结发布通过）**：冻结前 `(TO_VALIDATE, PASS, TESTED|DST_CHECKED)` 在 `PG2-06` 中仅允许作为不可晋升的开发测试记录；发布晋升校验阶段必须（MUST）fail-closed（`BLOCKED`/`BLOCK_RELEASE`），且晋升至 `Axis 3 == PROVEN` 必须满足 `Axis 1 == DESIGN_FROZEN`。
2. **VP-2（禁止过期证据通过）**：任何携带 `EVIDENCE_STALE`（`AV-06 == false` / `rt_verdict_v2 == STALE`）的 `PASS` 声明在发布门禁处必须（MUST）fail-closed（`BLOCKED`/`BLOCK_RELEASE`），并将 `Axis 3` 降级为 `UNVERIFIED`。
3. **VP-3（禁止零执行与跳过通过）**：若 `executed_case_count == 0` 或任何必需测试用例被跳过（`AV-01 == false` 或 `AV-02 == false`），轴 2 必须（MUST）fail-closed 判为 `BLOCKED`（`NOT_RUN` 仅适用于目标 SHA 尚未触发任何执行时），新鲜度记为 `EVIDENCE_MISSING` 且 `Axis 3 == UNVERIFIED`（严禁标为 `PASS`）。

严格隔离 Layer-12 四类产物边界：`DOC-TEST-001`（规范测试目录）、`rt-evidence-ledger.md`（人工可审计证据台账）、`scripts/ci/schemas/rt_verdict_v2.schema.json`（机读三轴裁决 Schema）与 `scripts/ci/rt_verdict_v2.py` + `scripts/ci/rt_gates_provenance.py`（替代 `#4131` De-Rust 已移除之 `rt_contract.json`/`rt_gates.json` 的纯架构实时校验器），任何产物不得越权覆盖其他产物的权威域。

## 2. `AcceptanceEvidenceEnvelope` 溯源信封（`aimba.acceptance-envelope.v1`）

每条 `Axis 2 == PASS` / `EVIDENCE_FRESH_VERIFIED` 声明必须（MUST）在规范外层 `in-toto Statement v1 + SLSA v1.0 + DSSE-v1` Schema（`00-governance/schemas/verification-evidence-envelope.schema.yaml`，`additionalProperties: false`）的 `statement.predicate.layer12_evidence.acceptance_envelope` 字段中填充 `aimba.acceptance-envelope.v1` 负载，包含以下必填字段：

- `schema_version`：固定字面量 `"aimba.acceptance-envelope.v1"`
- `envelope_id`：全局唯一标识（`ENV-YYYYMMDD-<uuid8>`，正则 `^ENV-[0-9]{8}-[0-9a-f]{8}$`）
- `gate_id`：目标门禁或 RT 编号
- `subject_commit_sha`：被评估的精确 40 位十六进制提交 SHA
- `evaluated_artifact_digests`：非空 `{path, sha256}` 摘要数组
- `case_counts`：`{total, executed, passed, failed, skipped}`，且 `PASS` 要求 `executed >= 1`、`failed == 0` 且 `skipped == 0`
- `hardware_workload_profile`：符合 `I-22` 的必填硬件与负载溯源对象（`{profile_id, hardware_spec, workload_spec}`）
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
| `GATE-GOV-ACC-01` | 强制 `PG2-06` 三轴值域（`设计成熟度 × 执行完整性 × 证明深度`）及唯一发布通过态 `(DESIGN_FROZEN, PASS, PROVEN)` 并附带 `EVIDENCE_FRESH_VERIFIED`（`AV-01..AV-06 == true`、`rt_verdict_v2 == FRESH`）。 | 硬失败 |
| `GATE-GOV-ACC-02` | 阻断 VP-1（禁止 `TO_VALIDATE + PASS` 发布晋升及未冻结状态晋升 `PROVEN`）与 VP-2（`EVIDENCE_STALE` / `AV-06 == false` 强制 `BLOCKED`/`BLOCK_RELEASE` 并将轴 3 降级为 `UNVERIFIED`）。 | 硬失败 |
| `GATE-GOV-ACC-03` | 强制 VP-3（`executed == 0` 或任何必需用例被跳过均依 `AV-01`/`AV-02` 强制轴 2 `BLOCKED`，仅未触发执行时为 `NOT_RUN`，新鲜度为 `EVIDENCE_MISSING` 且轴 3 为 `UNVERIFIED`）。 | 硬失败 |
| `GATE-GOV-ACC-04` | 依据 `00-governance/schemas/verification-evidence-envelope.schema.yaml` 校验 `layer12_evidence.acceptance_envelope`（`aimba.acceptance-envelope.v1`）必填字段，含 `I-22` `hardware_workload_profile`、40 位 `subject_commit_sha`、非空 `evaluated_artifact_digests` 与 `case_counts`。 | 硬失败 |
| `GATE-GOV-ACC-05` | 强制六值 ADR `current_status`、`is_blocked` 与阻断项四项闭环字段。 | 硬失败 |
| `GATE-GOV-ACC-06` | 将未闭环 Phase-1 阻断 ADR 映射至轴 2 `BLOCKED` 并保护四产物边界。 | 硬失败 |

不变量边界：顶层架构不变量严格冻结于 `I-01..I-24`，禁止新增任何未登记的第 25 号不变量。
