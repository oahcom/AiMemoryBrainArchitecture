# TECH-REALITY-001-C — Principal Agent Integration Research

**Task:** TECH-REALITY-001-C  
**Owner:** C — Agent Integration  
**Review level:** R2  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Package status:** RESEARCH IN PROGRESS; NOT FROZEN; INDEPENDENT REVIEW PENDING  
**Overall disposition:** RESEARCH PACKAGE; NOT IMPLEMENTATION READY; CROSS-OWNER ACCEPTANCE INCOMPLETE

---

## 1. Purpose and Scope

This package establishes an evidence-backed integration boundary between Agents, Agent Runtimes, Models, Providers, Tools, and the Memory Brain.

It defines C-owned integration requirements and records the external architecture contracts, research evidence, unresolved decisions, and validation obligations relevant to Agent integration.

This package is a research and normative proposal.

It is NOT:

- A production implementation.
- A replacement for any other Owner's authority.
- A new canonical Memory or lifecycle authority.
- An independently approved cross-Owner wire contract.
- A Provider or Agent framework approval.
- A production security certification.
- An implementation acceptance record.
- A substitute for V3 architecture approval or its implementation gates.

The package MUST remain consistent with:

`13-engineering-decisions/architecture-freeze-v3-contract.md`

The V3 architecture contract is normative for its approved scope. Its approval does not automatically approve C research candidates, prove implementation completion, or pass any validation gate.

---

## 2. Current Status

### 2.1 Research status

**RESEARCH IN PROGRESS; NOT FROZEN; INDEPENDENT REVIEW PENDING.**

The package contains C-owned integration requirements, historical research, cross-Owner contract analysis, and validation plans.

The existence or completeness of these documents does not establish that the proposed requirements have been implemented, tested, accepted by other Owners, or deployed.

### 2.2 Current M12 baseline

The following baseline values were supplied and locally verified by the M12 operator:

| Field | Value |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Base reference | `origin/main` |
| Base commit | `40afc35eb83761aa0f64dac893198bb064542a49` |
| Work branch | `docs/pure-arch-m12-tech-reality-001c` |
| Worktree | `D:\code\wt-old-M12` |
| Initial HEAD | `40afc35eb83761aa0f64dac893198bb064542a49` |
| Initial working tree | CLEAN |
| Initial uncommitted changes | 0 |
| Permitted modification scope | This package's Markdown files only |

**Evidence attribution:** These local Git values were supplied by the M12 operator. They are not claims of an independent local worktree inspection by this document's author.

The initial HEAD equals the declared base commit. No M12 commit had been created at the time these values were supplied.

The baseline above is the M12 work baseline. It MUST NOT be confused with any historical research baseline, Owner branch snapshot, historical PR HEAD, or historical CI commit.

The M12 final HEAD is:

`NOT YET MEASURED — to be filled from local git rev-parse after the final commit.`

The M12 PR number is:

`NOT YET CREATED — to be filled from the actual GitHub PR after creation.`

The final changed-path digest is:

`NOT YET MEASURED — to be computed from the actual committed changed-path list.`

The CI run identifiers are:

`NOT YET AVAILABLE — to be filled from the actual GitHub Actions runs for the final PR HEAD.`

Session Evidence is:

`NOT YET VERIFIED — to be filled from the actual associated Session Evidence record.`

No placeholder in this section may be replaced with an invented value.

### 2.3 Current architecture position

C owns Agent integration semantics, not the complete Memory Brain authority chain.

The approved V3 architecture remains controlling for:

- Domain and type ownership.
- Canonical lifecycle and Forget.
- Derived-memory production.
- Retrieval and activation.
- ContextVersion and Applied decisions.
- BMCP schemas, Wire Contract and ACK.
- Identity, authentication, authorization and trust.
- Durable commit and storage visibility.
- System integration and deployment.

C MUST preserve these boundaries.

---

## 3. V3 Architecture Alignment

