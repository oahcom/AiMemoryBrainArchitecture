---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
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
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

你是本仓库的 L1 治理裁决会话。我是受权的执行方（user-authorized operator, delegated by account owner），只做机械落地：把你这轮返回的块逐字套用到文件、提交、开 PR、跑门禁。内容（裁决、YAML 块、正文、PR 正文）全部由你产出；我不改写、不补全。缺什么我回问同一会话。

## 任务

用一个 PR 同时记录并落地两个治理 Issue 的裁决：

- #1216 [GOVERNANCE] Resolve the self-classification and interim authority of GOV-DOC-001 and GOV-DOC-002
- #1217 [GOVERNANCE] Classify the unmarked System, Domain, Context and Agent Integration architecture sources

仓库 `oahcom/AiMemoryBrainArchitecture`，基线 `origin/main = f21a82040d7162fa4acf20d4343ce0565a41c7cd`。工作项编号 `AID-2026-456`（我已在 claim 前占用；若你判定编号需改，直接说）。

## 已存在的 Owner 裁决（原文，必须被"记录"，不是被重新裁决）

Issue #1216 comment 7174537237（Owner decision, DECIDED）：
1. **GOV-DOC-002 is advisory while Under-Review.** 文档不能同时"临时有约束力"和"审查中"；选择 advisory。
2. 若 GOV-DOC-002 要变 Approved，必须记录授权 approver、decision date、exact version/blob、approval scope；否则其 usage/normative metadata 由授权决定更正，不得静默保留原状。
3. **GOV-DOC-001 is normative by decision of this ruling**, for its stated scope and version, **conditional on** its metadata block naming approver, version applicability and evidence verification。body 级 NORMATIVE 标签本身不是决定记录。
4. Reconcile GOV-DOC-001/002 与 `document-scope-registry.yaml`、README 入口、#479 source hierarchy；冲突时本裁决状态优先，直到后续决定改变。
   Disposition: DECIDED；recording change 是独立 work item；落地前文档保持 CANDIDATE，且无任何机制强制执行该决定。

Issue #1217 comment 7174538179（Owner decision, DECIDED）：
1. 对 `01-system-architecture`、`02-domain-model`、`06-memory-context` 每个 Markdown 文件逐个清点、逐个分类；不得从路径或标题推断状态。
2. 每份文档记录 canonical_status、normative_status、decision_status、usage_status、approver、decision date、approval scope、source version、evidence verification。
3. **默认 CANDIDATE / non-normative**；只有带可归属、指明 exact version/blob 的决定证据才成为 normative。Informative/candidate 文档要标注并写明其真实来源。
4. 每个 root 文件与 `docs/en`、`docs/zh-CN` 对应件按 source hierarchy 对账；root 与镜像冲突时由本次分类决定谁对，不由最后编辑者决定。
   注：`06-memory-context/README.md:1-5` 自述 "NOT FROZEN — CANDIDATE FOR CONTINUED CROSS-OWNER INTEGRATION"，该自述**正确且有约束力**。

两个 Issue 的 recording accountability 都是 `NOT_ASSIGNED`（comments 7183406768 / 7183407177）：决定已在 Issue 线程 DECIDED，在语料里 UNRECORDED。本工作项就是那个 recording change，归属记为 delegated operator 的**记录行为**，不得伪造自然人 Owner 批准。

## 实测事实（我刚跑的，不要重新假设）

- `python scripts/check_document_management.py --list-missing --json`（HEAD=f21a82040）：`governed=1479, classified=1114, present=593, missing=521`；全树判定 exit 2 `INCOMPLETE: no rule violations in 1114 classified documents, but 365 governed documents are still unclassified`。
- 已提交的 `14-ai-development/reports/steward-adoption-baseline.json`：`pin=e1f787d87154ebca5a115055698279bb37b12a5f, classified=963, governed=1328, present=440, missing=521 条`。门禁 DM-15b **只比对 `missing` 数组**，当前与实测一致（521=521）；`classified/governed/present` 三个字段已陈旧但不参与比对。任何让 `missing` 集合变化的改动都必须在同一 PR 内刷新该文件。
- 本次要改的文件都会触发 DM-15（changed 文档必须有非空 steward）与 DM-15b（census 同步）。
- 四类 root 目录（`01-system-architecture`、`02-domain-model`、`06-memory-context`、`07-agent-integration`）共 53 个 .md；其中 47 个缺分类或缺 steward（清单见下）。同目录 `docs/en`、`docs/zh-CN` 镜像另有 98 个缺 steward、31 个无 frontmatter，属 #479 的镜像拓扑范围，本 PR 不动。
- steward 取值惯例：本仓库 354 份文档使用固定值 `"user-authorized operator (delegated by account owner)"`；schema 只要求非空字符串。

