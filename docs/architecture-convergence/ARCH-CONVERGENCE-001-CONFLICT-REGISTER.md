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
      last_verified_date: "2026-11-27"
      last_verification_note: "Conflict register is a non-normative integration tracker; each status remains subject to its named Owner's closure evidence."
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
    canonical_scope: "Non-normative architecture conflict inventory and closure tracking"
    canonical_scope_id: "architecture-convergence/arch-convergence-001-conflict-register"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "conflict-register"
      - "closure-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# ARCH-CONVERGENCE-001 — Conflict Register
# ARCH-CONVERGENCE-001 — 架构冲突登记册

- Status: **OPEN REGISTER / NON-NORMATIVE — historical statistic: 2/16 RECONCILED (12.5%) at the historical W10 review; controlling current-round dispositions are in §6. The historical count is not a measurement at this baseline.**
- Baseline: `main@40afc35eb83761aa0f64dac893198bb064542a49` (current control baseline); historical baseline: `main@e52594f181d2edb77448adcfed64a0fbdffaf3aa` (historical anchor only).
- Rule: Conflicts remain visible until the authority owning the affected contract resolves them. This register does not decide Owner semantics.

## 1. Active conflicts / 当前冲突

| ID | Conflict | Evidence | Impact | Required owner(s) | Status / closure condition |
|---|---|---|---|---|---|
| CF-001 | README path map vs actual main tree | HISTORICAL SNAPSHOT @ e52594f181d2edb77448adcfed64a0fbdffaf3aa: the recursive tree then had 126 entries; the tree size at the control baseline 40afc35eb83761aa0f64dac893198bb064542a49 is UNKNOWN until read. | Normative source discoverability and implementation traceability | A + each affected Owner | OPEN — approve canonical paths and publish/link exact sources |
| CF-002 | PR #89 says `02-domain-model/` is missing | Main tree and Blob readback confirm six files under `02-domain-model/` | Source inventory in #89 is factually inaccurate | ARCH-CONVERGENCE integration | OPEN — correct report successor; preserve PR #89 as historical draft |
| CF-003 | H path name `08-protocols/` vs Owner path `08-bmcp-protocol/` | README vs H branch tree | Broken references and duplicate/ambiguous protocol root | H + A | OPEN — H confirms canonical path; update portal map under governance |
| CF-004 | I path name `10-security-and-governance/` vs actual Owner contracts under `09-security-governance/` | README, I branch tree; I tree contains both directory names | Ambiguous source of truth and potential duplicate contract copies | I + A | OPEN — identify canonical directory and disposition of alternate path |
| CF-005 | Storage source root absent; Storage artifacts in review namespace | Storage branch tree has 122 blobs but no `09-storage-and-index/`; L1 ADR is under `reviews/storage-consistency/` | Storage contract and ADR authority are hard to discover | Storage + D | OPEN — publish a canonical Storage source index and exact L1/L4 status |
| CF-006 | Fact/Claim semantic and identity decision; current-version applicability is pending | `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md` at `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`, blob `c4e82c37484ac514e56f95ced5335e98989787b9`; current metadata: `decision_status: Approved`, `approved_version: 82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`, `approval_applicability: Not-Applicable-To-Current-Version`, `modification_status: Pending-Reapproval`. The decision body is byte-identical to historical blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b`; metadata differs. | Historical decision body selects separate Fact attestation / Claim proposition and I1 stable Claim identity with immutable revisions. Current metadata does not make that approval applicable to the current file version; downstream Schema/DDL/API/Wire/Runtime contracts remain unfrozen and unaccepted. | B + Architecture Governance; D/E/F/G/H consulted | RECONCILED — HISTORICAL SEMANTIC/IDENTITY DECISION ONLY; CURRENT FILE VERSION PENDING-REAPPROVAL; downstream contract acceptance remains open |
| CF-007 | D/Storage logical topology vs physical realization | Storage L1 ADR selects Option A; L4 physical engine/deployment OPEN; D record/transaction implementation CANDIDATE | Canonical atomicity cannot be claimed physically | D + Storage | OPEN — exact row ownership, engine/profile, crash/failover/restore evidence |
| CF-008 | Forget local suppression vs global completion | D separates suppression, cleanup and physical erasure; I inventory contract CANDIDATE; D/I/Storage Phase 3.9 PRs #66/#68/#71 remain Draft | A DELETE/ACK cannot prove global Forget terminality | D + I + E/F/G/H/Storage | P0 OPEN — closed-world inventory, barriers, evidence joins and restore proof |
| CF-009 | H branch tree-integrity incident pins do not reconcile | PR #90/#91 cite H `0277a8b...` (7-path incident) and restored `4e65a2...`; fetched live H branch is `6608cde...` (216 blobs) | Cannot infer which H schema/validator/test set is exact current baseline | H + A; C consulted | OPEN — exact commit ancestry, branch ref, tree digest and restoration record |
| CF-010 | C tree-integrity incident vs restored branch | PR #91 cites C `a5dff...` (5-path incident); live C branch `session-c-agent-integration-2026-11-16` is `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c`; tree `db46a6d75cad94040cd5d5be236ce0c68e0964b8` has 160 entries / 138 blobs, truncated=false; compare from incident is ahead 11 / behind 0 | Source tree currentness is reconciled; C Provider Outcome 19/19 remains bounded evidence and exact tested commit must be pinned | C + A | RECONCILED FOR TREE CURRENTNESS — PR #92 remains open; no end-to-end C/Brain proof |
| CF-011 | G Applied draft vs C/H exact mapping and cross-owner acceptance | G Phase 3.8.22 says G owns Applied but is a design draft; C review says exact COutcomeRecord/final-boundary mapping NOT ACCEPTED/NOT VERIFIED | Cannot claim exact final request was applied | G + C + H + I + D + Storage | P0 OPEN — exact field mapping, identity, persistence and crash recovery acceptance |
| CF-012 | C Provider Outcome vs H wire vs Storage recovery bundle version | CSubmitOutcome 1.0.1 exists; H 1.2.15 exists on branch; Storage v3.3.2 report pin references H 1.2.14; PR #94 schema trigger execution pending | Version skew and CI false negatives can hide broken conformance | C + H + Storage | OPEN — one exact compatible bundle manifest and successful schema-only CI trigger |
| CF-013 | Cedar PDP candidate vs I authorization authority | PRODUCT-FIRST report recommends only a bounded Cedar candidate; no production approval; evaluation errors must fail closed | Product evaluator may accidentally become policy authority or permit on error | I + Security governance | CANDIDATE — wrapper vectors, revocation tests and Owner approval required |
| CF-014 | SQLite local vs PostgreSQL server profile | PRODUCT-FIRST and Storage research leave L4 open; no representative Brain workload or full restore evidence | Cannot freeze storage engine or deployment topology | Storage + D + Engineering | OPEN — workload, atomicity, HA, backup/restore and operational comparison |
| CF-015 | Bilingual reader guides vs detailed normative contract parity | Translation status says multiple detailed Owner sources NOT STARTED; only reader guides are paired | Normative meaning may diverge or be missing in Chinese | All Owners + A | OPEN — per-contract semantic parity and Owner review |
| CF-016 | Product research recommendation vs architecture approval | PR #74–#79 merged as non-normative historical research (2026-11-17; no approved Owner ADR); PR #89 is non-normative; candidate boundary & conformance contract drafted in `13-engineering-decisions/adr-product-first-001-owner-boundary.en.md` (`#3106`) | No product may be treated as approved or as Brain authority | Product research Owners + Architecture Governance | BLOCKED (Candidate ADR drafted) — pending joint Owner ratification and measured conformance evidence |

