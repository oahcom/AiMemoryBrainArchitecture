# TECH-REALITY-001-C — Principal Agent Integration Research
## 首席 Agent 集成技术现实性研究

**Task:** TECH-REALITY-001-C
**Owner:** C — Agent Integration
**Review:** R2
**Package status:** RESEARCH IN PROGRESS; NOT FROZEN; INDEPENDENT REVIEW PENDING
**Disposition:** RESEARCH PROPOSAL; NOT IMPLEMENTATION READY; CROSS-OWNER ACCEPTANCE INCOMPLETE
**Evidence layer:** REPOSITORY_OBSERVED for this document; individual evidence classifications remain those stated in each referenced document.
**Decision Owner:** C for Agent Integration; external decisions remain with their respective Owners.
**Non-claim:** This README cannot establish implementation, production readiness, cross-Owner approval, or completion of any validation gate.

## 1. Purpose

This package defines the C-owned integration boundary between Agents, Agent Runtimes, Models, Providers, Tools, and Memory Brain.

It records integration requirements, existing evidence, external Owner dependencies, unresolved decisions, and validation plans.

This is a research and normative proposal, not a production implementation, architecture approval, cross-Owner wire freeze, Provider approval, security certification, or implementation acceptance.

Evidence: REPOSITORY_OBSERVED / PROPOSED.
Decision Owner: C.
Cannot prove: deployed behavior, external Owner acceptance, or production correctness.

## 2. Scope and non-goals

In scope:
- Agent execution and orchestration boundaries.
- Inference Request and Attempt correlation.
- Provider handoff and execution evidence boundaries.
- Tool authorization, dispatch, execution, and result observations.
- Failure, retry, ambiguity, and recovery semantics.
- Telemetry correlation and evidence provenance.
- Cross-Owner constraints and unresolved decisions.
- Validation procedures and evidence references.

Non-goals:
- Taking over B, D, E, G, H, I, Storage, or A authority.
- Defining a new canonical Memory lifecycle.
- Approving a Provider, Agent framework, or wire protocol.
- Claiming production implementation, performance, or security verification.
- Replacing the V3 architecture contract.

Evidence: REPOSITORY_OBSERVED / PROPOSED.
Decision Owner: C, subject to the external Owner boundaries below.
Cannot prove: that any non-goal has been independently approved or implemented.

## 3. Contract conformance

Controlling reference:

`13-engineering-decisions/architecture-freeze-v3-contract.md`

The V3 document currently has:
- `decision_status: Draft`
- `approval_applicability: Not-Applicable-To-Current-Version`
- `modification_status: Pending-Reapproval`

The historical approval does NOT constitute approval of the current document version. This research package does not re-approve V3, change its status, or inherit its historical approval as current approval.

Detailed V3 clauses are not reproduced here. Consult the controlling document directly.

Relevant areas:
- Authority and dependency principles.
- Phase 1 / Phase 2 applicability.
- Freeze versus implementation acceptance.
- Workspace dependency boundaries.
- D authority and anti-forgery Evidence.
- Provider Wire Adapter and ToolCall/ToolResult pairing.
- Temporal semantics and commit-time revalidation.
- BMCP caller authentication, Taint, and Tool Catalog parity.

### V3 clause-to-document traceability

V3 remains the controlling source. This index locates C's integration treatment; it does not restate or redefine V3 requirements.