### 3.1 Controlling contract

The controlling reference is:

`13-engineering-decisions/architecture-freeze-v3-contract.md`

Relevant V3 decisions include:

| V3 reference | Requirement relevant to C |
|---|---|
| §1.2 — Authority and Dependency Principles | Preserve single authority, Evidence provenance, and approved dependency boundaries |
| §1.3 — Applicable Phases | Keep Phase 1 and Phase 2 capabilities separate |
| §1.4 — Freeze and Acceptance Distinction | Architecture approval is not implementation or test acceptance |
| §2.5 — OD-04 | Phase 1 minimal time semantics and read-only BMCP |
| §3.1 — #2180 | Workspace dependency DAG and Agent integration boundary |
| §3.2 — #2181 | D Authority, anti-forgery Evidence, and Watermark convergence |
| §3.4 — #2183 | Semantic Regions, Provider Wire Adapter, ToolCall/ToolResult pairing, and CacheBreakpoint |
| §3.6 — #2185 | Temporal semantics, revisions, CAS/Lease and commit-time revalidation |
| §3.7 — #2186 | BMCP caller authentication, continuous Taint, and Tool Catalog parity |
| Appendix A BR-02 | Anti-forgery Evidence |
| Appendix A BR-05 | Zero-trust caller authentication |
| Appendix A BR-05b | Verified Read does not establish Content Trust |
| Appendix B NT-03 | Structural CacheBreakpoint metadata |
| Appendix B NT-07 / NT-08 | Single-source Tool Catalog and runtime parity |

### 3.2 Alignment rules

This package MUST:

1. Treat V3 as the controlling approved architecture contract within its scope.
2. Preserve C's integration responsibility without taking over external Owner authority.
3. Keep Agent integration within the approved workspace dependency boundaries.
4. Preserve the distinction between Model output, Evidence, authorization, trust, canonical commit, and Applied.
5. Preserve the Phase 1 read-only BMCP restriction.
6. Preserve the Phase 1 distinction between Event Time, Recorded Time, and Logical Commit Order.
7. Defer full bitemporal query semantics and BMCP write capabilities to Phase 2.
8. Preserve Provider semantic requirements separately from Provider-specific wire representations.
9. Preserve ToolCall/ToolResult pairing and structural CacheBreakpoint metadata where applicable.
10. Respect trusted caller authentication and continuous Taint propagation.
11. Require external Owner acceptance before treating a candidate interface as a jointly accepted contract.
12. Keep implementation, test, verification, and production claims tied to actual evidence.

### 3.3 C authority boundary

C owns:

- Agent integration requirements.
- Inference Request and Attempt semantics.
- Provider handoff evidence requirements.
- Tool integration evidence requirements.
- C-owned execution orchestration and failure semantics.
- Telemetry correlation requirements.

C does not own the external decisions listed in §2.2.

The canonical C requirements are recorded in:

`agent-integration-canonical-contract.md`

Its status remains:

**C-OWNED SEMANTIC REQUIREMENTS PROPOSED; NOT CROSS-OWNER WIRE-FROZEN.**

---

## 4. Deliverables

This package contains exactly 17 Markdown files.

