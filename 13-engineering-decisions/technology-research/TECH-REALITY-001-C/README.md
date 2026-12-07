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

The 2026-12-06 AID-2027-042 work-item instruction designates the V3 architecture document as the controlling reference for this task. This designation does not re-approve the current repository file version: approved-version applicability is `Not-Applicable-To-Current-Version`, and `modification_status` is `Pending-Reapproval`. It does not approve C research candidates, prove implementation completion, or pass any validation gate.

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
| Permitted modification scope | Business scope: the 17 Markdown files in this package; narrow procedural exception: the three AID-2027-042 evidence files and the single AID-2027-042 INDEX.md row for this PR only |

**Evidence attribution:** These local Git values were supplied by the M12 operator. They are not claims of an independent local worktree inspection by this document's author.

The initial HEAD equals the declared base commit. No M12 commit had been created at the time these values were supplied.

The baseline above is the M12 work baseline. It MUST NOT be confused with any historical research baseline, Owner branch snapshot, historical PR HEAD, or historical CI commit.

The M12 exact-Head snapshot in this section is `HISTORICAL_ONLY`, as-of 2026-12-06. It records the Head at which the values below were measured; it is not a claim about the current pull-request Head. The current Head and its CheckRuns are resolved dynamically from live GitHub PR metadata and the CheckRuns attached to that exact Head. The review-evidence comment is recorded only after the independent reviews are complete; no such comment is currently asserted. This file does not chase a moving Head.

The Head measured for this snapshot is:

`719c6100e9e22edebab50e4254083d02a65a0937`

The M12 PR number is:

`#2888`

The final changed-path digest is:

`86c67ff210b358e3700f86f94ab1f768b8e483bdf0d78f7bef502759a956a3b8` over the 21 sorted changed paths, each newline-terminated, SHA-256.

The CI run identifiers are, read from that Head:

- `BMCP conformance suite (hard gate)` SUCCESS — `actions/runs/47639488639`
- `GOV-DOC-001 structural checks` SUCCESS — `actions/runs/47639518073`
- `Test reachability` SUCCESS — `actions/runs/47639518102`
- `crate-layering` SUCCESS — `actions/runs/47639488545`
- `rt-gates` SUCCESS — `actions/runs/47639488545`
- `rust-workspace-test` SUCCESS — `actions/runs/47639488531`
- `Session Evidence` SUCCESS — `actions/runs/47639518118`

Session Evidence is:

`SUCCESS` on `719c6100e9e22edebab50e4254083d02a65a0937`. This verdict proves the declared evidence files exist in the Head tree and their bytes are unchanged; it does not prove their content is true.

Two checks are red on this exact HEAD and are recorded rather than reclassified:

- `GOV-DOC-002 metadata checks` — the gate's `Enforce work-item uniqueness against the current target base` step fails on a pre-existing claim ref for `AID-2027-020` and `AID-2027-063` (both missing `records/` and `attestations/`), so the metadata step after it never ran. Neither claim ref nor either work item belongs to this change.
- `Repository hygiene (hard gate)` — `AID-2026-1013/manifest.yaml: REVIEW_NODE_NOT_MAPPING`. The finding is present at the base commit too (`review_contract_base_findings=1`), and the review-contract baseline holds zero entries, so the gate counts it as a new finding and fails. The finding is not in this change's paths.

Every value above is a point-in-time observation of the Head named above, not of a later Head. If the Head moves, these values are stale for that later Head and MUST be re-measured there; the authoritative per-Head conclusions live in the pull request's review-evidence comment. No value here is a prediction.

No placeholder in this section may be replaced with an invented value.

### 2.3 Current architecture position

C owns Agent integration semantics, not the complete Memory Brain authority chain.

The 2026-12-06 AID-2027-042 work-item instruction designates the V3 architecture document as the controlling reference for this task (not as an approval of the current repository file version):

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

1. Use V3 as the controlling reference designated by the 2026-12-06 AID-2027-042 work-item instruction, while treating the current repository file version as not re-approved (`applicability: Not-Applicable-To-Current-Version`; `modification_status: Pending-Reapproval`).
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
| C7 — GitHub Delivery | **M12 DELIVERY IN PROGRESS** | PR #2888 has been created. The six required CI contexts and Session Evidence were measured as SUCCESS on exact Head `8fbc060ae910fb6155a1e2a9a6b4b47ebcf4ce02` (HISTORICAL_ONLY observation, as-of 2026-12-07; not evidence for any later Head). Independent review and Owner acceptance remain incomplete. Complete gate status is determined from live GitHub CheckRuns attached to the current PR Head. |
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

- Original research baseline: `b3c666e67982cb3d3374e759cfb6552c7765aacb`, as-of 2026-11-17 (commit timestamp of that object, read with `git show -s --format=%cI`; the record is a point-in-time observation, not a current branch tip)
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

