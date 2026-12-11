---
document_metadata:
  domain: "security-governance"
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
        - "Issue #3634 (PG6-06)：跨仓库策略继承 SHA 锁定、LIMITATION 自动重开触发器与形式化/DST 一致性基线契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3634（PG6-06）的规范契约中文镜像；下游运行时与 DST 一致性验证仍为 OPEN/Unverified。"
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
    canonical_scope: "不可变 40 位 SHA 跨仓库策略继承清单、禁 P0 豁免与 RTG-01..05 自动重开触发器，以及形式化验证与 DST 硬分离基线"
    canonical_scope_id: "security-governance/cross-repo-policy-inheritance-dst-reopen-triggers"
    canonical_scope_keywords:
      - "policy-inheritance"
      - "reopen-triggers"
      - "dst-conformance"
      - "pg6-06"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md"
    en: "docs/en/00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md"
    zh-CN: null
  steward: "Owner A（主责：发布治理）、Owner C、Owner D、Owner F、Owner G、Owner H、Owner I"
---
# 跨仓策略继承 SHA 锚定、`LIMITATION` 重开触发器与形式化/DST 一致性基线契约（`PG6-06`）
- 源规范：[根级完整规范文档](../../../00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md)
- 源文件版本：d5116f8efd74c2a08e6dc3299f70138c3c3a437e
- 英文对应：[Cross-Repo Policy Inheritance SHA Pinning, `LIMITATION` Reopen Triggers, and Formal/DST Conformance Baseline Contract](../../en/00-governance/cross-repo-policy-inheritance-dst-conformance-and-reopen-trigger-contract.md)
> **状态**：`Under-Review` / `Unverified`（Issue `#3634` / `PG6-06`）；主责 `Owner A`，会签 `Owner C, D, F, G, H, I`；绑定 `I-16, I-20, I-22, I-23, I-24`（严格限定 `I-01..I-24`，`0 crates/**`）。
## 1. 权威性、范围与两阶段集成边界
1. **Stage-1 独立落地**：零碰撞独立契约及 EN/zh-CN 镜像。**Stage-2 延后回链**：`00-governance/templates/repository-policy-inheritance.md`、`00-governance/reports/bilingual-baseline-remediation-report.md`（`F-02`）、`00-governance/architecture-document-management-policy.md`（`historical-archive@1` 与全树诚实性）、`13-engineering-decisions/architecture-freeze-v3-contract.md`（冻结与运行时验收分离）。
2. **零重叠委托**：既有治理基线委托 `PG3-01 (#3396)`、`PG3-02 (#3397)`、`PG3-06 (#3401)`、`PG4-01`。
## 2. `CrossRepoPolicyInheritanceManifestV1`
继承策略的下游仓库 MUST 发布 `CrossRepoPolicyInheritanceManifestV1`；任何缺项、畸形或弱化企图 MUST 失败封闭：
- `schema_version`（MUST 等于 `"CrossRepoPolicyInheritanceManifestV1"`）；`upstream_repo`（`oahcom/AiMemoryBrainArchitecture`）；`upstream_branch`（`^origin/release/[0-9]{4}-[0-9]{2}-[0-9]{2}$`，仅作谱系标识，MUST NOT 单独用作可变锚点）。
- `pinned_commit_sha`（`^[0-9a-f]{40}$`；严禁浮动分支/短 SHA/Tag/`HEAD` -> `ERR_GOV_INHERIT_UNPINNED_REF`）。
- `bound_assets`（非空 `{path, sha256, mode}`：规范化相对路径，禁 `..`/绝对路径/符号链接逃逸，64 位小写 hex `sha256`，`mode: "STRICT_READONLY"` -> `ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH`）。
- `override_policy`（`"DENY_WEAKENING"`：可收紧但 MUST NEVER 弱化/跳过/禁用上游门禁 -> `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`）。
- `archive_profile`（MUST 等于 `"historical-archive@1"`）；`as_of_utc`（`YYYY-MM-DDTHH:MM:SSZ`，超 `max_as_of_age_hours [TO_VALIDATE]` -> `ERR_GOV_INHERIT_STALE_AS_OF`）；`max_upstream_lag_days`（整数 `[TO_VALIDATE]` -> `ERR_GOV_INHERIT_LAG_EXCEEDED`）。
- `full_tree_unverified_honesty`（`"EXPLICIT_NOT_VERIFIED"` | `"FULL_TREE_VERIFIED"`）：未全树扫描时 MUST 声明 `"EXPLICIT_NOT_VERIFIED"`；声明 `"FULL_TREE_VERIFIED"` MUST 附 `full_tree_scan_evidence {scanned_commit_sha, scan_scope, verifier_digest, scanned_at_utc}` 且 `scanned_commit_sha == pinned_commit_sha`（否则 `ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH`）。
## 3. `LimitationAndReopenTriggerStateMachineV1`
### 3.1 封闭状态集、不可变记录绑定与防自豁免规则
- **封闭状态**：`OPEN | LIMITATION_CANDIDATE | LIMITATION_BOUNDED | REOPENED_BLOCKING | CLOSED_VERIFIED`。稳定 `limitation_record_id`、不可变 `record_revision_sha256`（含严重度、受限范围、缓解措施、排除路径、`baseline_security_digest`）与 `severity`（`P0 | P1 | P2 | P3`）。任何修改均作废既有审批。
- **禁止 P0 降级**：`forbid_p0_as_limitation: true`。`P0` MUST NOT 进入 `LIMITATION_CANDIDATE`/`LIMITATION_BOUNDED`；缺失或不一致严重度 MUST 失败封闭（`ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`）。
- **`LIMITATION_BOUNDED` 三项前提**：(1) `bounded_impact_scope`（爆炸半径与不可行修复路径排除理由），(2) `verifiable_mitigation`（可机检护栏），(3) `expiry_review_window_days [TO_VALIDATE]` + `expires_at_utc`（禁止永久豁免）。
- **三方独立双签**：`Owner A`（`approver_owner_a`）与 `Owner I`（`approver_owner_i`）联合签署且均不同于 `proposer_principal`：`len({proposer_principal, approver_owner_a, approver_owner_i}) == 3`，绑定同一 `(limitation_record_id, record_revision_sha256)`（违背 -> `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`）。
### 3.2 允许的状态迁移（失败封闭）
未列出迁移 MUST 失败封闭拒绝：`OPEN -> LIMITATION_CANDIDATE`（`severity != P0`，不可变 `record_revision_sha256`）；`OPEN -> CLOSED_VERIFIED`（第三方复验）；`LIMITATION_CANDIDATE -> LIMITATION_BOUNDED`（终审重验 `severity != P0` + 三前提 + `len==3` + 零活跃 `RTG-01..05`）；`LIMITATION_CANDIDATE -> OPEN`（驳回/升级 P0/可修复）；`LIMITATION_BOUNDED -> REOPENED_BLOCKING`（任一 `RTG-01..05` 触发或求值失败封闭）；`LIMITATION_BOUNDED -> CLOSED_VERIFIED`（根治并验证）；`REOPENED_BLOCKING -> OPEN`（入队待修，仍阻断）；`REOPENED_BLOCKING -> CLOSED_VERIFIED`（已解决并独立验证）。
### 3.3 五项自动重开触发器（`RTG-01..05`）与求值器失败封闭规则
若任一信号源不可达/缺摘要或时间戳/不确定，求值器 MUST NOT 静默放行而 MUST 失败封闭（`ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`）。`LIMITATION_BOUNDED` 下任一触发强制转入 `REOPENED_BLOCKING` 并阻断发布：
- `RTG-01`：`now_utc >= expires_at_utc`（或缺失/畸形）-> 自动重开为 `REOPENED_BLOCKING`。`RTG-02`：上游 `origin/release/YYYY-MM-DD` 与 `pinned_commit_sha` 滞后超 `max_upstream_lag_days [TO_VALIDATE]`（`ERR_GOV_INHERIT_LAG_EXCEEDED`）-> 自动重开。
- `RTG-03`：6 项平台必选 CI（`app_id=15368`：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`rt-gates`、`crate-layering`）与 `DstSeedEnvelopeV1` 预言机（`I-16`, `I-20`, `RT-01..20`, `NT-01/06/10`）：`completed` 且 `{failure, timed_out, action_required}` 或 `oracle_status == FAIL` -> 自动重开；`queued`/`in_progress` -> 挂起不误重开；`{cancelled, skipped, neutral, stale}` 或缺失 -> 失败封闭。
- `RTG-04`：缓解检查失败/跳过/移除或 `override_policy` 违背 `DENY_WEAKENING` -> 自动重开（`ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`）。`RTG-05`：`current_security_digest != baseline_security_digest`（`09-security-governance/**` 与安全标签 `bound_assets`）且无新 `Owner A + Owner I` 重认证 -> 自动重开。
## 4. `DeclarativeFormalAndDstConformanceBaselineV1`
### 4.1 硬隔离不变量与 4.2 形式化层 vs DST 层（`DstSeedEnvelopeV1`）
- **非蕴含规则**：`formal_spec_pass.implies_rt_nt_pass == false`。声明式形式化验证（TLA+/Alloy；`FORMAL_MODEL_CHECKED`）MUST NEVER 替代 `RT-01..20` 或 `NT-01/06/10`（将 `formal_spec_pass` 映射为 `RT/NT` 通过 -> `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`）。
- **`DstSeedEnvelopeV1` 必填字段**（缺失/脏工作树/标志错误 -> `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`）：`upstream_spec_commit_sha`（`^[0-9a-f]{40}$` == `pinned_commit_sha`）、`downstream_impl_commit_sha`（`^[0-9a-f]{40}$`，干净树）、`prng_seed`（64 位无符号整数/16 位 hex）、`fault_schedule_digest`（`^[0-9a-f]{64}$`）、`invariant_oracle_set`（非空数组）、`virtual_time_budget_hours`（`[TO_VALIDATE]`）、`min_seeds_per_release_gate`（`[TO_VALIDATE]`）、`formal_spec_pass_implies_rt_nt_pass`（MUST 为 `false`）。
## 5. 标准失败封闭错误码
- `ERR_GOV_INHERIT_UNPINNED_REF`（缺/非 40 位 hex `pinned_commit_sha`）；`ERR_GOV_INHERIT_ASSET_DIGEST_MISMATCH``bound_assets` 缺失/逃逸/非 `STRICT_READONLY`/SHA-256 失配或无证据 `FULL_TREE_VERIFIED` -> 阻断门禁。
- `ERR_GOV_INHERIT_LAG_EXCEEDED`（滞后超 `max_upstream_lag_days [TO_VALIDATE]` -> `RTG-02`）；`ERR_GOV_INHERIT_STALE_AS_OF``as_of_utc` 畸形/超未来时钟偏差/超 `max_as_of_age_hours [TO_VALIDATE]` -> 门禁失败。
- `ERR_GOV_INHERIT_SELF_EXEMPTION_DENIED`（P0 豁免/缺严重度/`len != 3`/修订失配/弱化）；`ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE``LIMITATION_BOUNDED` 下 `RTG-01..05` 激活或求值不确定 -> 阻断并转 `REOPENED_BLOCKING`。
- `ERR_GOV_INHERIT_DST_ENVELOPE_INCOMPLETE`：`DstSeedEnvelopeV1` 不完整或 `formal_spec_pass` 映射 `RT/NT` -> 保持 `Unverified`。
## 6. 可证伪验收门禁（`GATE-PG6-06-01`..`06`）
- `GATE-PG6-06-01`（40 位 SHA、`STRICT_READONLY` SHA-256、`FULL_TREE_VERIFIED` 证据 -> `UNPINNED_REF`/`ASSET_DIGEST_MISMATCH`）；`GATE-PG6-06-02`上游滞后与 `as_of_utc` 新鲜度 -> `ERR_GOV_INHERIT_LAG_EXCEEDED` / `ERR_GOV_INHERIT_STALE_AS_OF`。
- `GATE-PG6-06-03`（禁 P0 降级 + `len==3` -> `SELF_EXEMPTION_DENIED`）；`GATE-PG6-06-04``RTG-01..05` 自动重开与失败封闭求值 -> `ERR_GOV_INHERIT_REOPEN_TRIGGER_ACTIVE`。
- `GATE-PG6-06-05`（形式化与 DST 隔离及 `DstSeedEnvelopeV1` -> `DST_ENVELOPE_INCOMPLETE`）；`GATE-PG6-06-06`双语对等（`I-23/I-24`）、`[TO_VALIDATE]`（`I-22`）及 Stage-2 路径有效 -> 零 CI 违规。
## 7. 外部权威标准与参考
- [OPA Management Bundles](https://openpolicyagent.org/docs/management-bundles) | [Conftest Sharing](https://www.conftest.dev/sharing/) | [SLSA v1.0 Provenance](https://slsa.dev/spec/v1.0/provenance) | [OpenSSF Scorecard](https://github.com/ossf/scorecard/blob/main/docs/checks.md) | [AWS Formal Methods](https://www.amazon.science/publications/how-amazon-web-services-uses-formal-methods) | [FoundationDB Paper](https://www.foundationdb.org/files/fdb-paper.pdf) | [TigerBeetle VOPR](https://github.com/tigerbeetle/tigerbeetle/blob/main/docs/internals/vopr.md) | [TigerBeetle Protocol-Aware DST](https://tigerbeetle.com/blog/2026-08-20-protocol-aware-dst) | [Antithesis DST](https://antithesis.com/docs/resources/deterministic_simulation_testing/)