### 1.1 Active conflicts — Chinese mirror / 当前冲突中文镜像

| ID | 冲突 | 证据 | 影响 | 所需 Owner | 状态 / 关闭条件 |
|---|---|---|---|---|---|
| CF-001 | README 路径映射与 Main 实际目录树不一致 | 历史快照 @ e52594f181d2edb77448adcfed64a0fbdffaf3aa：当时递归树有 126 项；控制基线 40afc35eb83761aa0f64dac893198bb064542a49 的树规模在读取前为 UNKNOWN。 | 规范来源难以发现，实施追溯受阻 | A 及各受影响 Owner | OPEN — 批准规范路径并发布/链接精确来源 |
| CF-002 | PR #89 错称 `02-domain-model/` 缺失 | Main tree 与 Blob 回读确认该目录有六个文件 | #89 来源清单存在事实错误 | ARCH-CONVERGENCE integration | OPEN — 发布更正后继报告；保留 #89 为历史草案 |
| CF-003 | H 路径名 `08-protocols/` 与 Owner 路径 `08-bmcp-protocol/` 不同 | README 与 H branch tree | 引用失效，协议根目录重复/歧义 | H + A | OPEN — H 确认规范路径；治理 portal map 更新 |
| CF-004 | I 路径名 `10-security-and-governance/` 与实际合同目录 `09-security-governance/` 不同 | README、I branch tree；I tree 同时包含两个目录 | 来源真相歧义，可能存在重复合同副本 | I + A | OPEN — 明确规范目录及替代目录处置 |
| CF-005 | Storage 源根目录缺失，Storage 材料位于 review 路径 | Storage branch tree 有 122 blobs，无 `09-storage-and-index/`；L1 ADR 位于 review 路径 | Storage 合同与 ADR 难以发现 | Storage + D | OPEN — 发布规范 Storage 索引并明确 L1/L4 状态 |
| CF-006 | Fact/Claim 语义与身份决议；当前版本适用性待重新批准 | `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md` 位于 `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`，blob `c4e82c37484ac514e56f95ced5335e98989787b9`；当前 metadata：`decision_status: Approved`、`approved_version: 82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`。决议正文与历史 blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b` 字节一致；metadata 不同。 | 历史决议正文选择 Fact attestation / Claim proposition 分离及 I1 稳定 Claim 身份与不可变修订。当前 metadata 不表示批准适用于当前文件版本；下游 Schema/DDL/API/Wire/Runtime 合同仍未冻结且未获接受。 | B + Architecture Governance；咨询 D/E/F/G/H | 有限 RECONCILED — 仅历史语义/身份决议；当前文件版本 PENDING-REAPPROVAL；下游合同接受仍未完成 |
| CF-007 | D/Storage 逻辑拓扑与物理实现不一致 | Storage L1 ADR 选择 Option A；L4 物理引擎/部署 OPEN；D 实现 CANDIDATE | 不能声称 canonical 原子性已由物理实现保证 | D + Storage | OPEN — 明确行所有权、引擎/profile 及恢复证据 |
| CF-008 | Forget 本地抑制与全局完成之间存在缺口 | D 区分 suppression、cleanup、physical erasure；I 清单仍 CANDIDATE；Phase 3.9 PR 仍 Draft | DELETE/ACK 不能证明全局 Forget terminality | D + I + E/F/G/H/Storage | P0 OPEN — 闭世界清单、barrier、证据关联及 restore proof |
| CF-009 | H 分支树完整性事件的版本锚点未对齐 | PR #90/#91 引用 incident 与 restored commit；当前分支另有 live head | 无法确定当前 schema/validator/test 的唯一基线 | H + A；C 咨询 | OPEN — 精确祖先链、branch ref、tree digest 和恢复记录 |
| CF-010 | C 树完整性事件与恢复分支 | 历史记录指向 incident；曾核验 live C branch 与 tree | 树当前性有限冲突已解决；Provider Outcome 证据仍有边界 | C + A | 有限 RECONCILED — 仅 tree currentness；不代表端到端证明 |
| CF-011 | G Applied 草案与 C/H 精确映射及跨 Owner 接受未完成 | G Phase 3.8.22 为设计草案；C review 标记映射未接受/未验证 | 不能声称精确最终请求已应用 | G + C + H + I + D + Storage | P0 OPEN — 精确字段映射、身份、持久化和恢复接受 |
| CF-012 | C Provider Outcome、H wire 与 Storage recovery bundle 版本不一致 | C/H schema 版本及 Storage 报告引用版本存在差异；CI trigger pending | 版本漂移可能掩盖符合性故障 | C + H + Storage | OPEN — 单一兼容 bundle manifest 和绑定 manifest 的成功 CI |
| CF-013 | Cedar PDP 候选与 I 授权权威边界 | 研究仅建议有限 Cedar 候选，未获生产批准；错误必须 fail closed | 产品 evaluator 可能被误当作 policy authority | I + Security Governance | CANDIDATE — wrapper vectors、撤销测试及 Owner 批准 |
| CF-014 | SQLite local 与 PostgreSQL server profile 尚未裁决 | 研究将 L4 留空；缺少代表性 workload 和完整恢复证据 | 不能冻结数据库引擎或部署拓扑 | Storage + D + Engineering | OPEN — workload、原子性、HA、备份恢复及运维比较 |
| CF-015 | 双语读者指南与详细规范合同的语言覆盖不一致 | 翻译状态显示多个详细 Owner 来源未开始；仅读者指南成对存在 | 规范语义可能在中文中缺失或漂移 | All Owners + A | OPEN — 逐合同语义对齐及 Owner 审查 |
| CF-016 | 产品研究建议不等于架构批准 | PR #74–#79 已于 2026-11-17 作为非规范历史研究合并（不构成 Owner ADR 批准）；PR #89 非规范性；候选边界与符合性契约已起草于 `13-engineering-decisions/adr-product-first-001-owner-boundary.md`（`#3106`） | 不得将产品视为已批准或 Brain 权威 | Product research Owners + Architecture Governance | BLOCKED（候选 ADR 已起草）— 待联合 Owner 签批与实测符合性证据 |

## 2. Priority order / 优先级

1. **P0 source and identity blockers:** CF-001, CF-006, CF-007.
2. **P0 safety blockers:** CF-008, CF-009, CF-011, CF-012.
3. **P1 implementation readiness:** CF-005, CF-010, CF-014, CF-015.
4. **P1 product governance:** CF-013, CF-016.

Priority is an integration planning classification, not a formal Owner severity change.

优先级是集成规划分类，不是正式的 Owner 严重性变更。

## 3. Resolution protocol / 冲突解决规则

For every conflict:
1. Identify the exact authority and version that owns the decision.
2. Read the live branch ref and exact Blob; never rely on an old PR body alone.
3. Record the affected downstream consumers and incompatible assumptions.
4. Ask the Owner to accept, reject or amend the proposed resolution on its own branch.
5. Require bilingual semantic parity for normative changes.
6. Require executable acceptance tests for state, concurrency, crash, retry, authorization, Forget and restore claims.
7. Preserve unresolved alternatives; do not resolve by silently copying a candidate into main.
8. Update this register only with evidence and exact commit/PR pins.