| V3 clause | C-owned document(s) | C responsibility boundary |
|---|---|---|
| §1.2 Authority/dependency | `agent-integration-boundary.md`; `agent-integration-cross-owner-contract-matrix.md`; `agent-integration-decision-record.md` | Define Agent integration ownership and record dependencies; do not assume another Owner's authority. |
| §1.3 Phase applicability | `inference-boundary-and-trust-model.md`; `tool-execution-boundary.md` | Keep inference and tool surfaces phase-bounded; do not expand Brain/BMCP authority. |
| §1.4 Freeze/acceptance | `agent-integration-decision-record.md`; `agent-integration-validation-plan.md` | Separate proposal, freeze, implementation evidence, and acceptance; C does not approve V3. |
| §2.5 Phase 1 time/read-only BMCP | `provider-outcome-and-execution-evidence.md`; `agent-integration-failure-semantics.md`; `tool-execution-boundary.md`; `agent-integration-telemetry.md` | Correlate outcomes and observations while preserving read-only boundaries; do not define canonical time/storage semantics. |
| §3.1 Workspace DAG/ownership/SQLite UoW | `agent-integration-boundary.md`; `agent-integration-cross-owner-contract-matrix.md`; `agent-integration-technology-assessment.md` | State Agent integration dependencies only; crate DAG and SQLite transaction ownership remain with controlling Owners. |
| §3.2 D Authority/anti-forgery Evidence | `provider-outcome-and-execution-evidence.md`; `inference-boundary-and-trust-model.md`; `agent-integration-telemetry.md` | Preserve provenance and carry D-issued references; C neither mints nor validates D-authoritative evidence. |
| §3.4 Context/Prompt-Wire | `inference-boundary-and-trust-model.md`; `provider-integration-research.md`; `agent-integration-canonical-contract.md` | Specify Agent/Provider adapter boundary; Brain semantic regions and Context ownership remain external. |
| §3.6 Temporal/Fact→Claim/CAS-Lease | `provider-outcome-and-execution-evidence.md`; `agent-integration-failure-semantics.md`; `agent-integration-canonical-contract.md` | Correlate outcomes/revalidation; do not redefine temporal fields, revision relations, or storage linearizability. |
| §3.7 BMCP auth/Taint/Tool Catalog | `tool-execution-boundary.md`; `inference-boundary-and-trust-model.md`; `agent-integration-telemetry.md` | Integrate authenticated dispatch and propagate Taint; caller-auth and catalog authority stay with designated Owners. |
| Appendix A BR-02 | `provider-outcome-and-execution-evidence.md`; `agent-integration-telemetry.md`; `evidence/README.md` | Consume/correlate authoritative evidence only; D retains evidence authority. |
| Appendix A BR-05 | `tool-execution-boundary.md`; `agent-integration-boundary.md` | Carry caller identity/transport context; do not create or override caller-auth authority. |
| Appendix A BR-05b | `inference-boundary-and-trust-model.md`; `tool-execution-boundary.md` | Preserve verified-read versus trusted-content distinction; integration does not elevate trust. |
| Appendix B NT-07 | `tool-execution-boundary.md`; `agent-integration-cross-owner-contract-matrix.md` | Integrate with the declared catalog; do not create a competing catalog. |
| Appendix B NT-08 | `tool-execution-boundary.md`; `agent-integration-validation-plan.md`; `validation/README.md` | Reference parity validation/evidence; do not claim gate execution or own catalog policy. |


Evidence: REPOSITORY_OBSERVED; V3 approval applicability remains NOT APPLICABLE TO CURRENT VERSION.
Decision Owner: the V3 architecture approval authority.
Cannot prove: current V3 approval, implementation completion, or acceptance of any C proposal.

## 4. Document map

The package contains sixteen supporting Markdown documents in addition to this README.

| Document | Responsibility | Evidence layer / status | Decision Owner | Cannot prove |
|---|---|---|---|---|
| `existing-integration-baseline.md` | Historical and M12 source baselines | HISTORICAL_ONLY; CURRENT_M12_BASELINE | C; referenced Owners retain decisions | Current branch or production state |
| `agent-integration-boundary.md` | Agent/Brain/Provider/Tool boundaries | REPOSITORY_OBSERVED; PROPOSED | C; external domain Owners | Implementation or external approval |
| `inference-boundary-and-trust-model.md` | Inference stages and trust distinctions | REPOSITORY_OBSERVED; PROPOSED; OPEN | C, B, D, E, H, I, G, Storage | Trusted output or canonical acceptance |
| `provider-integration-research.md` | Provider and framework research | OFFICIAL_DOC_VERIFIED; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | C; H for Provider execution authority | Runtime compatibility, performance, or license approval |
| `provider-outcome-and-execution-evidence.md` | Request/Attempt/Outcome evidence | REPOSITORY_OBSERVED; PROPOSED; OPEN | C, H, B, D, E, G, I, Storage, A | Provider completion or Brain Commit |
| `tool-execution-boundary.md` | Tool identity, authorization, effects | REPOSITORY_OBSERVED; PROPOSED | C, I, B, D, G, Storage | Authorization or exactly-once effects |
| `agent-integration-telemetry.md` | Traces, metrics, logs, privacy | REPOSITORY_OBSERVED; RESEARCHED; NOT YET MEASURED | C, I and relevant evidence Owners | Immutable audit or retention guarantees |
| `agent-integration-failure-semantics.md` | Failure, ambiguity, recovery, races | REPOSITORY_OBSERVED; PROPOSED; OPEN | C, H, I, D, Storage | Safe recovery in deployed systems |
| `agent-integration-cross-owner-contract-matrix.md` | Authority and interface matrix | CONSTRAINT_ONLY; REFERENCE; OPEN | Each Owner identified in its columns | Joint acceptance or implementation |
| `agent-integration-conflict-register.md` | Unresolved cross-Owner conflicts | OPEN; NOT VERIFIED where evidence is missing | Named deciding Owners | Resolution by documentation alone |
| `agent-integration-technology-assessment.md` | Architecture and technology options | OFFICIAL_DOC_VERIFIED; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | C; relevant external Owners | Production selection or benchmark superiority |
| `agent-integration-validation-plan.md` | Validation procedures and gates | NOT YET MEASURED unless exact-head evidence exists | C; relevant gate Owners | Test execution or acceptance |
| `agent-integration-decision-record.md` | Decision provenance and candidates | PROPOSED; DEFERRED; OPEN | Named Decision Owner per entry | Approval from a proposal or historical label |
| `agent-integration-canonical-contract.md` | C-owned normative requirements | PROPOSED; NOT CROSS-OWNER WIRE-FROZEN | C within C authority | External Owner obligations or approval |
| `evidence/README.md` | Evidence indexing and limitations | HISTORICAL_ONLY; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | Source-owning authority; I for audit authority | Truth, approval, or immutable audit |
| `validation/README.md` | Validation assets and result vocabulary | NOT YET MEASURED; NOT VERIFIED; PASS/FAIL when evidenced | Criterion Owner and gate Owner | A passing gate without actual execution |