## 门禁契约（必须逐条满足，我按此验收）

1. `document_metadata:` 必须是 frontmatter 顶层嵌套块；根级不得出现 `prompt_sha256`/`prompt_bytes`；不得手写 `superseded_by`（DM-08 派生字段）。
2. schema 必填叶子：`domain`(13 枚举)、`role`(9 枚举)、`lifecycle.approval.decision_status`、`lifecycle.evidence_verification.verification_status`、`lifecycle.usage_status`、`lifecycle.modification_status`、`authority.canonical_status`、`authority.canonical_conflict_status`、`authority.normative_status`、`steward`。`approval_scope.type` 只接受 `Full-document`；`approval_applicability` ∈ {Applicable-To-Current-Version, Not-Applicable-To-Current-Version}。
3. DM-10：`decision_status: Approved` 必须给 `approved_version`（`scheme: content-hash|git`, `value`）。若 `value` 与当前正文哈希不一致（必然，因为本 PR 改动了正文），则 `modification_status` 必须为 `Pending-Reapproval` 且 `approval_applicability` 必须为 `Not-Applicable-To-Current-Version`，否则报错。`decision_status` 非 Approved 时 DM-10 不检查。
4. DM-11：`canonical_conflict_status: Under-Review` 要求 `canonical_status: Candidate`。
5. DM-12：镜像组必须 `domain`/`role`/`normative_status` 一致且最多一份 Canonical；`docs/en`、`docs/zh-CN` 下文档必须声明 `bilingual_counterpart.source`（本 PR 不改镜像，但 root 文档若新增 `bilingual_counterpart` 必须与既有镜像一致）。
6. DM-07：同一 `canonical_scope_id` 只能有一份 Canonical。给新分类文档新增 `canonical_scope_id` 前要确认不与既有 scope 冲突；保守做法是给 `null`。
7. **GOV-DOC-001 双语门禁（实测）**：任何 root 下的 .md 改动 + PR 正文出现 `BILINGUAL-MANIFEST: COMPLETE` 时，`scripts/check_bilingual_docs.py` 要求该 root 文件的 `docs/en/<path>` 与 `docs/zh-CN/<path>` **在同一 PR 内一并改动**；对没有镜像的文件，实测报错原文：`06-memory-context/context-architecture.md requires all counterparts changed in this PR: 06-memory-context/context-architecture.md, docs/en/06-memory-context/context-architecture.md, docs/zh-CN/06-memory-context/context-architecture.md`。新建 docs/ 下的新 md 会被 `outside_root_additions` 判为 root 外新增而报错。唯一合法出路是 PR 正文给出**完整文档化的** `BILINGUAL-EXCEPTION: APPROVED` 块（`approved_exception()` 会逐字段校验，缺一即视为无例外；字段必须是非空、非 TBD/TODO/N/A/PENDING 的实值，Due date 必须是 `YYYY-MM-DD` 可解析日期）：
   `Exception Owner:` / `Authoritative language/version:` / `Missing counterpart path:` / `Exact source revision:` / `Due date (YYYY-MM-DD` / `Tracking Issue/PR:` / `Approval evidence`（每行以 `- <label>:` 开头）。
   本次 47 个待改 root 文件中，有 11 个完全没有 en/zh 镜像（清单里标 `mirrors=NONE`），36 个有 en+zh 镜像。**你必须裁决：是（A）对 36 个有镜像的文件也一并改镜像（会把改动面扩到 100+ 文件并触发镜像侧 DM-15/census 同步），还是（B）本 PR 只改 root、镜像留待 #479 拓扑决定，并在 PR 正文给出覆盖 `mirrors=NONE` 文件的 `BILINGUAL-EXCEPTION: APPROVED` 块。** 我的执行能力上两者都能做，但 (A) 会让本 PR 触碰 #479 的镜像归属，且镜像组分类一致性（DM-12）会连带要求镜像与 root 同步改分类。