对每一项冲突：
1. 确定拥有该决策的精确权威方和版本。
2. 读取实时分支引用和精确 Blob；不得仅依赖旧 PR 正文。
3. 记录受影响的下游消费者及不兼容假设。
4. 要求 Owner 在其自身分支上接受、拒绝或修订拟议解决方案。
5. 规范性变更必须满足中英语义一致。
6. 对状态、并发、崩溃、重试、授权、Forget 和恢复声明，要求可执行的验收测试。
7. 保留尚未解决的替代方案；不得通过静默复制候选内容到 main 来解决冲突。
8. 只有在具备证据和精确 commit/PR 锚点时，才更新本登记册。

## 4. Explicit non-resolutions / 明确不作出的决定

- The historical Owner decision body selects Fact/Claim Option A + I1 semantics and identity; the current decision-file metadata is `Pending-Reapproval` and not applicable to the current version. Downstream schema, DDL, API, wire and runtime contracts remain unfrozen and unaccepted.
- No physical database engine or deployment profile is selected.
- No new global Forget state machine is approved.
- No Cedar/OPA/OpenFGA production selection is made.
- No H/C/G Applied wire mapping is frozen.
- No external memory product is granted Canonical Truth, Evidence, Authorization, Forget, Lifecycle or Applied authority.
- No implementation or production activation is authorized.

- 历史 Owner 决议正文已选择 Fact/Claim Option A + I1 语义与身份；当前决议文件 metadata 为 `Pending-Reapproval`，且批准不适用于当前版本。下游 schema、DDL、API、wire 和 runtime 合同仍未冻结且未获接受。
- 不选择任何物理数据库引擎或部署配置。
- 不批准新的全局 Forget 状态机。
- 不作出 Cedar/OPA/OpenFGA 的生产选型。
- 不冻结任何 H/C/G Applied wire 映射。
- 不授予任何外部 Memory 产品 Canonical Truth、Evidence、Authorization、Forget、Lifecycle 或 Applied 权威。
- 不授权任何实现或生产激活。

Except for the explicitly bounded RECONCILED scopes recorded for CF-006 and CF-010, the remaining conflicts retain their per-row OPEN, BLOCKED, DEFERRED or CANDIDATE status; this register has no blanket status that overrides §1 or §6.

除 CF-006 和 CF-010 在本登记册中明确限定的 RECONCILED 范围外，其余冲突继续保持各自行内的 OPEN、BLOCKED、DEFERRED 或 CANDIDATE 状态；本登记册不存在覆盖 §1 或 §6 的一概 OPEN 状态。

## 5. W10 closure review — 2026-11-27 (AID-2026-253)

This W10 table is a historical snapshot from 2026-11-27; its historical blob/metadata pins are not the current main-file version. The current path, blob and metadata are established by the direct readback in §6.2. This review applies each row's existing closure condition literally. It does not substitute evidence of discussion, product maturity, or a candidate recommendation for the accountable Owner's required decision and acceptance evidence. The register remains DRAFT and NON-NORMATIVE.

本节 W10 表格是 2026-11-27 的历史快照；其中历史 blob/metadata pins 不代表当前 main 文件版本。当前路径、blob 和 metadata 以 §6.2 的直接回读为准。本次审查逐字适用每一行既有的关闭条件。讨论记录、产品成熟度或候选方案建议，均不能替代责任 Owner 必须作出的决定及其验收证据。本登记册仍为 DRAFT 且 NON-NORMATIVE。

| ID | Prior status | W10 status | Missing closure evidence / accountable completion |
|---|---|---|---|
| CF-001 | OPEN | OPEN | A and each affected Owner must approve canonical paths and publish/link exact source documents. Missing: approved path map and per-owner source pins. |
| CF-002 | OPEN | OPEN | ARCH-CONVERGENCE integration must publish a correction successor to the inaccurate PR #89 report while retaining #89 as historical draft. Missing: correction artifact and exact main-tree/blob readback. |
| CF-003 | OPEN | OPEN | H must confirm the canonical path and A must update the governance portal map. Missing: H confirmation and committed portal-map correction. |
| CF-004 | OPEN | OPEN | I must identify the canonical directory and disposition alternate copies. Missing: explicit I decision and disposition/readback for the alternate directory. |
| CF-005 | OPEN | OPEN | Storage must publish a canonical source index and exact L1/L4 status. Missing: accepted index and exact source/version/status pins. |
| CF-006 | ADR-BLOCKED | RECONCILED — SEMANTIC/IDENTITY DECISION ONLY | Approved OWNER-DECISION-FACT-CLAIM-001.md on main, blob 2225dcb469db37dbebe8d8bab202f3ea4f8b600b, approved version 003fa0063e1e359bc91de8c2950366f757bd1210; Owner delegation instrument is Issue #305 comment 7042461592. Schema, DDL, API, wire and runtime implementation remain expressly unfrozen. |
| CF-007 | OPEN | OPEN | D and Storage must settle row ownership, physical engine/profile and supply crash/failover/restore evidence. Missing: accepted topology and executable recovery evidence. |
| CF-008 | P0 OPEN | P0 OPEN | D/I/Storage must supply closed-world inventory, barriers, evidence joins and restore proof. Missing: accepted inventory and end-to-end Forget/restore evidence. |
| CF-009 | OPEN | OPEN | H and A must pin exact ancestry, live branch ref, tree digest and restoration record. Missing: complete reproducible incident-to-restoration chain. |
| CF-010 | RECONCILED FOR TREE CURRENTNESS | RECONCILED FOR TREE CURRENTNESS | Re-verified live C branch `session-c-agent-integration-2026-11-16` at `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c`; tree `db46a6d75cad94040cd5d5be236ce0c68e0964b8` returned 160 entries / 138 blobs / truncated=false; compare from incident returned ahead=11, behind=0, merge-base=incident. This is tree-currentness only; Provider Outcome 19/19, exact tested-commit pinning and end-to-end C/Brain proof remain outside this reconciliation. |
| CF-011 | P0 OPEN | P0 OPEN | G/C/H/I/D/Storage must accept exact field mapping, identity, persistence and crash recovery. Missing: complete mapping and acceptance tests. |
| CF-012 | OPEN | OPEN | C/H/Storage must publish one exact compatible bundle manifest and trigger successful schema-only CI on that bundle. Missing: pinned manifest and successful exact-bundle run. |
| CF-013 | CANDIDATE | CANDIDATE | I must accept the Cedar wrapper, fail-closed vectors and revocation tests. Missing: version-pinned wrapper vectors, revocation evidence and explicit I approval. |
| CF-014 | OPEN | OPEN | Storage/D/Engineering must provide representative workload, atomicity, HA, backup/restore and operational comparison. Missing: reproducible workload results and accepted physical-profile comparison. |
| CF-015 | OPEN | OPEN | All Owners must complete per-contract bilingual semantic parity and review. Missing: complete contract-by-contract parity evidence and Owner review. |
| CF-016 | OPEN | OPEN | Product research Owners and Architecture Governance must issue exact Owner ADRs and measured conformance evidence. Missing: approved ADRs and reproducible conformance results. |