| # | File | Responsibility |
|---:|---|---|
| 1 | `README.md` | Package scope, status, architecture alignment, gates and evidence policy |
| 2 | `existing-integration-baseline.md` | Existing integration baseline, historical source pins and repository evidence |
| 3 | `agent-integration-boundary.md` | Agent, Brain, Provider and Tool responsibility boundaries |
| 4 | `inference-boundary-and-trust-model.md` | Inference stages, trust dimensions, validation and Memory boundary |
| 5 | `provider-integration-research.md` | Provider and Agent framework research, capabilities and adapter assessment |
| 6 | `provider-outcome-and-execution-evidence.md` | Request, Attempt, Provider Outcome and execution evidence semantics |
| 7 | `tool-execution-boundary.md` | Tool identity, authorization boundaries, side effects and retry requirements |
| 8 | `agent-integration-telemetry.md` | Traces, identifiers, metrics, logs, privacy and audit boundaries |
| 9 | `agent-integration-failure-semantics.md` | Failure classification, uncertainty, recovery and race semantics |
| 10 | `agent-integration-cross-owner-contract-matrix.md` | C and external Owner contract responsibilities and acceptance states |
| 11 | `agent-integration-conflict-register.md` | Unresolved architecture and cross-Owner conflicts |
| 12 | `agent-integration-technology-assessment.md` | Architecture options, Provider adapters, framework fit and technology assessment |
| 13 | `agent-integration-validation-plan.md` | Validation scenarios, benchmark plan and acceptance criteria |
| 14 | `agent-integration-decision-record.md` | C-owned decisions, candidates, open decisions and decision provenance |
| 15 | `agent-integration-canonical-contract.md` | C-owned normative Agent integration requirements |
| 16 | `evidence/README.md` | Official sources, repository evidence and evidence limitations |
| 17 | `validation/README.md` | Validation assets, execution status and outstanding evidence |

All 17 files remain within:

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/`

No additional directory or deliverable is required by this package revision.

---

## 5. Gate Status

The following Gate states are retained. Document restructuring MUST NOT upgrade them.

| Gate | Status | Interpretation |
|---|---|---|
| C0 — Baseline | **PARTIAL** | Baseline evidence exists, but exhaustive current PR/Issue and all-source audit is not established |
| C1 — Boundary | **DEFINED AS CANDIDATE** | C boundary is documented; required Owner confirmation is not universally established |
| C2 — Inference | **DEFINED AS CANDIDATE** | Inference boundary exists; cross-Owner reconciliation remains incomplete |
| C3 — Provider Outcome | **EXISTING C CONTRACT FOUND; CURRENT JOINT BINDING OPEN** | Historical C Outcome semantics exist; current joint acceptance is not established |
| C4 — Telemetry / Failure | **RESEARCHED; IMPLEMENTATION AND PRIVACY RETENTION APPROVAL OPEN** | Research exists; implementation and applicable privacy approval remain outstanding |
| C5 — Cross-Owner | **BLOCKED-PARTIAL** | Relevant contracts have been examined, but joint adoption and all required Owner decisions are not proven |
| C6 — Validation | **PLAN READY-NOT RUN** | Validation plan exists; required execution evidence has not been established |
| C7 — GitHub Delivery | **M12 DELIVERY IN PROGRESS** | The M12 work branch is operator-provided; final PR number and CI evidence are not yet available |
| C8 — Independent Review | **INDEPENDENT_REVIEW_PENDING** | Independent review and disposition remain outstanding |

### 5.1 Gate invariants

The following rules are mandatory:

- C0 MUST NOT be upgraded merely because known historical source pins have been documented.
- C1 MUST NOT be upgraded to cross-Owner acceptance merely because the C boundary is written.
- C2 MUST NOT be upgraded because inference terminology has been normalized.
- C3 MUST NOT be upgraded because historical Provider Outcome tests passed.
- C4 MUST NOT be upgraded because telemetry research or semantic-convention references exist.
- C5 MUST NOT be upgraded because a matrix contains a row for every Owner.
- C6 MUST NOT be upgraded because a validation plan or test scenario list exists.
- C7 MUST NOT be upgraded because files have been prepared for local delivery.
- C8 MUST NOT be upgraded without actual independent review evidence.

C0 remains PARTIAL.

C5 remains BLOCKED-PARTIAL.

C6 remains PLAN READY-NOT RUN.

These three states are explicit package invariants for the present M12 document-convergence work.

---

## 6. Non-Claims

This package makes no claim that:

1. Any Provider has been approved for production.
2. Any Agent framework has been approved for production.
3. A production Agent Runtime has been implemented.
4. A production Brain Runtime integration has been completed.
5. A production Provider egress boundary has been deployed.
6. A production cryptographic key registry has been established.
7. Production identity or authorization security has been independently certified.
8. Provider signatures establish real-world truth.
9. Model output is inherently trustworthy.
10. Verified Read establishes Content Trust.
11. Tool registration establishes authorization.
12. Tool success establishes canonical Memory success.
13. Provider acceptance establishes inference completion.
14. Brain candidate submission establishes Canonical Commit.
15. Canonical Commit establishes G Applied.
16. C can independently decide G Applied.
17. A historical schema candidate is a currently accepted cross-Owner Wire Contract.
18. Branch-local CI establishes production service integration.
19. Mock callbacks or injected replay prove deployed authority or durable replay.
20. Test plans establish test execution.
21. Test execution automatically establishes independent verification.
22. A passing local test establishes a GitHub Required Context.
23. A passing Required Context on an earlier commit establishes success on a later commit.
24. A documented Forget workflow proves end-to-end production Forget.
25. Unmeasured thresholds, performance targets or security guarantees have been empirically verified.

No statement in this package may be interpreted as overriding these non-claims.

---

## 7. Historical Evidence and Snapshot Policy

### 7.1 Historical evidence preservation

Historical SHA values, PR references, branch snapshots, Blob identifiers and CI Run IDs are retained for provenance and auditability.

They MUST NOT be presented as current repository state unless independently re-observed at the relevant time and reference.

All historical commit and branch pins have the status:

**HISTORICAL_ONLY**

Historical evidence MUST retain its original value.

It MUST NOT be silently replaced with a newer SHA.

A newer observation is a separate record, not a correction that erases the earlier observation.

### 7.2 Required historical snapshot fields

Each historical snapshot SHOULD record:

| Field | Meaning |
|---|---|
| Snapshot type | HISTORICAL |
| Observed at | Actual observation timestamp, including timezone when available |
| Repository | Repository identity |
| Ref | Branch, tag, PR or other original reference |
| Commit SHA | Original observed commit, when available |
| Blob SHA | Original observed file content identity, when available |
| PR / Issue | Original GitHub object identifier, when applicable |
| CI Run ID | Original execution identifier, when applicable |
| Evidence source | Original URL or recorded command result |
| Currentness | HISTORICAL_ONLY |

When the original source does not provide a timestamp, the record MUST say:

`as-of: NOT RECORDED IN SOURCE`

It MUST NOT invent a date or timestamp.

A partial SHA MUST remain explicitly partial and MUST NOT be represented as a verified full 40-character commit SHA.

### 7.3 Historical research baseline

The original research package records:

- Original research baseline: `b3c666e67982cb3d3374e759cfb6552c7765aacb`
- Main observation dated 2026-11-18: `e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- Research branch: `research/tech-reality-001-c`