Evidence: each classification is bounded by its source document.
Decision Owner: the Owner identified in each row.
Cannot prove: that a document's existence or completeness makes its claims true.

## 5. Per-clause Owner map

The following ownership assignments preserve the existing authority boundaries. They do not transfer or enlarge any Owner's authority.

| Clause / decision area | Decision Owner | C responsibility | Cannot prove |
|---|---|---|---|
| Agent orchestration and integration | C | Request, Attempt, handoff, correlation | Brain domain authority |
| Provider execution and inference evidence | H | Record handoff observations | Inference completion from handoff acceptance |
| Domain types, Claims, epistemic semantics | B | Preserve typed references and provenance | Domain truth |
| Identity, authorization, trust, revocation | I | Consume authorized evidence | Authorization from Tool visibility |
| Canonical lifecycle and Forget | D | Respect lifecycle predicates | Forget completion from a C record |
| Derived-memory production | E | Preserve provenance | Canonical status of derived output |
| Applied and publication | G | Supply applicable integration evidence | Applied from delivery or submission |
| Durable commit, persistence, visibility | Storage | Preserve commit evidence boundaries | Durable commit from Provider response |
| System integration and deployment | A | Respect integration constraints | Deployment acceptance from research |

Evidence: REPOSITORY_OBSERVED; ownership references are constraints.
Decision Owner: the named Owner in each row.
Cannot prove: joint adoption, approval, or implementation of another Owner's contract.

## 6. Preserved semantic and safety constraints

The following eighteen constraint groups remain applicable. Detailed clause wording and identifiers remain in their source documents.

1. A single authority must own each canonical decision.
2. C integration observations must not become canonical Memory authority.
3. Phase 1 and Phase 2 capabilities must remain separate.
4. Phase 1 BMCP remains read-only.
5. Model output remains untrusted candidate data.
6. `HANDOFF_ACCEPTED` is not Inference Completed.
7. Output Receipt is not Validation.
8. Validation is not Brain Commit.
9. Brain Commit is not G Applied.
10. `Verified Read` does not establish `Content Trust`.
11. Tool proposal, authorization, dispatch, execution, and result are distinct.
12. Tool success does not establish Brain Commit.
13. Authorization must remain under I authority and applicable execution-boundary checks.
14. Unknown or ambiguous Tool identity must fail closed.
15. Ambiguous side effects must not be blindly retried.
16. Forget and lifecycle predicates remain under D authority.
17. Storage durability and commit visibility remain under Storage authority.
18. Unmeasured thresholds, historical results, and incomplete evidence must not be promoted into current verified claims.

Evidence: REPOSITORY_OBSERVED / PROPOSED / OPEN / NOT YET MEASURED, according to the controlling source.
Decision Owner: C for C-owned integration requirements; the corresponding external Owner for external decisions.
Cannot prove: that these constraints have been implemented or accepted across Owners.

## 7. OPEN decisions and unresolved risks

`OPEN` is an unresolved state, not a default, waiver, or implied approval.

The full conflict inventory remains in:
- `agent-integration-conflict-register.md`
- `agent-integration-cross-owner-contract-matrix.md`
- `agent-integration-decision-record.md`

Preserve all existing OPEN entries, including dependencies concerning:
- Provider execution evidence and terminal-state semantics.
- Output validity and trust.
- Authorization evidence and revocation.
- Forget and late-result admissibility.
- Canonical Commit and durable visibility.
- G Applied evidence and acceptance.
- Retry, idempotency, and recovery.
- Privacy, telemetry retention, and external acceptance.

Do not resolve, downgrade, or remove an OPEN item through README restructuring.

Evidence: OPEN / NOT VERIFIED where evidence is incomplete.
Decision Owner: the exact Owner named by each source entry.
Cannot prove: resolution, agreement, or acceptance.

## 8. What this package cannot prove

This package cannot prove:

1. Any Provider or Agent framework is production-approved.
2. Production Agent Runtime or Brain Runtime integration exists.
3. Production Provider egress is deployed.
4. A production cryptographic key registry exists.
5. Production identity or authorization security is certified.
6. Provider signatures establish real-world truth.
7. Model output is inherently trustworthy.
8. Verified Read establishes Content Trust.
9. Tool registration establishes authorization.
10. Tool success establishes canonical Memory success.
11. Provider acceptance establishes inference completion.
12. Brain candidate submission establishes Canonical Commit.
13. Canonical Commit establishes G Applied.
14. C can independently decide G Applied.
15. A historical schema candidate is a current accepted cross-Owner Wire Contract.
16. Branch-local CI proves production integration.
17. Mock callbacks or injected replay prove deployed authority or durable replay.
18. A test plan proves test execution.
19. Test execution automatically proves independent verification.
20. Local test success proves a Required Context passed.
21. An earlier commit's passing check proves a later commit passed.
22. A documented Forget workflow proves production Forget.
23. Unmeasured thresholds or security guarantees have been empirically verified.
24. A research document constitutes Owner approval.
25. This README establishes the truth or completeness of any referenced evidence.