| ID | 先前状态 | W10 状态 | 缺失的关闭证据 / 责任方待完成事项 |
|---|---|---|---|
| CF-001 | OPEN | OPEN | A 和各受影响 Owner 必须批准规范路径并发布/链接精确源文件。缺失：已批准的路径映射及各 Owner 的 source pins。 |
| CF-002 | OPEN | OPEN | ARCH-CONVERGENCE integration 必须发布针对 PR #89 不准确报告的更正后继文件，同时保留 #89 为历史草案。缺失：更正文件及精确 main-tree/blob 回读。 |
| CF-003 | OPEN | OPEN | H 必须确认规范路径，A 必须更新治理 portal map。缺失：H 确认及已提交的 portal-map 更正。 |
| CF-004 | OPEN | OPEN | I 必须确定规范目录并处置替代副本。缺失：I 的明确决定及替代目录处置/回读。 |
| CF-005 | OPEN | OPEN | Storage 必须发布规范 source index 并明确 L1/L4 状态。缺失：已接受的索引及精确 source/version/status pins。 |
| CF-006 | ADR-BLOCKED | RECONCILED — SEMANTIC/IDENTITY DECISION ONLY | main 上已批准 OWNER-DECISION-FACT-CLAIM-001.md，blob 为 2225dcb469db37dbebe8d8bab202f3ea4f8b600b，批准版本为 003fa0063e1e359bc91de8c2950366f757bd1210；Owner delegation instrument 为 Issue #305 comment 7042461592。Schema、DDL、API、wire 和 runtime 实现仍明确未冻结。 |
| CF-007 | OPEN | OPEN | D 和 Storage 必须确定 row ownership、物理引擎/profile，并提供 crash/failover/restore 证据。缺失：已接受的拓扑和可执行恢复证据。 |
| CF-008 | P0 OPEN | P0 OPEN | D/I/Storage 必须提供闭世界清单、barriers、evidence joins 和 restore proof。缺失：已接受的清单及端到端 Forget/restore 证据。 |
| CF-009 | OPEN | OPEN | H 和 A 必须固定精确 ancestry、live branch ref、tree digest 和恢复记录。缺失：完整且可复现的 incident-to-restoration 链。 |
| CF-010 | RECONCILED FOR TREE CURRENTNESS | RECONCILED FOR TREE CURRENTNESS | 已重新核验 live C branch `session-c-agent-integration-2026-11-16`，head 为 `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c`；tree `db46a6d75cad94040cd5d5be236ce0c68e0964b8` 返回 160 entries / 138 blobs / truncated=false；从 incident 比较返回 ahead=11、behind=0、merge-base=incident。此结论仅限 tree-currentness；Provider Outcome 19/19、exact tested-commit pinning 和端到端 C/Brain 证明仍不属于本次对账范围。 |
| CF-011 | P0 OPEN | P0 OPEN | G/C/H/I/D/Storage 必须接受精确字段映射、身份、持久化和 crash recovery。缺失：完整映射和验收测试。 |
| CF-012 | OPEN | OPEN | C/H/Storage 必须发布唯一精确兼容 bundle manifest，并针对该 bundle 触发成功的 schema-only CI。缺失：固定 manifest 和成功的 exact-bundle run。 |
| CF-013 | CANDIDATE | CANDIDATE | I 必须接受 Cedar wrapper、fail-closed vectors 和撤销测试。缺失：版本固定的 wrapper vectors、撤销证据及 I 的明确批准。 |
| CF-014 | OPEN | OPEN | Storage/D/Engineering 必须提供代表性 workload、原子性、HA、backup/restore 和运维比较。缺失：可复现 workload 结果及已接受的物理 profile 比较。 |
| CF-015 | OPEN | OPEN | 所有 Owners 必须完成逐合同中英语义一致性及审查。缺失：完整的逐合同 parity 证据和 Owner review。 |
| CF-016 | OPEN | OPEN | 产品研究 Owners 和 Architecture Governance 必须发布精确 Owner ADR 及实测 conformance 证据。缺失：已批准 ADR 和可复现符合性结果。 |

### W10 reconciliation accounting / W10 对账

- RECONCILED: 2/16 (12.5%) bounded historical dispositions: CF-006 historical semantic/identity decision body only (the current file version remains Pending-Reapproval); CF-010 tree currentness only.
- Unresolved: 14/16. The accountable Owners and missing evidence are listed above.
- CF-006's historical decision body resolves the semantic/identity question only. The current file metadata is not applicable to the current version and remains Pending-Reapproval; downstream schema/consumer implementation remains explicitly unfrozen and unaccepted.
- The pre-existing CF-010 evidence is retained as recorded in §1. This review does not claim a fresh shell command/output for it; no unexecuted command is represented as measured output.

- RECONCILED：2/16（12.5%）有限历史处置：CF-006 仅历史语义/身份决议正文（当前文件版本仍为 Pending-Reapproval）；CF-010 仅 tree currentness。
- 未解决：14/16。责任 Owner 和缺失证据已在上文列明。
- CF-006 的历史决议正文仅解决语义/身份问题。当前文件 metadata 不适用于当前版本且仍为 Pending-Reapproval；下游 schema/consumer 实现仍未冻结且未获接受。
- 保留 §1 中既有的 CF-010 证据。本次审查不声称为其执行了新的 shell 命令/输出；任何未执行的命令都不会被表述为实测输出。

### CF-006 reproducible evidence anchor / CF-006 可复现证据锚点

- GitHub API: GET /repos/oahcom/AiMemoryBrainArchitecture/contents/14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md?ref=main
- Current baseline path: `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md` at `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`
- Current observed blob SHA: `c4e82c37484ac514e56f95ced5335e98989787b9`
- Current metadata: `decision_status=Approved`; `approved_version=82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`; `approval_applicability=Not-Applicable-To-Current-Version`; `modification_status=Pending-Reapproval`
- Historical semantic-decision blob: `2225dcb469db37dbebe8d8bab202f3ea4f8b600b`; its decision body is byte-identical to the current body, but its metadata differs.
- Authority evidence: GET /repos/oahcom/AiMemoryBrainArchitecture/issues/comments/7042461592; comment authored by repository Owner (OWNER association), establishing the delegation instrument.
- Bounded result: Fact/Claim semantic and identity decision reconciled. Schema, DDL, public API, BMCP wire and runtime implementation remain outside this closure.

- GitHub API：GET /repos/oahcom/AiMemoryBrainArchitecture/contents/14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md?ref=main
- 当前基线路径：`14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md`，位于 `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`
- 当前观察到的 blob SHA：`c4e82c37484ac514e56f95ced5335e98989787b9`
- 当前 metadata：`decision_status=Approved`；`approved_version=82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`；`approval_applicability=Not-Applicable-To-Current-Version`；`modification_status=Pending-Reapproval`
- 历史语义决议 blob：`2225dcb469db37dbebe8d8bab202f3ea4f8b600b`；其决议正文与当前正文逐字节一致，但 metadata 不同。
- 权威证据：GET /repos/oahcom/AiMemoryBrainArchitecture/issues/comments/7042461592；该评论由仓库 Owner（OWNER association）发布，构成授权委托依据。
- 有限结论：Fact/Claim 语义与身份冲突已解决。Schema、DDL、public API、BMCP wire 和 runtime 实现仍不属于本次关闭范围。

### CF-010 reproducible evidence anchor / CF-010 可复现证据锚点