These values are **HISTORICAL_ONLY**.

The `e52594f181d2edb77448adcfed64a0fbdffaf3aa` observation retains its source-recorded date of 2026-11-18.

The original research branch is not the M12 work branch.

### 7.4 Historical PR #69 snapshots

The existing research record contains the following historical references:

| Evidence | Historical value | as-of |
|---|---|---|
| PR #69 initial reviewed HEAD | `1a1d6f26a793fc285a1806edf21b696f748a8fed` | NOT RECORDED IN SOURCE |
| PR #69 latest recorded HEAD | `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | NOT RECORDED IN SOURCE |
| PR #69 intermediate commit | `274f5ec...` | NOT RECORDED IN SOURCE |
| PR #69 original merge-base snapshot | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | NOT RECORDED IN SOURCE |
| Recorded main comparison | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-18 |

All rows are **HISTORICAL_ONLY**.

The original record's seven-commits-ahead/two-commits-behind comparison is historical and MUST NOT be interpreted as a current comparison.

### 7.5 Historical H snapshots

The existing research record contains:

| Evidence | Historical value | as-of |
|---|---|---|
| H tested commit | `0d36324457e39bd50ad56ae902d477c4ea765b61` | NOT RECORDED IN SOURCE |
| Branch-integrity incident HEAD | `0277a8b9ee63be850acc0b8b1b08625524aaa33b` | NOT RECORDED IN SOURCE |
| Restored H Owner branch | `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6` | NOT RECORDED IN SOURCE |
| Recorded H Owner branch HEAD | `6608cde89d959257db612d8ff8080f631333f3f3` | NOT RECORDED IN SOURCE |
| H Applied Delivery Evidence schema Blob | `2ce8776...` | NOT RECORDED IN SOURCE |
| H validator Blob | `2f6de24...` | NOT RECORDED IN SOURCE |
| H test Blob | `bb2bb6c...` | NOT RECORDED IN SOURCE |
| H candidate decision Blob | `36dff0b...` | NOT RECORDED IN SOURCE |

