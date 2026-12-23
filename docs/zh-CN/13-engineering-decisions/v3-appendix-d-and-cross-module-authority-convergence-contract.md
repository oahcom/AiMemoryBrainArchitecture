---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "面向 Issue #2621 的中文镜像，锁定根文件 blob ee172cd36849c41839933216655240279a66319f；待 Owner 裁决与运行时核验。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
    en: "docs/en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
---

# V3 附录 D 16 项处置与跨模块规范权威收敛契约（`#2621`）

- 文档 ID：DEC-V3-APPD-CONV-001
- 状态：`DRAFT / CANDIDATE`（Issue `#2621`，纳入 Task-10 A11/A12 收口；待独立 Owner 评审）
- Owner：A — Architecture Authority + 跨模块治理
- 当前发布审查基线：`origin/release/2026-12-23`（`6c61713342f82e72e6b9b47b798c9c8deb91ef8b`）
- 附录 D Cargo 证据的历史可复现测量基线：`release/2026-12-09`（`e79da3c732b4161564c0b482b62dc3da96e72ef7`）
- 历史 `origin/main` 参考基线：`40afc35eb83761aa0f64dac893198bb064542a49`（仅保留历史语境，不是当前审查基线）
- 源规范：[13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md](../../../13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)
- 源版本：ee172cd36849c41839933216655240279a66319f
- 对应英文：[V3 Appendix D 16-Item Disposition & Cross-Module Authority Convergence Contract (#2621)](../../en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)

## 1. 范围与零碰撞边界

已合入 PR `#3057` 引入附录 D 核销台账；已合入 PR `#3168`（`6f0a4b814d082638fdfc6394874e96f1e7e052c5`）锚定可复现测量基线并关闭基线锚定子单 `#3190`。本文是 P0 Issue `#2621`（含 Task-10 `A11-1..A11-4` 与 `A12` 共享门禁）的当前独立收敛契约，登记：（1）V3 附录 D 全部 16 处冲突/漏登与 `BR-06` 的明确处置；（2）`01`–`10` 及 `13` 逐模块当前权威与历史归档边界，以及跨文档身份/双语护栏；（3）`#1865`–`#1875` Umbrella Issue 的实证状态快照。

本修订对 `13-engineering-decisions/architecture-freeze-v3-contract.en.md` 及其中文对照本保持 `0` 修改，对 `scripts/**` 保持 `0` 修改，对 `crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock` 与 `*.rs` 保持 `0` 修改，对 `14-ai-development/work-items/INDEX.md` 保持 `0` 修改。已关闭或未合入的 PR 分支不得重新作为权威。本文不自行合并、不关闭 `#2621`、不修改 GitHub Issue 勾选框，也不宣称 Owner 批准。

## 2. V3 附录 D 16 项处置与 `BR-06` 核验

| 分组 | # | 依赖边 / 条目 | 规范裁决 | 约束规则 |
|---|---|---|---|---|
| A（规则） | 1 | `agent-integration -> memory-runtime` | `SUPERSEDED`（仅规则） | `rules_version: 4` 保留 `DEP-UP-04` 为唯一 exception；不得宣称 Cargo 生产依赖已实现。 |
| B（V3 要求） | 2 | `bmcp-server -> memory-authorization` | `RETAIN_V3` | 历史测量基线上仅 dev 依赖；保留 V3 目标，不得将 dev 边升格为生产证明。 |
| B（V3 要求） | 3 | `bmcp-server -> memory-domain` | `SUPERSEDED` | 历史测量基线上 normal baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 4 | `bmcp-server -> memory-event-store` | `RETAIN_V3` | 历史测量基线上未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 5 | `bmcp-server -> memory-event-store-sqlite` | `RETAIN_V3` | 历史测量基线上未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 6 | `bmcp-server -> memory-runtime` | `RETAIN_V3` | 历史测量基线上仅 dev 依赖；生产读路径接入 `VerifiedReadAuthority` 必需。 |
| B（V3 要求） | 7 | `bmcp-server -> memory-storage` | `RETAIN_V3` | 历史测量基线上仅 dev 依赖；保留 V3 目标，不得提前篡改 baseline。 |
| B（V3 要求） | 8 | `bmcp-server -> memory-storage-sqlite` | `SUPERSEDED` | 历史测量基线上 normal baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 9 | `bmcp-server -> memory-store` | `SUPERSEDED` | 历史测量基线上 normal baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 10 | `memory-compiler -> memory-authorization` | `RETAIN_V3` | 历史测量基线上未登记/未声明；保留 V3 目标待工程阶段落地。 |
| B（V3 要求） | 11 | `memory-compiler -> memory-store` | `SUPERSEDED` | 历史测量基线上 normal baseline 与 Cargo normal dependency 已对齐。 |
| B（V3 要求） | 12 | `memory-event-store-sqlite -> memory-storage-sqlite` | `SUPERSEDED` | 严格限定于共享 `SqliteUnitOfWork` handle，不授权任意 Storage 职责。 |
| B（V3 要求） | 13 | `memory-runtime -> memory-store` | `SUPERSEDED` | 历史测量基线上 normal baseline 与 Cargo normal dependency 已对齐。 |
| C（历史） | 14 | `agent-integration -> memory-context` | `SUPERSEDED` | 允许访问已验证 Context 边界；MUST NOT 绕过 `memory-runtime` 或直连物理存储。 |
| C（历史） | 15 | `memory-compiler -> memory-storage` | `SUPERSEDED` | 历史基线与 Cargo 均不存在；MUST NOT 重新引入。 |
| C（历史） | 16 | `memory-runtime -> memory-storage` | `SUPERSEDED` | 已迁移至 `memory-store`（`9f3f3e8ae7`）；legacy 盲区已消除。 |
| 非冲突项 | — | `memory-compiler -> memory-event-store-sqlite` | `RATCHET_RETAINED` | 不计入 16 项；`DEP-ADAPTER-02` 棘轮 MUST 持续保留。 |
| `BR-06` | — | `architecture-freeze-v3-contract.md` §A.6 | `NOT-IN-REPO` | 保留 `BR-06` 编号；MUST NOT 将其他 BR 发现改配给 `BR-06`；原始红队正文不在本仓库。 |

上述裁决语汇是对历史冲突的规范处置，不是对当前树 Cargo 清单的陈述。以下测量必须区分：

- 历史测量基线 `e79da3c732b4161564c0b482b62dc3da96e72ef7` 中存在 `scripts/ci/crate_layers.json`，实测 `rules_version=4`、`declared_normal_edges=38`、`declared_optional_edges=0`、`dev_edges=19`、`known_violations=0`；该历史树存在 `crates/`。
- 当前发布审查基线 `6c61713342f82e72e6b9b47b798c9c8deb91ef8b` 中 `crates/` 与 `scripts/ci/crate_layers.json` 均不存在，因为已接受树为纯架构树；`scripts/ci/pure_arch_policy.py` 禁止 `crates/`、`benchmarks/`、`Cargo.toml`、`Cargo.lock` 与 `*.rs`。本契约 MUST NOT 将历史 Cargo 测量当作当前树证据，也 MUST NOT 重建这些路径。

复现：

```text
git cat-file -e e79da3c732b4161564c0b482b62dc3da96e72ef7:scripts/ci/crate_layers.json   # exit 0
git cat-file -e 6c61713342f82e72e6b9b47b798c9c8deb91ef8b:scripts/ci/crate_layers.json  # exit 1 (absent)
git ls-tree -d --name-only 6c61713342f82e72e6b9b47b798c9c8deb91ef8b crates              # 空输出
```

### 2.1 `BR-06` 一手来源核验边界

`13-engineering-decisions/architecture-freeze-v3-contract.en.md` §A.6 已记录 `NOT-IN-REPO`；中文对照本记录同一结论。在当前基线上执行全仓检索，可复现 16 个文件共 53 行命中；这些命中是契约编号、核销/状态引用、Work Item 提示词/证据引用以及一处不相关的 `INV-BR-06` 标签。没有一条是 `BR-06` 的独立红队原始发现正文。

```text
git grep -n 'BR-06' 6c61713342f82e72e6b9b47b798c9c8deb91ef8b -- '*.md' '*.yaml' '*.yml' | wc -l    # 53
git grep -n 'BR-06' 6c61713342f82e72e6b9b47b798c9c8deb91ef8b -- '*.md' '*.yaml' '*.yml' | cut -d: -f2 | sort -u | wc -l  # 16
```

处置：与 V3 冻结契约一致使用 `NOT-IN-REPO`，保留 `BR-06` 编号，不从相邻发现推测内容，不虚构仓外材料。原始发现核验在取得权威红队来源之前保持待完成。该状态是已完成的一手来源边界处置，不宣称已核验仓外原文。

## 3. `01`–`10` 与 `13` 规范权威边界及 Task-10（`A11`/`A12`）护栏

### 3.1 约束力规则与归档规则

依 `00-governance/architecture-document-management-policy.md` §4.3.1 与 §5.2（及其变更记录 1.22、1.23 的语义澄清），约束力仅由 `normative_status` 决定：`Normative` 内容在其声明范围内具有约束力；`Informative` 内容无论 `usage_status` 或 `modification_status` 如何均不得作为要求来源。`canonical_status` 决定规范位置与范围；不得由 `decision_status`、`usage_status`、`role` 或 `canonical_status` 推导约束力，也不得互相推导。因此 `canonical_status: Canonical` 不是 `Normative` 文档产生约束力的前提，`Candidate`/`Non-Canonical` + `Normative` 在其声明范围内仍具有约束力。本登记表点名的后继文档或控制条款支配该特定条款；未解决的权威冲突须由 Owner 裁决，不得静默合成。

对于以下每个模块，“历史归档”指带 `usage_status: Superseded`、归档元数据、显式历史/退役标记或纯架构化之前实现/评审快照的文件或条款。历史文件保留为可追溯证据；其中的旧 `OPEN`、`BLOCKED`、`PARTIAL`、`IMPLEMENTED`、Cargo 或 `crates/**` 表述 MUST NOT 当作当前要求或当前实现证明。历史标签只有在当前 `Normative` 来源重新表述时才成为当前要求。

### 3.2 逐模块当前权威边界登记表

| 模块 | 当前规范来源面 | 历史归档边界与被取代条款 |
|---|---|---|
| `01-system-architecture` | 当前规范根包括 `system-overview.md`、`system-architecture-specification.md`、`component-map.md`、`responsibility-matrix.md` 与 `system-boundaries.md`；`README.md` 仅为索引。 | 索引/台账文字及历史评审/审计快照仅为导航或证据；纯架构化之前的实现陈述不是当前要求或证明。 |
| `02-domain-model` | 当前规范面包括 `domain-model-overview.md`、`core-entities.md`、`scope-and-permission-model.md`、`phase-1-domain-model-freeze.md` 及现行生命周期/修订契约。 | `phase-2-domain-extension.md` 及其中文对照本已被 `domain-model-overview.md` 明确列为 DM-14 退役历史归档；Phase 2 扩展不是 Phase 1 要求。 |
| `03-memory-brain` | 当前规范面包括 `memory-brain-overview.md` 及主要根规范 `memory-lifecycle-manager.md`、`commit-cursor-semantics.md`、`forget-fence-operation-and-publication-gate.md`、`canonical-memory-store.md`、`memory-brain-guide.md` 和现行规范性伴随契约；`README.md` 仅为索引。 | 该索引在本基线上未报告现行被取代根桩；历史评审、分支锚定快照与纯架构化之前的实现主张保持非规范证据。 |
| `04-memory-compiler` | 当前规范根包括 `compiler-overview.md`、`compiler-state-and-producer-admission.md`、`accepted-receipt-and-idempotency-contract.md`、`extraction-and-normalization.md`、`event-store-contract.md`、`forget-fence-and-derived-registration.md`、`compilation-deduplication-and-required-preservation-contract.md` 与 `module-baseline-and-redlines.md`；根 `README.md` 是阅读指南。 | `compiler-deduplication-ssot-and-partition-isolation-contract.md` 已被编译去重契约取代（`Superseded`）。`phase-3.6-joint-producer-publication-decision.md` 与 `phase-3.6.1-joint-defect-closure-e-addendum.md` 为历史决策记录，其规范状态迁移让位于当前根规范。`decision-change-log.md` 中陈旧的 `OPEN`/`BLOCKED` 条目属于历史陈述，受其自身取代表和当前根规范约束。`memory-compiler -> memory-storage` MUST NOT 重新引入。阅读指南中的 `crates/memory-compiler/**` 实现映射行是纯架构化之前的历史快照，不是当前树证明。 |
| `05-memory-runtime` | 当前规范面包括五个规范根 `runtime-overview.md`、`retrieval-engine.md`、`runtime-scheduling.md`、`working-set-and-cache.md`、`activation-policy-engine.md` 及现行 `Normative` 伴随契约；`README.md` 是指南。 | `index-healing-authority-refresh-and-cutover-contract.md` 已被 `index-healing-authority-refresh-and-bounded-cutover-contract.md` 取代（`Superseded`）。历史分支/blob 锚点与纯架构化之前的 Cargo/运行时主张仅为溯源信息。 |
| `06-memory-context` | 当前规范根包括 `context-architecture.md`、`context-version-immutability-decision.md` 与 `compaction-boundary-forget-backref-and-monotonic-cas-contract.md`；`context-version-contract-convergence.md` 是其所列条款和历史覆盖记录的规范澄清，其他 frontmatter 为 `Normative` 的文档依各自范围生效。 | `requirement-graph-optimizer-and-compaction-fidelity-contract.md` 已 `Superseded`。`context-implementation-coverage.md`（及其中文对照本）是 `Informative` 工作记录快照：其旧 `crates/memory-context/src/lib.rs` 路径与 `IMPLEMENTED`/`PARTIAL` 标签仅为历史证据，不是当前要求或当前运行时证明。与控制收敛或当前 `Normative` 根冲突的旧 `OPEN`/`BLOCKED`/`PARTIAL` 标签为 `SUPERSEDED`。 |
| `07-agent-integration` | 当前规范根包括 `agent-integration-overview.md`、`agent-integration-architecture-completion.md`、`applied-evidence-contract.md`、`delivery-replay-and-currentness.md` 与 `inference-boundary-model.md` 及现行规范性伴随契约。 | `agent-integration-umbrella-1871-convergence-and-ratification-ledger.md` 及其中文对照本为 `Draft`/`Informative` 证据台账，不构成约束要求，也不关闭 `#1871`。旧评审/运行时快照与纯架构化之前的 Cargo/运行时主张属于历史。Phase 2/延期项与 `#1213` 未决边界除非有当前裁决，否则仍属未决。 |
| `08-bmcp-protocol` | 当前规范面包括 `protocol-index.md`（仅索引/状态）、`version-lifecycle-state-machine.md`、`canonical-declaration-jcs-and-receipt-crypto-profile-contract.md` 与 `protocol-baseline-bundle-manifest-and-cross-layer-contract.md` 及现行规范性契约。`protocol-index.md` 在本基线记录 canonical-current 为 `NOT DECLARED`。 | “Historical Candidate Proposal (Retained for Provenance)”章节及已退役/被取代协议版本不是当前要求。`version-release-and-supersession-rule*.md` 为 `Informative` 候选材料，不得覆盖版本生命周期状态机。纯架构化之前的证据与非基线版本提案属于历史。 |
| `09-security-governance` | 当前规范面包括 `security-and-identity-overview.md`、`principal-actor-and-authorization-contract.md`、`scope-and-revocation-policy.md`、`forget-retention-backup-and-erasure-policy.md`、`global-forget-target-inventory-and-completion-evidence.md`、`threat-model-and-adversarial-test-plan.md` 及现行规范性伴随契约；`README.md` 仅为索引。 | `partial-scope-projection-addendum.md` 已被 `scope-and-revocation-policy.md` §15.1 取代（`Superseded`）。`phase2-decision-cache-12d-and-revocable-lease-contract.md` 是 `Informative` Phase 2 材料，不是 Phase 1 要求。历史 91 文件安全治理工作树与旧评审记录不导入为当前规范要求。 |
| `10-storage-consistency` | 当前规范面包括 `storage-physical-consistency-contract.md`、`five-domain-physical-consistency-and-lock-order.md`、`storage-ownership-atomicity-sc13-and-profile-promotion-contract.md`、`unified-forget-restore-fenced-witness-contract.md` 及规范伴随契约（如 `fts5-physical-erasure-tokenization-and-conformance-contract.md`、`global-admission-barrier-cas-linearizability-and-failover-contract.md`）；`README.md` 仅为索引。 | `phase-1-eventstore-outbox-and-watermark-contract.md`、`phase-1-forget-projection-and-recovery-contract.md` 与 `phase-1-storage-authority-and-boundary-contract.md` 均为 `Informative`，不施加要求。README 的历史材料条款支配旧评审/Issue/PR 材料；纯架构化之前的 `crates/**` 主张为历史证据。 |
| `13-engineering-decisions` | `architecture-freeze-v3-contract.en.md` 是唯一 `Canonical`/`Normative` 的 V3 冻结承载；其中文对照本为信息性。本收敛契约以 `Candidate`/`Normative` 在其声明收敛范围内生效；`architecture-freeze-v3-appendix-d-reconciliation-2026-12-08.md` 是 `Informative` 证据台账；`README.md` 仅为索引。 | 历史 `origin/main`（`40afc35e...`）与历史测量基线（`e79da3c7...`）保持测量参考，不是当前树清单。已关闭/未合入 PR 内容不重新作为权威。核销台账摘要不得替代 V3 契约或当前 Owner 决议。 |

### 3.3 Task-10 `A11` 义务保留对照

| 义务 | 本修订保留的结果 |
|---|---|
| `A11-1` | `#2621` 原有三项义务均明确保留并可追溯：（1）§2 的 16 项附录 D 处置与 `BR-06`；（2）§3 的 `01`–`10` 权威/归档边界及 `04`/`06`/`07` 清场；（3）§4 的 `#1865`–`#1875` 实证状态刷新。原义务未删除、替换或静默缩窄。 |
| `A11-2` | §3.1 依治理政策将约束力校准到 `normative_status`；§3.2 为每个 `01`–`10` 与 `13` 模块指定当前来源面与历史边界。冲突旧条款由已识别的当前来源取代，而非按文档数量假设。 |
| `A11-3` | 根规范是唯一规范来源。`docs/en/` 与 `docs/zh-CN/` 镜像 MUST 将 `Source revision`/`源版本` 锚定到当前根 blob SHA，保持标题/表格结构对应，且 MUST NOT 引入互斥规范条款。镜像冲突在镜像侧修正，绝不覆盖根规范。校验使用 `git hash-object` 及 `scripts/check_source_revision_pointers.py`、`scripts/check_bilingual_docs.py`；哈希只证明绑定，不证明语义批准。 |
| `A11-4` | 四类身份域在 §3.4 严格分离；内容相等、数值相近或共享存储 MUST NOT 合并任何两类身份。 |
| `A12` | §3.5 的阶段边界防止 Phase 2 目标混入 Phase 1 必交清单，也防止遗漏 Phase 1 工作却报告完成。 |

### 3.4 跨文档幂等身份矩阵（`A11-4`）

| 身份域 | 控制定义/来源 | 不可互换规则 |
|---|---|---|
| 提交、准入与规范提交身份 | `03-memory-brain/commit-cursor-semantics.md` §1–§2；`04-memory-compiler/accepted-receipt-and-idempotency-contract.md`；`08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md` | `CanonicalCommitCursor` 是 D 按分区拥有的 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`。`AcceptedReceiptId`、`EventId`、`CompileIntentId` 与 `CSubmitOutcome` 分别是准入/编译/C 边界身份，不是 commit cursor。任何 source cursor、outbox offset、attempt ID、幂等键或内容摘要均不得合成规范提交身份。 |
| 投递三元组身份 | `07-agent-integration/applied-evidence-contract.md` §3 与 §6 | 投递尝试仅由 `(delivery_id, attempt_id, context_version_id)` 标识。三者均必填且稳定；相同内容/摘要在不同三元组下属于不同尝试，MUST NOT 合并。终态后的重试须分配新 `attempt_id`；后继 `ContextVersion` 须使用新逻辑 `delivery_id` 或显式不可变后继关系。 |
| 协议版本与 ContextVersion | `08-bmcp-protocol/version-lifecycle-state-machine.md`；`08-bmcp-protocol/protocol-index.md`；`06-memory-context/README.md` 与 `06-memory-context/context-versioning.md` | BMCP 协议/制品版本生命周期（Owner H）与 `ContextVersion`（Owner G）是独立的身份/版本轴。BMCP 生命周期 MUST NOT 与 `ContextVersion` 混同；MCP wire 版本协商是又一独立轴。本基线 BMCP canonical-current 为 `NOT DECLARED`，禁止静默降级。 |
| 遗忘栅栏与游标/纪元令牌 | `03-memory-brain/commit-cursor-semantics.md` §2；`03-memory-brain/forget-fence-operation-and-publication-gate.md`；`06-memory-context/context-version-contract-convergence.md` | D 的 `ForgetFenceCursor` 为 `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`。它不是 `CanonicalCommitCursor`、`IndexWatermark`、`ContextVersion` 或 I 的 `PermissionEpoch`；禁止在这些类型间做算术、投射、复制或替代。缺失/过期栅栏证据必须 Fail-closed。 |

### 3.5 Phase 1 / Phase 2 阶段门禁隔离（`A12`）

Phase 1 仍限于 V3 冻结及当前模块权威已接受的最小范围；本契约不新增 Phase 1 要求，也不把运行时提案转成批准。Phase 2 候选项——包括全图遍历、多策略域原子性、`JF-10` 扩展与 91 份旧安全文档——MUST NOT 混入 Phase 1 必交清单或用来宣称 Phase 1 完成。反之，未解决的 Phase 1 义务 MUST NOT 通过引用 Phase 2 架构而隐藏。任何实现或生产主张仍须有自己的精确版证据与验收。

## 4. 基于实证的 `#1865`–`#1875` Umbrella 状态快照（`6c61713342f82e72e6b9b47b798c9c8deb91ef8b`）

2026-12-23 对 GitHub 的线上只读观察（本文未编辑任何 Issue 正文或勾选框）：

| Umbrella | 线上状态 | 勾选进度 | 实证状态与防虚标规则 |
|---|---|---|---|
| `#1865` | `OPEN` | `0/6` | 纯架构树中存在架构/边界规范文档；文档存在不证明运行时完成。无子项勾选框被勾选。 |
| `#1866` | `OPEN` | `0/45` | 领域模型规范文档存在；历史运行时证据不是当前纯架构树证明。无子项勾选框被勾选。 |
| `#1867` | `OPEN` | `0/11` | Memory Brain 与存储规范文档存在；本文不建立运行时/物理一致性证明。无子项勾选框被勾选。 |
| `#1868` | `OPEN` | `0/8` | `04-memory-compiler` 契约与归档边界见 §3.2；无子项勾选框被勾选，不宣称运行时符合。 |
| `#1869` | `CLOSED` | `0/8` | GitHub 状态为 `CLOSED`；8 个子项勾选框仍全部未勾。关闭不等于运行时符合，也不证明每个子项完成。 |
| `#1870` | `CLOSED` | `0/15` | GitHub 状态为 `CLOSED`；15 个子项勾选框仍全部未勾。关闭不等于运行时符合，也不证明每个子项完成。 |
| `#1871` | `OPEN` | `0/6` | `07-agent-integration` 契约存在，其 Umbrella 台账明确不关闭 `#1871`；无子项勾选框被勾选。 |
| `#1872` | `OPEN` | `0/11` | 安全/授权/全局遗忘规范契约存在；无子项勾选框被勾选，不宣称运行时证明。 |
| `#1873` | `OPEN` | `0/4` | BMCP 协议契约存在；canonical-current 仍为 `NOT DECLARED`；无子项勾选框被勾选。 |
| `#1874` | `CLOSED` | `0/9` | GitHub 状态为 `CLOSED`；9 个子项勾选框仍全部未勾。关闭不证明本纯架构树中的 Rust/运行时完成。 |
| `#1875` | `OPEN` | `0/71` | 非阻塞 P2 治理/文档积压；71 个子项勾选框仍未勾，且 MUST 仅凭逐项一手证据勾选。 |

观察合计：`0/194` 个子项勾选框已勾。以上 11 个 Issue 的标题、状态与勾选计数是所述基线的线上快照；仓库内变更无法改写 GitHub Issue 清单。实际更新 Issue 勾选框需要单独的授权 Issue 编辑及逐项证据。

```text
gh issue view 1865 --repo oahcom/AiMemoryBrainArchitecture --json number,state,title,body
# 对 #1866..#1875 重复并统计正文中的 [x]/[ ] 标记
```

## 5. 验证边界与剩余门禁

本契约是文档/架构处置，不建立运行时符合、生产就绪、安全验收、独立语义评审或 Owner 批准。仓库检查只验证结构与锚定修订；精确 PR 检查状态必须在精确 PR head 上读取。

可复现只读基线检查：

```text
git cat-file -e e79da3c732b4161564c0b482b62dc3da96e72ef7:scripts/ci/crate_layers.json   # exit 0
git cat-file -e 6c61713342f82e72e6b9b47b798c9c8deb91ef8b:scripts/ci/crate_layers.json  # exit 1
git grep -n 'BR-06' 6c61713342f82e72e6b9b47b798c9c8deb91ef8b -- '*.md' '*.yaml' '*.yml' | wc -l  # 53
gh issue view 1869 --repo oahcom/AiMemoryBrainArchitecture --json state  # "CLOSED"
```

剩余门禁：`BR-06` 仓外红队原文的一手核验；Umbrella 的实际逐项勾选；实现/运行时证据；独立双语语义评审；以及 `#2621` 的 Owner 验收。本文不虚构、也不将任何一项标为完成。