- GET /repos/oahcom/AiMemoryBrainArchitecture/branches/session-c-agent-integration-2026-11-16
  - commit.sha = 3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c
  - commit.commit.tree.sha = db46a6d75cad94040cd5d5be236ce0c68e0964b8
- GET /repos/oahcom/AiMemoryBrainArchitecture/git/trees/db46a6d75cad94040cd5d5be236ce0c68e0964b8?recursive=1
  - truncated=false; tree.length=160; blob count=138
- Compare incident a5dff993e5c2928a28deb777c41023cfe923366f to live C branch head 3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c
  - ahead_by=11; behind_by=0; merge_base=incident commit

- GET /repos/oahcom/AiMemoryBrainArchitecture/branches/session-c-agent-integration-2026-11-16
  - commit.sha = 3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c
  - commit.commit.tree.sha = db46a6d75cad94040cd5d5be236ce0c68e0964b8
- GET /repos/oahcom/AiMemoryBrainArchitecture/git/trees/db46a6d75cad94040cd5d5be236ce0c68e0964b8?recursive=1
  - truncated=false；tree.length=160；blob count=138
- 将 incident `a5dff993e5c2928a28deb777c41023cfe923366f` 与 live C branch head `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c` 比较
  - ahead_by=11；behind_by=0；merge_base=incident commit

## 6. Pinned-baseline disposition reconciliation / 固定基线处置对账

本节是本轮对冲突状态的控制性补充。旧处置保留为历史证据；没有在 `40afc35eb83761aa0f64dac893198bb064542a49` 上重新验证的分支、PR、tree 或 CI 状态一律不得作为当前事实。

This section is the controlling supplement for conflict status in this round. Prior dispositions remain historical evidence. Branch, PR, tree, or CI states not reverified at `40afc35eb83761aa0f64dac893198bb064542a49` must not be represented as current facts.

### 6.1 Status and pointer rules / 状态与指针规则

- `RECONCILED` 只对明确列出的有限范围有效。/ `RECONCILED` applies only to its expressly stated bounded scope.
- `DEFERRED` 必须保留 Owner、重开条件和替代指针。/ `DEFERRED` retains the Owner, reopening condition, and supersession pointer.
- `BLOCKED` 必须列出缺少的交付物或验收证据。/ `BLOCKED` identifies missing deliverables or acceptance evidence.
- 未有明确裁决来源时标记 `UNRESOLVED`，并写明所需裁决人及证据。/ Without an explicit decision source, use `UNRESOLVED` and identify the required decision-maker and evidence.
- 状态更新不得删除原始裁决指针。/ Status updates must not delete original decision pointers.

### 6.2 Reconciled and historical dispositions / 已裁决及历史处置

| ID | 本轮状态 / Round status | 裁决来源或替代指针 / Decision source or supersession pointer | 范围限制 / Scope limit |
|---|---|---|---|
| CF-006 | RECONCILED — HISTORICAL SEMANTIC/IDENTITY ONLY; CURRENT VERSION PENDING-REAPPROVAL | Current path `14-ai-development/adr/OWNER-DECISION-FACT-CLAIM-001.md` at `main@6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`; current blob `c4e82c37484ac514e56f95ced5335e98989787b9`; current metadata `Approved` / `Not-Applicable-To-Current-Version` / `Pending-Reapproval`; historical body blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b` (body byte-identical, metadata differs); approved_version `82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`; Issue #305 comment `7042461592` | 仅历史 Fact/Claim 语义与身份决议；当前文件版本尚待重新批准。schema、DDL、API、wire、runtime 均未冻结且未获下游接受。当前路径和 blob 已在 main 基线上直接读取，不是 UNKNOWN。/ Historical semantic and identity decision only; current file version awaits reapproval. Downstream contracts remain unfrozen and unaccepted. Current path and blob were directly read from the main baseline and are not UNKNOWN. |
| CF-010 | RECONCILED — TREE CURRENTNESS ONLY (HISTORICAL) | Historical branch `session-c-agent-integration-2026-11-16`; head `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c`; tree `db46a6d75cad94040cd5d5be236ce0c68e0964b8`; 160 entries / 138 blobs / truncated=false; compare ahead=11, behind=0, merge-base=incident | 仅保留旧 tree-currentness 裁决；在 40afc35 重新核验 branch ref 前，不声明当前仍成立。Provider Outcome、tested-commit pinning 和 C/Brain E2E 不在范围内。/ Historical tree-currentness only; current validity is UNKNOWN until ref verification. |

### 6.3 Current disposition table / 当前处置表

下表保留 16 条冲突的状态和唯一责任方。历史证据无法绑定到本轮基线时，明确标记 UNKNOWN。

The table retains the disposition and accountable owner for all 16 conflicts. Historical evidence not bound to this round's baseline is explicitly marked UNKNOWN.

| ID | 状态 / Status | 唯一责任方 / Accountable owner | 所需裁决或证据 / Required decision or evidence |
|---|---|---|---|
| CF-001 | DEFERRED | A + affected Owners | 批准的 canonical path map 和逐 Owner 精确 source pins。/ Approved path map and exact Owner source pins. |
| CF-002 | BLOCKED | A | PR #89 correction artifact、指定基线 tree/blob readback；PR 状态及 merge SHA UNKNOWN。/ Correction artifact and pinned tree/blob readback; PR state and merge SHA UNKNOWN. |
| CF-003 | DEFERRED | H；A 负责索引 | H Owner 的 canonical path 决定和引用检查。/ H canonical-path decision and reference scan. |
| CF-004 | DEFERRED | I；A 负责索引 | I Owner 的 canonical directory 决定及 alternate files 处置。/ I directory decision and alternate-file disposition. |
| CF-005 | BLOCKED | Storage + D | 精确 source index、L4 决策和可复核证据。/ Exact source index, L4 decision, and evidence. |
| CF-006 | RECONCILED — 历史语义/身份范围；当前文件版本 PENDING-REAPPROVAL | B + Architecture Governance | 保留 §6.2 当前与历史 blob/metadata 双重指针；下游 schema、DDL、API、wire、runtime 映射仍未获接受。/ Retain current and historical blob/metadata pins in §6.2; downstream mappings remain unaccepted. |
| CF-007 | BLOCKED | D + Storage | row ownership、physical profile、crash/failover/restore 证据。/ Row ownership, physical profile, and recovery evidence. |
| CF-008 | BLOCKED | D + I + Storage | 完整资源清单、barrier、evidence joins 和 restore proof。/ Complete inventory, barriers, evidence joins, and restore proof. |
| CF-009 | BLOCKED | H；A 负责治理记录 | incident/restoration/live ancestry 和 tree digest；旧 commit 链当前状态 UNKNOWN。/ Ancestry and tree digests; current status of historical commits UNKNOWN. |
| CF-010 | RECONCILED — 历史有限范围 / historical bounded | C + A | 保留 §6.2 替代指针；当前 branch ref 未重新核验。/ Retain §6.2 pointer; current branch ref not reverified. |
| CF-011 | BLOCKED | G + C/H/I/D/Storage | 唯一 Applied mapping、外部边界证明、持久化、恢复及共同接受。/ Unique mapping, external proof, persistence, recovery, and joint acceptance. |
| CF-012 | BLOCKED | C + H + Storage | 单一 bundle manifest、schema blob pins 和绑定该 manifest 的成功 CI run。/ One bundle manifest, schema pins, and bound successful CI run. |
| CF-013 | BLOCKED | I + Security Governance | 固定版本 wrapper vectors、revocation、fail-closed 测试和 I 批准。/ Pinned vectors, revocation, fail-closed tests, and I approval. |
| CF-014 | DEFERRED | Storage + D + Engineering | 同一代表性 workload 的可复现比较和 Owner 决策。/ Reproducible comparison and Owner decision. |
| CF-015 | DEFERRED | All Owners；A 协调 | 逐规范文件双语配对、条款审查和 Owner review。/ Per-contract bilingual pairing, clause review, and Owner review. |
| CF-016 | BLOCKED | Product Owners + Architecture Governance | 候选边界 ADR 与符合性契约已落盘于 `13-engineering-decisions/adr-product-first-001-owner-boundary.{md,en.md}`（`#3106`），仍待联合 Owner 签批及逐产品实测 conformance evidence。/ Candidate boundary ADR drafted (`#3106`); pending joint ratification and measured conformance evidence. |

