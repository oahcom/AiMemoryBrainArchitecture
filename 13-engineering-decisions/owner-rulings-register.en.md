---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Owner Rulings Register (2026-12-01 / 2026-12-02)

Document status: CANDIDATE

## 1. Purpose of This Register

This register brings Owner rulings previously existing only in conversation sessions and the local `D:\code\opencode-supervisor\` directory into a verifiable repository record. Entries are based on the supplied source references and measured repository evidence; unverified facts are not added. This document records and cross-references existing rulings only. It does not create new rulings or change the authority of their source documents. Items without sufficient landing evidence are explicitly marked `EVIDENCE-REQUIRED`, with the missing evidence identified.

## 2. Status Vocabulary

| Status | Meaning |
|---|---|
| DECIDED | The source marks the matter as decided. |
| CANDIDATE | A candidate decision awaiting further approval or verification. |
| FROZEN | The source marks the matter as frozen. |
| SUPERSEDED | Superseded by subsequent facts or decisions. |
| TO_VALIDATE | Awaiting validation; must not be treated as approved. |
| EVIDENCE-REQUIRED | Evidence sufficient to verify the corresponding claim is missing. |

Status values are copied verbatim from the source files and are not upgraded or inferred. This register itself remains `CANDIDATE` until the Owner has reviewed every entry individually.

## 3. Evidence Standards

Evidence is classified into three levels:

1. **Repository commits:** A verifiable PR, commit SHA, file, and line reference exist. These establish what actually landed, but do not automatically prove unrecorded ruling clauses.
2. **Branch exists only:** A remote branch exists, but has not been merged into main. This proves that work exists on a branch, not that it has landed on the main branch.
3. **No landing artifact:** No repository file, commit, or test supports the claim. Mark it `EVIDENCE-REQUIRED` and identify only what is missing.

Evidence priority: actual files and commits on main take precedence over unmerged branches; executable test results take precedence over design descriptions; source status words must not be upgraded based on partial implementation or mechanism evidence. Local paths outside the repository are source references, not independently verifiable repository evidence.

Verification commands:

- `git log --oneline origin/main | Select-String "<PR>"`
- `git ls-remote --heads origin`
- `python -X utf8 scripts/check_document_management.py`

## 4. Rulings Register

| Ruling ID | Date | Ruling in one line | Status | Scope | Landing evidence | Source |
|---|---|---|---|---|---|---|
| R-2026-1201-01 | 2026-12-01 | Preserve existing physical crate boundaries without destructive consolidation; map four logical pillars to physical crates, with `crates/memory-runtime` assigned to brain-context under #2108. | DECIDED | Repository-wide Cargo topology; ARCHITECTURE_ROADMAP.md | E1: #2207 `3eee2fb8a8`, #2231 `f0693b4253`; roadmap:121; `test_roadmap_crate_topology.py`. | OWNER_RULING_20261201.md Ruling 1; OWNER_ADJUDICATION_20261202.md §I Conclusion 1 |
| R-2026-1201-02 | 2026-12-01 | Lock BMCP 1.2.17 as the sole Phase 1 protocol baseline; features at 1.3.0 and above belong to Phase 2. | DECIDED | 08-bmcp-protocol, protocol implementation and conformance | E2: #2224 `56803a11f6`; protocol-index.md:346, 341-342. | OWNER_RULING_20261201.md Ruling 2; ADJ §I Conclusion 2 |
| R-2026-1201-03 | 2026-12-01 | Silent restoration after revocation is prohibited; restoration requires a new appended Revision/Claim and new provenance. ActorRef/ScopeRef/monotonic Epoch are authoritative, with fail-closed behavior on failure. | DECIDED | 02-domain-model, 09-security-governance, commit revalidation path | E3: `ActorRef` exists in `crates/memory-domain/src/lib.rs`; runtime-overview.md:175. | OWNER_RULING_20261201.md Ruling 3; ADJ §I Conclusion 3 |
| R-2026-1201-04 | 2026-12-01 | D is the sole logical Fence/Cursor issuer; local SQLite auto-increment sequences must not create divergent issuers. | DECIDED | 10-storage-consistency, memory-store/storage-sqlite/event-store | E4: #2233 `fa095347ce`; contract:396. | OWNER_RULING_20261201.md Ruling 4; ADJ §III Blocker 1 |
| R-2026-1201-04F | 2026-12-01 | Keep FTS5 at TO_VALIDATE; it may be tested concurrently as an external content index. Promotion to DECIDED requires all SC-04..18, TAB-G1..G5, and Forget erasure consistency checks to pass, plus Owner approval. | TO_VALIDATE | 10-storage-consistency, retrieval Port, memory erasure | E4: contract:368/370/376/403; full-green measurements for all three promotion conditions and Owner approval: EVIDENCE-REQUIRED. | OWNER_RULING_20261201.md Ruling 4; ADJ §I Conclusion 5, §II Objection 4 |
| R-2026-1201-05 | 2026-12-01 | Three hard prerequisites for context injection: A, the host must expose visible thinking/reasoning; B, it must read current thinking and direction in real time and permit dynamic recall within tool loops; C, stability decreases from forward to backward, with configurable High-Cache / Balanced / Low-Cache tiers. | CANDIDATE | 06-memory-context, 07-agent-integration, host adapter | E5: #2218 `6665159451`; two CANDIDATE tier records. Host real-time A/B authentication tests: EVIDENCE-REQUIRED. | OWNER_RULING_20261201.md Ruling 5; ADJ §I Conclusions 6/7, §II Objection 3 |
| R-2026-1201-06 | 2026-12-01 | OD-01: Final decision on a single-file brain.sqlite remains pending. | CANDIDATE | Storage layout, backup and migration | EVIDENCE-REQUIRED: The source contains only a one-line summary, no clause text, and no corresponding repository decision record. | OWNER_RULING_20261201.md "Architecture Review Summary and Open-Decision Tracker", OD-01 |
| R-2026-1201-07 | 2026-12-01 | OD-02: Forget T1/T2 and L3/L4 SLAs remain pending a decision. | CANDIDATE | Forget deadlines and erasure SLA | EVIDENCE-REQUIRED: The source contains only a summary, no clause text, and no corresponding repository decision record. | OWNER_RULING_20261201.md "Architecture Review Summary and Open-Decision Tracker", OD-02 |
| R-2026-1201-08 | 2026-12-01 | OD-03: The Balanced tier and calibration boundaries remain pending a decision; Balanced must not automatically become the default. | CANDIDATE | Cache tiers and parameter calibration | E5: Tier documentation is CANDIDATE; the actual decision: EVIDENCE-REQUIRED. | OWNER_RULING_20261201.md "Architecture Review Summary and Open-Decision Tracker", OD-03; ADJ §I 5C, §II Objection 3 |
| R-2026-1201-09 | 2026-12-01 | OD-04: Phase 2 bitemporal semantics and BMCP Transport remain pending a decision. | CANDIDATE | 02-domain-model temporal semantics and protocol transport | EVIDENCE-REQUIRED: The source contains only a summary, no clause text; ADJ has classified this as DEFER-PHASE-2. | OWNER_RULING_20261201.md "Architecture Review Summary and Open-Decision Tracker", OD-04; ADJ §II Objection 5 |
| R-2026-1202-FRZ | 2026-12-02 | Architecture review freeze: prohibit creating, advancing, or merging crate feature code, new skeletons, and source changes without individual final review. Whitelist: read-only audits, research closure, fixing existing gates, documentation only, and read-only scripts not connected to CI. Lifting the freeze requires individual written Owner authorization. | FROZEN | crates/**, 08-bmcp-protocol/schemas, benches | EVIDENCE-REQUIRED: No freeze document or unfreeze record exists in the repository. E6 counterevidence: at least 12 crates commits were merged after the freeze became effective. | FREEZE_ARCH_REVIEW_20261202.md, full document; OWNER_SESSION_RULING_20261202_B.md ⑦ |
| R-2026-1202-B1 | 2026-12-02 | Approve the seven Pillar A documentation branches for sequential PR creation and merging, rebasing subsequent branches after each merge. | DECIDED | docs (01-10 entry documents, roadmap, BMCP, storage) | E10: #2207, #2209 `0f35b21a51`, #2242 `e816633736`, #2243 `61782b0155`, #2224, #2233, #2247 `97f68978b7`. | OWNER_SESSION_RULING_20261202_B.md ①; MERGE_ORDER_20261202.md |
| R-2026-1202-B2 | 2026-12-02 | #2128 is already CLOSED; the closure action is void and no further action is required. | SUPERSEDED | PR #2128 | No landing artifact required; source §0 records CLOSED as the factual anchor. | OWNER_SESSION_RULING_20261202_B.md ② |
| R-2026-1202-B3 | 2026-12-02 | Adopt Fence remediation option C as the review direction: tighten final_publication_gate through D issuance, make record_forget/install_fence local-only, and remove issuance semantics from forget_*; defer code implementation without exempting Ruling 4. | DECIDED (direction only) | 10-storage-consistency, fence call chain | E11: `docs/m20-fence-remediation-options` branch exists but is unmerged; the remediation document has not entered the repository: EVIDENCE-REQUIRED. | OWNER_SESSION_RULING_20261202_B.md ③ |
| R-2026-1202-B4 | 2026-12-02 | Upgrade issuer == "D" validation to asymmetric signatures (D holds the private key + IssuerTrustRegistry + credentials covering seven fields); schedule for the later Phase 1 stage; during the freeze, produce specifications only, not Rust code. | CANDIDATE | memory-authorization issuance/verification separation | EVIDENCE-REQUIRED: No specification document or implementation; only session text exists. | OWNER_SESSION_RULING_20261202_B.md ④ |
| R-2026-1202-B5 | 2026-12-02 | Approve merging dm10fix (AID-2026-930): nine files × two front-matter lines, with zero body changes. | DECIDED | 14-ai-development/work-items | E8: AID-2026-930, #2165 `6a8a81986f`, #2222 `e1b3beb5d5`; E7: DM-10 = 0. | OWNER_SESSION_RULING_20261202_B.md ⑤ |
| R-2026-1202-B6 | 2026-12-02 | Approve consolidating work-items front-matter violations (927 / 730 / 822 / 828) into one PR, avoiding concurrent INDEX.md conflicts. | DECIDED | 14-ai-development/work-items front matter | E7: zero rule violations; E8: all four directories exist. Gate exit 2 is due to unclassified documents, not violations. | OWNER_SESSION_RULING_20261202_B.md ⑥ |
| R-2026-1202-C1 | 2026-12-02 | Main-branch containment: until the full main check_document_management.py returns exit 0, only fix/gate-* PRs and pure-documentation PRs with zero intersection under --require-changed may merge. Any merge with rollup=FAILURE must document each failing item and its irrelevance in the PR body. Branch protection tightening (six required checks and at least one review) is the first priority after unfreeze; prepare a plan first, without changing configuration. | DECIDED | Merge gates, branch protection, PR workflow | E13: three required checks, 30/30 FAILURE, four cases of required red checks still merged; E7: current exit 2, containment not lifted; E11: branch protection plan branch unmerged, tightening portion EVIDENCE-REQUIRED. | OWNER_SESSION_RULING_20261202_B.md §4 C-1; MERGE_GATE_BYPASS_AUDIT.md |
| R-2026-1202-ADJ-S1 | 2026-12-02 | Blocker 1: The D Fence/Cursor writer/reader/transaction matrix is MUST-RESOLVE-BEFORE-CODING. Scan all crates, produce a reviewable matrix, and add automated checks proving there is no local issuer divergence. | CANDIDATE | 13/14 crates, fence authority path | E12: main has only the crate topology checker; E11: `docs/m20-fence-authority-matrix` is unmerged; matrix and automated checker: EVIDENCE-REQUIRED. | OWNER_ADJUDICATION_20261202.md §III 1, §V PR-1 |
| R-2026-1202-ADJ-S2 | 2026-12-02 | Blocker 2: Prove the Outbox/business-commit/ACK atomic loop through crash injection, demonstrating no lost events, no premature ACK, and identifiable duplicate consumption. | CANDIDATE | memory-event-store(-sqlite) | E11: `test/m20-outbox-atomicity` and `docs/m20-outbox-state-machine` are both unmerged; crash-injection tests: EVIDENCE-REQUIRED. | ADJ §III 2, §V PR-2 |
| R-2026-1202-ADJ-S3 | 2026-12-02 | Blocker 3: Online backup, migration, recovery, and anti-rollback require interruption and old-backup restoration drills proving that previously Forgotten content cannot be revived from old data. | CANDIDATE | Storage, backup/migration, Fence/Forget state | EVIDENCE-REQUIRED: No drill records or recovery tests on main. | ADJ §III 3 |
| R-2026-1202-ADJ-S4 | 2026-12-02 | Blocker 8: Define separate transaction boundaries for single-item CAS, cross-item Lease, and draft review, and perform fault injection to establish final linearization boundaries; CAS/Lease must not replace final revalidation. | CANDIDATE | compiler, domain, authorization | EVIDENCE-REQUIRED: No corresponding tests on main. | ADJ §III 8, §V PR-3 |
| R-2026-1202-ADJ-S5 | 2026-12-02 | Blocker 12: Complete principal/audience/namespace source authentication, binding, cross-tenant, privilege-escalation, and replay tests before opening generic writes by untrusted Agents and cross-tenant aggregate retrieval. | CANDIDATE | authorization, agent-integration | E6: #2234 AuthenticatedContext sealing and #2237 I-Authorization store gate have merged, providing partial implementation; cross-tenant and replay tests: EVIDENCE-REQUIRED. | ADJ §III 12, §I Conclusion 8 |
| R-2026-1202-ADJ-P1 | 2026-12-02 | Adopt version A of the D Fence/Cursor authority matrix as the minimum initial PR-1 slice; remove the 27 parameter registrations from the critical dependency chain. Run PR-2/3/4 in parallel after PR-1 merges, PR-5 after PR-3, and PR-6 after PR-1. | DECIDED (dependency sequence only) | Implementation sequence | E12/E11: PR-1 body has not landed; sequence decided, slice not landed: EVIDENCE-REQUIRED. | ADJ §V |
| R-2026-1202-ADJ-X2 | 2026-12-02 | Objection 2: Do not delete R14 internal state yet. First complete the writer/reader/consumer/authority/transaction/recovery matrix and demonstrate equivalent test coverage before any individual replacement or deletion. | ADOPT-WITH-CONDITIONS | memory-compiler internal state | EVIDENCE-REQUIRED: No matrix document or equivalence tests. | ADJ §II Objection 2 |
| R-2026-1202-ADJ-X6 | 2026-12-02 | Objection 6: Do not speculate about R11 consumers or transaction details. Obtain the original report and actual call chain before issuing a persistence-integrity conclusion. | ADOPT-WITH-CONDITIONS | Persistence-integrity conclusions | EVIDENCE-REQUIRED: No R11 call-chain document. | ADJ §II Objection 6 |
| R-2026-1202-ADJ-PARAM | 2026-12-02 | Classify 27 [pending empirical calibration] parameters: those determining implementation strategy, runtime admission, or external performance claims must be measured before being classified DECIDED; person-day estimates and old snapshots are placeholders only and must not become API or production defaults. | CANDIDATE | Storage, retrieval, injection, cache, graph-expansion parameters | EVIDENCE-REQUIRED: Parameter register not in repository; none of the 27 parameters has a measurement record. | ADJ §IV |
| R-2026-1202-BL | 2026-12-02 | Prohibit refreshing baselines to pass gates; baselines are maintained by the Owner only, and defects must be fixed in files rather than by changing baselines. | CANDIDATE | scripts/ci/baselines, scripts/bilingual-baseline.txt, steward baseline | E9: red-required-merges-debt.json `_comment` explicitly states Owner-maintained only and CI MUST NOT append or modify records; `bilingual-baseline.txt` has not changed since `87c4ae9d06` (2026-11-28). Mechanism is verifiable; original Owner prohibition text: EVIDENCE-REQUIRED. | Session (no source-file original); M20-STEWARD-GAP report gap |

## 5. Consolidation and Deduplication

1. ADJ Conclusions 1–4 and OWNER_RULING Rulings 1–4 originate from the same rulings and are represented by one row each.
2. ADJ Objections 3/4/5 are consolidated with R-2026-1201-04F, R-2026-1201-08, and R-2026-1201-09 respectively; no additional rows are created.
3. B⑦ is consolidated with R-2026-1202-FRZ; only one freeze entry is retained.
4. The 27 parameters occupy one row and are not expanded individually.
5. The five blockers (S1–S5) each occupy one row and are not split into sub-rulings.
6. The register retains exactly 28 ruling IDs. Consolidation removes duplicate expressions without changing source status values.

## 6. Known Evidence Gaps

The following rows have full or partial `EVIDENCE-REQUIRED` gaps:

- Row 5: Missing full-green measurements for the three FTS5 promotion conditions and Owner approval.
- Row 6: Missing host real-time thinking/reasoning access authentication tests.
- Row 7: Missing OD-01 clause text and corresponding decision record.
- Row 8: Missing OD-02 clause text and corresponding decision record.
- Row 9: Missing the Owner's OD-03 decision record.
- Row 10: Missing OD-04 clause text and corresponding decision record.
- Row 11: Missing a repository freeze document and unfreeze record.
- Row 14: Missing a landed Fence remediation specification.
- Row 15: Missing asymmetric-signature specification and implementation evidence.
- Row 18: Missing merged evidence for the branch protection tightening plan.
- Row 19: Missing the complete writer/reader/transaction matrix and automated checker.
- Row 20: Missing Outbox crash-injection tests and atomicity proof.
- Row 21: Missing online backup, migration, interruption recovery, and anti-rollback drill records.
- Row 22: Missing CAS/Lease transaction-boundary and fault-injection tests.
- Row 23: Missing cross-tenant, privilege-escalation, and replay tests.
- Row 24: Missing evidence that the PR-1 authority matrix has landed.
- Row 25: Missing the R14 state matrix and equivalence tests.
- Row 26: Missing the original R11 report and actual call-chain documentation.
- Row 27: Missing the parameter register and empirical measurements for all 27 parameters.
- Row 28: Missing the original Owner text explicitly prohibiting baseline refreshing.

**Evidence boundary for the prohibition on baseline refreshing:** Only the mechanism-level constraint is currently verifiable: red-required-merges-debt.json records Owner-only maintenance and prohibits CI from appending or modifying records. The original Owner prohibition text is absent. Mechanism evidence must not be upgraded into repository proof that the Owner formally issued this specific ruling.

Additionally, the current measured result of `python -X utf8 scripts/check_document_management.py` is exit 2. Rule violations are zero, but 407 governed documents remain unclassified, and DM-15 reports 353 classified documents missing a steward. Zero rule violations must not be represented as a passing gate.

## 7. Verification Procedures

1. Verify PRs and commits on main:
   `git log --oneline origin/main | Select-String "<PR>"`
2. Verify remote branch existence:
   `git ls-remote --heads origin`
3. Re-run the document-management gate:
   `python -X utf8 scripts/check_document_management.py`
4. Verify crate topology:
   Inspect `ARCHITECTURE_ROADMAP.md:121` and `scripts/ci/test_roadmap_crate_topology.py`.
5. Verify protocol and Fence status:
   Inspect `08-bmcp-protocol/protocol-index.md:341-346` and `10-storage-consistency/storage-physical-consistency-contract.md:368-403`.

Record actual commits, file line references, and command exit codes for every verification. Do not change any register status without new supporting evidence.
