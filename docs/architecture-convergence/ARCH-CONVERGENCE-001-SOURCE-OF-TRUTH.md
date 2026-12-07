---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
      last_verified_date: "2026-12-06"
      last_verification_note: "来源分类、Owner 分支观察与证据登记仅构成非规范性清单，未完成所有来源在当前控制基线上的重新取证及 Owner 接受核验。"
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
    canonical_scope: "Non-normative architecture source provenance inventory, Owner source classification, and evidence register"
    canonical_scope_id: "architecture-convergence/arch-convergence-001-source-of-truth"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "source-of-truth"
      - "source-provenance"
      - "owner-inventory"
      - "evidence-register"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# ARCH-CONVERGENCE-001 — Source of Truth Inventory
# ARCH-CONVERGENCE-001 — 架构规范事实源清单

- Program: ARCH-CONVERGENCE-001
- Workstream: A — Architecture Source of Truth & Contract Inventory
- Status: **DRAFT / EVIDENCE INVENTORY / NON-NORMATIVE**
- Control baseline: `main@40afc35eb83761aa0f64dac893198bb064542a49`
- Inventory date: 2026-11-18
- Rule: This inventory classifies source provenance; it does not approve, amend, supersede, or merge any Owner contract.

- 项目：ARCH-CONVERGENCE-001
- 工作流：A — 架构事实源与契约清单
- 状态：**DRAFT / EVIDENCE INVENTORY / NON-NORMATIVE**
- 控制基线：`main@40afc35eb83761aa0f64dac893198bb064542a49`
- 清单日期：2026-11-18
- 规则：本清单仅对来源进行分类，不批准、修订、取代或合并任何 Owner 契约。

## 1. Executive result / 执行摘要

The sole control baseline for this inventory is `main@40afc35eb83761aa0f64dac893198bb064542a49`. Observations from earlier repository states, Owner branch snapshots, and historical PR metadata are not current facts for this baseline unless independently reverified against it.

The inventory records a limited normative and documentation foundation, alongside unresolved source-publication, ownership, approval-provenance, and cross-Owner acceptance questions. The presence of a document on an Owner branch does not by itself establish publication on `main`, governance approval, or current cross-Owner acceptance.

This inventory does not change `main` or any Owner branch. Source pins and status observations are evidence references with explicitly bounded scope.

本清单唯一控制基线为 `main@40afc35eb83761aa0f64dac893198bb064542a49`。较早仓库状态、Owner 分支快照和历史 PR 元数据中的观察，除非已在该基线上重新独立取证，否则不得视为该基线的当前事实。

本清单记录有限的规范与文档基础，同时登记尚未解决的来源发布、所有权、审批来源和跨 Owner 验收问题。某份文档存在于 Owner 分支，并不能单独证明它已发布到 `main`、已获治理批准或已获当前跨 Owner 接受。

本清单不修改 `main` 或任何 Owner 分支。来源固定信息和状态观察均为有明确适用范围的证据引用。

## 2. Frozen GitHub baseline / GitHub 基线

### HISTORICAL SNAPSHOT @ e52594f181d2edb77448adcfed64a0fbdffaf3aa

At the historical baseline `e52594f181d2edb77448adcfed64a0fbdffaf3aa`, the recursive tree was recorded as containing 126 entries with `truncated=false`. The historical observation also recorded the then-current `main` reference, several blob identifiers, and a repository implementation-status description. None of those observations is asserted as the state of `main@40afc35eb83761aa0f64dac893198bb064542a49`.

历史基线 `e52594f181d2edb77448adcfed64a0fbdffaf3aa` 的记录显示，当时递归树包含 126 个条目，且 `truncated=false`。该历史观察还记录了当时的 `main` 引用、若干 blob 标识和仓库实现状态描述。这里不将这些观察宣称为 `main@40afc35eb83761aa0f64dac893198bb064542a49` 的状态。

| Item | Historical observation at `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | Current treatment |
|---|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` | Repository identity; control baseline remains the pinned commit |
| Default branch | `main` | Control baseline is the specified commit, not an unpinned live ref |
| Main HEAD | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | HISTORICAL SNAPSHOT; not the current control baseline |
| Main recursive tree | 126 entries; `truncated=false` | HISTORICAL SNAPSHOT; current tree count is UNKNOWN |
| README blob | `429e873bd5bf081e10a449b27e3495428e1046f1` | HISTORICAL SNAPSHOT; current blob at the control baseline is not inferred |
| Documentation portal blob | `c6420882476fc905ce313d93c809ba4896b2c542` | HISTORICAL SNAPSHOT; current blob at the control baseline is not inferred |
| Architecture invariants blob | `33b037318e459ebb73bea33b3186f31a41d5dcfe` | HISTORICAL SNAPSHOT; current blob at the control baseline is not inferred |
| Responsibility matrix blob | `fbeb6935fe874e6c843c25c3a891d6b3242cbfd3` | HISTORICAL SNAPSHOT; current blob at the control baseline is not inferred |
| Domain overview blob | `4d1debc0ec19b3917f9e76d04bb66da4df4cd346` | HISTORICAL SNAPSHOT; current blob at the control baseline is not inferred |
| Main implementation status | Historical README described architecture definition and implementation as not started by design | HISTORICAL SNAPSHOT; current implementation status must be checked from the pinned tree and implementation evidence |