### 6.4 W10 reconciliation accounting / W10 对账

历史 W10 记录为有限范围 RECONCILED 2/16（12.5%）：CF-006 仅历史语义/身份决议（不代表当前文件版本已重新批准），CF-010 仅 tree currentness；14/16 未解决。该统计是历史记录，不是本轮在 40afc35 上重新执行的测量。

The historical W10 record counted 2/16 bounded reconciliations (12.5%): CF-006's historical semantic/identity decision only (not reapproval of the current file version) and CF-010 tree currentness only; 14/16 remained unresolved. This is a historical record, not a new measurement at 40afc35.

### 6.5 Disposition accounting / 处置计数

| 状态 / Disposition | 数量 / Count | 冲突 / Conflicts |
|---|---:|---|
| RECONCILED（有限范围 / bounded） | 2 | CF-006（历史语义/身份；当前版本待重新批准）、CF-010（tree currentness） |
| DEFERRED | 5 | CF-001、CF-003、CF-004、CF-014、CF-015 |
| BLOCKED | 9 | CF-002、CF-005、CF-007、CF-008、CF-009、CF-011、CF-012、CF-013、CF-016 |
| 合计 / Total | 16 | — |

### 6.6 What this disposition does not prove / 本处置不证明什么

- 不证明实现完成、生产发布获准或端到端验收通过。/ It does not prove implementation completion, production publication authorization, or end-to-end acceptance.
- 不证明 S1/S2 本地铸造债务已清除。/ It does not prove S1/S2 local-minting debt is retired.
- 不证明 G ACK 是外部 AppliedAttestation。/ It does not equate G ACK with external AppliedAttestation.
- 不证明 L4 已达到或所有 RT 已通过。/ It does not prove L4 or passage of all RT checks.
- 不扩大 CF-006/CF-010 的有限裁决范围。/ It does not expand the bounded CF-006/CF-010 dispositions.
- 不证明历史 PR 已合并或旧 Actions run 仍对应当前基线。/ It does not prove historical PRs merged or old Actions runs map to the current baseline.

**AC3 disposition: PARTIAL → PARTIAL.** 本节不升级为 PASS。

**AC3 处置：PARTIAL → PARTIAL。** 本节不将其升级为 PASS。

Recorded by the coordinating session acting under delegated Owner authority (operator instruction, 2026-11-29; not a natural-person signature). This section adds a disposition per conflict; it does not change any conflict's facts, evidence, impact or accountable owner as recorded in §1.

本节由在委托 Owner 权限下执行的协调会话记录（操作指令，2026-11-29；并非自然人签名）。本节为每项冲突补充处置，不改变 §1 中记录的任何冲突事实、证据、影响或责任 Owner。