Evidence: REPOSITORY_OBSERVED / NOT VERIFIED / NOT YET MEASURED, according to the claim.
Decision Owner: the authority responsible for the claimed property.
Cannot prove: anything beyond the explicitly inspected evidence scope.

## 9. Bilingual documentation

`BILINGUAL-MANIFEST: COMPLETE` is the package's recorded manifest status, not a new verification result from this README.

Each of the seventeen package documents retains the single-file bilingual form:
- English normative body.
- `## 完整中文版本`.
- Corresponding Chinese normative body.

The following distinctions must remain semantically equivalent:
- MUST / 必须
- MUST NOT / 禁止、不得
- SHOULD / 应当
- SHOULD NOT / 不应
- MAY / 可以
- PROPOSED / 提案
- OPEN / 未决
- BLOCKED / 阻塞
- NOT VERIFIED / 未核验
- NOT YET MEASURED / 尚未测量
- HISTORICAL_ONLY / 仅历史用途

Clause identifiers, Owner assignments, file paths, SHA values, dates, thresholds, exceptions, failure semantics, and Phase restrictions must remain equivalent.

Evidence: BILINGUAL-MANIFEST: COMPLETE; actual parity must be checked against the corresponding file contents.
Decision Owner: C for this research package; each external Owner retains authority over its clauses.
Cannot prove: semantic parity from heading presence alone.

## 10. Verification snapshot

**HISTORICAL_ONLY — observation date:** 2026-12-07
**Repository:** `oahcom/AiMemoryBrainArchitecture`
**PR:** #2888
**Head branch at that observation:** `docs/pure-arch-m12-tech-reality-001c`
**HISTORICAL_ONLY observed Head:** `7fd33db142655f4de525af6917b3b121cee5a50f`
**Target branch at that observation:** `release/2026-12-07`

The SHA `7fd33db142655f4de525af6917b3b121cee5a50f` is retained as `HISTORICAL_ONLY`; it is not the current or authoritative PR Head.

**HISTORICAL_ONLY Workflow Runs snapshot for that observation:**
- 9 successful Workflow Runs.
- 4 failed Workflow Runs.
- 1 Workflow Run in progress.
- Reported failures included Repository hygiene, Session Evidence Gate, Architecture document management gate, and Existing gates; Rust Phase 1 Workspace Tests was in progress at that observation.

These are historical Workflow Run observations only. They do not establish the status of any later commit, do not imply that all six Required Contexts passed or failed, and must not be inherited by a later Head. The combined commit-status response at that observation contained no status entries; that absence is not evidence that CheckRuns were missing or passing.

**Current Head and CI authority:** `DYNAMIC_GITHUB_LIVE_HEAD_CHECKRUNS`. Resolve the current exact `head.sha`, base branch, and base SHA from live GitHub PR #2888 metadata at the time of review; inspect CheckRuns attached only to that exact `head.sha`. This README intentionally contains no static current-Head SHA or current CI conclusion.

`https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2888/checks`

The independent review evidence is to be recorded in the PR #2888 review-evidence comment after the independent reviews are completed. This README does not claim that such a comment or Owner acceptance already exists.

Evidence: the dated snapshot above is `HISTORICAL_ONLY`; current state is dynamically resolved from live PR metadata and exact-Head CheckRuns.
Decision Owner: repository CI authority for checks; C Owner for C acceptance; designated reviewers for review conclusions.
Cannot prove: complete merge readiness, independent review completion, Owner acceptance, or production readiness.

## 11. Change log

- Research package originates from the historical TECH-REALITY-001-C research baseline: HISTORICAL_ONLY.
- M12 documentation convergence is tracked by PR #2888 and Work Item AID-2027-042.
- Detailed session and authoring evidence: `14-ai-development/work-items/AID-2027-042/session-evidence.md`.
- Structured work-item evidence: `14-ai-development/work-items/AID-2027-042/manifest.yaml`.

Evidence: HISTORICAL_ONLY / REPOSITORY_OBSERVED.
Decision Owner: C for research-package maintenance; external Owners retain their respective decision rights.
Cannot prove: approval or completion from a change-log entry.

---

## 完整中文版本

## 首席 Agent 集成技术现实性研究

**任务：** TECH-REALITY-001-C
**Owner：** C — Agent Integration
**评审级别：** R2
**状态：** RESEARCH IN PROGRESS；NOT FROZEN；INDEPENDENT REVIEW PENDING
**定位：** 研究提案；不是实现就绪或跨 Owner 已接受的合同。
**证据层：** 本文件为 REPOSITORY_OBSERVED；各项具体证据分类仍以对应来源文件为准。
**裁决 Owner：** C 负责 Agent Integration；其他 Owner 保留其原有裁决权。
**不能证明：** 本 README 不能证明实现、生产就绪、跨 Owner 批准或任何验证 Gate 已完成。