The historical record reports 91 Provider Outcome tests and 288 Recovery Cutoff tests, with 22 skipped, for the historical tested commit.

The historical record also reports an H Applied Delivery Evidence 1.0.0 candidate CI run:

- Run ID: `44130722532`
- Recorded result: 11 tests, 0 failures.

All these references and results are **HISTORICAL_ONLY**.

They do not establish current H branch status, production deployment, C/H joint acceptance, or current CI success.

### 7.6 Historical B snapshots

The existing research record contains:

| Evidence | Historical value | as-of |
|---|---|---|
| B PR #55 recorded HEAD | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` | NOT RECORDED IN SOURCE |

This reference is **HISTORICAL_ONLY**.

### 7.7 Historical G snapshots

The existing research record contains:

| Evidence | Historical value | as-of |
|---|---|---|
| G branch HEAD | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | NOT RECORDED IN SOURCE |
| G Applied Persistence contract Blob | `bd297873bc1e593280484a43cb44b56058d9c4ff` | NOT RECORDED IN SOURCE |

These references are **HISTORICAL_ONLY**.

They do not establish current G branch status or current Applied acceptance.

### 7.8 Historical C Owner branch snapshots

The existing research record contains:

| Evidence | Historical value | as-of |
|---|---|---|
| C Owner branch HEAD | `88992da30331121b81cf2773acab11d921daf281` | NOT RECORDED IN SOURCE |

The original record identifies the branch as:

`session-c-agent-integration-2026-11-16`

The historical record reports:

- 136 blobs.
- C Provider Outcome CI run `44129914790`.
- 19 tests, 0 failures.

These are **HISTORICAL_ONLY**.

They do not establish current C Owner branch state or current M12 delivery status.

### 7.9 Historical PR and Issue references

The existing research record references PRs:

- #66
- #67
- #68
- #69
- #71
- #73
- #92
- #94

These are historical research references, not assertions of their current state.

PR #94 was recorded as a Draft PR associated with a C workflow-trigger change. Its historical state does not establish the status of M12 delivery.

Historical repository-wide PR/Issue counts are not a current inventory.

Every future current-state assertion MUST be based on a newly observed GitHub result and MUST identify its observation time and relevant commit or object.

---

## 8. Evidence Classification

Evidence in this package MUST be classified according to what it actually proves.

| Evidence class | What it can establish | What it cannot establish automatically |
|---|---|---|
| Official documentation | Published product or protocol behavior | Compatibility with this repository's architecture |
| Source inspection | Behavior visible in the inspected source revision | Production deployment or runtime operation |
| Repository contract | A recorded architectural or semantic requirement | Implementation completion |
| Owner decision | The scope of an explicitly approved decision | Successful implementation |
| Branch-local test | Results for the tested revision and environment | Cross-Owner integration or production trust |
| CI execution | Results for a specific workflow, commit and run | Success on a different commit |
| Mock or injected test | Behavior under the simulated conditions | Real external authority or durable replay |
| Independent review | Findings within the actual reviewed scope | Unreviewed implementation or production properties |
| Production evidence | Only the properties directly demonstrated by its evidence | Properties outside its verified scope |