| ID | Disposition | Basis（处置依据） | Accountable owner | Reopen / closure condition（机械判定） | Blocking dependency |
|---|---|---|---|---|---|
| CF-001 | DEFERRED | 历史快照 @ e52594f181d2edb77448adcfed64a0fbdffaf3aa 的 Main recursive tree 有 126 entries；控制基线 40afc35eb83761aa0f64dac893198bb064542a49 的 tree size 未读取，标记 UNKNOWN。现有 README path map 不能证明规范源文件的完整可发现性。尚无批准的 canonical path map，也无逐 Owner source pins。暂不接受现有路径映射为规范架构事实。 | A（Architecture Governance）及 D/E/F/G/H/I/Storage 各 Owner | **重开条件：** main 出现经 A 批准的 canonical path map；逐个受影响 Owner 的规范源文件均有可验证的仓库路径及 blob SHA；路径引用全部通过存在性检查。 | `README.md` 现有路径映射；各 Owner 尚未发布的规范源文件及 source pins。 |
| CF-002 | BLOCKED | Main tree 与 Blob readback 已确认 `02-domain-model/` 下存在六个文件，直接否定 PR #89 中该目录缺失的事实陈述。PR #89 必须保留为历史草案，不能作为当前 source inventory。缺少 correction successor。 | ARCH-CONVERGENCE integration | **关闭条件：** correction successor 已合并 main；包含六个文件的精确路径和 blob SHA；PR #89 明确保留为历史记录且不再被引用为当前目录清单。可通过 GitHub PR 状态、main 文件检查和 blob 比对判定。 | PR #89；尚未发布的 correction successor。 |
| CF-003 | DEFERRED | README 使用 `08-protocols/`，H branch tree 使用 `08-bmcp-protocol/`。现有证据证明命名不一致，但不能证明 H 已批准其中一个为 canonical path。不能由 A 单方面推定 H 的 Owner 语义。 | H Owner（路径裁定）；A（portal map） | **重开条件：** H 提交明确 canonical path 决定；A 将 portal map 修改为该路径；main 中不存在指向旧路径的未处置规范引用。通过决定文件、README/portal diff 和路径扫描判定。 | H Owner 尚未提交的 canonical path 决定；`README.md` 现有路径映射。 |
| CF-004 | DEFERRED | README 与 I branch tree 显示 `10-security-and-governance/` 与 `09-security-governance/` 并存。I tree 同时包含两个目录，不能仅凭目录存在性推断哪个具有规范效力，也不能推断另一个目录可以删除。 | I Owner（目录裁定）；A（portal map） | **重开条件：** I 发布明确 canonical directory 决定；对 alternate directory 中每个文件给出保留、迁移或删除处置；main 中完成对应变更，并通过两目录文件清单及 blob 比对。 | I Owner 尚未发布的目录裁定；I branch tree 中两个目录的现存文件。 |
| CF-005 | BLOCKED | Storage branch tree 有 122 blobs，但不存在 `09-storage-and-index/`；L1 ADR 位于 `reviews/storage-consistency/`。现有证据只能证明 Storage 源文件与 ADR 的位置分散，不能证明规范源索引已建立，也不能将 L4 状态推定为已确定。 | Storage Owner；D Owner（相关逻辑契约） | **关闭条件：** Storage 发布并合并 canonical source index；索引逐项列出规范文件路径、blob SHA、L1/L4 状态；L1 ADR 与 L4 决策均有精确版本引用；索引中的路径和 SHA 检查全部通过。 | `reviews/storage-consistency/` 下的 L1 ADR；缺失的 Storage canonical source index；尚未确定的 L4 决策。 |
| CF-006 | RECONCILED — 历史语义/身份范围；当前版本 PENDING-REAPPROVAL | 当前 main 基线 `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb` 上的 `OWNER-DECISION-FACT-CLAIM-001.md` blob 为 `c4e82c37484ac514e56f95ced5335e98989787b9`；metadata：`decision_status: Approved`、`approved_version: 82b7020dbc2159dde50107bb9f7b58d01cdaa5e9c8a3fad991fe969d2a4b428b`、`approval_applicability: Not-Applicable-To-Current-Version`、`modification_status: Pending-Reapproval`。历史 blob `2225dcb469db37dbebe8d8bab202f3ea4f8b600b` 的决议正文与当前正文字节一致，但 metadata 不同；历史正文选择 Fact attestation / Claim proposition 分离及 I1 stable Claim identity / immutable revisions。Owner delegation instrument 为 Issue #305 comment `7042461592`。 | B；Architecture Governance | **历史关闭范围：** 语义/身份决议正文存在且内容与历史 blob 一致。**当前状态：** 文件版本待重新批准；schema、DDL、API、wire、runtime implementation 仍未冻结且未获下游 Owner 接受。若当前 blob 或 metadata 变化，须重新读取并对账。 | 无（仅历史语义/身份决议正文已记录）；当前版本重新批准及下游 schema、DDL、API、wire、runtime 接受仍待完成。 |
| CF-007 | BLOCKED | Storage L1 ADR 已选择 Option A，但 L4 physical engine/deployment 仍为 OPEN，D record/transaction implementation 仍为 CANDIDATE。逻辑拓扑决定不等于物理实现已经具备原子性保证。缺少 crash/failover/restore 证据，因此不能宣称物理原子性已成立。 | D Owner；Storage Owner | **关闭条件：** D 与 Storage 对 row ownership、engine/profile、transaction boundary 签署一致决定；对应实现有精确 commit pin；crash、failover、restore 测试均有可复现记录且全部通过。 | `reviews/storage-consistency/` 下的 L1 ADR；尚未完成的 L4 physical profile 决策；D record/transaction implementation CANDIDATE。 |
| CF-008 | BLOCKED | D 已区分 suppression、cleanup、physical erasure；I inventory contract 仍为 CANDIDATE；D/I/Storage Phase 3.9 PR #66/#68/#71 均为 Draft。现有证据不足以证明闭世界 inventory、跨组件 barriers、evidence joins 和 restore proof 已成立。DELETE/ACK 不能作为 global Forget terminality 的证据。 | D、I、Storage；E/F/G/H 为参与验收 Owner | **关闭条件：** inventory 有完整且可机器读取的 Owner/resource 清单；所有清理阶段具备可验证 barrier；evidence joins 覆盖全部登记资源；restore 测试证明已删除数据不能被重新恢复；相关测试全部通过，PR #66/#68/#71 不再处于 Draft。 | PR #66、#68、#71；I inventory contract CANDIDATE；D/I/Storage Phase 3.9。 |
| CF-009 | BLOCKED | PR #90/#91 引用 H `0277a8b...`（7-path incident）及恢复版本 `4e65a2...`，但实际抓取的 H live branch 为 `6608cde...`（216 blobs）。现有证据存在三个不同版本锚点，不能据此确认 incident、restoration 与 live baseline 的完整祖先关系。 | H Owner；A（治理记录）；C（咨询） | **关闭条件：** 提交 incident commit、restoration commit、live branch ref 的完整 ancestry 记录；提供三个 commit 的 tree digest；通过 Git ancestry、tree digest 和 branch ref 检查证明恢复链连续且 live baseline 唯一。 | PR #90、PR #91；H branch 当前 `6608cde...`；尚未提供的 restoration record。 |
| CF-010 | RECONCILED | live C branch `session-c-agent-integration-2026-11-16` 已核验为 `3e7640cbe8a3d5c1dc95b6a0b887a1c41f62916c`；tree `db46a6d75cad94040cd5d5be236ce0c68e0964b8` 返回 160 entries、138 blobs、truncated=false；incident compare 返回 ahead=11、behind=0、merge-base=incident。足以消解 C tree currentness 冲突。关闭范围不包括 Provider Outcome 19/19、exact tested-commit pinning 或 end-to-end C/Brain proof。 | C Owner；A（治理记录） | **已关闭范围：** live branch ref、commit SHA、tree digest 和 160/138 计数保持一致。若 branch ref 指向其他 commit，或 tree digest 不再匹配，则重新打开。Provider Outcome 与端到端验收另行处理。 | 无（仅 tree currentness 已关闭）；PR #92 仍 OPEN，不构成端到端验收完成的证据。 |
| CF-011 | BLOCKED | G Phase 3.8.22 声明 G owns Applied，但该材料是 design draft；C review 明确指出 exact COutcomeRecord/final-boundary mapping 为 NOT ACCEPTED/NOT VERIFIED。现有证据不能证明最终请求确实被应用，更不能证明跨 Owner persistence 和 crash recovery 已被接受。 | G Owner；C、H、I、D、Storage 为共同验收 Owner | **关闭条件：** 发布唯一版本化字段映射；逐项验证 identity、final boundary、persistence；提供 crash/recovery 测试；G/C/H/I/D/Storage 对同一 mapping commit 或 artifact 明确 ACCEPT；所有验收测试通过。 | G Phase 3.8.22 design draft；C review 中 NOT ACCEPTED/NOT VERIFIED 的 mapping；待完成的跨 Owner acceptance tests。 |
| CF-012 | BLOCKED | CSubmitOutcome `1.0.1`、H `1.2.15` 与 Storage v3.3.2 report 所引用的 H `1.2.14` 存在明确版本差异。PR #94 的 schema trigger execution 仍待完成。版本不一致意味着不能证明三方实际消费的是同一个兼容 bundle。 | C、H、Storage | **关闭条件：** 发布一个唯一 bundle manifest，逐项 pin C/H/Storage schema 版本及 blob SHA；PR #94 对该精确 manifest 触发 schema-only CI；CI run 成功且记录对应 commit、manifest digest、run ID。 | PR #94；CSubmitOutcome `1.0.1`；H `1.2.15`；Storage v3.3.2 report 中的 H `1.2.14` 引用。 |
| CF-013 | BLOCKED | PRODUCT-FIRST report 只推荐 bounded Cedar candidate，没有 production approval。现有证据没有版本固定的 wrapper vectors、revocation tests 或 I Owner 明确批准。产品评估结果不能代替 I 的 authorization authority。 | I Owner；Security Governance | **关闭条件：** 提交版本固定的 Cedar wrapper；allow/deny/error vectors 全部通过；revocation tests 全部通过；明确验证 evaluator error fail-closed；I Owner 与 Security Governance 发布明确批准记录并 pin 对应版本。 | PRODUCT-FIRST report 中的 Cedar candidate；尚未完成的 wrapper vectors、revocation tests 和 I Owner approval。 |
| CF-014 | DEFERRED | PRODUCT-FIRST 与 Storage research 均将 L4 保持 OPEN；尚无 representative Brain workload，也没有 full restore evidence。因此现在选择 SQLite 或 PostgreSQL 都缺乏足够实测依据。本处置不预先接受任何一种引擎或部署拓扑。 | Storage Owner；D Owner；Engineering | **重开条件：** 提交可复现的 representative Brain workload；SQLite local 与 PostgreSQL server 使用相同 workload 执行；记录 atomicity、HA、backup/restore、operational comparison；结果文件包含执行版本、测试命令及结果；Storage、D、Engineering 对比较结果签署决定。 | PRODUCT-FIRST report；Storage research；尚未完成的 L4 physical engine/profile 决策。 |
| CF-015 | DEFERRED | Translation status 明确显示多个详细 Owner sources 为 NOT STARTED，当前只有 reader guides 配对。reader-guide bilingual parity 不能证明 normative contract parity。现阶段不接受中文读者指南等价于完整规范翻译。 | All Owners；A（协调与汇总） | **重开条件：** 建立逐规范文件的中英对应清单；每个 normative contract 均具有对应中文文件；对每个文件执行章节/规范条款对应检查；各 Owner 对对应版本提交 review 记录；NOT STARTED 项计数为 0。 | Translation status 中 NOT STARTED 的 Owner normative sources；尚未完成的逐合同中英对应文件。 |
| CF-016 | BLOCKED | PR #74–#79 已于 2026-11-17 作为历史研究 PR 合并但仍为非规范性输入，PR #89 明确为 non-normative。PRODUCT research recommendation 不等于架构批准，候选边界与符合性契约已起草于 `13-engineering-decisions/adr-product-first-001-owner-boundary.{md,en.md}`（`#3106`），但现有证据仍没有 approved Owner ADR 或 reproducible conformance results。不得把候选产品写成已批准架构组件或 Brain authority。 | Product research Owners；Architecture Governance；相关契约 Owner | **关闭条件：** 每个拟采用产品均有明确 Owner ADR；ADR pin 精确产品版本、适用边界、替代方案和决策理由；提供可复现 conformance results；相关契约 Owner 与 Architecture Governance 明确批准；PR #74–#79 对应的各项产品研究结论已完成规范 ADR 裁定或明确关闭处置。 | PR #74、#75、#76、#77、#78、#79；PR #89（non-normative）；尚未批准的 Owner ADR（候选边界 ADR 已起草于 `13-engineering-decisions/adr-product-first-001-owner-boundary.{md,en.md}`，`#3106`）。 |