## 1. 目的

本研究包定义 Agent、Agent Runtime、Model、Provider、Tool 与 Memory Brain 之间由 C 负责的集成边界。

记录集成要求、已有证据、外部 Owner 依赖、未决决策及验证计划。

本包属于研究和规范提案，不是生产实现、架构批准、跨 Owner Wire 冻结、Provider 批准、安全认证或实现验收。

证据：REPOSITORY_OBSERVED / PROPOSED。
裁决 Owner：C。
不能证明：部署行为、外部 Owner 接受或生产正确性。

## 2. 范围与非目标

范围包括：
- Agent 执行和编排边界。
- Inference Request 与 Attempt 关联。
- Provider Handoff 和执行证据边界。
- Tool 授权、派发、执行和结果观察。
- 失败、重试、不确定性和恢复语义。
- Telemetry 关联及证据来源。
- 跨 Owner 约束与未决决策。
- 验证程序和证据引用。

非目标：
- 接管 B、D、E、G、H、I、Storage 或 A 的权威。
- 定义新的规范 Memory 生命周期。
- 批准 Provider、Agent Framework 或 Wire Protocol。
- 声称生产实现、性能或安全验证已经完成。
- 替代 V3 架构合同。

证据：REPOSITORY_OBSERVED / PROPOSED。
裁决 Owner：C，同时遵守外部 Owner 的既有边界。
不能证明：任何非目标事项已经获得独立批准或实现。

## 3. 合同一致性

控制性参考文件：

`13-engineering-decisions/architecture-freeze-v3-contract.md`

V3 当前状态：
- `decision_status: Draft`
- `approval_applicability: Not-Applicable-To-Current-Version`
- `modification_status: Pending-Reapproval`

历史批准不构成对当前文档版本的批准。本研究包不重新批准 V3，不改变其状态，也不将历史批准继承为当前批准。

V3 详细条款不在此复制，必须直接查阅控制文件。

相关内容包括：
- 权威和依赖原则。
- Phase 1 / Phase 2 适用范围。
- 冻结与实现验收的区别。
- Workspace 依赖边界。
- D 权威和 Evidence 防伪。
- Provider Wire Adapter 与 ToolCall/ToolResult 配对。
- 时间语义和提交时重新验证。
- BMCP 调用方认证、Taint 和 Tool Catalog 一致性。

### V3 条款到文档的可追溯性

V3 仍是控制性来源。本索引定位 C 对集成影响的处理位置，不复述或重新定义 V3 要求。

| V3 条款 | C 负责的文档 | C 的责任边界 |
|---|---|---|
| §1.2 权威/依赖 | `agent-integration-boundary.md`；`agent-integration-cross-owner-contract-matrix.md`；`agent-integration-decision-record.md` | 定义 Agent 集成归属并记录依赖；不代行其他 Owner 权威。 |
| §1.3 Phase 适用性 | `inference-boundary-and-trust-model.md`；`tool-execution-boundary.md` | 保持推理和 Tool 表面的阶段边界；不扩大 Brain/BMCP 权威。 |
| §1.4 冻结/验收 | `agent-integration-decision-record.md`；`agent-integration-validation-plan.md` | 区分提案、冻结、实现证据与验收；C 不批准 V3。 |
| §2.5 Phase 1 时间/只读 BMCP | `provider-outcome-and-execution-evidence.md`；`agent-integration-failure-semantics.md`；`tool-execution-boundary.md`；`agent-integration-telemetry.md` | 关联结果与观察并保持只读边界；不定义规范时间/存储语义。 |
| §3.1 Workspace DAG/归属/SQLite UoW | `agent-integration-boundary.md`；`agent-integration-cross-owner-contract-matrix.md`；`agent-integration-technology-assessment.md` | 仅说明 Agent 集成依赖；Crate DAG 与 SQLite 事务归属仍由控制性 Owner 决定。 |
| §3.2 D Authority/防伪 Evidence | `provider-outcome-and-execution-evidence.md`；`inference-boundary-and-trust-model.md`；`agent-integration-telemetry.md` | 保留来源链并传递 D 签发引用；C 不铸造或验证 D 权威证据。 |
| §3.4 Context/Prompt-Wire | `inference-boundary-and-trust-model.md`；`provider-integration-research.md`；`agent-integration-canonical-contract.md` | 规定 Agent/Provider Adapter 边界；Brain 语义区域和 Context 归属仍属外部 Owner。 |
| §3.6 Temporal/Fact→Claim/CAS-Lease | `provider-outcome-and-execution-evidence.md`；`agent-integration-failure-semantics.md`；`agent-integration-canonical-contract.md` | 关联结果/重新验证；不重定义时间字段、修订关系或存储线性化。 |
| §3.7 BMCP 认证/Taint/Tool Catalog | `tool-execution-boundary.md`；`inference-boundary-and-trust-model.md`；`agent-integration-telemetry.md` | 集成认证 Dispatch 并传播 Taint；调用方认证和 Catalog 权威仍归指定 Owner。 |
| 附录 A BR-02 | `provider-outcome-and-execution-evidence.md`；`agent-integration-telemetry.md`；`evidence/README.md` | 仅消费/关联权威证据；D 保留证据权威。 |
| 附录 A BR-05 | `tool-execution-boundary.md`；`agent-integration-boundary.md` | 传递调用方身份/传输上下文；不创建或覆盖认证权威。 |
| 附录 A BR-05b | `inference-boundary-and-trust-model.md`；`tool-execution-boundary.md` | 保留已验证读取与可信内容的区别；集成本身不提升信任。 |
| 附录 B NT-07 | `tool-execution-boundary.md`；`agent-integration-cross-owner-contract-matrix.md` | 集成声明式 Catalog；不创建竞争性 Catalog。 |
| 附录 B NT-08 | `tool-execution-boundary.md`；`agent-integration-validation-plan.md`；`validation/README.md` | 引用一致性验证/证据；不声称 Gate 已执行或拥有 Catalog 策略。 |