The M12 permitted modification scope consists of two distinct categories:

**Business scope — 17 Markdown files:**

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/**/*.md`

**Narrow procedural exception — this PR only:**

The following procedural-evidence and registry paths are additionally permitted:

- `14-ai-development/work-items/AID-2027-042/manifest.yaml`
- `14-ai-development/work-items/AID-2027-042/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-042/session-evidence.md`
- The single AID-2027-042 registration row in `14-ai-development/work-items/INDEX.md`

This exception authorizes procedural-evidence and registry maintenance only. It does not expand the business scope, authorize any other Work Item, or permit modification of any other path under `14-ai-development/**`.

The following MUST NOT be modified by M12:

- `crates/**`
- `benchmarks/**`
- `Cargo.toml`
- `Cargo.lock`
- `00-governance/**`
- All other paths under `14-ai-development/**`, except the four explicitly enumerated procedural paths above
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
- Aligns its requirements with V3 as the controlling architecture reference; historical approval does not establish that the complete current V3 documents have been re-approved.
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

## 完整中文版本

# TECH-REALITY-001-C — Principal Agent 集成研究

**任务：** TECH-REALITY-001-C  
**Owner：** C — Agent Integration  
**评审级别：** R2  
**仓库：** `oahcom/AiMemoryBrainArchitecture`  
**研究包状态：** RESEARCH IN PROGRESS；NOT FROZEN；INDEPENDENT REVIEW PENDING  
**总体结论：** 研究包；尚未达到实现就绪状态；跨 Owner 接受尚未完成。

---

## 1. 目的与范围

本研究包建立 Agent、Agent Runtime、Model、Provider、Tool 与 Memory Brain 之间有证据支持的集成边界。

本包定义 C 自有集成要求，并记录与 Agent 集成有关的外部架构合同、研究证据、未决决策和验证义务。

本包属于研究及规范提案。

本包不是：

- 生产实现。
- 对任何其他 Owner 权威的替代。
- 新的规范 Memory 或生命周期权威。
- 独立批准的跨 Owner Wire Contract。
- Provider 或 Agent Framework 批准。
- 生产安全认证。
- 实现验收记录。
- V3 架构批准或其实现门禁的替代品。

本研究包 MUST 与以下文件保持一致：

`13-engineering-decisions/architecture-freeze-v3-contract.md`

2026-12-06 AID-2027-042 工作项指令指定 V3 架构文档作为本任务的控制性参考；此指定不构成对当前仓库文件版本的重新批准。当前版本的 applicability 为 `Not-Applicable-To-Current-Version`，`modification_status` 为 `Pending-Reapproval`。这不自动批准 C 研究候选，不证明实现完成，也不会通过任何验证门禁。

---

## 2. 当前状态

### 2.1 研究状态

**RESEARCH IN PROGRESS；NOT FROZEN；INDEPENDENT REVIEW PENDING。**

本包包含 C 自有集成要求、历史研究、跨 Owner 合同分析和验证计划。

这些文档的存在或完整性不代表相关要求已经实现、测试、获得其他 Owner 接受或部署。

### 2.2 当前 M12 基线

以下基线值由 M12 操作方提供，并已由其在本地核验：

| 字段 | 值 |
|---|---|
| 仓库 | `oahcom/AiMemoryBrainArchitecture` |
| 基线引用 | `origin/main` |
| 基线 Commit | `40afc35eb83761aa0f64dac893198bb064542a49` |
| 工作分支 | `docs/pure-arch-m12-tech-reality-001c` |
| 工作树 | `D:\code\wt-old-M12` |
| 初始 HEAD | `40afc35eb83761aa0f64dac893198bb064542a49` |
| 初始工作树 | CLEAN |
| 初始未提交变更 | 0 |
| 允许修改范围 | 业务范围：本研究包的 17 份 Markdown 文件；程序性例外：仅限本 PR 的 AID-2027-042 三件证据文件及 INDEX.md 单行 |

**证据归属：** 这些本地 Git 值由 M12 操作方提供。本文件作者不声称已经独立检查该本地工作树。

上述初始 HEAD 等于声明的基线 Commit。在提供这些值时，尚未创建任何 M12 Commit。

上述基线是 M12 工作基线，不得与历史研究基线、Owner 分支快照、历史 PR HEAD 或历史 CI Commit 混淆。

本节是 `HISTORICAL_ONLY` 的精确 Head 快照，as-of 2026-12-06。它记录下方各值被测量时的那个 Head，不主张它就是当前 Pull Request 的 Head。当前 Head 及其 CheckRuns 从 GitHub 实时 PR 元数据和该精确 Head 对应的 CheckRuns 动态读取。review-evidence 评论仅在独立审查完成后记录；目前不声称该评论已经存在。本文件不追一个会移动的 Head。

本快照所测量的 Head 为：

`719c6100e9e22edebab50e4254083d02a65a0937`

M12 PR 编号：

`#2888`

最终 changed-path digest：

`86c67ff210b358e3700f86f94ab1f768b8e483bdf0d78f7bef502759a956a3b8`，覆盖 21 条已排序变更路径，每条以换行结尾，算法为 SHA-256。

CI Run 标识（读取自该 HEAD）：

- `BMCP conformance suite (hard gate)` SUCCESS — `actions/runs/47639488639`
- `GOV-DOC-001 structural checks` SUCCESS — `actions/runs/47639518073`
- `Test reachability` SUCCESS — `actions/runs/47639518102`
- `crate-layering` SUCCESS — `actions/runs/47639488545`
- `rt-gates` SUCCESS — `actions/runs/47639488545`
- `rust-workspace-test` SUCCESS — `actions/runs/47639488531`
- `Session Evidence` SUCCESS — `actions/runs/47639518118`

Session Evidence：

`719c6100e9e22edebab50e4254083d02a65a0937` 上为 `SUCCESS`。该结论只证明所声明的证据文件存在于 Head 树中且字节未变，不证明其内容为真。

该精确 HEAD 上另有两项红灯，如实记录、不作重新归类：

- `GOV-DOC-002 metadata checks` — 该门禁的 `Enforce work-item uniqueness against the current target base` 步骤因 `AID-2027-020` 和 `AID-2027-063`（两者均缺少 `records/` 与 `attestations/`） 既有 claim ref 缺少 `records/` 与 `attestations/` 而失败，其后的 metadata 步骤从未执行。该 claim ref 与工作项均不属于本次变更。
- `Repository hygiene (hard gate)` — `AID-2026-1013/manifest.yaml: REVIEW_NODE_NOT_MAPPING`。该发现在 base 提交上同样存在（`review_contract_base_findings=1`），而 review-contract baseline 条目为零，门禁因此将其计为新增发现并失败。该发现不在本次变更路径内。

以上所有值都是对上方所命名 Head 的时点观察，不是对更晚 Head 的观察。若 Head 变化，这些值对更晚 Head 即失效，必须在那个 Head 上重新实测；每个 Head 的权威结论以 Pull Request 的 review-evidence 评论为准。此处没有任何预测值。

本节任何占位符 MUST NOT 被替换为编造的值。

### 2.3 当前架构定位

C 负责 Agent 集成语义，而不是完整 Memory Brain 权威链。

按 2026-12-06 AID-2027-042 工作项指令，V3 架构文档是本任务的控制性参考；这不表示当前仓库文件版本已获重新批准。该版本的 applicability 为 `Not-Applicable-To-Current-Version`，`modification_status` 为 `Pending-Reapproval`：

- 领域与类型所有权。
- 规范生命周期与 Forget。
- 派生记忆生产。
- 检索与激活。
- ContextVersion 和 Applied 决策。
- BMCP Schema、Wire Contract 和 ACK。
- 身份、认证、授权与信任。
- 持久化 Commit 和存储可见性。
- 系统集成和部署。

C MUST 保持这些边界。

---

## 3. V3 架构对齐

### 3.1 控制性合同

控制性参考文件：

`13-engineering-decisions/architecture-freeze-v3-contract.md`

与 C 直接相关的 V3 决策包括：

| V3 依据 | 对 C 的相关要求 |
|---|---|
| §1.2 — 权威与依赖原则 | 保留单一权威、Evidence 来源和批准的依赖边界 |
| §1.3 — 适用阶段 | 保持 Phase 1 与 Phase 2 能力分离 |
| §1.4 — 冻结与验收区别 | 架构批准不等于实现或测试验收 |
| §2.5 — OD-04 | Phase 1 最小时间语义和只读 BMCP |
| §3.1 — #2180 | Workspace 依赖 DAG 和 Agent 集成边界 |
| §3.2 — #2181 | D Authority、防伪 Evidence 和 Watermark 收敛 |
| §3.4 — #2183 | Semantic Regions、Provider Wire Adapter、ToolCall/ToolResult 配对及 CacheBreakpoint |
| §3.6 — #2185 | 时间语义、Revision、CAS/Lease 和提交时重新验证 |
| §3.7 — #2186 | BMCP 调用方认证、连续 Taint 和 Tool Catalog 一致性 |
| 附录 A BR-02 | 防伪 Evidence |
| 附录 A BR-05 | 零信任调用方认证 |
| 附录 A BR-05b | Verified Read 不建立 Content Trust |
| 附录 B NT-03 | 结构化 CacheBreakpoint 元数据 |
| 附录 B NT-07 / NT-08 | 单一事实来源 Tool Catalog 和 Runtime 一致性 |

### 3.2 对齐规则

本研究包 MUST：

1. 将 2026-12-06 AID-2027-042 工作项指令指定的 V3 作为控制性参考，同时将当前仓库文件版本视为尚未重新获得批准（`applicability: Not-Applicable-To-Current-Version`；`modification_status: Pending-Reapproval`）。
2. 保留 C 的集成职责，不接管外部 Owner 权威。
3. 使 Agent 集成保持在批准的 Workspace 依赖边界内。
4. 保留 Model Output、Evidence、授权、信任、规范 Commit 和 Applied 之间的区别。
5. 保留 Phase 1 BMCP 只读限制。
6. 保留 Phase 1 中 Event Time、Recorded Time 和 Logical Commit Order 的区别。
7. 将完整双时态查询语义和 BMCP 写能力推迟至 Phase 2。
8. 将 Provider 语义要求与 Provider 特定 Wire 表示分开。
9. 在适用时保留 ToolCall/ToolResult 配对和结构化 CacheBreakpoint 元数据。
10. 遵守可信调用方认证及连续 Taint 传播。
11. 在候选接口被视为联合接受合同之前，要求外部 Owner 接受。
12. 将实现、测试、验证和生产声明绑定到真实证据。

### 3.3 C 权威边界

C 负责：

- Agent 集成要求。
- Inference Request 和 Attempt 语义。
- Provider Handoff 证据要求。
- Tool 集成证据要求。
- C 自有执行编排和失败语义。
- 遥测关联要求。

C 不拥有 §2.2 所列外部决策。

C 规范要求记录在：

`agent-integration-canonical-contract.md`

其状态保持：

**C 自有语义要求提案；尚未冻结为跨 Owner Wire Contract。**

---

## 4. 交付物

本研究包恰好包含 17 份 Markdown 文件。

| # | 文件 | 职责 |
|---:|---|---|
| 1 | `README.md` | 研究包范围、状态、架构对齐、Gate 和证据策略 |
| 2 | `existing-integration-baseline.md` | 现有集成基线、历史来源 Pin 和仓库证据 |
| 3 | `agent-integration-boundary.md` | Agent、Brain、Provider 和 Tool 职责边界 |
| 4 | `inference-boundary-and-trust-model.md` | 推理阶段、信任维度、验证和 Memory 边界 |
| 5 | `provider-integration-research.md` | Provider 和 Agent Framework 研究、能力及 Adapter 评估 |
| 6 | `provider-outcome-and-execution-evidence.md` | Request、Attempt、Provider Outcome 和执行证据语义 |
| 7 | `tool-execution-boundary.md` | Tool 身份、授权边界、副作用和重试要求 |
| 8 | `agent-integration-telemetry.md` | Trace、标识符、Metrics、Logs、隐私和审计边界 |
| 9 | `agent-integration-failure-semantics.md` | 失败分类、不确定性、恢复和竞争语义 |
| 10 | `agent-integration-cross-owner-contract-matrix.md` | C 与外部 Owner 合同职责及接受状态 |
| 11 | `agent-integration-conflict-register.md` | 未解决的架构及跨 Owner 冲突 |
| 12 | `agent-integration-technology-assessment.md` | 架构选项、Provider Adapter、Framework 适配性和技术评估 |
| 13 | `agent-integration-validation-plan.md` | 验证场景、基准计划和验收条件 |
| 14 | `agent-integration-decision-record.md` | C 自有决策、候选、未决决策和决策来源 |
| 15 | `agent-integration-canonical-contract.md` | C 自有规范 Agent 集成要求 |
| 16 | `evidence/README.md` | 官方来源、仓库证据和证据限制 |
| 17 | `validation/README.md` | 验证资产、执行状态和待补证据 |

全部 17 份文件均位于：

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/`

本次研究包修订不要求任何额外目录或交付物。

---

## 5. Gate 状态

以下 Gate 状态予以保留。文档重组 MUST NOT 将其升级。

| Gate | 状态 | 解释 |
|---|---|---|
| C0 — Baseline | **PARTIAL** | 已有基线证据，但尚未证明完成全部当前 PR/Issue 和来源审计 |
| C1 — Boundary | **DEFINED AS CANDIDATE** | C 边界已记录，但未普遍证明已获得所需 Owner 确认 |
| C2 — Inference | **DEFINED AS CANDIDATE** | 已有推理边界；跨 Owner 对账仍未完成 |
| C3 — Provider Outcome | **EXISTING C CONTRACT FOUND; CURRENT JOINT BINDING OPEN** | 存在历史 C Outcome 语义，但尚未证明当前联合接受 |
| C4 — Telemetry / Failure | **RESEARCHED; IMPLEMENTATION AND PRIVACY RETENTION APPROVAL OPEN** | 已完成研究；实现和适用隐私批准仍未完成 |
| C5 — Cross-Owner | **BLOCKED-PARTIAL** | 已检查相关合同，但未证明联合采纳及全部必要 Owner 决策 |
| C6 — Validation | **PLAN READY-NOT RUN** | 验证计划已存在；尚未建立所需执行证据 |
| C7 — GitHub Delivery | **M12 DELIVERY IN PROGRESS** | PR #2888 已创建。六个必需 CI context 与 Session Evidence 已在精确 Head `8fbc060ae910fb6155a1e2a9a6b4b47ebcf4ce02` 上实测为 SUCCESS（HISTORICAL_ONLY 观测，as-of 2026-12-07，不作为任何更晚 Head 的证据）。独立审查与 Owner 接受尚未完成。完整门禁状态以 GitHub 实时读取的当前 PR Head 对应 CheckRuns 为准。 |
| C8 — Independent Review | **INDEPENDENT_REVIEW_PENDING** | 独立审查及处置仍未完成 |

### 5.1 Gate 不变量

以下规则为强制要求：

- C0 MUST NOT 仅因已记录已知历史来源 Pin 而升级。
- C1 MUST NOT 仅因 C 边界已写入文档而升级为跨 Owner 接受。
- C2 MUST NOT 因推理术语已统一而升级。
- C3 MUST NOT 因历史 Provider Outcome 测试通过而升级。
- C4 MUST NOT 因存在遥测研究或语义约定参考而升级。
- C5 MUST NOT 因矩阵包含每个 Owner 的行而升级。
- C6 MUST NOT 因存在验证计划或测试场景清单而升级。
- C7 MUST NOT 因文件已准备好本地交付而升级。
- C8 MUST NOT 在没有真实独立审查证据时升级。

C0 保持 PARTIAL。

C5 保持 BLOCKED-PARTIAL。

C6 保持 PLAN READY-NOT RUN。

这些状态是当前 M12 文档收敛工作的明确研究包不变量。

---

## 6. 非声明

本研究包不声明：

1. 任何 Provider 已获生产批准。
2. 任何 Agent Framework 已获生产批准。
3. 生产 Agent Runtime 已实现。
4. 生产 Brain Runtime 集成已完成。
5. 生产 Provider Egress 边界已经部署。
6. 已建立生产密码密钥注册表。
7. 生产身份或授权安全已通过独立认证。
8. Provider 签名可以证明现实世界真实性。
9. Model Output 天然可信。
10. Verified Read 能建立 Content Trust。
11. Tool 注册能够建立授权。
12. Tool 成功能够证明规范 Memory 成功。
13. Provider 接受能够证明推理完成。
14. Brain Candidate 提交能够证明 Canonical Commit。
15. Canonical Commit 能够证明 G Applied。
16. C 可以独立决定 G Applied。
17. 历史 Schema 候选是当前已接受的跨 Owner Wire Contract。
18. 分支级 CI 能证明生产服务集成。
19. Mock Callback 或注入式 Replay 能证明已部署权威或持久化 Replay。
20. 测试计划能证明测试执行。
21. 测试执行自动构成独立验证。
22. 本地测试通过能证明 GitHub Required Context 通过。
23. 较早 Commit 上的 Required Context 通过能证明较新 Commit 成功。
24. 已记录的 Forget 工作流能证明端到端生产 Forget。
25. 未测量的阈值、性能目标或安全保证已经得到实证验证。

本研究包中的任何陈述均不得解释为覆盖上述非声明。

---

## 7. 历史证据与快照策略

### 7.1 保留历史证据

历史 SHA、PR 引用、分支快照、Blob 标识符和 CI Run ID 均作为来源和审计依据保留。

除非在相关时间和引用上重新独立观察，否则 MUST NOT 将它们描述为当前仓库状态。

所有历史 Commit 和分支 Pin 均具有以下状态：

**HISTORICAL_ONLY**

历史证据 MUST 保留其原始值。

MUST NOT 静默地使用更新的 SHA 替换它。

新的观察是独立记录，不是抹除旧观察的修正。

### 7.2 历史快照必需字段

每个历史快照 SHOULD 记录：

| 字段 | 含义 |
|---|---|
| Snapshot type | HISTORICAL |
| Observed at | 实际观察时间；可用时包含时区 |
| Repository | 仓库身份 |
| Ref | 原始分支、标签、PR 或其他引用 |
| Commit SHA | 原始观察到的 Commit |
| Blob SHA | 原始观察到的文件内容身份 |
| PR / Issue | 适用时的原始 GitHub 对象编号 |
| CI Run ID | 原始执行标识 |
| Evidence source | 原始 URL 或记录的命令结果 |
| Currentness | HISTORICAL_ONLY |

当原始来源没有提供时间戳时，记录 MUST 写明：

`as-of: NOT RECORDED IN SOURCE`

MUST NOT 编造日期或时间戳。

部分 SHA MUST 明确保留为部分值，MUST NOT 被描述为已验证的完整 40 位 Commit SHA。

### 7.3 历史研究基线

原始研究包记录：

- 原始研究基线：`b3c666e67982cb3d3374e759cfb6552c7765aacb`，as-of 2026-11-17（该对象的提交时间戳，由 `git show -s --format=%cI` 读取；此记录是时点观察，不是当前分支尖端）
- 2026-11-18 的 Main 观察：`e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- 研究分支：`research/tech-reality-001-c`

这些值均为 **HISTORICAL_ONLY**。

`e52594f181d2edb77448adcfed64a0fbdffaf3aa` 保留来源记录的 2026-11-18 日期。

原始研究分支不是 M12 工作分支。

### 7.4 历史 PR #69 快照

现有研究记录包含以下历史引用：

| 证据 | 历史值 | as-of |
|---|---|---|
| PR #69 初始审查 HEAD | `1a1d6f26a793fc285a1806edf21b696f748a8fed` | NOT RECORDED IN SOURCE |
| PR #69 最后记录的 HEAD | `a69007a016aea4fcd60a05dfebf5a66ccf7f2538` | NOT RECORDED IN SOURCE |
| PR #69 中间 Commit | `274f5ec...` | NOT RECORDED IN SOURCE |
| PR #69 原始 Merge-base 快照 | `b3c666e67982cb3d3374e759cfb6552c7765aacb` | NOT RECORDED IN SOURCE |
| 记录的 Main 比较值 | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` | 2026-11-18 |

所有行均为 **HISTORICAL_ONLY**。

原记录中的领先 7 个 Commit、落后 2 个 Commit 的比较是历史比较，MUST NOT 被解释为当前比较。

### 7.5 历史 H 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| H 测试 Commit | `0d36324457e39bd50ad56ae902d477c4ea765b61` | NOT RECORDED IN SOURCE |
| 分支完整性事故 HEAD | `0277a8b9ee63be850acc0b8b1b08625524aaa33b` | NOT RECORDED IN SOURCE |
| 恢复后的 H Owner 分支 | `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6` | NOT RECORDED IN SOURCE |
| 记录的 H Owner 分支 HEAD | `6608cde89d959257db612d8ff8080f631333f3f3` | NOT RECORDED IN SOURCE |
| H Applied Delivery Evidence Schema Blob | `2ce8776...` | NOT RECORDED IN SOURCE |
| H Validator Blob | `2f6de24...` | NOT RECORDED IN SOURCE |
| H Test Blob | `bb2bb6c...` | NOT RECORDED IN SOURCE |
| H Candidate Decision Blob | `36dff0b...` | NOT RECORDED IN SOURCE |

现有历史记录报告，在历史测试 Commit 上执行了 91 个 Provider Outcome 测试和 288 个 Recovery Cutoff 测试，其中 22 个跳过。

历史记录还报告 H Applied Delivery Evidence 1.0.0 候选 CI：

- Run ID：`44130722532`
- 记录结果：11 个测试，0 个失败。

所有这些引用和结果均为 **HISTORICAL_ONLY**。

它们不能证明当前 H 分支状态、生产部署、C/H 联合接受或当前 CI 成功。

### 7.6 历史 B 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| B PR #55 记录的 HEAD | `8ba14b99f1c303d9a368eb65178b0d79d507f2ff` | NOT RECORDED IN SOURCE |

该引用为 **HISTORICAL_ONLY**。

### 7.7 历史 G 快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| G 分支 HEAD | `763b3d31e910db8fd29c6e4dbaff9273b7fb66b8` | NOT RECORDED IN SOURCE |
| G Applied Persistence Contract Blob | `bd297873bc1e593280484a43cb44b56058d9c4ff` | NOT RECORDED IN SOURCE |

这些引用均为 **HISTORICAL_ONLY**。

它们不能证明当前 G 分支状态或当前 Applied 接受状态。

### 7.8 历史 C Owner 分支快照

现有研究记录包含：

| 证据 | 历史值 | as-of |
|---|---|---|
| C Owner 分支 HEAD | `88992da30331121b81cf2773acab11d921daf281` | NOT RECORDED IN SOURCE |

原始记录标识的分支为：

`session-c-agent-integration-2026-11-16`

历史记录报告：

- 136 个 Blob。
- C Provider Outcome CI Run `44129914790`。
- 19 个测试，0 个失败。

这些均为 **HISTORICAL_ONLY**。

它们不能证明当前 C Owner 分支状态或当前 M12 交付状态。

### 7.9 历史 PR 和 Issue 引用

现有研究记录引用以下 PR：

- #66
- #67
- #68
- #69
- #71
- #73
- #92
- #94

这些属于历史研究引用，不是对其当前状态的声明。

PR #94 曾被记录为与 C Workflow Trigger 变更有关的 Draft PR。其历史状态不能证明 M12 当前交付状态。

历史仓库范围内的 PR/Issue 数量不是当前库存。

所有未来的当前状态声明 MUST 基于新观察到的 GitHub 结果，并标明观察时间和相关 Commit 或对象。

---

## 8. 证据分类

本研究包中的证据 MUST 按照其实际能够证明的内容分类。

| 证据类别 | 能够证明 | 不能自动证明 |
|---|---|---|
| 官方文档 | 已发布的产品或协议行为 | 与本仓库架构的兼容性 |
| 源码检查 | 被检查源代码版本中的行为 | 生产部署或运行 |
| 仓库合同 | 已记录的架构或语义要求 | 实现完成 |
| Owner 决策 | 明确批准决策的范围 | 实现成功 |
| 分支级测试 | 被测试版本及环境的结果 | 跨 Owner 集成或生产信任 |
| CI 执行 | 特定 Workflow、Commit 和 Run 的结果 | 不同 Commit 上的成功 |
| Mock 或注入测试 | 模拟条件下的行为 | 真实外部权威或持久化 Replay |
| 独立审查 | 实际审查范围内的发现 | 未审查实现或生产属性 |
| 生产证据 | 证据直接证明的属性 | 超出验证范围的属性 |

### 8.1 证据来源

每项重要的实现或验证声明 SHOULD 标识：

- Repository。
- Commit 或不可变来源引用。
- 文件、测试或 Workflow。
- 实际执行或观察时间。
- 实际结果。
- 已知限制。

### 8.2 证据限制

当来源无法证明相关事实时，C MUST 保留不确定性。

记录缺失 MUST NOT 被解释为成功。

外部 Owner 决策不可获得 MUST NOT 被解释为批准。

未执行的验证 MUST 保持 NOT RUN。

历史结果 MUST 保持 HISTORICAL_ONLY。

---

## 9. 双语清单

**BILINGUAL-MANIFEST: COMPLETE**

本研究包使用单文件双语结构：

1. 英文规范正文。
2. `## 完整中文版本`。
3. 中文规范对应正文。

COMPLETE 表示语义等价，而不仅仅是中文标题存在。

该声明只在全部 17 份文件均满足以下要求后成立。

### 9.1 结构等价

每个英文规范章节、要求、例外、表格、列表和状态声明 MUST 存在可识别的中文对应内容。

### 9.2 规范等价

以下区别 MUST 保留：

| 英文 | 中文 |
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

中文内容 MUST NOT 比英文内容更宽松。

英文内容 MUST NOT 比中文内容更宽松。

### 9.3 事实等价

两种语言章节 MUST 保持以下内容一致：

- 文件路径。
- 标识符。
- SHA 值。
- PR 和 Issue 引用。
- 日期和时间戳。
- Run ID。
- 数值阈值。
- 版本号。
- 状态值。
- 所有权分配。
- Phase 边界。
- 明确禁止事项。

### 9.4 语义审查

每一项 MUST、MUST NOT、SHOULD、Owner 边界、Phase 限制、例外和 Gate 条件 MUST 能够在两种语言中独立理解。

任何漏掉禁止事项、弱化义务、扩大例外或升级状态的翻译 MUST 被视为失败。

### 9.5 完成规则

只有全部 17 份文件均满足结构及语义等价要求时，本研究包才能保留：

`BILINGUAL-MANIFEST: COMPLETE`

任何规范性陈述发生变化，都必须同步审查其中文对应内容。

仅检查标题不能证明完成。

---

## 10. M12 交付证据

### 10.1 允许修改范围

M12 允许修改范围由两个明确区分的类别组成：

**业务范围——17 份 Markdown 文件：**

`13-engineering-decisions/technology-research/TECH-REALITY-001-C/**/*.md`

**窄程序性例外——仅限本 PR：**

另外允许修改以下程序性证据与注册路径：

- `14-ai-development/work-items/AID-2027-042/manifest.yaml`
- `14-ai-development/work-items/AID-2027-042/prompt-v1.md`
- `14-ai-development/work-items/AID-2027-042/session-evidence.md`
- `14-ai-development/work-items/INDEX.md` 中仅属于 AID-2027-042 的单条注册记录

此例外仅授权程序性证据与注册记录维护，不扩大业务范围，不授权任何其他 Work Item，也不允许修改 `14-ai-development/**` 下的任何其他路径。

M12 MUST NOT 修改：

- `crates/**`
- `benchmarks/**`
- `Cargo.toml`
- `Cargo.lock`
- `00-governance/**`
- `14-ai-development/**` 下除上述四项明确列出的程序性路径以外的所有其他路径
- `scripts/**`
- `.github/**`
- `docs/en/00-governance/**`
- `docs/zh-CN/00-governance/**`
- `docs/en/14-ai-development/**`
- `docs/zh-CN/14-ai-development/**`
- `docs/governance/**`
- 根级 `01-system-architecture/**` 至 `10-storage-consistency/**`
- `13-engineering-decisions/rt-evidence-ledger*`
- `13-engineering-decisions/architecture-freeze-v3-contract*`
- 所有其他活跃 M01–M19 和 M21 赛道路径。

### 10.2 M12 完成证据

最终交付记录 MUST 基于实际观察。

所需值包括：

| 字段 | 所需证据 |
|---|---|
| Base SHA | 精确的本地 Git 基线 Commit |
| Initial HEAD | 精确的初始 Commit |
| Final HEAD | 精确的已提交 HEAD |
| Branch | 实际分支名称 |
| Changed paths | 实际已提交路径清单 |
| Changed-path digest | 本地计算的 SHA-256 |
| Scope check | 实际命令及退出码 |
| Bilingual check | 实际结构和语义审查结果 |
| Required Contexts | 实际六项 Context 结果 |
| CI Run IDs | 实际 GitHub Actions 标识符 |
| Session Evidence | 实际关联会话证据 |
| PR | 实际 PR 编号及 HEAD |

未测量的值 MUST 保持明确的未测量状态。

### 10.3 必选 CI Context

从以下文件提供的 Required Context：

`scripts/ci/config/main-required-contexts.json`

包括：

1. `BMCP conformance suite (hard gate)`
2. `GOV-DOC-001 structural checks`
3. `Test reachability`
4. `crate-layering`
5. `rt-gates`
6. `rust-workspace-test`

配置值为：

- `strict=false`
- `expected_app_id=15368`

另外一项必需证据为：

- `Session Evidence`

这些配置值不构成 CI 通过结果。

每项 Required Context MUST 针对实际最终 PR HEAD 进行评估。

### 10.4 AIMBA_REVIEW_EVIDENCE

最终 PR Conversation 证据记录使用以下 11 字段 Schema：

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

记录 MUST 包含全部 11 个字段。

以下值 MUST 来源于实际测量或执行结果：

- Base SHA。
- 最终 HEAD SHA。
- Changed-path digest。
- Scope Check 退出码。
- Required Context 结论。
- CI Run ID 和结论。
- 本地验证命令及退出码。
- 关联 Session Evidence 标识和结果。

占位符、猜测的标识符或从早期 Commit 复制的结果 MUST NOT 被描述为当前证据。

该证据记录不授予修改 CI 配置或 M12 允许范围以外文件的权限。

---

## 11. 变更控制与维护

### 11.1 研究维护

Provider 能力、Framework 版本、API 行为、许可证和安全公告可能发生变化。

有关当前外部产品的声明 MUST 标明来源和观察时间。

历史观察 MUST 与当前研究保持可区分。

### 11.2 架构维护

任何影响 V3 架构合同的变更 MUST 通过其授权治理流程处理。

C 文档 MUST NOT 静默修改 V3。

任何影响外部 Owner 合同的变更 MUST 由该 Owner 明确审查。

### 11.3 状态维护

文档重写、术语修正、双语同步或证据索引清理，均不能独立升级架构或实现 Gate。

Gate 状态变化必须具有独立且可验证的证据。

### 11.4 范围维护

M12 交付必须保持在本研究包现有 Markdown 路径内。

本 README 不授权增加目录、实现文件、测试文件、脚本或 Workflow。

---

## 12. 最终研究包定位

TECH-REALITY-001-C 仍然是 C 自有的 Agent Integration 研究及规范提案。

本研究包：

- 定义 C 自有集成职责。
- 保留外部 Owner 权威。
- 将 V3 作为要求对齐的架构基准；历史批准不构成当前完整 V3 文档已重新获批的证据。
- 将历史证据保留为历史证据。
- 区分候选与已接受合同。
- 区分计划与实际执行的测试。
- 区分执行证据与规范 Commit、Applied 决策。
- 保留明确的未决跨 Owner 义务。
- 保持原有 17 文件研究包边界。

本研究包尚未独立冻结为跨 Owner 实现合同。

以下 Gate 状态保持不变：

- **C0：PARTIAL**
- **C5：BLOCKED-PARTIAL**
- **C6：PLAN READY-NOT RUN**

文档收敛 MUST NOT 升级这些状态。

独立审查、必要 Owner 决策、实现证据和实际验证仍然是彼此独立的义务。