### Summary / 汇总

### 1. Disposition 计数

| Disposition | 数量 | 占比 | 冲突 ID |
|---|---:|---:|---|
| RECONCILED（bounded historical / 有限历史范围） | 2 | 12.5% | CF-006（历史语义/身份；当前版本待重新批准）、CF-010（tree currentness） |
| DEFERRED | 5 | 31.25% | CF-001、CF-003、CF-004、CF-014、CF-015 |
| ACCEPTED_RISK | 0 | 0% | — |
| BLOCKED | 9 | 56.25% | CF-002、CF-005、CF-007、CF-008、CF-009、CF-011、CF-012、CF-013、CF-016 |
| OUT_OF_SCOPE | 0 | 0% | — |
| **合计** | **16** | **100%** | |

### 2. Owner 处置原则

1. `RECONCILED` 只授予存在明确决定载体、且证据足以证明冲突消解的条目。
2. `DEFERRED` 表示 Owner 明确暂缓裁定，并规定可以通过文件检查、Git 检查或测试结果机械触发重新处理的条件。
3. `BLOCKED` 表示存在明确未完成的上游交付物或跨 Owner 验收依赖；解除阻塞不自动意味着冲突已经解决。
4. 没有证据证明 Owner 接受风险，因此不授予 `ACCEPTED_RISK`。
5. 没有证据证明冲突属于仓库或需求范围之外，因此不授予 `OUT_OF_SCOPE`。

### 3. 本处置不证明什么

以下边界必须保留，不得将本表作为相关事实已经成立的证明：

- **不证明实现完成。** 特别是 CF-007、CF-008、CF-011、CF-012，处置不证明物理原子性、全局 Forget、Applied final-boundary 或跨组件 schema compatibility 已实现。
- **不证明产品获批。** CF-013、CF-014、CF-016 不构成 Cedar、SQLite、PostgreSQL 或其他候选产品的生产架构批准。
- **不证明所有规范源文件已经完整。** CF-001 至 CF-005 的处置不替代各 Owner 发布规范目录、source index 和精确版本 pin。
- **不证明中英规范语义一致。** CF-015 仍须逐合同完成 parity 和 Owner review。
- **不证明 PR 已合并或 CI 已通过。** PR #66/#68/#71、#74–#79、#89、#92、#94 的状态不会因本表改变。
- **不证明系统端到端验收通过。** CF-006、CF-010 的局部关闭不能推导 schema、runtime、Provider Outcome 或 C/Brain 集成验收通过。
- **不证明 14 条未解决冲突可以被忽略。** `DEFERRED` 和 `BLOCKED` 均保留为显式治理义务，不得统计为已消解。

**AC3 裁定：PARTIAL → PARTIAL（有条件推进，不升级为 PASS）。**

本表补齐了 16 条冲突的 Owner disposition、裁定依据、责任方和机械重开/关闭条件，但 14 条仍未达到 `RECONCILED`。只有相应依赖交付、证据复核和 Owner 裁定实际落盘后，才可以重新计算 AC3。

### 6.7 Owner disposition principles — English mirror

1. RECONCILED is assigned only where an explicit decision artifact exists and the evidence is sufficient to show that the conflict has been resolved.
2. DEFERRED means the Owner has explicitly postponed the decision and specified a mechanically testable condition for reopening.
3. BLOCKED means an upstream deliverable or cross-Owner acceptance dependency remains incomplete; removing the blocker does not itself resolve the conflict.
4. ACCEPTED_RISK is not assigned because there is no evidence that an Owner accepted the risk.
5. OUT_OF_SCOPE is not assigned because there is no evidence that the conflict is outside the repository or requirements scope.

### 6.8 What this disposition does not prove — English mirror

The following boundaries must remain explicit; this table is not evidence that any of these facts has been established:

- It does not prove implementation completion. For CF-007, CF-008, CF-011 and CF-012, the disposition does not prove physical atomicity, global Forget, Applied final-boundary behavior, or cross-component schema compatibility.
- It does not prove product approval. CF-013, CF-014 and CF-016 do not approve Cedar, SQLite, PostgreSQL, or another candidate product for production architecture.
- It does not prove that all normative source files are complete. CF-001 through CF-005 remain subject to Owner publication of canonical directories, source indexes, and exact-version pins.
- It does not prove Chinese/English normative parity. CF-015 still requires per-contract parity and Owner review.
- It does not prove PR merge or CI passage. This register does not change the status of PRs #66/#68/#71, #74–#79, #89, #92, or #94.
- It does not prove end-to-end system acceptance. The bounded closure of CF-006 and CF-010 cannot establish schema, runtime, Provider Outcome, or C/Brain integration acceptance.
- It does not make the 14 unresolved conflicts ignorable. DEFERRED and BLOCKED remain explicit governance obligations and must not be counted as reconciled.

AC3 disposition: PARTIAL -> PARTIAL (conditional progress; not upgraded to PASS).

The table supplies an Owner disposition, rationale, accountable party, and mechanical reopen/closure condition for all 16 conflicts, but 14 have not reached RECONCILED. AC3 may be recalculated only after the relevant dependencies are delivered, evidence is rechecked, and the Owner disposition is recorded.

**BILINGUAL-MANIFEST: COMPLETE**
