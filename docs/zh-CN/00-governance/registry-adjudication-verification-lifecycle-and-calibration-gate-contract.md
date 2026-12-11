---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: security-governance
  role: normative-standard
  bilingual_counterpart:
    source: "00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md"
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
    canonical_scope: "Governance: registry conflict adjudication FSM, orthogonal evidence verification lifecycle, and calibration promotion gate"
    canonical_scope_id: "security-governance/registry-adjudication-calibration-gate"
    canonical_scope_keywords:
      - registry-adjudication
      - verification-lifecycle
      - calibration-promotion
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---
# 登记册冲突裁决、证据验证生命周期与校准晋升门禁契约
<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md](../../../00-governance/registry-adjudication-verification-lifecycle-and-calibration-gate-contract.md)
- Source revision: f1d6e29c3e2d9a261b892260098b41729e55bf54
- 契约编号：GOV-PG5-06（对应 Issue `#3480` / `PG5-06`）
- 状态：**规范性——零碰撞第一阶段契约**
- 责任人：A — Principal Integration / Architecture Governance
- 上游回链（第二阶段延后折叠）：`00-governance/schemas/work-item-registry.source-rules.md`、`00-governance/architecture-document-management-policy.md`（§4.2）、`13-engineering-decisions/architecture-freeze-v3-contract.md`（§1.4、§2.1）
## 1. `RegistryConflictAdjudicationRecord` 四态有限状态机
当规范登记册来源在工作项或治理记录上出现分歧时，必须（MUST）遵循确定性四态状态机：
`CONFLICT_DETECTED -> UNCONFIRMED_LOCKED -> OWNER_ADJUDICATED -> RESOLVED_KNOWN`
- **锁定与升级**：进入 `UNCONFIRMED_LOCKED` 后，下游投影必须（MUST）冻结冲突键；若裁决超过 `72` 小时仍未闭环，系统必须（MUST）自动升级至 `Owner A`。
- **签名裁决与失败封闭滞留**：从 `UNCONFIRMED_LOCKED` 跃迁至 `OWNER_ADJUDICATED` 必须（MUST）具备权威 Owner 的可验证密码学签名裁决记录（含 `adjudicator_id`、`decision_rationale`、`evidence_refs` 与 `adjudication_signed_at`）。任何缺失、未签名、格式错误或未授权的裁决工件均必须（MUST）失败封闭并滞留于 `UNCONFIRMED_LOCKED`，不得（MUST NOT）推进至 `OWNER_ADJUDICATED` 或 `RESOLVED_KNOWN`。
- **禁止启发式消解**：严禁（FORBIDDEN）按最新时间戳、多数投票或 PR 合并顺序自动裁决冲突。
- **投影写保护**：派生投影文件严格只读；任何直接写入投影面的操作必须（MUST）以 `ERR_PROJECTION_WRITE_FORBIDDEN` 拒绝。
## 2. 正交 `EvidenceVerificationState` 验证生命周期
证据有效性与网络/存储可达性必须（MUST）作为两个正交维度独立追踪，并与 `00-governance/architecture-document-management-policy.md`（§4.2）保持一致：
- **`verification_status`**：`{UNVERIFIED, VERIFIED, INVALIDATED}`
- **`reachability_state`**：`{REACHABLE, TRANSIENT_UNREACHABLE, PERMANENTLY_GONE}`
状态转移规则：
1. 瞬态不可达将 `reachability_state` 置为 `TRANSIENT_UNREACHABLE` 并给予 `72` 小时宽限窗口，期间不得（MUST NOT）修改 `verification_status`。
2. 超过 `72` 小时或确认永久失效时，`reachability_state` 转为 `PERMANENTLY_GONE` 且必须（MUST）将该状态记入 `last_verification_note`；无钉选归档时，`verification_status` 必须（MUST）降级为 `UNVERIFIED`，不得（MUST NOT）与 `INVALIDATED`（仅限证据被证伪或因提交漂移失效）混同。
3. 任何针对固定提交的 `GIT_COMMIT_DRIFT` 必须（MUST）立即将 `verification_status` 衰减为 `INVALIDATED`。
4. 严禁（FORBIDDEN）`INVALIDATED -> VERIFIED` 直接跳转；重新验证必须（MUST）经由 `UNVERIFIED` 并提交新鲜证据。
5. **CI 权责边界**：自动化 CI 验证流水线仅维护 `evidence_verification` 元数据，不得（MUST NOT）修改 `approval.decision_status`。
## 3. `CalibrationPromotionEnvelope` 校准晋升门禁（`OD-02.*` 与 `OD-03.*`）
暂定参数必须（MUST）通过 `CalibrationPromotionEnvelope` 严格沿 `TO_VALIDATE -> CALIBRATED_CANDIDATE -> DECIDED` 晋升：
- **`OD-02.*` 范围**：T1/T2 时延 SLA 与 L3/L4 遗忘及备份清理周期。
- **`OD-03.*` 范围（`13-engineering-decisions/architecture-freeze-v3-contract.md` §2.1 精确 1:1 映射）**：`CachePolicy::Balanced` 默认策略与 `Ephemeral vs K-turn` 决策，及 5 项 `[TO_VALIDATE]` 缓存与并发调优参数组：
| `OD-03.*` 子项 | 上游 §2.1 参数组 | 状态 |
| --- | --- | --- |
| `OD-03.1` | `ThinkingWindow.k` | `TO_VALIDATE` |
| `OD-03.2` | `ProjectionThresholds` | `TO_VALIDATE` |
| `OD-03.3` | `ModelProfile` / Provider 缓存阈值 | `TO_VALIDATE` |
| `OD-03.4` | 统计显著性边界（`brain-bench` / `#2184`） | `TO_VALIDATE` |
| `OD-03.5` | 并发与 P95 上限（`concurrency/P95 caps`） | `TO_VALIDATE` |
每份晋升信封必须（MUST）携带 `I-22` 必填溯源字段：`hardware_profile`、`dataset_ref`、`workload_profile`、`confidence_interval`、`pinned_git_commit`、`acm_badging_level: "RESULTS_REPRODUCED_V1_1"`，以及防回溯三时间戳 `artifact_generated_at`、`reproduction_completed_at` 与 `ratification_signed_at`。每份信封必须（MUST）满足 `ratification_signed_at >= max(artifact_generated_at, reproduction_completed_at)`；任一字段缺失或时间戳违规均必须（MUST）以 `ERR_RETROACTIVE_RATIFICATION_FORGERY` 失败封闭阻断。上述三个时间戳（`artifact_generated_at`、`reproduction_completed_at` 与 `ratification_signed_at`）均必须（MUST）锚定至独立可信时间戳权威或可验证的仅追加/提交锚定不可回溯事件证明（禁止事后自签虚假历史时间），且必须（MUST）与工件内容摘要、不可变复现证据引用及授权批准人的密码学签名进行认证绑定；任何时间戳缺失、绑定失配或验真失败均必须（MUST）失败封闭并将参数滞留于 `TO_VALIDATE`（绝不得（MUST NEVER）晋升至 `DECIDED`）。
## 4. 机器可验证验收门禁（`GATE-PG5-06-01..06`）
| 门禁编号 | 校验规则 | 失败处置 |
| --- | --- | --- |
| `GATE-PG5-06-01` | 零启发式冲突消解与反写阻断：强制四态 `RegistryConflictAdjudicationRecord` FSM、签名 `OWNER_ADJUDICATED` 与失败封闭滞留 `UNCONFIRMED_LOCKED`、72 小时升级 `Owner A`、禁用启发式消解及 `ERR_PROJECTION_WRITE_FORBIDDEN`。 | 硬失败 |
| `GATE-PG5-06-02` | 验证态与可达态正交断言：强制 `TRANSIENT_UNREACHABLE` 72 小时宽限内零修改 `verification_status`、`PERMANENTLY_GONE` 记入 `last_verification_note`（无钉选归档降为 `UNVERIFIED`、不混同 `INVALIDATED`）及 CI 不改 `approval.decision_status`。 | 硬失败 |
| `GATE-PG5-06-03` | `GIT_COMMIT_DRIFT` 衰减与禁直跳断言：强制提交漂移立即进入 `INVALIDATED`，严禁无新鲜证据经由 `UNVERIFIED` 而直接 `INVALIDATED -> VERIFIED`。 | 硬失败 |
| `GATE-PG5-06-04` | `OD-02.*` / `OD-03.*` 归属精确对齐：强制 `OD-02.*`（SLA 与遗忘/备份清理）与 `OD-03.*`（上下文/缓存/并发 5 项参数）严格沿 `TO_VALIDATE -> CALIBRATED_CANDIDATE -> DECIDED` 晋升。 | 硬失败 |
| `GATE-PG5-06-05` | `I-22` 复现封套与防回溯伪造断言：缺少 `hardware_profile`/`dataset_ref`/`workload_profile`/`confidence_interval`/`pinned_git_commit`/`RESULTS_REPRODUCED_V1_1`、三时间戳（`artifact_generated_at`、`reproduction_completed_at`、`ratification_signed_at`）缺失或缺少独立不可回溯时间证明、密码学认证或摘要/不可变证据/批准人签名绑定失败、或违反 `ratification_signed_at >= max(artifact_generated_at, reproduction_completed_at)` 时均触发 `ERR_RETROACTIVE_RATIFICATION_FORGERY`，且断言失败项强制滞留 `TO_VALIDATE`（永不晋升 `DECIDED`）。 | 硬失败 |
| `GATE-PG5-06-06` | 纯架构红线与 `I-23`/`I-24` 双语对等：强制零 `crates/**`/代码改动、冻结 `I-01..I-24` 上限（严格限于 `I-01`–`I-24`）及 `docs/en/` 与 `docs/zh-CN/` 完整镜像对等。 | 硬失败 |
不变量边界：顶层架构不变量严格冻结于 `I-01..I-24`，禁止新增任何未登记的第 25 号不变量。
