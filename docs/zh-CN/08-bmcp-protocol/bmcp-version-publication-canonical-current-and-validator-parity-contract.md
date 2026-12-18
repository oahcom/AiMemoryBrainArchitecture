---
document_metadata:
  domain: "protocol"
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
        - "Issue #3628 (PG6-01)：BMCP 版本发布、CANONICAL_CURRENT 唯一宣告与 1.2.17 校验器对齐契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3628（PG6-01）的规范契约中文镜像；运行时一致性与 CANONICAL_CURRENT 正式激活仍为 OPEN/Unverified。"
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
    canonical_scope: "BMCP 1.2.17 唯一 CANONICAL_CURRENT 宣告、单链替代、Phase-2 防泄漏与 100% Fail-Closed 校验器对齐"
    canonical_scope_id: "protocol/bmcp-version-publication-canonical-current-validator-parity"
    canonical_scope_keywords:
      - "bmcp-versioning"
      - "canonical-current"
      - "validator-parity"
      - "pg6-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    en: "docs/en/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md"
    zh-CN: null
  steward: "Architecture Governance"
---
# BMCP 版本发布、`CANONICAL_CURRENT` 唯一宣告与 `1.2.17` 校验器对齐契约（`PG6-01`）
- 源规范：[规范性原文](../../../08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)；源版本：ceda97bc9d01db1f1d761298047dea1d5e291e1c；英文镜像：[BMCP Version Publication, CANONICAL_CURRENT Declaration, and 1.2.17 Validator Parity Contract](../../en/08-bmcp-protocol/bmcp-version-publication-canonical-current-and-validator-parity-contract.md)；状态：`Under-Review` / `Unverified`（面向 Issue `#3628` / `PG6-01` 的纯架构 Stage-1 规范契约；主责 `Owner H`，联合会签 `Owner A, C, D, G, I`；绑定 `I-16`、`I-22`、`I-23`、`I-24`；严格遵循 `I-01..I-24`，严禁触碰 `crates/**`）。
## 1. 权威来源、版本轴分离与非重叠边界
- **基线溯源与仓库现状如实陈述**：依据 `14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md`（`OWNER_RULING_20261202#16` / `C-DEC-008`）、`08-bmcp-protocol/protocol-index.md`（`BMCP-1.2.17-BASELINE-STATUS-01`）及 `08-bmcp-protocol/version-release-policy.yaml`：；`phase1_baseline_declaration` 为 `bmcp.coc-jf10-unified-1.2.17`（`DECIDED`，Phase-1 唯一协议基线）。；`canonical_current_declaration.status` 当前仍为 `NOT_DECLARED`（`artifact: null`、`decision_reference: null`）。；本契约定义规范性的版本发布、唯一 `CANONICAL_CURRENT` 宣告门禁、单链替代、Phase-2 防泄漏及 `100%` 校验器对齐规则；在第 3 节所列双签激活门禁全部满足前，本契约**不**单方面将 `Phase 1 Baseline` 提升为已生效的 `CANONICAL_CURRENT` 宣告。；**显式版本轴分离**：遵循 `protocol-index.md`（`BMCP-1.2.17-BASELINE-STATUS-01` / 冲突 `C-b`），规范与校验器 MUST 区分：；`schema_artifact_revision`（`"1.2.17"`）：受本契约约束的单个 BMCP Schema 产物修订版本。；`schema_version`（`"1.3.0"`）：统一 Schema 信封中的协议族线版本标识，与受 `phase_leakage_guard_hash` 阻断的 **Phase-2（`1.3.0+`）保留特性字段**严格区分，后者严禁渗入 Phase-1 `1.2.17` 规范与 Schema。；**封闭注册表兼容性**：`08-bmcp-protocol/version-release-policy.yaml` 采用封闭顶层键集合与封闭枚举 `allowed_artifact_statuses`（`CANDIDATE`、`DECIDED`、`SUPERSEDED`、`ARCHIVED`），由 `08-bmcp-protocol/scripts/check_version_release_policy.py` 机检。本 Stage-1 契约 MUST NOT 向 `version-release-policy.yaml` 注入未知键或枚举字面量；后续机器持久化扩展须经独立批准的 Schema 与校验器升级。；**非重叠委托边界**：；Layer-12 ADR 闭环委托 `PG4-05`。；BMCP 传输安全委托 `PG5-01`。；Owner Snapshot 与密钥注册表委托 `PG5-06`。；面向 `08-bmcp-protocol/protocol-index.md`、`08-bmcp-protocol/schema-nonempty-audit.md` 与 `13-engineering-decisions/decision-register.md` 的 Stage-2 最小反链延迟至既有重叠 PR 合入后落地（Stage-1 零文件碰撞）。
## 2. `BmcpVersionPublicationAndSupersessionContractV1`
### 2.1 字段级契约
| 字段 | 类型 / 取值约束 | 规范性要求 |
|---|---|---|
| `protocol_version` | 严格 SemVer 字符串（`MAJOR.MINOR.PATCH`） | 按 `schema_artifact_revision` 轴限定；Phase-1 唯一基线产物修订版为 `"1.2.17"`（对齐 `C-DEC-008` / `OWNER_RULING_20261202#16`）；禁止字典序比较。 |
| `lifecycle_state` | 封闭枚举（`6` 个发布治理态） | 发布治理视图（`DRAFT_UNBOUND`、`CANDIDATE_FROZEN`、`CANONICAL_CURRENT`、`SUPERSEDED`、`OBSOLETE`、`RESCINDED`）；MUST NOT 合并或覆盖 `version-lifecycle-state-machine.md` §2 中的六个独立运行时生命周期态（`Candidate`、`Phase 1 Baseline`、`Canonical Current`、`Deprecated`、`Superseded`、`Archived`）。 |
| `supersedes_version` | `SemVer \| null` | 单链前驱指针；MUST 构成单一无环链，严禁分叉或多头替代。 |
| `superseded_by_version` | `SemVer \| null` | 单链后继指针；迁入 `SUPERSEDED` 后 MUST 与后继版本的 `supersedes_version` 互为对称引用。 |
| `compatibility_mode` | `BACKWARD_TRANSITIVE \| FULL_TRANSITIVE` | 仅允许传递兼容模式；显式禁止 `NONE`（fail-closed）。 |
| `grace_window_days` | 正整数 | `90 [TO_VALIDATE]`（`I-22`）；约束版本处于运行时 `Deprecated` 态期间、迁入运行时 `Superseded` 之前的受控兼容窗口期。 |
| `phase_leakage_guard_hash` | 小写 SHA-256 十六进制（`64` 字符） | 对按 **RFC 8785（JCS）** 规范化的 UTF-8 JSON 载荷 `{"phase1_schema_pointers":[...],"phase2_reserved_field_denylist":[...]}`（排序去重的 POSIX 相对路径及 blob SHA-256、排序去重的 Phase-2 `1.3.0+` 保留 JSON Pointer/字段令牌）计算的确定性 SHA-256 摘要；阻断任何 Phase-2 保留字段渗入 Phase-1 `1.2.17` 规范与 Schema。 |
### 2.2 状态机迁移规则与运行时生命周期映射
- **与运行时生命周期严格区分**：`PG6-01` 的 6 态发布契约枚举仅作为发布治理投影，MUST NOT 混淆 `version-lifecycle-state-machine.md` §2–§4 中的独立运行时状态（`Candidate` 与 `Phase 1 Baseline`、`Deprecated` 与 `Superseded`、`Superseded` 与 `Archived`），并完整保留 `Phase 1 Baseline = 1.2.17` 与 `Canonical Current = NOT_DECLARED` 并存的合法性。；**强制迁移前置条件（对齐 `version-lifecycle-state-machine.md` §3，8 条允许 / 28 条禁止，Default-Deny）**：；**普通替代路径（`Canonical Current -> Deprecated -> Superseded`）**：普通替代 MUST NOT 绕过运行时 `Deprecated`。进入 `Deprecated` 须具 `Owner H + Owner A` 双签弃用公告及兼容窗口截止条件（`grace_window_days`）；从 `Deprecated` 进入 `Superseded` 须同时满足：（1）激活并持续保持 **Admission Close Fence（准入关闭栅栏）**，（2）正式关闭兼容窗口，（3）在栅栏持续生效期间提供**栅栏后零在途证明**，以及（4）写入完整的 `Owner H + Owner A` `supersession_records[]`。；**紧急直接替代路径（`Canonical Current -> Superseded`）**：仅限紧急替代场景，且须在提交时刻同时齐备并持续有效以下三项证明与正式 `Owner H + Owner A` `supersession_records[]`：（1）对旧版本激活 **Admission Close Fence**，（2）在栅栏持续生效期间提供**栅栏后零在途证明**，（3）提供**兼容窗口关闭证明**（未开启须书面裁决“未开启且已关闭”；曾开启须有关闭决议及生效时间）。若存在任何在途请求，MUST 先迁入 `Deprecated` 完成排空。；**禁止迁移 Fail-Closed**：自环、逆向回退、凭 SemVer 序隐式晋升、普通替代绕过 `Deprecated`、`Archived` 重新激活及分叉替代链均 MUST 以 `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` fail-closed。；**向 `version-lifecycle-state-machine.md` 与 `version-release-policy.yaml` 的不折叠映射**：
| 发布契约状态（`PG6-01`） | 独立运行时生命周期态（`version-lifecycle-state-machine.md` §2） | 既有注册表槽位/状态（`version-release-policy.yaml`）与边界 |
|---|---|---|
| `DRAFT_UNBOUND` | `Candidate`（未冻结草稿） | `CANDIDATE`（未冻结，不得承载生产流量） |
| `CANDIDATE_FROZEN` | 独立运行时状态：冻结 `Candidate` **或** `Phase 1 Baseline`（严禁混同；`Phase 1 Baseline` 不等同于 `Canonical Current`） | `CANDIDATE`（冻结候选）或 `phase1_baseline_declaration = DECIDED` 且 `canonical_current_declaration = NOT_DECLARED` |
| `CANONICAL_CURRENT` | `Canonical Current`（全局唯一活跃推荐版本；激活前 `NOT_DECLARED` 合法） | `canonical_current_declaration`（须正式 `Owner H + Owner A` 双签激活） |
| `SUPERSEDED` | 仅对应 `Superseded`（`grace_window_days` 窗口期内运行时态保持独立的 `Deprecated`；普通路径 MUST 经过 `Deprecated -> Superseded`，紧急直替须齐备上述三项证明） | `SUPERSEDED`（须显式写入 `supersession_records[]`，严禁凭 SemVer 推断） |
| `OBSOLETE` | `Archived`（只读历史审计与回放终态；仅可从 `Superseded` 迁入） | `ARCHIVED`（离线审计完整性校验就绪，不可重新激活） |
| `RESCINDED` | `Archived` 附已撤销终态处置（须在 `Superseded` / 紧急栅栏与撤销裁决后迁入；阻断新执行） | `ARCHIVED` 并附显式 `Owner H + Owner A` 撤销证据引用 |
## 3. `CanonicalCurrentVersionDeclarationGateV1`
### 3.1 字段级契约
| 字段 | 类型 / 取值约束 | 规范性要求 |
|---|---|---|
| `version_axis` | 固定字面量 `"schema_artifact_revision"` | 依据 `protocol-index.md`（`C-b`）将规范当前版本宣告显式绑定至 `schema_artifact_revision` 轴，保持线协议族 `schema_version = "1.3.0"` 为独立版本轴；未指定版本轴的宣告以 `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` fail-closed。 |
| `canonical_current_version` | 按轴限定的 SemVer 字符串（`schema_artifact_revision`） | 一经正式宣告，全局有且仅有 **1 个（`== 1`）**`schema_artifact_revision` MAY 持有 `lifecycle_state == CANONICAL_CURRENT`（Phase-1 唯一合资格基线为 `"1.2.17"`，双签激活前仓库现状保持 `NOT_DECLARED`）。在受控宣告门禁下为 `0` 触发 `ERR_BMCP_VER_CANONICAL_NOT_DECLARED`，`>= 2` 触发 `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT`。 |
| `dual_signoff` | 结构化签署元组 | 强制独立的 `Owner H + Owner A` 双签，并附 `Owner C, D, G, I` 跨层会签摘要。 |
| `validator_parity_ref` | 不可变摘要（`sha256`）+ 证据 URI | 指向不可变 Stage-2 覆盖率清单，明确记录 `denominator_rule_count`、`verified_rule_count`、逐条规则 ID、负例夹具绑定及可复现的 `validator_coverage_ratio == 1.0`。 |
| `zero_open_divergence_certified` | 布尔值（强制 `true`） | MUST 为 `true`；存在任何未裁决 `PROSE_VERSION_DRIFT` 或 `CONDITIONAL_FIELD_NAME_SPLIT` 即以 `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN` 阻断发布。 |
| `bilingual_mirror_sync_certified` | 布尔值（强制 `true`） | MUST 为 `true`；`docs/en/` 与 `docs/zh-CN/` 镜像 MUST 与根规范在章节、字段表、错误码及门禁 ID 上逐项 1:1 一致（`I-23` / `I-24`）。 |
### 3.2 幂等性与并发序列化纪律（`I-16`）
- 版本发布与 `CANONICAL_CURRENT` 宣告变更 MUST 在单一治理裁决锁下串行化执行。；重复提交完全相同的宣告请求（相同 `version_axis`、`protocol_version`、`dual_signoff` 摘要与 `phase_leakage_guard_hash`）MUST 保持幂等（`I-16`）；同版本冲突载荷或并发双宣告 MUST 以 `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT` fail-closed。
## 4. `SchemaValidatorParityAndDivergenceAdjudicationV1`
### 4.1 字段级契约
| 字段 | 类型 / 取值约束 | 规范性要求 |
|---|---|---|
| `validator_coverage_ratio` | 浮点数（`== 1.0`） | 严格定义为 `verified_rule_count / denominator_rule_count == 1.0`，基于不可变 Stage-2 覆盖率清单统计全部 `1.2.17` 规范 Schema 指针、`schema-nonempty-audit.md` 非空约束（基线实测 `325` 项）及强制负例回归夹具（如 `neg_i_snapshot_legacy_inventory_alias.json`）；任意缺口触发 `ERR_BMCP_VER_VALIDATOR_PARITY_GAP`。 |
| `legacy_validator_fallback_policy` | `"FORBID_FAIL_CLOSED"` | 显式禁止在 `1.2.17` 规则缺失或不确定时静默降级回退至 `1.2.15`（或更早）校验器。 |
| `divergence_categories` | 封闭分叉类别集 | MUST 追踪并裁决 `PROSE_VERSION_DRIFT`（如 `1.2.15` vs `1.2.17` 叙述漂移）与 `CONDITIONAL_FIELD_NAME_SPLIT`（`I` 分支条件字段命名分叉）。 |
| `ci_index_consistency_mode` | `"REQUIRED_BLOCKING"` | 协议索引一致性校验（`08-bmcp-protocol/scripts/check_protocol_index.py`、`check_version_release_policy.py` 与 Stage-2 契约清单路径/版本对齐）MUST 作为强阻断 CI 门禁运行。 |
| `max_adjudication_sla_hours` | 正整数 | `48 [TO_VALIDATE]`（`I-22`）；超过 SLA 仍未闭环的分叉自动锁定 `zero_open_divergence_certified = false` 并阻断 `CANONICAL_CURRENT` 晋升。 |
### 4.2 基线分叉实证台账
- **`PROSE_VERSION_DRIFT`（已登记，OPEN）**：；`bmcp.applied-delivery-evidence-1.0.0.schema.json:5` 仍指向 Unified `1.2.15` Gateway C Provider Outcome 消息（`protocol-index.md` Divergence 3）。；`1.2.13..1.2.17` 顶层 `description` 复制文本漂移（`protocol-index.md` Divergence 2）。；`schema-nonempty-audit.md:5765-5773` 仍保留 `#1999` 之前的 `inventory_epoch_ref` 陈旧叙述。；**`CONDITIONAL_FIELD_NAME_SPLIT`（产物层 CLOSED；实现层 OPEN）**：；`1.2.17` Schema 产物层的 `inventory_epoch_ref` 与 `producer_domain_inventory_epoch_ref` 命名分叉已由 `#1999`（`7eba3c63e`，合入 `main` 于 `21e71a403d`）闭环。；回归夹具 `neg_i_snapshot_legacy_inventory_alias.json` 仍为强制负例锚点；Rust 校验器嵌套字段名检查缺口仍在 CRATES/BMCP 赛道保持 OPEN，闭环前阻断 `validator_coverage_ratio == 1.0` 认证。
## 5. 标准 Fail-Closed 错误码
| 错误码 | 触发条件 | 阻断范围与 Fail-Closed 处置 |
|---|---|---|
| `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` | 需启用或解析全局规范当前版本时，`lifecycle_state == CANONICAL_CURRENT` 的版本数为 `0`（或缺失 `version_axis`） | 阻断规范发布与默认分发；严禁将 `Phase 1 Baseline` 冒充为 `CANONICAL_CURRENT`。 |
| `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT` | `>= 2` 个版本持有 `lifecycle_state == CANONICAL_CURRENT`，或出现并发冲突宣告 | 原子拒绝变更，保留先前经验证的注册表状态。 |
| `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` | 出现分叉/多头替代、`supersedes_version`/`superseded_by_version` 不对称、逆向迁移或 `compatibility_mode == NONE` | Fail-closed 拒绝版本发布与生命周期迁移。 |
| `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED` | `phase_leakage_guard_hash` 失配，或任意 Phase-2（`1.3.0+`）保留字段渗入 Phase-1 `1.2.17` 规范或 Schema | 阻断合入与发布，直至剥离或隔离至 Phase-2 候选赛道。 |
| `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` | `validator_coverage_ratio < 1.0`、缺失任意 `1.2.17` 校验规则，或尝试回退至 `1.2.15` 校验器 | 执行 `FORBID_FAIL_CLOSED` 阻断，禁止通过 `CANONICAL_CURRENT` 认证。 |
| `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN` | 存在未闭环的 `PROSE_VERSION_DRIFT` 或 `CONDITIONAL_FIELD_NAME_SPLIT`，或超出 `max_adjudication_sla_hours` | 维持 `zero_open_divergence_certified = false` 并阻断发布。 |
| `ERR_BMCP_VER_INDEX_CI_UNVERIFIED` | `08-bmcp-protocol/protocol-index.md`、`version-release-policy.yaml` 与契约清单路径/版本失配，或索引 CI 非阻断 | 阻断 CI（`REQUIRED_BLOCKING`），禁止进入 `release ready`。 |
| `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT` | 根规范与 `docs/{en,zh-CN}/` 镜像在章节、字段表、错误码、门禁 ID 或 `源版本` blob 指针上发生漂移（`I-23`/`I-24`） | 阻断双语 CI 门禁，禁止进入 `release ready`。 |
## 6. 可证伪验收门禁（`GATE-PG6-01-01` .. `GATE-PG6-01-06`）
| 门禁 ID | 可证伪验证注入步骤 | 必须触发的 Fail-Closed 错误码 |
|---|---|---|
| `GATE-PG6-01-01` | 扫描协议版本注册表，构造 `0` 个或 `>= 2` 个 `CANONICAL_CURRENT` 条目（或省略 `version_axis = "schema_artifact_revision"`）。 | `ERR_BMCP_VER_CANONICAL_NOT_DECLARED` / `ERR_BMCP_VER_DUAL_CANONICAL_CONFLICT` |
| `GATE-PG6-01-02` | 注入分叉替代链（或 `compatibility_mode: NONE`），或将 Phase-2 `1.3.0` 保留字段写入 `1.2.17` Schema。 | `ERR_BMCP_VER_SUPERSESSION_CHAIN_BROKEN` / `ERR_BMCP_VER_PHASE_LEAKAGE_DETECTED` |
| `GATE-PG6-01-03` | 删除任一 `1.2.17` 校验规则（或放行 `neg_i_snapshot_legacy_inventory_alias.json`），或模拟回退至 `1.2.15` 校验器。 | `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` |
| `GATE-PG6-01-04` | 保留任一未闭环的 `PROSE_VERSION_DRIFT` 或 `CONDITIONAL_FIELD_NAME_SPLIT` 条目（或超出 `48 [TO_VALIDATE]` 小时 SLA）。 | `ERR_BMCP_VER_SCHEMA_DIVERGENCE_OPEN` |
| `GATE-PG6-01-05` | 在 `08-bmcp-protocol/protocol-index.md` 与契约/Schema 清单间制造任一路径或版本失配（现有 Schema 索引校验已生效；`PG6-01` 契约指针机检随 Stage-2 反链一并启用）。 | `ERR_BMCP_VER_INDEX_CI_UNVERIFIED` |
| `GATE-PG6-01-06` | 在 `docs/en/` 与 `docs/zh-CN/` 镜像间制造任一章节、字段、错误码或门禁 ID 漂移（`I-23`/`I-24`）。 | `ERR_BMCP_VER_BILINGUAL_MIRROR_DRIFT` |
## 7. Stage-2 延迟反链计划与显式非声明边界
- **SSOT-5 处置计划（`#4246`）**：（1）**校验器覆盖缺口（`22` 个已注册 `message_type` 中 `19` 个缺失专用语义校验器、`7` 个缺失符合性测试）**：在 CRATES/BMCP 实现赛道补齐全部 `22/22` 类型且每类满足 `>= 1` 正例 / `>= 3` 负例向量前，`CANONICAL_CURRENT` 晋升持续以 `ERR_BMCP_VER_VALIDATOR_PARITY_GAP` 阻断；（2）**已冻结 `bmcp.recovery-cutoff-1.0.5.schema.json`（1,271 行，PascalCase 与 `snake_case` 不可满足分支）**：严禁原地修改，按 `PG7-03` 正式归类为冻结/非等价/`SUPERSEDED_BY_UNIFIED`（`1.2.17`），排期由 Owner H+A 通过正式 `supersession_records` 退役；（3）**`protocol-index.md` `canonical_current: NOT_DECLARED`**：确认为与 `Phase 1 Baseline = 1.2.17` 并存的诚实 Phase 1 预期状态。
- **Stage-2 延迟反链目标**（待既有重叠 PR 合入后执行最小反链补齐与契约指针 CI 接入）：；`08-bmcp-protocol/protocol-index.md`（在 `BMCP-1.2.17-BASELINE-STATUS-01` 与冲突台账 `C-a..C-c` 旁补充 `PG6-01` 契约引用，并启用 `GATE-PG6-01-05` 的 Stage-2 机检）。；`08-bmcp-protocol/schema-nonempty-audit.md`（使 L5765-5773 陈旧 `inventory_epoch_ref` 叙述与 `#1999` 闭环及 `PG6-01` 分叉裁决对齐）。；`13-engineering-decisions/decision-register.md`（登记 `PG6-01` 版本发布与校验器对齐契约引用）。；**显式非声明边界**：本 Stage-1 规范契约**不**宣称 Rust 校验器已完成运行时一致性闭环，**不**宣称 Stage-2 契约指针机检已接入 `check_protocol_index.py`，**不**修改 `crates/**` 或 `version-release-policy.yaml`，且在缺乏正式 `Owner H + Owner A` 双签激活前**不**将 `canonical_current_declaration = NOT_DECLARED` 转为已激活宣告。
## 8. 一手外部标准参考
- [RFC 2026 — The Internet Standards Process](https://www.rfc-editor.org/rfc/rfc2026.html)；[W3C Process Document](https://www.w3.org/policies/process/)；[JSON Schema 2020-12 Core](https://json-schema.org/draft/2020-12/json-schema-core)；[Buf Breaking Change Rules](https://buf.build/docs/breaking/rules/)；[Confluent Schema Evolution & Compatibility](https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html)；[OpenAPI Specification v3.2.1](https://spec.openapis.org/oas/v3.2.1.html)