8. 改了 `00-governance/` 下的文件时，PR 正文必须含且仅含一个 `POLICY-INHERITANCE-DECLARATION` 块，字段：`Policy ID` / `Inherited Version` / `Authoritative Repository` / `Approved Source Commit` / `Policy Blob SHA` / `Inheritance State`，以 `- 字段: 值` 逐行、以 `===END` 结束。仓库既有事实：`.governance/GOV-DOC-001-inheritance.json` = policy_id `GOV-DOC-001`，inherited_version `1.1`，source_commit `c33a1bcd36f767c96f641d2a154f34d102ce2645`，source_path `00-governance/bilingual-documentation-policy.md`，policy_blob_sha `0e170479e1a71e8f4c124c6f1dc170241652f42b`。
9. 工作项 manifest schema 必填：`work_item_id,title,class,risk,risk_rationale,status,id_status,sponsor,accountable_owner,acceptance_authority,attribution,date,repository,base_branch,base_commit_sha,scope,evidence,documentation,session_evidence,implementation`；`documentation[].relationship` ∈ {normative,design,implementation,evidence,reference,code,schema}；`implementation.status` ∈ {NOT_STARTED,IN_PROGRESS,IMPLEMENTED,BLOCKED,NOT_APPLICABLE}。
10. Session evidence 文档必须有：`# Session role / use case` 节、`## Actual AI input` 节、`## AI-visible output` 节（三节内容都不得为空，不得用 "Summary:" 代替），manifest 的 `session_evidence[]` 每项含 `role`、`issue_refs`（块形式列表）、`implementing_ai_session: <会话 id 整行>`。
11. PR 正文必须含：`Related issue(s): #1216` 与 `Related issue(s): #1217`、`AI-assisted work: YES`、同行内联的 `Session evidence reference(s): \`<path>\``、Issue 映射表两行（`| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`，两行 #1216/#1217 均为 `LEGACY_UNDECLARED | N/A`，因为两个 Issue 创建于 2026-11-29 之前、正文未声明 AI-assisted，策略生效时刻为 2026-12-01T00:00:00Z）、`BILINGUAL-MANIFEST: COMPLETE`。

## 待分类清单（root，47 个）

格式：`- path [STATE] mirrors=... | 正文前 3 行`
STATE=`METADATA_WITHOUT_STEWARD` 表示已有完整 document_metadata 但缺 `steward`；`NO_FRONTMATTER` 表示完全没有元数据块。

## 01-system-architecture
- 01-system-architecture/component-interactions.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Component Interactions / **Status:** DECIDED for authority and primary collaboration; CANDIDATE for orchestration patterns and call topology; OPEN for protocol details delegated to Session H. / **Scope:** Inter-component contracts, inputs/outputs, sequencing
- 01-system-architecture/component-map.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Logical System Component Map / This map describes responsibility boundaries. It does not prescribe process, service, or crate boundaries. / ## Level 0 — System
- 01-system-architecture/data-flows.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # System Data Flows / **Status:** DECIDED for ownership and semantic boundaries; CANDIDATE for scheduling/transport choices; TO_VALIDATE for quantitative targets. / **Scope:** End-to-end logical data paths.
- 01-system-architecture/responsibility-matrix.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Subsystem Responsibility Matrix / Legend: **P** = primary component; **S** = supporting component / 表格矩阵
- 01-system-architecture/system-overview.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # System Architecture Overview / **Status:** DECIDED baseline with explicitly marked candidates and validation items / **Scope:** Logical system architecture
- 01-system-architecture/system-quality-attributes.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # System Quality Attributes / **Status:** DECIDED quality priorities and measurement principles; CANDIDATE architectural tactics; TO_VALIDATE quantitative targets.