证据：REPOSITORY_OBSERVED；V3 当前版本的批准适用性仍为 NOT APPLICABLE TO CURRENT VERSION。
裁决 Owner：V3 架构批准权威。
不能证明：当前 V3 已获批准、实现已经完成或任何 C 提案已被接受。

## 4. 文件索引

本研究包除 README 外包含十六份支持文件。

| 文件 | 职责 | 证据层 / 状态 | 裁决 Owner | 不能证明 |
|---|---|---|---|---|
| `existing-integration-baseline.md` | 历史及 M12 基线 | HISTORICAL_ONLY; CURRENT_M12_BASELINE | C；相关 Owner 保留裁决权 | 当前分支或生产状态 |
| `agent-integration-boundary.md` | Agent/Brain/Provider/Tool 边界 | REPOSITORY_OBSERVED; PROPOSED | C 及外部领域 Owner | 实现或外部批准 |
| `inference-boundary-and-trust-model.md` | 推理阶段与信任区别 | REPOSITORY_OBSERVED; PROPOSED; OPEN | C、B、D、E、H、I、G、Storage | 可信输出或规范接受 |
| `provider-integration-research.md` | Provider 和 Framework 研究 | OFFICIAL_DOC_VERIFIED; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | C；Provider 执行权威归 H | 运行时兼容性、性能或许可证批准 |
| `provider-outcome-and-execution-evidence.md` | Request/Attempt/Outcome 证据 | REPOSITORY_OBSERVED; PROPOSED; OPEN | C、H、B、D、E、G、I、Storage、A | Provider 完成或 Brain Commit |
| `tool-execution-boundary.md` | Tool 身份、授权和副作用 | REPOSITORY_OBSERVED; PROPOSED | C、I、B、D、G、Storage | 授权或恰好一次副作用 |
| `agent-integration-telemetry.md` | Trace、Metrics、Logs、隐私 | REPOSITORY_OBSERVED; RESEARCHED; NOT YET MEASURED | C、I 及相关证据 Owner | 不可变审计或保留保证 |
| `agent-integration-failure-semantics.md` | 失败、不确定性、恢复和竞争 | REPOSITORY_OBSERVED; PROPOSED; OPEN | C、H、I、D、Storage | 已部署系统中的安全恢复 |
| `agent-integration-cross-owner-contract-matrix.md` | 权威及接口矩阵 | CONSTRAINT_ONLY; REFERENCE; OPEN | 对应列出的每个 Owner | 联合接受或实现 |
| `agent-integration-conflict-register.md` | 未决跨 Owner 冲突 | OPEN; NOT VERIFIED | 每个条目指定的裁决 Owner | 仅靠文档解决冲突 |
| `agent-integration-technology-assessment.md` | 架构及技术方案 | OFFICIAL_DOC_VERIFIED; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | C 及相关外部 Owner | 生产选型或基准优势 |
| `agent-integration-validation-plan.md` | 验证程序与 Gate | NOT YET MEASURED，除非存在精确 Head 证据 | C 及相关 Gate Owner | 测试执行或验收 |
| `agent-integration-decision-record.md` | 决策来源与候选 | PROPOSED; DEFERRED; OPEN | 每个条目指定的 Decision Owner | 从提案或历史标签推断批准 |
| `agent-integration-canonical-contract.md` | C 自有规范要求 | PROPOSED; NOT CROSS-OWNER WIRE-FROZEN | C 在其自身权责范围内 | 外部 Owner 义务或批准 |
| `evidence/README.md` | 证据索引及限制 | HISTORICAL_ONLY; REPOSITORY_OBSERVED; NOT_VERIFIED; NOT YET MEASURED | 来源权威；审计权威归 I | 真实性、批准或不可变审计 |
| `validation/README.md` | 验证资产及结果术语 | NOT YET MEASURED; NOT VERIFIED; PASS/FAIL 仅在有证据时 | Criterion Owner 和 Gate Owner | 没有实际执行的 Gate 通过 |