### 8.1 Evidence provenance

Every material implementation or verification claim SHOULD identify:

- Repository.
- Commit or immutable source reference.
- File, test, or workflow.
- Actual execution or observation time.
- Actual result.
- Known limitations.

### 8.2 Evidence limitations

C MUST preserve uncertainty when the source does not establish the relevant fact.

A missing record MUST NOT be interpreted as success.

An unavailable external Owner decision MUST NOT be interpreted as approval.

An unexecuted validation MUST remain NOT RUN.

A historical result MUST remain HISTORICAL_ONLY.

---

## 9. Bilingual Manifest

**BILINGUAL-MANIFEST: COMPLETE**

The package uses a single-file bilingual structure:

1. English normative body.
2. `## 完整中文版本`.
3. Chinese normative counterpart.

COMPLETE means semantic equivalence, not merely the presence of a Chinese heading.

The declaration applies only after all 17 documents satisfy the requirements below.

### 9.1 Structural equivalence

Every English normative section, requirement, exception, table, list, and status declaration MUST have an identifiable Chinese counterpart.

### 9.2 Normative equivalence

The following distinctions MUST be preserved:

| English | Chinese |
|---|---|
| MUST | 必须 |
| MUST NOT | 禁止 / 不得 |
| SHOULD | 应当 |
| SHOULD NOT | 不应 |
| MAY | 可以 |
| PROPOSED | 提案 |
| OPEN | 未决 |
| BLOCKED | 阻塞 |
| NOT VERIFIED | 未核验 |
| NOT RUN | 未执行 |
| HISTORICAL_ONLY | 仅历史用途 |
| OWNER ACCEPTED | Owner 已接受 |
| FROZEN | 已冻结 |

The Chinese text MUST NOT be more permissive than the English text.

The English text MUST NOT be more permissive than the Chinese text.

### 9.3 Fact equivalence

The two language sections MUST preserve identical:

- File paths.
- Identifiers.
- SHA values.
- PR and Issue references.
- Dates and timestamps.
- Run IDs.
- Numeric thresholds.
- Version numbers.
- Status values.
- Ownership assignments.
- Phase boundaries.
- Explicit prohibitions.

### 9.4 Semantic review

Each MUST, MUST NOT, SHOULD, Owner boundary, Phase restriction, exception, and Gate condition MUST be independently understandable in both languages.

A translation that omits a prohibition, weakens an obligation, broadens an exception, or upgrades a status MUST be treated as a failure.

### 9.5 Completion rule

The package may retain `BILINGUAL-MANIFEST: COMPLETE` only while all 17 files satisfy structural and semantic equivalence.

Any changed normative statement requires corresponding review of its Chinese counterpart.

A heading check alone cannot establish completion.

---

## 10. M12 Delivery Evidence

### 10.1 Permitted modification scope