## 02-domain-model
- 02-domain-model/core-entities.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Core Domain Entities / **Status:** DECIDED semantics unless marked otherwise. / **Owner:** Memory Domain Model (MB-01).
- 02-domain-model/domain-model-overview.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Canonical Domain Model Specification / - Document ID: DOMAIN-MODEL-001 / - Version: 2.0
- 02-domain-model/epistemic-and-temporal-semantics.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Epistemic and Temporal Semantics / **Status:** Core distinctions DECIDED; calibration and uncertain-time representation partly OPEN.
- 02-domain-model/lifecycle-model.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Memory Lifecycle Model / **Status:** State vocabulary and separation DECIDED; policy thresholds and selected transitions OPEN.
- 02-domain-model/phase-1-domain-model-freeze.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 1 Domain Model Freeze / **Status:** DECIDED for Phase 1 implementation scope; global unresolved decisions remain OPEN/CANDIDATE/TO_VALIDATE.
- 02-domain-model/phase-1-memory-store.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 1 Memory Store Facade / Status: DECIDED for the Phase 1 orchestration boundary; storage backend remains replaceable.
- 02-domain-model/phase-1-sqlite-adapter-contract.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 1 SQLite Adapter Contract / Status: DECIDED — Phase 1 SQLite persistence boundary only. This is not production-readiness evidence.
- 02-domain-model/phase-1-storage-trait-contract.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 1 Storage Trait Contract / Status: CANDIDATE implementation seam; no backend is selected.
- 02-domain-model/phase-2-domain-extension.md [NO_FRONTMATTER] mirrors=NONE | # Phase 2 Domain Extension Specification / - Work Item: GAP-05 / GAP-BASELINE-001 / - Owner: B — Domain Model Architect / - Status: PROPOSED — specification only
- 02-domain-model/phase-2-domain-extension.zh-CN.md [NO_FRONTMATTER] mirrors=NONE | 同上的中文语义对等件（与上一份互为 normative semantic peers）
- 02-domain-model/relationships-and-provenance.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Relationships and Provenance Model / **Status:** Core semantics DECIDED; graph representation and lineage compaction CANDIDATE/OPEN.
- 02-domain-model/scope-and-permission-model.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Scope and Permission Model / **Status:** Separation and isolation DECIDED; policy language and inheritance edge cases OPEN.

## 06-memory-context
- 06-memory-context/README.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Session G — Memory Context package / **Publication status:** candidate architecture and historical review evidence; not a frozen cross-owner contract.
- 06-memory-context/context-architecture.md [NO_FRONTMATTER] mirrors=NONE | # Memory Context Architecture / **Status:** DECIDED boundaries; CANDIDATE internal model; OPEN cross-module wire details / **Owner:** Session G
- 06-memory-context/context-budget-and-sufficiency.md [NO_FRONTMATTER] mirrors=NONE | # Context Budget and Sufficiency / **Status:** DECIDED multi-dimensional policy; CANDIDATE optimization; TO_VALIDATE thresholds
- 06-memory-context/context-edit-operations.md [NO_FRONTMATTER] mirrors=NONE | # Context Edit Operations / **Status:** DECIDED semantic rules; CANDIDATE operation encoding
- 06-memory-context/context-implementation-coverage.md [METADATA_WITHOUT_STEWARD] mirrors=NONE | # Memory Context Implementation Coverage / - Work Item: GAP-02 / GAP-BASELINE-001
- 06-memory-context/context-implementation-coverage.zh-CN.md [METADATA_WITHOUT_STEWARD] mirrors=NONE | 上件的中文对等件
- 06-memory-context/context-manager.md [NO_FRONTMATTER] mirrors=NONE | # Memory Context Manager / **Status:** DECIDED ownership boundaries; CANDIDATE coordinator workflow; TO_VALIDATE latency targets
- 06-memory-context/context-reconciliation.md [NO_FRONTMATTER] mirrors=NONE | # Context Reconciliation / **Status:** DECIDED safety ordering; CANDIDATE workflow implementation
- 06-memory-context/context-version-immutability-decision.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # ContextVersion Immutability Decision / Decision ID: CV-IMM-01 / Authority: user-authorized operator (delegated by account owner)
- 06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 3.6 — Context Applied State, Forget and Reconciliation Contract / - Owner: Session G / - Status: G semantic decisions recorded; C/G/H Applied contract FREEZE BLOCKED
- 06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # G Owner — JF-10 ↔ COC Bridge Applied-Evidence Acceptance
- 06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # G Owner — Exact COC Durable Protocol Applied-Evidence Boundary Acceptance
- 06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # G Owner — Exact JF-10 Prepared Participant Identity / GID Applied-Evidence Acceptance
- 06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # G Owner — Exact Restore Reconciliation / Context Delivery Consumer Acceptance
- 06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md [NO_FRONTMATTER] mirrors=NONE | # Phase 3.7 — G Local Lifecycle: Producer, Derivative, Queue, Recall, Context and Restore
- 06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | 双语内嵌（# EN / # 中文）审查记录
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Phase 3.8.22 — G Normative Applied Persistence, Idempotency, Crash Recovery and Restore-Fencing Contract（双语内嵌）
- 06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | 上件的中文对等件
- 06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md [NO_FRONTMATTER] mirrors=NONE | 双语内嵌审查记录
- 06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md [NO_FRONTMATTER] mirrors=NONE | 双语内嵌影响审查
- 06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md [NO_FRONTMATTER] mirrors=NONE | 双语内嵌复审