证据：各项分类受对应来源文件约束。
裁决 Owner：各行明确指定的 Owner。
不能证明：文件存在或完整就意味着文件中的声明为真。

## 5. 逐条款 Owner 映射

以下归属保持原有权责边界，不转移或扩大任何 Owner 的裁决权。

| 条款 / 决策领域 | 裁决 Owner | C 的责任 | 不能证明 |
|---|---|---|---|
| Agent 编排与集成 | C | Request、Attempt、Handoff、关联 | Brain 领域权威 |
| Provider 执行和推理证据 | H | 记录 Handoff 观察 | 从 Handoff Accepted 推断推理完成 |
| Domain 类型、Claim 和认知语义 | B | 保留类型引用和来源 | 领域真实性 |
| 身份、授权、信任、撤销 | I | 使用已授权证据 | 从 Tool 可见性推断授权 |
| 规范生命周期和 Forget | D | 遵守生命周期谓词 | 从 C 记录推断 Forget 完成 |
| Derived Memory 生产 | E | 保留来源 | Derived Output 的规范地位 |
| Applied 和发布 | G | 提供适用集成证据 | 从交付或提交推断 Applied |
| 持久提交、持久化和可见性 | Storage | 保留提交证据边界 | 从 Provider 响应推断持久提交 |
| 系统集成和部署 | A | 遵守集成约束 | 从研究推断部署验收 |

证据：REPOSITORY_OBSERVED；Owner 引用仅构成约束。
裁决 Owner：表中指定的 Owner。
不能证明：其他 Owner 的合同已联合采纳、批准或实现。

## 6. 必须保留的语义与安全约束

以下十八组约束继续适用，详细条款和标识符保留在各自来源文件。

1. 每个规范决策必须只有一个权威 Owner。
2. C 集成观察不得成为规范 Memory 权威。
3. Phase 1 与 Phase 2 能力必须分离。
4. Phase 1 BMCP 保持只读。
5. Model Output 始终是未经信任的候选数据。
6. `HANDOFF_ACCEPTED` 不等于 Inference Completed。
7. Output Receipt 不等于 Validation。
8. Validation 不等于 Brain Commit。
9. Brain Commit 不等于 G Applied。
10. `Verified Read` 不建立 `Content Trust`。
11. Tool Proposal、Authorization、Dispatch、Execution 和 Result 必须区分。
12. Tool Success 不等于 Brain Commit。
13. 授权必须保持在 I 权威及适用的执行边界检查之下。
14. 未知或模糊的 Tool 身份必须 fail closed。
15. 存在不确定副作用时不得盲目重试。
16. Forget 和生命周期谓词保持在 D 权威之下。
17. Storage 持久性和提交可见性保持在 Storage 权威之下。
18. 未测量阈值、历史结果和不完整证据不得升级为当前已验证声明。

证据：REPOSITORY_OBSERVED / PROPOSED / OPEN / NOT YET MEASURED，以控制性来源为准。
裁决 Owner：C 负责 C 自有集成要求；外部决策由相应 Owner 裁决。
不能证明：这些约束已经实现或得到跨 Owner 接受。

## 7. OPEN 决策和未决风险

`OPEN` 是未解决状态，不是默认值、豁免或默示批准。

完整冲突清单保留在：
- `agent-integration-conflict-register.md`
- `agent-integration-cross-owner-contract-matrix.md`
- `agent-integration-decision-record.md`

保留全部既有 OPEN 条目，包括：
- Provider 执行证据和终止状态语义。
- Output 有效性和信任。
- 授权证据和撤销。
- Forget 和迟到结果的可接受性。
- Canonical Commit 和持久可见性。
- G Applied 证据和接受条件。
- Retry、Idempotency 和恢复。
- 隐私、Telemetry 保留和外部接受。

不得通过 README 重组解决、降级或删除任何 OPEN 项。

证据：OPEN；证据不足时为 NOT VERIFIED。
裁决 Owner：各来源条目指定的确切 Owner。
不能证明：问题已经解决、达成一致或获得批准。

## 8. 本研究包不能证明什么

本研究包不能证明：