| 项目 | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` 的历史观察 | 当前处理 |
|---|---|---|
| 仓库 | `oahcom/AiMemoryBrainArchitecture` | 仓库身份；控制基线仍为指定 commit |
| 默认分支 | `main` | 控制基线为指定 commit，而非未固定的实时引用 |
| Main HEAD | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | HISTORICAL SNAPSHOT；不是当前控制基线 |
| Main 递归树 | 126 entries；`truncated=false` | HISTORICAL SNAPSHOT；当前树条目数为 UNKNOWN |
| README blob | `429e873bd5bf081e10a449b27e3495428e1046f1` | HISTORICAL SNAPSHOT；不推断控制基线上的当前 blob |
| 文档门户 blob | `c6420882476fc905ce313d93c809ba4896b2c542` | HISTORICAL SNAPSHOT；不推断控制基线上的当前 blob |
| 架构不变量 blob | `33b037318e459ebb73bea33b3186f31a41d5dcfe` | HISTORICAL SNAPSHOT；不推断控制基线上的当前 blob |
| 职责矩阵 blob | `fbeb6935fe874e6c843c25c3a891d6b3242cbfd3` | HISTORICAL SNAPSHOT；不推断控制基线上的当前 blob |
| 领域概览 blob | `4d1debc0ec19b3917f9e76d04bb66da4df4cd346` | HISTORICAL SNAPSHOT；不推断控制基线上的当前 blob |
| Main 实现状态 | 历史 README 将其描述为架构定义阶段，并称按设计尚未开始实现 | HISTORICAL SNAPSHOT；当前实现状态必须依据固定树和实现证据核验 |

The historical tree count, historical blob identifiers, and historical implementation-status description must not be used as current-baseline evidence. Reverification requires reading the exact tree and file contents at `40afc35eb83761aa0f64dac893198bb064542a49`, recording the returned tree/blob identifiers, and comparing the relevant content.

历史树条目数、历史 blob 标识和历史实现状态描述不得用作当前基线证据。重新核验必须读取 `40afc35eb83761aa0f64dac893198bb064542a49` 上的精确树和文件内容，记录返回的 tree/blob 标识，并比较相关内容。

## 3. Main source classification / Main 来源分类

### 3.1 Classification vocabulary / 分类词表

- **AUTHORITATIVE** — A source explicitly states normative authority or an approved baseline within its stated scope.
- **APPROVED** — An explicit approval record exists for the exact scope and version.
- **CANDIDATE** — A proposed design or technology that is not binding.
- **DRAFT** — Work in progress or an explicitly non-normative proposal.
- **HISTORICAL** — Material retained for historical context and not asserted as current authority.
- **UNVERIFIED** — Provenance, approval, or currentness has not been established by sufficient evidence.

- **AUTHORITATIVE** — 来源明确声明其适用范围内的规范性权威或已批准基线。
- **APPROVED** — 存在针对精确适用范围和版本的明确批准记录。
- **CANDIDATE** — 尚不具约束力的候选设计或技术方案。
- **DRAFT** — 正在编写的内容或明确标记为非规范性的提案。
- **HISTORICAL** — 为历史背景保留的材料，不宣称其具有当前权威。
- **UNVERIFIED** — 尚无充分证据确立其来源、审批状态或当前有效性。

### 3.2 Main source inventory / Main 来源清单

The following paths and classifications are the inventory entries associated with the pinned baseline. A classification applies only to the stated source scope; it does not transfer authority to a different Owner or contract.

以下路径和分类为固定基线对应的清单条目。分类仅适用于所声明的来源范围，不会将权威转移给其他 Owner 或契约。

| Main path | Blob SHA | Classification | Scope / limit |
|---|---|---|---|
| `00-governance/architecture-invariants.md` | `33b037318e459ebb73bea33b3186f31a41d5dcfe` | AUTHORITATIVE | Main normative invariants I-01..I-24 |
| `00-governance/bilingual-documentation-policy.md` | `b51b054b9f1022133666542680df74dfe19de2fb` | AUTHORITATIVE | Bilingual change policy |
| `00-governance/design-principles.md` | `192e6ba6e9287792a02b679dda0d391844270228` | AUTHORITATIVE | Main principles; reconciliation with the B Fact/Claim ADR remains necessary |
| `01-system-architecture/responsibility-matrix.md` | `fbeb6935fe874e6c843c25c3a891d6b3242cbfd3` | AUTHORITATIVE | Existing logical responsibility matrix; predates detailed Owner branch contracts |
| `01-system-architecture/system-overview.md` | `995a1c5a3815d7e7b81b8d7f2ccc546c91d4c256` | AUTHORITATIVE | High-level architecture baseline |
| `02-domain-model/domain-model-overview.md` | `4d1debc0ec19b3917f9e76d04bb66da4df4cd346` | AUTHORITATIVE | States a DECIDED baseline; §5 describes Claim as canonical and Fact as a qualified interpretation |
| `02-domain-model/core-entities.md` | `8cb5a674eec8eac1f3c4d83c400dc08d00166f23` | AUTHORITATIVE | Main domain model source; Fact/Claim identity remains subject to ADR |
| `07-agent-integration/*` | See recursive tree | AUTHORITATIVE / scope-limited | Main integration documents; detailed C branch contract currentness must be reconciled separately |
| `13-engineering-decisions/technology-architecture-blueprint.md` | `7b6f2d139217dbe13ab3a3af31bfbff525f20e71` | CANDIDATE | TAB-001 candidate blueprint; not a technology freeze |
| `docs/README.md`, `docs/translation-status.md` | `c642088...`, `7b15c500...` | AUTHORITATIVE for documentation navigation/status | Reader guides do not replace detailed Owner contracts |
| `README.md`, `ARCHITECTURE_ROADMAP.md` | `429e873...`, `2928936...` | AUTHORITATIVE for repository claims/navigation | Repository navigation sources; path-map correctness must be evaluated against the pinned tree |

| Main 路径 | Blob SHA | 分类 | 范围 / 限制 |
|---|---|---|---|
| `00-governance/architecture-invariants.md` | `33b037318e459ebb73bea33b3186f31a41d5dcfe` | AUTHORITATIVE | Main 规范性不变量 I-01..I-24 |
| `00-governance/bilingual-documentation-policy.md` | `b51b054b9f1022133666542680df74dfe19de2fb` | AUTHORITATIVE | 双语变更政策 |
| `00-governance/design-principles.md` | `192e6ba6e9287792a02b679dda0d391844270228` | AUTHORITATIVE | Main 原则；仍需与 B Fact/Claim ADR 对账 |
| `01-system-architecture/responsibility-matrix.md` | `fbeb6935fe874e6c843c25c3a891d6b3242cbfd3` | AUTHORITATIVE | 现有逻辑职责矩阵；早于详细 Owner 分支契约 |
| `01-system-architecture/system-overview.md` | `995a1c5a3815d7e7b81b8d7f2ccc546c91d4c256` | AUTHORITATIVE | 高层架构基线 |
| `02-domain-model/domain-model-overview.md` | `4d1debc0ec19b3917f9e76d04bb66da4df4cd346` | AUTHORITATIVE | 声明 DECIDED 基线；§5 将 Claim 描述为 canonical，将 Fact 描述为有条件的解释 |
| `02-domain-model/core-entities.md` | `8cb5a674eec8eac1f3c4d83c400dc08d00166f23` | AUTHORITATIVE | Main 领域模型来源；Fact/Claim 身份仍受 ADR 约束 |
| `07-agent-integration/*` | 见递归树 | AUTHORITATIVE / scope-limited | Main 集成文档；C 分支详细契约的当前性须另行对账 |
| `13-engineering-decisions/technology-architecture-blueprint.md` | `7b6f2d139217dbe13ab3a3af31bfbff525f20e71` | CANDIDATE | TAB-001 候选蓝图；不是技术冻结 |
| `docs/README.md`, `docs/translation-status.md` | `c642088...`, `7b15c500...` | AUTHORITATIVE for documentation navigation/status | 阅读指南不能替代详细 Owner 契约 |
| `README.md`, `ARCHITECTURE_ROADMAP.md` | `429e873...`, `2928936...` | AUTHORITATIVE for repository claims/navigation | 仓库导航来源；路径映射正确性必须对照固定树判断 |

The historical `e52594f181d2edb77448adcfed64a0fbdffaf3aa` recursive-tree observation recorded the root directories as `00-governance`, `01-system-architecture`, `02-domain-model`, `07-agent-integration`, `13-engineering-decisions`, `14-ai-development`, `docs`, and `reviews`. Whether the same root-directory inventory applies at the control baseline is UNKNOWN until the recursive tree at `40afc35eb83761aa0f64dac893198bb064542a49` is read and compared.

历史快照 `e52594f181d2edb77448adcfed64a0fbdffaf3aa` 的递归树观察记录了以下根目录：`00-governance`、`01-system-architecture`、`02-domain-model`、`07-agent-integration`、`13-engineering-decisions`、`14-ai-development`、`docs` 和 `reviews`。在读取并比较 `40afc35eb83761aa0f64dac893198bb064542a49` 的递归树之前，这一根目录清单是否同样适用于控制基线仍为 UNKNOWN。

## 4. Owner branch source inventory / Owner 分支来源清单

### HISTORICAL SNAPSHOT — Owner branch observations

The following Owner branch heads, blob counts, and source descriptions are historical observations. They are not asserted to be the current branch heads or current tree contents at the control baseline. Branch presence is not equivalent to publication on `main`, governance approval, or cross-Owner acceptance.

以下 Owner 分支 HEAD、blob 数量和来源描述均为历史观察。不宣称它们是控制基线时的当前分支 HEAD 或当前树内容。分支存在不等于已发布到 `main`、已获治理批准或已获跨 Owner 接受。

| Owner | Historical branch | HISTORICAL SNAPSHOT head SHA | Historical blob count | Historical source observation |
|---|---|---|---:|---|
| A | `session-a-integration-2026-11-16` | `6e05831d264040e0e3b3359245b1e01ea613b46c` | 128 | Review/integration packages; not a domain Owner contract |
| B | `session-b-domain-model-phase3` | `2faf8ec38f14dba49e7263d7a60804dae1a74ee2` | 58 | Domain model, typed references, Fact/Claim ADR proposals |
| C | `session-c-agent-integration-2026-11-16` | `88992da30331121b81cf2773acab11d921daf281` | 136 | Provider Outcome, inference boundary, schemas, vectors and tests |
| D | `session-d-memory-brain-2026-11-16` | `194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f` | 86 | Canonical Store, lifecycle, versioning, Forget Fence, producer admission |
| E | `session-e-memory-compiler-2026-11-16` | `ee098e14747d9915de5b3efb63b3a8dd77f670ed` | 54 | Accepted Receipt, compiler stages, provenance, derived registration |
| F | `session-f-memory-runtime` | `1908ce4d233b20f7cafd00cb679affd01bd15174` | 49 | Retrieval, activation, working set, Forget suppression |
| G | `session-g-memory-context` | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | 50 | Context lifecycle/versioning and Applied persistence proposal |
| H | `session-h-bmcp-protocol` | `6608cde89d959257db612d8ff8080f631333f3f3` | 216 | BMCP schemas, validators, conformance vectors and tests; integrity incident required reconciliation |
| I | `session-i-security-governance-2026-11-16` | `0d071bf1ee7cc71912398c6ae57e4496e08f44ab` | 139 | Identity, authorization, PermissionEpoch, Forget inventory and restore governance |
| Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `830a559bd2f4ec72608f5a51e1a0b43779f2b989` | 122 | Storage/COC/JF-10 work under `reviews/storage-consistency/`; no root `09-storage-and-index/` source tree in this snapshot |

| Owner | 历史分支 | HISTORICAL SNAPSHOT head SHA | 历史 blob 数 | 历史来源观察 |
|---|---|---|---:|---|
| A | `session-a-integration-2026-11-16` | `6e05831d264040e0e3b3359245b1e01ea613b46c` | 128 | Review/集成材料；不是领域 Owner 契约 |
| B | `session-b-domain-model-phase3` | `2faf8ec38f14dba49e7263d7a60804dae1a74ee2` | 58 | 领域模型、类型化引用、Fact/Claim ADR 提案 |
| C | `session-c-agent-integration-2026-11-16` | `88992da30331121b81cf2773acab11d921daf281` | 136 | Provider Outcome、推理边界、Schema、向量和测试 |
| D | `session-d-memory-brain-2026-11-16` | `194c4c8d64972547cdbcf3fe64bd806c4d1d6a2f` | 86 | Canonical Store、生命周期、版本化、Forget Fence、生产者准入 |
| E | `session-e-memory-compiler-2026-11-16` | `ee098e14747d9915de5b3efb63b3a8dd77f670ed` | 54 | Accepted Receipt、编译器阶段、来源追踪、派生注册 |
| F | `session-f-memory-runtime` | `1908ce4d233b20f7cafd00cb679affd01bd15174` | 49 | 检索、激活、工作集、Forget 抑制 |
| G | `session-g-memory-context` | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | 50 | Context 生命周期/版本化及 Applied 持久化提案 |
| H | `session-h-bmcp-protocol` | `6608cde89d959257db612d8ff8080f631333f3f3` | 216 | BMCP Schema、验证器、一致性向量和测试；完整性事件当时仍需对账 |
| I | `session-i-security-governance-2026-11-16` | `0d071bf1ee7cc71912398c6ae57e4496e08f44ab` | 139 | 身份、授权、PermissionEpoch、Forget 清单和恢复治理 |
| Storage | `session-storage-consistency-forget-atomicity-2026-11-16` | `830a559bd2f4ec72608f5a51e1a0b43779f2b989` | 122 | Storage/COC/JF-10 工作位于 `reviews/storage-consistency/`；该快照没有根级 `09-storage-and-index/` 来源树 |

### 4.1 Exact contract status observations / 契约状态观察

### HISTORICAL SNAPSHOT — Owner contract observations

The following eight observations describe the historical Owner artifacts and branch snapshots recorded for this inventory. They are not current approval or implementation claims for the control baseline. Each item is UNKNOWN as a statement of current status until the relevant Owner branch/ref and exact document version are reread and verified.

以下八条观察描述本清单记录的历史 Owner 材料和分支快照。它们不是控制基线上的当前审批或实现结论。每条观察作为当前状态陈述均为 UNKNOWN，直至重新读取并核验相关 Owner 分支/ref 和精确文档版本。

1. **B — Fact/Claim ADR:** The historical `02-domain-model/ADR-001-fact-claim-semantics.md` stated `ADR-BLOCKED`; the historical record did not identify a formal Architecture Governance decision. A second ADR artifact was also recorded as `ADR-BLOCKED`. The historical Main Domain Model Overview and governance invariant/principle wording were described as conflicting. Current status is UNKNOWN. Reverify the exact B branch ref, both ADR documents, and the pinned Main domain/governance sources, then inspect the approval record and compare the exact versions.

   **B — Fact/Claim ADR：** 历史 `02-domain-model/ADR-001-fact-claim-semantics.md` 标记为 `ADR-BLOCKED`；历史记录未发现正式 Architecture Governance 决定。另一份 ADR 材料也被记录为 `ADR-BLOCKED`。历史 Main Domain Model Overview 与治理不变量/原则措辞被描述为存在冲突。当前状态为 UNKNOWN。复验时应读取精确 B 分支 ref、两份 ADR 文档及固定 Main 领域/治理来源，再检查批准记录并比较精确版本。

2. **D — Canonical Store and Forget:** The historical `03-memory-brain/canonical-memory-store.md` marked authority/immutability as DECIDED while detailed record layouts and transaction implementation remained CANDIDATE. The historical artifact explicitly left Fact/Claim persistence ADR-BLOCKED. It assigned global completion/physical erasure to I and local execution to other Owners. Current status is UNKNOWN. Reverify the D branch ref, the exact Canonical Store and Forget contract versions, and any later Owner decisions.

   **D — Canonical Store 与 Forget：** 历史 `03-memory-brain/canonical-memory-store.md` 将 authority/immutability 标记为 DECIDED，同时将详细记录布局和事务实现保留为 CANDIDATE。历史材料明确将 Fact/Claim 持久化标记为 ADR-BLOCKED，并将全局完成/物理擦除职责分配给 I、将本地执行分配给其他 Owner。当前状态为 UNKNOWN。复验时应读取 D 分支 ref、精确 Canonical Store 与 Forget 契约版本，以及后续 Owner 决定。

3. **E — Accepted Receipt:** The historical `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` was recorded as CANDIDATE; Storage realization, D producer APIs, H envelope, and I policy approval were recorded as OPEN. Current status is UNKNOWN. Reverify the E branch ref, exact contract version, and the referenced Storage/D/H/I acceptance artifacts.

   **E — Accepted Receipt：** 历史 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 被记录为 CANDIDATE；Storage 实现、D producer API、H envelope 和 I policy approval 被记录为 OPEN。当前状态为 UNKNOWN。复验时应读取 E 分支 ref、精确契约版本，以及所引用的 Storage/D/H/I 验收材料。

4. **G — Applied persistence:** The historical Phase 3.8.22 artifact stated that G owns the unique durable Applied decision, while identifying itself as `G-OWNED NORMATIVE DESIGN DRAFT`, with implementation not verified and cross-Owner acceptance required. It disclaimed an independent human Owner signature. Current status is UNKNOWN. Reverify the exact G contract version, its approval applicability, implementation references, and cross-Owner acceptance records.

   **G — Applied 持久化：** 历史 Phase 3.8.22 材料称 G 拥有唯一持久化 Applied 决定，同时将自身标记为 `G-OWNED NORMATIVE DESIGN DRAFT`，并注明实现未验证且需要跨 Owner 验收。该材料不声称具有独立自然人 Owner 签名。当前状态为 UNKNOWN。复验时应读取精确 G 契约版本、审批适用性、实现引用和跨 Owner 验收记录。

5. **I — Global Forget:** The historical `global-forget-target-inventory-and-completion-evidence.md` was recorded as a CANDIDATE global governance contract; D/E/F/G/H/Storage conformance was recorded as OPEN. Current status is UNKNOWN. Reverify the I branch ref, exact inventory contract version, and the named Owner conformance evidence.

   **I — Global Forget：** 历史 `global-forget-target-inventory-and-completion-evidence.md` 被记录为 CANDIDATE 全局治理契约；D/E/F/G/H/Storage 一致性被记录为 OPEN。当前状态为 UNKNOWN。复验时应读取 I 分支 ref、精确 inventory 契约版本和所列 Owner 一致性证据。

6. **Storage — L1/L4:** The historical `reviews/storage-consistency/phase-3.8.2-storage-serialization-topology-adr.md` selected L1 logical Option A (one serializable transaction domain per Canonical Memory authority), while L4 physical engine/deployment remained OPEN. The artifact was in a review path rather than a published root Storage specification directory. Current status is UNKNOWN. Reverify the Storage branch ref, exact ADR version, Owner decision, and canonical publication location.

   **Storage — L1/L4：** 历史 `reviews/storage-consistency/phase-3.8.2-storage-serialization-topology-adr.md` 选择了 L1 逻辑 Option A（每个 Canonical Memory authority 使用一个可串行化事务域），而 L4 物理引擎/部署仍为 OPEN。该材料位于 review 路径，而非已发布的根级 Storage 规范目录。当前状态为 UNKNOWN。复验时应读取 Storage 分支 ref、精确 ADR 版本、Owner 决定和规范发布位置。

7. **H — branch integrity:** The historical PR #90/#91 records described an H tree-integrity incident, a restored commit, a later live branch ref, and a comparison between those snapshots. The historical record also stated that H Applied Evidence CI 11/11 was pinned to the restored commit and did not automatically verify the later head. Current status is UNKNOWN. Reverify the incident and restoration ancestry, the current H branch ref and recursive tree digest, and the exact CI run head SHA and conclusion.

   **H — 分支完整性：** 历史 PR #90/#91 记录描述了 H 树完整性事件、恢复提交、后续实时分支 ref，以及这些快照之间的比较。历史记录还称 H Applied Evidence CI 11/11 固定在恢复提交上，并未自动验证后续 head。当前状态为 UNKNOWN。复验时应检查事件与恢复提交的 ancestry、当前 H 分支 ref 和递归 tree digest，以及精确 CI run 的 head SHA 和结论。

8. **C — branch integrity and Provider Outcome:** The historical C branch record described a live ref one commit ahead of an incident head and a restored source tree. It also stated that PR #92 remained open and targeted the C research branch, and that bounded Provider Outcome tests did not establish end-to-end C/Brain proof. Current status is UNKNOWN. Reverify the C branch ref, incident/restoration ancestry, PR metadata, and exact test-run head SHA and coverage.

   **C — 分支完整性与 Provider Outcome：** 历史 C 分支记录描述了一个比事件 head 超前一个提交的实时 ref，以及恢复后的源树。该记录还称 PR #92 仍为开放状态且目标为 C research branch，并指出有限范围的 Provider Outcome 测试不能证明 C/Brain 端到端成立。当前状态为 UNKNOWN。复验时应检查 C 分支 ref、事件/恢复 ancestry、PR 元数据，以及精确测试 run 的 head SHA 和覆盖范围。

## 5. README path-map and publication conflicts / 路径映射与发布冲突

### HISTORICAL SNAPSHOT — path-map observations

The following path-map table records the historical comparison between README-declared source paths, the historical Main tree, and Owner branch evidence. These entries are not current path-presence assertions for the control baseline. Current presence, absence, and ownership are UNKNOWN until each path is checked in the recursive tree at `40afc35eb83761aa0f64dac893198bb064542a49` and compared with the exact Owner source.

以下路径映射表记录 README 声明的来源路径、历史 Main 树和 Owner 分支证据之间的历史比较。这些条目不是控制基线上的当前路径存在性结论。当前路径是否存在、缺失及其所有权均为 UNKNOWN，须在 `40afc35eb83761aa0f64dac893198bb064542a49` 的递归树中逐项检查，并与精确 Owner 来源比较。

| README-declared source path | Historical Main tree observation | Historical Owner evidence | Historical finding |
|---|---|---|---|
| `02-domain-model/` | Present | B branch present | Historical PR #89 report incorrectly called it missing |
| `03-memory-brain/` | Missing | D branch present | Owner source was not published on historical Main |
| `04-memory-compiler/` | Missing | E branch present | Owner source was not published on historical Main |
| `05-memory-runtime/` | Missing | F branch present | Owner source was not published on historical Main |
| `06-memory-context/` | Missing | G branch present | Owner source was not published on historical Main |
| `07-agent-integration/` | Present | C branch had a newer expanded package | Main source currentness required reconciliation |
| `08-protocols/` | Missing | H branch used `08-bmcp-protocol/` | Historical path naming mismatch |
| `09-storage-and-index/` | Missing | Storage work was under `reviews/storage-consistency/` | Historical normative source directory absence |
| `10-security-and-governance/` | Missing | I branch normative files were under `09-security-governance/`; the branch also contained a second `10-security-and-governance/` directory | Historical path/namespace conflict |
| `11-consistency-and-recovery/` | Missing | COC/JF-10 artifacts were mainly in Storage reviews and D/I/H Owner artifacts | No single historical published source root |
| `12-testing-and-acceptance/` | Missing | Tests existed in H/C branch trees; Main had a reader guide only | Historical test-source publication gap |

| README 声明的来源路径 | 历史 Main 树观察 | 历史 Owner 证据 | 历史发现 |
|---|---|---|---|
| `02-domain-model/` | Present | B 分支存在 | 历史 PR #89 报告错误地将其列为缺失 |
| `03-memory-brain/` | Missing | D 分支存在 | Owner 来源未发布到历史 Main |
| `04-memory-compiler/` | Missing | E 分支存在 | Owner 来源未发布到历史 Main |
| `05-memory-runtime/` | Missing | F 分支存在 | Owner 来源未发布到历史 Main |
| `06-memory-context/` | Missing | G 分支存在 | Owner 来源未发布到历史 Main |
| `07-agent-integration/` | Present | C 分支有更新且扩展的材料包 | Main 来源当前性需要对账 |
| `08-protocols/` | Missing | H 分支使用 `08-bmcp-protocol/` | 历史路径命名不一致 |
| `09-storage-and-index/` | Missing | Storage 工作位于 `reviews/storage-consistency/` | 历史规范来源目录缺失 |
| `10-security-and-governance/` | Missing | I 分支规范文件位于 `09-security-governance/`；该分支还包含第二个 `10-security-and-governance/` 目录 | 历史路径/命名空间冲突 |
| `11-consistency-and-recovery/` | Missing | COC/JF-10 材料主要位于 Storage review 和 D/I/H Owner 材料中 | 历史上没有单一已发布来源根目录 |
| `12-testing-and-acceptance/` | Missing | 测试存在于 H/C 分支树；Main 只有阅读指南 | 历史测试来源发布缺口 |

The historical README and documentation portal stated that reader guides do not override detailed Owner specifications. The historical translation-status record also marked detailed source-level translation for multiple Owner specifications as NOT STARTED. A bilingual reader guide alone therefore did not establish bilingual parity for normative fields, states, or schemas. Whether these statements and statuses remain current at the control baseline is UNKNOWN and requires rereading the exact documentation and translation-status files at the pinned commit.

历史 README 和文档门户规定阅读指南不能覆盖详细 Owner 规范。历史 translation-status 记录还将多个 Owner 规范的源级翻译标记为 NOT STARTED。因此，仅有双语阅读指南并不能证明规范字段、状态或 Schema 已实现双语一致性。这些陈述和状态在控制基线是否仍然有效为 UNKNOWN，须重新读取固定提交上的精确文档和 translation-status 文件。

## 6. Related PR evidence / 相关 PR 证据

### HISTORICAL SNAPSHOT — PR observations

The PR states below are historical metadata observations, not current PR states and not approval evidence. In particular, the historical PR #89 observation and the historical PRODUCT-FIRST-001 PR #74–#79 observations must not be presented as current GitHub status. Reverification requires reading each PR's current `state`, `draft`, `merged_at`, `merge_commit_sha`, base/head refs, and checking whether any merge commit is reachable from the pinned `main@40afc35eb83761aa0f64dac893198bb064542a49` history.

以下 PR 状态均为历史元数据观察，不是当前 PR 状态，也不是批准证据。尤其不得将历史 PR #89 观察和历史 PRODUCT-FIRST-001 PR #74–#79 观察表述为当前 GitHub 状态。重新核验时须读取每个 PR 当前的 `state`、`draft`、`merged_at`、`merge_commit_sha`、base/head refs，并检查任何 merge commit 是否可从固定的 `main@40afc35eb83761aa0f64dac893198bb064542a49` 历史到达。

| PR | Historical observed state | Historical evidence status / significance |
|---|---|---|
| #89 | Open / Draft / Unmerged | PRODUCT-FIRST integration proposal; historical report blob `3e7f0fc...`; non-normative |
| #74–#79 | All Open / Draft / Unmerged | Six product research proposals; historical records stated no Brain implementation or end-to-end conformance |
| #66 | Open / Draft / Unmerged | D Forget terminalization proposal; based on D branch, not Main |
| #68 | Open / Draft / Unmerged | I Forget authorization proposal; based on I branch, not Main |
| #71 | Open / Draft / Unmerged | Storage Forget terminalization/read-suppression proposal; based on Storage branch, not Main |
| #80–#83 | Open / Draft / Unmerged | Forget model, Memory OS, Memory IR and coordination research |
| #84–#86 | Open / Draft / Unmerged | Breakthrough coordinator and B/C research |
| #87–#88 | Open / Draft / Unmerged | B-02 reconciliation and bounded Forget formal review |
| #90–#91 | Open / Draft / Unmerged | H/C branch-tree integrity incident reviews |
| #92 | Open; non-draft at last historical metadata read; unmerged | C review/remediation; targeted C research branch, not Main |
| #93 | Open / Draft / Unmerged | Breakthrough integration; explicitly not Owner sign-off and no P0 closure |
| #94 | Open / Draft / Unmerged | C workflow path-filter correction; schema-only trigger execution pending in the historical record |

| PR | 历史观察状态 | 历史证据状态 / 意义 |
|---|---|---|
| #89 | Open / Draft / Unmerged | PRODUCT-FIRST 集成提案；历史报告 blob `3e7f0fc...`；非规范性 |
| #74–#79 | 全部 Open / Draft / Unmerged | 六份产品研究提案；历史记录称没有 Brain 实现或端到端一致性证明 |
| #66 | Open / Draft / Unmerged | D Forget terminalization 提案；基于 D 分支而非 Main |
| #68 | Open / Draft / Unmerged | I Forget authorization 提案；基于 I 分支而非 Main |
| #71 | Open / Draft / Unmerged | Storage Forget terminalization/read-suppression 提案；基于 Storage 分支而非 Main |
| #80–#83 | Open / Draft / Unmerged | Forget 模型、Memory OS、Memory IR 和协调研究 |
| #84–#86 | Open / Draft / Unmerged | Breakthrough coordinator 和 B/C 研究 |
| #87–#88 | Open / Draft / Unmerged | B-02 对账和有限范围 Forget 形式化审查 |
| #90–#91 | Open / Draft / Unmerged | H/C 分支树完整性事件审查 |
| #92 | 上次历史元数据读取时为 Open、非 Draft、未合并 | C review/remediation；目标为 C research branch 而非 Main |
| #93 | Open / Draft / Unmerged | Breakthrough 集成；明确不是 Owner 签署，也未关闭 P0 |
| #94 | Open / Draft / Unmerged | C workflow path-filter 修正；历史记录称 schema-only trigger execution 尚未完成 |

Open/Draft/mergeable metadata is not approval. A branch or PR is not promoted to APPROVED solely because it contains a decision-shaped document, a bounded test result, or a mergeability flag.

Open/Draft/mergeable 元数据不等于批准。不能仅因分支或 PR 包含类似决策的文档、有限范围测试结果或 mergeability 标记，就将其提升为 APPROVED。

## 7. Missing specification register / 缺失规范登记

The following register separates missing or unresolved source material from historical branch and PR observations. The required actions identify the evidence or Owner decision needed; they do not imply that the action has been completed.

以下登记将缺失或未决来源材料与历史分支、PR 观察分开。所列 required action 指明所需证据或 Owner 决定，不表示该行动已经完成。

| ID | Missing or unresolved source | Impact | Required action |
|---|---|---|---|
| SRC-01 | D/E/F/G/H/I detailed specifications not established as complete Main sources | Main cannot be treated as a complete implementation baseline without exact Owner sources and approval provenance | Publish or formally link exact Owner snapshots with approval records |
| SRC-02 | Storage canonical specification location and index | Storage L1/L4 decision provenance and row ownership are difficult to discover | Storage Owner establishes a canonical source location and index |
| SRC-03 | README path map and H/I path naming | Traceability may be broken and canonical paths may be ambiguous | A and affected Owners approve a path-map decision |
| SRC-04 | B Fact/Claim ADR disposition | The historical Owner Decision body selects separate Fact/Claim Option A + I1 semantics and identity. At `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`, the current file blob is `c4e82c37484ac514e56f95ced5335e98989787b9`; metadata is `decision_status: Approved`, `approved_version: 82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`, `approval_applicability: Not-Applicable-To-Current-Version`, and `modification_status: Pending-Reapproval`. The body matches historical blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b`, but metadata differs. | Reconfirm/reapprove the current decision-file version and obtain explicit downstream B/D/E/F/G/H consumer-contract acceptance; the historical semantic choice alone does not freeze schema, DDL, API, wire or runtime. |
| SRC-05 | H/C integrity incident pins and later refs | Exact currentness cannot be inferred from incident reports alone | H/C Owners reconcile branch refs, ancestry, and tree digests |
| SRC-06 | Bilingual detailed Owner contract parity | Normative semantics may diverge across languages | Establish a per-contract bilingual parity matrix and Owner review |
| SRC-07 | Storage L4 engine/deployment decision | Physical transaction and recovery guarantees cannot be frozen from an unresolved L4 decision | Storage/D provide workload, crash, restore evidence and an exact-version decision |
| SRC-08 | Uniformly discoverable cross-Owner approval records | Owner draft, delegated draft, and accepted contract may be confused | Record exact-version approval and consumer-acceptance references |

| ID | 缺失或未决来源 | 影响 | 所需行动 |
|---|---|---|---|
| SRC-01 | D/E/F/G/H/I 详细规范尚未确立为完整 Main 来源 | 若没有精确 Owner 来源和审批来源记录，Main 不能被视为完整实现基线 | 发布或正式链接带有审批记录的精确 Owner 快照 |
| SRC-02 | Storage 规范来源的规范位置和索引 | Storage L1/L4 决策来源及行所有权难以发现 | Storage Owner 建立规范来源位置和索引 |
| SRC-03 | README 路径映射及 H/I 路径命名 | 可追溯性可能中断，规范路径可能存在歧义 | A 与受影响 Owner 批准路径映射决定 |
| SRC-04 | B Fact/Claim ADR 处置 | 历史 Owner 决议正文已选择 Fact/Claim Option A + I1 语义与身份。在 `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb` 上，当前文件 blob 为 `c4e82c37484ac514e56f95ced5335e98989787b9`；metadata 为 `decision_status: Approved`、`approved_version: 82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`。正文与历史 blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b` 一致，但 metadata 不同。 | 对当前决议文件版本重新确认/批准，并取得 B/D/E/F/G/H 下游消费者合同的明确接受；历史语义选择本身不冻结 schema、DDL、API、wire 或 runtime。 |
| SRC-05 | H/C 完整性事件 pins 与后续 refs | 不能仅凭事件报告推断精确当前性 | H/C Owner 对账分支 refs、ancestry 和 tree digest |
| SRC-06 | Owner 详细契约的双语一致性 | 规范语义可能在不同语言间发生偏移 | 建立逐契约双语一致性矩阵并由 Owner 审查 |
| SRC-07 | Storage L4 引擎/部署决定 | 未决 L4 决定无法冻结物理事务和恢复保证 | Storage/D 提供 workload、crash、restore 证据及精确版本决定 |
| SRC-08 | 可统一发现的跨 Owner 审批记录 | Owner draft、delegated draft 和 accepted contract 可能被混淆 | 记录精确版本审批和消费者接受引用 |

## 8. Contract dependency map / 契约依赖关系（initial）

The following graph is an initial dependency hypothesis grounded in the cited Owner documents. It does not allocate new authority, amend any Owner contract, or establish implementation completion. Each Owner retains its own contract and state authority.

以下图示是基于所引用 Owner 文档形成的初始依赖假设。它不分配新的权威、不修订任何 Owner 契约，也不证明实现已经完成。每个 Owner 仍保有自己的契约和状态权威。

```text
B Domain semantics (Fact/Claim, typed identities)
  ├── D Canonical Memory identity/version/commit
  │     ├── Storage transaction + visibility + restore
  │     ├── E producer admission / derived registration / publication
  │     └── D Forget Fence / canonical suppression
  ├── F retrieval / activation / indexes / caches
  ├── G ContextVersion / Delivery / Applied ledger
  │     └── C final inference boundary + Provider Outcome
  ├── H BMCP wire / authenticated delivery / evidence transport
  └── I principal / authorization / PermissionEpoch / global Forget

Storage JF-10 / COC durable protocol joins D + E + I + C/H/G recovery evidence.
```

```text
B 领域语义（Fact/Claim、类型化身份）
  ├── D Canonical Memory 身份/版本/提交
  │     ├── Storage 事务 + 可见性 + 恢复
  │     ├── E 生产者准入 / 派生注册 / 发布
  │     └── D Forget Fence / canonical suppression
  ├── F 检索 / 激活 / 索引 / 缓存
  ├── G ContextVersion / Delivery / Applied ledger
  │     └── C 最终推理边界 + Provider Outcome
  ├── H BMCP wire / 认证交付 / 证据传输
  └── I principal / 授权 / PermissionEpoch / 全局 Forget

Storage JF-10 / COC 持久化协议连接 D + E + I + C/H/G 恢复证据。
```

## 9. Publication and recovery plan / 发布与恢复计划

1. Freeze each Owner branch head and recursive tree digest at the time of review; record the exact ref and retrieval time.
2. For every normative contract, record its path, Blob SHA, Owner, status, language pair, exact approval evidence, consumer acceptance, and supersession relation.
3. Reconcile H/C tree-integrity history against the refs and recursive tree digests actually read for the review.
4. Ask B and Architecture Governance to complete reapproval of the current Owner Decision file version and obtain exact downstream consumer-mapping acceptance; until then, keep implementation/schema mapping fail-closed and use typed candidate-neutral proposals where required.
5. Ask D/Storage to publish the exact L1/L4 serialization decision, row ownership, database profile, and recovery contract at a discoverable canonical path.
6. Ask I/D/E/F/G/H/Storage to close the Forget producer/recipient inventory, fence, publication, cleanup, backup/restore, and terminal evidence joins.
7. Correct README and documentation-portal path maps only after the affected Owners agree on canonical paths; preserve old paths as redirects or history where required.
8. Build a bilingual source index and CI checks for link integrity, exact Blob/commit pins, status parity, and required paired-language files.
9. Do not bulk-copy Owner branches into Main. Publication must proceed through Owner-owned Draft PRs and exact approval gates.
10. Keep unapproved materials CANDIDATE/DRAFT/UNVERIFIED; do not infer APPROVED from branch presence.

1. 在审查时固定每个 Owner 分支 HEAD 和递归 tree digest，并记录精确 ref 与读取时间。
2. 对每份规范性契约记录其路径、Blob SHA、Owner、状态、语言配对、精确审批证据、消费者接受情况和 supersession 关系。
3. 根据审查时实际读取的 refs 和递归 tree digest，对账 H/C 树完整性历史。
4. 请 B 与 Architecture Governance 完成当前 Owner 决议文件版本的重新批准，并取得精确的下游消费者映射接受；在此之前，实施/schema 映射必须 fail-closed，并在需要时使用强类型候选中立提案。
5. 请 D/Storage 在可发现的规范路径发布精确 L1/L4 序列化决定、行所有权、数据库配置和恢复契约。
6. 请 I/D/E/F/G/H/Storage 完成 Forget producer/recipient 清单、fence、publication、cleanup、backup/restore 和 terminal evidence joins。
7. 只有在相关 Owner 同意规范路径后，才修正 README 和文档门户的路径映射；必要时将旧路径保留为重定向或历史记录。
8. 建立双语来源索引和 CI 检查，覆盖链接完整性、精确 Blob/commit pins、状态一致性及必需的配对语言文件。
9. 不得将 Owner 分支批量复制到 Main。发布必须通过 Owner 自有的 Draft PR 和精确审批门禁进行。
10. 未批准材料保持 CANDIDATE/DRAFT/UNVERIFIED；不得从分支存在推断 APPROVED。

## 10. Pinned-baseline fact register / 固定基线事实登记

This section is the sole fact-definition location for this directory. Other documents cite SOT-F IDs and do not duplicate their factual conclusions. Each fact is limited to the pinned commit and the source scope identified in its evidence anchor.

本节是本目录唯一的事实定义位置。其他文档只引用 SOT-F ID，不重复定义事实结论。每条事实均仅适用于固定提交及其证据锚点所标明的来源范围。

| ID | 事实 / Fact | Evidence / 证据 | Limit / 限制 |
|---|---|---|---|
| SOT-F-01 | 本轮唯一主干控制基线为 `40afc35eb83761aa0f64dac893198bb064542a49`。/ The sole mainline control baseline for this round is the pinned commit. | `refs/heads/main @40afc35eb83761aa0f64dac893198bb064542a49` | 不混入其他工作区或历史 HEAD。/ Excludes other workspaces and historical HEADs. |
| SOT-F-02 | 历史获批精确版本的 `approved_version` 为 `f826f6d1c64327385fffc159ae53a5c126f07375881efe2e1864c06406092c5d`；V3 文件 metadata 明示 `approval_applicability: Not-Applicable-To-Current-Version`。/ The historically approved exact version has the stated `approved_version`; V3 metadata says approval is not applicable to the current version. | `13-engineering-decisions/architecture-freeze-v3-contract.md#来源与状态 @40afc35eb83761aa0f64dac893198bb064542a49` | 历史版本获批不等于当前文件版本获批，也不证明实现或验收完成。/ Historical-version approval does not approve the current file version or prove implementation or acceptance. |
| SOT-F-03 | V3 Phase 1 规定单一 `brain.sqlite` 与单一 `SqliteUnitOfWork`，协调 canonical data、D Fence、accepted events、`compile_outbox` 和 admission ledger。/ V3 Phase 1 specifies one `brain.sqlite` and one `SqliteUnitOfWork` coordinating canonical data, D Fence, accepted events, `compile_outbox`, and the admission ledger. | `13-engineering-decisions/architecture-freeze-v3-contract.md#§2.2 OD-01：单一 SQLite 物理文件 @40afc35eb83761aa0f64dac893198bb064542a49` | 架构要求不等于每条生产路径均已实现。/ A contract requirement does not prove every production path implements it. |
| SOT-F-04 | 生产适配器的 `publication_participant_admitted=false`、`protected_visibility_authorized=false`；生产 gate 在缺少这两项 authority 时返回 `PublicationDisposition::Suppressed`。/ The production adapter sets both authorization fields to false; the production gate returns `PublicationDisposition::Suppressed` when either authority is missing. | `crates/memory-compiler/src/publication_authority.rs:152-153 @40afc35eb83761aa0f64dac893198bb064542a49`; `crates/memory-compiler/src/lib.rs:655-664 @40afc35eb83761aa0f64dac893198bb064542a49` | 仅能得出该生产路径受抑制；不得称缺陷已修或可发布。/ Establishes suppression for this production path only; does not establish a fix or publishability. |
| SOT-F-05 | 两项测试分别验证生产适配器 gate 返回 blocked/not published，以及 validated record commit 后 gate 仍然 suppress。/ Two tests verify that the production-adapter gate is blocked/not published and that the gate remains suppressed after a validated-record commit. | `crates/memory-compiler/src/publication_authority.rs:507-525 @40afc35eb83761aa0f64dac893198bb064542a49`; `crates/memory-compiler/src/publication_authority.rs:573-580 @40afc35eb83761aa0f64dac893198bb064542a49` | 测试中注入 authority 的 Published 分支不构成生产授权。/ A Published branch under test-injected authority is not production authorization. |
| SOT-F-06 | D Fence 持久化权威唯一归属于 `memory-event-store-sqlite`；V3 仍登记 S1/S2 本地铸造债务。/ D Fence persistence authority belongs uniquely to `memory-event-store-sqlite`; V3 still records S1/S2 local-minting debt. | `13-engineering-decisions/architecture-freeze-v3-contract.md#§1.2 权威与依赖原则 @40afc35eb83761aa0f64dac893198bb064542a49`; `13-engineering-decisions/architecture-freeze-v3-contract.md#已知债务：D Fence/Cursor 本地铸造 @40afc35eb83761aa0f64dac893198bb064542a49` | 不得声称生产本地铸造债务已消除。/ Do not claim the production local-minting debt has been retired. |
| SOT-F-07 | `PermissionEpoch`、`ForgetFenceCursor`、`CanonicalCommitCursor`、`LifecycleEventCursor` 不可互换、比较或合成。/ `PermissionEpoch`, `ForgetFenceCursor`, `CanonicalCommitCursor`, and `LifecycleEventCursor` are non-interchangeable, incomparable, and non-synthesizable. | `13-engineering-decisions/architecture-freeze-v3-contract.md#附录 B §B.1 NT-01 — Cursor/Epoch Domain Non-Interchangeability @40afc35eb83761aa0f64dac893198bb064542a49` | Index `generation` 不得替代 `CanonicalCommitCursor`。/ Index `generation` is not a substitute for `CanonicalCommitCursor`. |
| SOT-F-08 | RT Evidence Ledger 按 RT 项登记状态和证据缺口。/ The RT Evidence Ledger records status and evidence gaps per RT item. | `13-engineering-decisions/rt-evidence-ledger.md#1. 本台账的边界 @40afc35eb83761aa0f64dac893198bb064542a49`; `13-engineering-decisions/rt-evidence-ledger.md#1.1 保鲜规则（防腐烂） @40afc35eb83761aa0f64dac893198bb064542a49` | 局部测试或单项状态不得推导全部 RT 通过。/ Partial tests or an individual status do not prove that all RT checks pass. |
| SOT-F-09 | **UNKNOWN** — G 侧 ACK 是否与外部 `AppliedAttestation` 具有明确且不可混淆的契约区分，尚无本登记可引用的直接 Owner 裁决条款。/ **UNKNOWN** — No directly citable Owner ruling clause has been established here that explicitly distinguishes a G-side ACK from an external `AppliedAttestation`. | **UNKNOWN — required evidence:** an exact-version G Owner ruling that defines the distinction and its authority boundary; inspect `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md`, `07-agent-integration/applied-evidence-contract.md`, and `08-bmcp-protocol/adapter-capability-and-applied-attestation.md` at the pinned baseline. Reverify by reading the exact clauses and schema fields, tracing the producer and consumer call paths, checking the durable G ledger binding, and obtaining explicit G/C/H Owner acceptance of the same mapping. | 在取得直接条款、精确版本映射和 Owner 接受之前，不得将 ACK 与外部 AppliedAttestation 的区别写成已证实事实。/ Until direct clauses, an exact-version mapping, and Owner acceptance exist, the distinction must not be stated as an established fact. |

## 11. Superseded observations / 过期观察

### HISTORICAL SNAPSHOT @ e52594f181d2edb77448adcfed64a0fbdffaf3aa

The observations in this section were recorded against earlier repository or Owner-branch snapshots. They are not current facts for `40afc35eb83761aa0f64dac893198bb064542a49`. Every UNKNOWN item requires the stated re-verification method before it can be used as a current claim.

本节观察记录于较早的仓库或 Owner 分支快照。它们不是 `40afc35eb83761aa0f64dac893198bb064542a49` 的当前事实。每个 UNKNOWN 项在作为当前结论使用之前，都必须按所列方法重新核验。

| ID | Historical observation | Current treatment and verification method |
|---|---|---|
| SOT-H-01 | HISTORICAL SNAPSHOT: At the historical baseline `e52594f181d2edb77448adcfed64a0fbdffaf3aa`, the observed Main HEAD was that historical commit. | Superseded by SOT-F-01. Verify the exact repository commit/ref before describing any other Main HEAD. |
| SOT-H-02 | HISTORICAL SNAPSHOT: Earlier PR #89 and PRs #74–#79 had historical state observations recorded in §6. | UNKNOWN; read each PR's current state, draft flag, merged timestamp, merge commit SHA, base/head refs, and test whether its merge commit is reachable from the pinned Main history. |
| SOT-H-03 | HISTORICAL SNAPSHOT: Earlier Owner branch HEADs, recursive trees, blob counts, and source descriptions were recorded in §4. | UNKNOWN; reread each Owner branch ref, resolve its commit, retrieve its recursive tree, and record the exact tree/blob identifiers. Compare each exact source file with the control baseline and its Owner approval record. |
| SOT-H-04 | HISTORICAL SNAPSHOT: Earlier RT run counts and pass/fail states were recorded in historical evidence. | UNKNOWN; retrieve the exact Actions run URL, workflow, `head_sha`, conclusion, and associated commit; verify that the run is bound to the control baseline before using it as current evidence. |

| ID | 历史观察 | 当前处理与核验方法 |
|---|---|---|
| SOT-H-01 | HISTORICAL SNAPSHOT：在历史基线 `e52594f181d2edb77448adcfed64a0fbdffaf3aa`，当时观察到的 Main HEAD 为该历史提交。 | 已由 SOT-F-01 取代。描述任何其他 Main HEAD 前，必须核验精确仓库 commit/ref。 |
| SOT-H-02 | HISTORICAL SNAPSHOT：§6 记录了较早 PR #89 和 PR #74–#79 的历史状态观察。 | UNKNOWN；读取每个 PR 当前的 state、draft 标记、合并时间、merge commit SHA、base/head refs，并检查 merge commit 是否可从固定 Main 历史到达。 |
| SOT-H-03 | HISTORICAL SNAPSHOT：§4 记录了较早 Owner 分支 HEAD、递归树、blob 数量和来源描述。 | UNKNOWN；重新读取每个 Owner 分支 ref，解析其 commit，获取递归树并记录精确 tree/blob 标识。将每份精确来源文件与控制基线及其 Owner 审批记录比较。 |
| SOT-H-04 | HISTORICAL SNAPSHOT：历史证据中记录了较早 RT run 数量和通过/失败状态。 | UNKNOWN；获取精确 Actions run URL、workflow、`head_sha`、结论及关联 commit；在将其用作当前证据前，验证该 run 与控制基线绑定。 |

## 12. Missing specification register / 缺失规范登记

Missing specifications are tracked separately from superseded observations. The entries below describe unresolved contract or evidence requirements; they do not assert that the required decisions, artifacts, or tests have been completed.

缺失规范与过期观察分开登记。以下条目描述尚未解决的契约或证据要求；不宣称所需决定、材料或测试已经完成。

| ID | Missing or unresolved specification | Required decision or evidence |
|---|---|---|
| SOT-N-01 | Storage L4 physical engine/deployment profile | Storage and D must record a joint exact-version decision. |
| SOT-N-02 | Retirement of S1/S2 local-minting debt | All V3 §3.2 retirement conditions and production evidence must be satisfied. |
| SOT-N-03 | External Applied field mapping, Owner acceptance, and crash recovery | G/C/H/I/D/Storage must record cross-Owner acceptance and exact-version test evidence. |
| SOT-N-04 | Authorization to move production publication from Suppressed to publishable | Establish the authority source for both production authorization fields, verify the gate, and record Owner approval. |
| SOT-N-05 | Bilingual semantic equivalence of all normative Owner documents | Establish per-file language pairing, clause-level review, and Owner review evidence. |

| ID | 缺失或未决规范 | 所需决定或证据 |
|---|---|---|
| SOT-N-01 | Storage L4 物理引擎/部署配置 | Storage 与 D 必须记录共同的精确版本决定。 |
| SOT-N-02 | 退役 S1/S2 本地铸造债务 | 必须满足 V3 §3.2 的全部退役条件并提供生产证据。 |
| SOT-N-03 | 外部 Applied 字段映射、Owner 接受和崩溃恢复 | G/C/H/I/D/Storage 必须记录跨 Owner 接受和精确版本测试证据。 |
| SOT-N-04 | 将生产发布从 Suppressed 转为可发布的授权 | 确立两个生产授权字段的权威来源，验证 gate，并记录 Owner 批准。 |
| SOT-N-05 | 所有规范性 Owner 文档的双语语义等价 | 建立逐文件语言配对、条款级审查和 Owner 审查证据。 |

**A status: IN PROGRESS — the control baseline is pinned; Owner-level approval provenance and the unresolved evidence items above remain OPEN or UNKNOWN.**

A may continue source pinning, path reconciliation, bilingual status inventory, and conflict registration. A cannot independently approve B Fact/Claim, D/Storage transaction semantics, I global Forget, H wire schemas, or any technology choice.

**No Owner contract is amended. No ADR is approved by this report. No PR is declared merged by this report. No implementation or production release is authorized by this report.**

**A 状态：IN PROGRESS — 控制基线已固定；Owner 级审批来源以及上述未解决证据项仍为 OPEN 或 UNKNOWN。**

A 可以继续来源固定、路径对账、双语状态清单和冲突登记。A 无权独立批准 B Fact/Claim、D/Storage 事务语义、I global Forget、H wire schemas 或任何技术选型。

本报告不修订任何 Owner 契约，不批准任何 ADR，不宣称任何 PR 已合并，也不授权实现或生产发布。

**BILINGUAL-MANIFEST: COMPLETE**