## 07-agent-integration
- 07-agent-integration/adapter-capability-tiers.md [METADATA_WITHOUT_STEWARD] mirrors=NONE | # Agent Adapter Capability Tiers / **Status:** DECIDED tier intent and guarantee boundaries; CANDIDATE conformance details
- 07-agent-integration/adapter-capability-tiers.zh-CN.md [METADATA_WITHOUT_STEWARD] mirrors=NONE | 上件的中文对等件
- 07-agent-integration/agent-integration-architecture-completion.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | > **Provenance:** PR #430 working copy, not the historical source at `b5658b088...`
- 07-agent-integration/agent-integration-guide.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Agent Integration — Architecture Guide / - Document ID: DOC-AGENT-001 | Version: 1.1
- 07-agent-integration/agent-integration-overview.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Agent Integration Architecture Overview / - Document ID: AI-INT-ARCH-OVERVIEW-001 / **Status:** DECIDED baseline and family-level routing; exact C-H operation registry OPEN / DEPENDENCY_NOT_FROZEN
- 07-agent-integration/applied-evidence-contract.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # C/G Applied Evidence Contract / Decision ID: APPLIED-EVIDENCE-01 / Authority: user-authorized operator (delegated by account owner)
- 07-agent-integration/inference-boundary-model.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Inference Boundary Model / **Status:** DECIDED safety/semantic boundaries; CANDIDATE execution details; OPEN provider mapping
- 07-agent-integration/telemetry-model.md [METADATA_WITHOUT_STEWARD] mirrors=en+zh | # Agent Telemetry Model / **Status:** DECIDED semantic boundaries; CANDIDATE field profiles; TO_VALIDATE operational limits

注意：#1217 的 Owner 裁决只点名 01/02/06 三个 root；`07-agent-integration` 只在 Issue 标题里出现。**07 的处理方式需要你裁决**（是否沿用同一默认口径，或另立规则）。

## 现有 GOV-DOC-001 状态

`00-governance/bilingual-documentation-policy.md` 无 frontmatter，正文首行即 `# Bilingual Architecture Documentation Policy / 架构双语文档规范`，随后 `- Policy ID: GOV-DOC-001 / - Version: 1.1 / - Status: **NORMATIVE — REQUIRED FOR ALL ARCHITECTURE WORK** / - Owner: A — Principal Integration / Architecture Governance`。该文件在 `EMBEDDED_BILINGUAL_SOURCES` 注册表里（豁免双语配对）。

## 现有 GOV-DOC-002 状态

`00-governance/architecture-document-management-policy.md` 已有完整 frontmatter：`steward: "A — Principal Integration / Architecture Governance"`、`domain: security-governance`、`role: normative-standard`、`decision_status: Under-Review`、`approver: NOT_RECORDED`、`decision_date: NOT_RECORDED`、`approved_version: null`、`approval_scope.type: Full-document`、`approval_applicability: Not-Applicable-To-Current-Version`、`evidence_verification: Unverified`、`usage_status: Active`、`modification_status: Unchanged`、`canonical_status: Canonical`、`canonical_scope: "Governance: architecture document management"`、`canonical_scope_id: "security-governance/document-management-policy"`、`canonical_conflict_status: None`、`normative_status: Normative`。正文首行 `# Architecture Document Management Policy / 架构文档管理条例`，`- Version: 1.25`，`- Status: **NORMATIVE — PARTIALLY MACHINE-CHECKED**`。该文件也在 `EMBEDDED_BILINGUAL_SOURCES` 注册表里。

## 请按下列标记输出（块内不要用 ``` 围栏；每个块用 ---OLD--- / ---NEW--- 表示精确替换）

### 1. `<<<DECISION>>>` … `<<<END>>>`
裁决记录全文（Markdown，用于工作项 evidence 文档与 Issue 评论）。必须包含：GOV-DOC-001 与 GOV-DOC-002 的文档类型（domain/role）、权威等级（canonical/normative）、interim 期解释权归属与解释边界、四类架构源（System/Domain/Context/Agent Integration）的分类判定规则（每类给可执行规则，不逐个拍脑袋）、07 的处理、已分类但声明 Normative 而无审批证据的文档如何处理、`mirrors=NONE` 与 #479 的边界、以及本记录属 delegated recording 而非自然人 Owner 批准的声明。