1. 任何 Provider 或 Agent Framework 已获生产批准。
2. 生产 Agent Runtime 或 Brain Runtime 集成已存在。
3. 生产 Provider Egress 已部署。
4. 生产密码密钥注册表已建立。
5. 生产身份或授权安全已经过认证。
6. Provider 签名证明现实世界真实性。
7. Model Output 天然可信。
8. Verified Read 建立 Content Trust。
9. Tool 注册建立授权。
10. Tool 成功建立规范 Memory 成功。
11. Provider 接受证明推理完成。
12. Brain Candidate 提交证明 Canonical Commit。
13. Canonical Commit 证明 G Applied。
14. C 可以独立决定 G Applied。
15. 历史 Schema 候选是当前已接受的跨 Owner Wire Contract。
16. 分支级 CI 证明生产集成。
17. Mock Callback 或注入式 Replay 证明已部署权威或持久化 Replay。
18. 测试计划证明测试执行。
19. 测试执行自动证明独立验证。
20. 本地测试通过证明 Required Context 通过。
21. 较早 Commit 的检查通过证明较新 Commit 通过。
22. 已记录的 Forget 工作流证明生产 Forget。
23. 未测量阈值或安全保证已经过实证验证。
24. 研究文档本身构成 Owner 批准。
25. 本 README 建立任何引用证据的真实性或完整性。

证据：REPOSITORY_OBSERVED / NOT VERIFIED / NOT YET MEASURED，以声明为准。
裁决 Owner：所声明属性对应的权威。
不能证明：超出明确检查证据范围的任何事实。

## 9. 双语文档

`BILINGUAL-MANIFEST: COMPLETE` 是研究包已记录的 Manifest 状态，不是本 README 新产生的验证结果。

17 份研究包文件继续使用单文件双语结构：
- 英文规范正文。
- `## 完整中文版本`。
- 对应的中文规范正文。

以下区别必须保持语义等价：
- MUST / 必须
- MUST NOT / 禁止、不得
- SHOULD / 应当
- SHOULD NOT / 不应
- MAY / 可以
- PROPOSED / 提案
- OPEN / 未决
- BLOCKED / 阻塞
- NOT VERIFIED / 未核验
- NOT YET MEASURED / 尚未测量
- HISTORICAL_ONLY / 仅历史用途

条款标识符、Owner 归属、文件路径、SHA、日期、阈值、例外、失败语义和 Phase 限制必须保持一致。

证据：BILINGUAL-MANIFEST: COMPLETE；实际一致性仍须依据对应文件内容检查。
裁决 Owner：C 负责本研究包；各外部 Owner 保留其条款裁决权。
不能证明：仅凭标题存在就能证明语义一致。

## 10. 验证快照

**HISTORICAL_ONLY — 观察日期：** 2026-12-07
**Repository：** `oahcom/AiMemoryBrainArchitecture`
**PR：** #2888
**该次观察时的 Head branch：** `docs/pure-arch-m12-tech-reality-001c`
**HISTORICAL_ONLY 观察到的 Head：** `7fd33db142655f4de525af6917b3b121cee5a50f`
**该次观察时的目标分支：** `release/2026-12-07`

SHA `7fd33db142655f4de525af6917b3b121cee5a50f` 仅作为 `HISTORICAL_ONLY` 保留；它不是当前或权威 PR Head。

**该次观察对应的 HISTORICAL_ONLY Workflow Runs 快照：**
- 9 项 Workflow Run 成功。
- 4 项 Workflow Run 失败。
- 1 项 Workflow Run 进行中。
- 当时报告的失败包括 Repository hygiene、Session Evidence Gate、Architecture document management gate 和 Existing gates；Rust Phase 1 Workspace Tests 当时仍在进行。

这些只是历史 Workflow Run 观察，不证明任何后续提交的状态，不代表六项 Required Context 全部通过或全部失败，也不得由后续 Head 继承。该次观察中的 combined commit-status 响应没有 Status 条目；缺少该类条目不能证明 CheckRuns 缺失或通过。

**当前 Head 与 CI 权威：** `DYNAMIC_GITHUB_LIVE_HEAD_CHECKRUNS`。在审查时从 GitHub PR #2888 实时元数据解析当前精确 `head.sha`、目标分支和 base SHA；只检查附着于该精确 `head.sha` 的 CheckRuns。本 README 不静态记录当前 Head SHA 或当前 CI 结论。

`https://github.com/oahcom/AiMemoryBrainArchitecture/pull/2888/checks`

独立审查完成后，应将审查证据记录到 PR #2888 的 review-evidence 评论。本 README 不声称该评论或 Owner 接受已经存在。

证据：上述带日期快照为 `HISTORICAL_ONLY`；当前状态必须从实时 PR 元数据和精确 Head 的 CheckRuns 动态解析。
裁决 Owner：仓库 CI 权威负责检查；C Owner 负责 C 验收；指定审查者负责审查结论。
不能证明：完整合并就绪、独立审查完成、Owner 接受或生产就绪。

## 11. 变更日志

- 研究包源自历史 TECH-REALITY-001-C 研究基线：HISTORICAL_ONLY。
- M12 文档收敛由 PR #2888 和 Work Item AID-2027-042 追踪。
- 完整会话及作者证据：`14-ai-development/work-items/AID-2027-042/session-evidence.md`。
- 结构化 Work Item 证据：`14-ai-development/work-items/AID-2027-042/manifest.yaml`。

证据：HISTORICAL_ONLY / REPOSITORY_OBSERVED。
裁决 Owner：C 负责研究包维护；外部 Owner 保留各自决策权。
不能证明：变更日志条目本身构成批准或完成。