The M12 work is restricted to:

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/**/*.md`

The following MUST NOT be modified by M12:

- `crates/**`
- `benchmarks/**`
- `Cargo.toml`
- `Cargo.lock`
- `00-governance/**`
- `14-ai-development/**`
- `scripts/**`
- `.github/**`
- `docs/en/00-governance/**`
- `docs/zh-CN/00-governance/**`
- `docs/en/14-ai-development/**`
- `docs/zh-CN/14-ai-development/**`
- `docs/governance/**`
- Root-level `01-system-architecture/**` through `10-storage-consistency/**`
- `13-engineering-decisions/rt-evidence-ledger*`
- `13-engineering-decisions/architecture-freeze-v3-contract*`
- All other active M01–M19 and M21 workstream paths.

### 10.2 M12 completion evidence

The final delivery record MUST be based on actual observations.

Required values include:

| Field | Required evidence |
|---|---|
| Base SHA | Exact local Git base commit |
| Initial HEAD | Exact initial commit |
| Final HEAD | Exact committed HEAD |
| Branch | Actual branch name |
| Changed paths | Actual committed path list |
| Changed-path digest | Locally calculated SHA-256 |
| Scope check | Actual command and exit code |
| Bilingual check | Actual structural and semantic review result |
| Required Contexts | Actual six-context results |
| CI Run IDs | Actual GitHub Actions identifiers |
| Session Evidence | Actual associated session evidence |
| PR | Actual PR number and HEAD |

Unmeasured values MUST remain explicitly unmeasured.

### 10.3 Required CI contexts

The required contexts supplied from:

`scripts/ci/config/main-required-contexts.json`

are:

1. `BMCP conformance suite (hard gate)`
2. `GOV-DOC-001 structural checks`
3. `Test reachability`
4. `crate-layering`
5. `rt-gates`
6. `rust-workspace-test`

The configuration values are:

- `strict=false`
- `expected_app_id=15368`

The additional required evidence item is:

- `Session Evidence`

These configuration values do not constitute passing CI results.

Each required context MUST be evaluated against the actual final PR HEAD.

### 10.4 AIMBA_REVIEW_EVIDENCE

The final PR Conversation evidence record uses the following 11-field schema:

`AIMBA_REVIEW_EVIDENCE/1`

1. `schema`
2. `target`
3. `base_sha`
4. `head_sha`
5. `changed_paths_sha256`
6. `scope_check`
7. `bilingual_manifest`
8. `required_contexts`
9. `ci_runs`
10. `local_validation`
11. `session_evidence`

The record MUST contain all 11 fields.

The following values MUST come from actual measurements or execution results:

- Base SHA.
- Final HEAD SHA.
- Changed-path digest.
- Scope-check exit code.
- Required Context conclusions.
- CI Run IDs and conclusions.
- Local validation commands and exit codes.
- Associated Session Evidence identifiers and result.

A placeholder, guessed identifier, or result copied from an earlier commit MUST NOT be represented as current evidence.

The evidence record does not grant approval to modify CI configuration or files outside the permitted M12 scope.

---

## 11. Change Control and Maintenance

### 11.1 Research maintenance

Provider capabilities, framework versions, API behavior, licensing, and security advisories may change.

Claims about current external products MUST identify their source and observation time.

Historical observations MUST remain distinguishable from current research.

### 11.2 Architecture maintenance

Any change affecting the V3 architecture contract MUST be handled through its authorized governance process.

C documentation MUST NOT silently amend V3.

Any change affecting an external Owner contract MUST be explicitly reviewed by that Owner.

### 11.3 Status maintenance

A document rewrite, terminology correction, bilingual synchronization, or evidence-index cleanup does not independently upgrade an architecture or implementation Gate.

Gate changes require their own verifiable evidence.

### 11.4 Scope maintenance

The M12 delivery must remain within the package's existing Markdown paths.

No additional directory, implementation file, test file, script, or workflow is authorized by this README.

---

## 12. Final Package Position

TECH-REALITY-001-C remains a C-owned Agent Integration research and normative proposal.

The package:

- Defines C-owned integration responsibilities.
- Preserves external Owner authority.
- Aligns its requirements with the approved V3 architecture contract.
- Preserves historical evidence as historical evidence.
- Distinguishes candidates from accepted contracts.
- Distinguishes plans from executed tests.
- Distinguishes execution evidence from canonical Commit and Applied decisions.
- Retains explicit unresolved cross-Owner obligations.
- Maintains the original 17-file package boundary.

The package is not independently frozen as a cross-Owner implementation contract.

The following Gate states remain unchanged:

- **C0: PARTIAL**
- **C5: BLOCKED-PARTIAL**
- **C6: PLAN READY-NOT RUN**

Document convergence MUST NOT upgrade these states.

Independent review, required Owner decisions, implementation evidence, and actual validation remain separate obligations.

---