### 2. `<<<GOV001>>>` … `<<<END>>>`
`00-governance/bilingual-documentation-policy.md` 的改动：完整 frontmatter 块（含 steward）+ 正文权威声明段的位置与全文。给出 ---OLD---（当前首行 `# Bilingual Architecture Documentation Policy / 架构双语文档规范` 起的若干行原文）与 ---NEW---。

### 3. `<<<GOV002>>>` … `<<<END>>>`
`00-governance/architecture-document-management-policy.md` 的改动：frontmatter 逐字段修正（按裁决 1/2：advisory 与 normative_status、modification_status、evidence 说明）+ 正文权威声明段。---OLD---/---NEW--- 精确到行。

### 4. `<<<CLASS-RULES>>>` … `<<<END>>>`
四类 + 07 的分类判定规则表（class → domain / role / decision_status 取值规则 / canonical_status 规则 / normative_status 规则 / approval_applicability / evidence 说明模板），并明确"已有元数据但声明 Normative 且无审批证据"的文档在本 PR 是保留还是纠正（若纠正，给出统一规则）。

### 5. `<<<BLOCKS>>>` … `<<<END>>>`
逐文件落地块。要求：
- 对 36 个 `METADATA_WITHOUT_STEWARD` 文件：给出要插入的**精确一行**（缩进 2 空格的 `steward:` 行）以及其应插入位置的锚点行原文；若按第 4 项规则还需改其它字段，逐条给 `path | 旧行 | 新行`。
- 对 11 个 `NO_FRONTMATTER` 文件：给出完整 frontmatter 块（`---` … `---`），按类规则填满必填叶子，`canonical_scope_id` 保守为 `null`，并在块后给出应插入文件首行的确切文本。
- 每个文件一个小节，标题写完整仓库相对路径。

### 6. `<<<CENSUS>>>` … `<<<END>>>`
census 同步的裁决与执行口径：确认"用 `python scripts/check_document_management.py --list-missing --json` 的实测输出整体替换 `14-ai-development/reports/steward-adoption-baseline.json`（pin 取落地提交的 HEAD）"是否合规；若不合规，给出正确做法与块。当前实测：`missing=521`，本 PR 落地后 `missing` 会减少（减少数量 = 本次新增 steward 的文件数），因此必须同 PR 刷新。

### 7. `<<<MANIFEST>>>` … `<<<END>>>`
`14-ai-development/work-items/AID-2026-456/manifest.yaml` 全文（严格照仓库既有形状：顶层标量、`scope`（objective/in_scope/out_of_scope/contract）、`evidence`、`documentation`（每项 `path`+`relationship`）、`session_evidence`（含 `role`、块形式 `issue_refs`、`implementing_ai_session: <会话 id>`、`executed_prompt_snapshot_file`、`executed_prompt_sha256`、`executed_prompt_bytes`、`executed_prompt_provenance`、`session_reference_status`、`session_evidence_ref`）、`review`、`implementation`）。`prompt_sha256`/`prompt_bytes` 只允许出现在 manifest 里，不得出现在文档 frontmatter 根级。会话 id 我落地时回填，请写成占位 `<CONV_ID>` 并说明哪些行需要替换。

### 8. `<<<SESSION-EVIDENCE>>>` … `<<<END>>>`
`14-ai-development/work-items/AID-2026-456/session-evidence.md` 全文（frontmatter + `# Session role / use case` + `## Actual AI input` + `## AI-visible output` 三节，内容必须实指本轮投递的盘点清单与门禁数字）。

### 9. `<<<INDEX-ROW>>>` … `<<<END>>>`
`14-ai-development/work-items/INDEX.md` 的新增行（与既有 9 列格式一致）。

### 10. `<<<BODY>>>` … `<<<END>>>`
PR 正文全文，含：`Work Item ID`、`Related issue(s): #1216`、`Related issue(s): #1217`、`AI-assisted work: YES`、`Session evidence reference(s): \`…\``（同行内联反引号）、Issue 映射表两行、`BILINGUAL-MANIFEST: COMPLETE`、按第 7 项决定是否需要的 `BILINGUAL-EXCEPTION: APPROVED` 完整字段块、`POLICY-INHERITANCE-DECLARATION` 块（以 `===END` 结束）、改动清单、门禁实测结果位（留 `<GATE_OUTPUT>` 占位由我填实测）。

请先给 `<<<DECISION>>>`，再给落地块；不要省略任何一个文件。
