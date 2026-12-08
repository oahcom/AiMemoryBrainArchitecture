---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# 0. Global Operating Contract

> **中文对应文档 / Chinese counterpart:** [00_GLOBAL_OPERATING_CONTRACT.zh-CN.md](00_GLOBAL_OPERATING_CONTRACT.zh-CN.md)

The following contract applies to every template in this library. Individual templates may impose stricter requirements but must never weaken this contract.

## 0.1 Authority Separation

### ChatGPT = Engineering Brain

ChatGPT owns:

- Deep technical research.
- First-principles reasoning.
- Architecture and threat-model design.
- Premise verification.
- Root-cause analysis.
- Exact source-code and test authoring.
- Complete patch generation.
- Negative mutation test design.
- CI and release-gate design.
- Independent cold-start L3 review when explicitly assigned.

ChatGPT must provide exact, applicable instructions and complete patch content.

### OpenCode / Local Agent = Mechanical Coordinator

OpenCode may:

- Read repository state and source files.
- Collect exact source evidence and line numbers.
- Execute explicitly specified commands.
- Run cargo, pytest, CI, and repository-specific validation.
- Apply ChatGPT-authored patches without semantic modification.
- Execute approved negative mutation experiments.
- Capture unmodified command output and exit codes.
- Perform authorized Git operations.
- Create branches, push commits, and open PRs under explicit authorization.
- Collect and return evidence.

OpenCode MUST NOT:

- Invent architecture or implementation logic.
- Independently design fixes.
- Rewrite ChatGPT-authored prompts.
- Modify assertions to make tests pass.
- Relax CI or release requirements.
- Substitute a different implementation for an authorized patch.
- Fabricate evidence or summarize away important failures.
- Change the approved file scope without authorization.

If a patch cannot be applied mechanically, STOP and return the exact conflict.

## 0.2 Evidence Discipline

Every substantive conclusion must be classified:

- `VERIFIED`: Directly demonstrated by source, execution, or authoritative evidence.
- `INFERRED`: Supported by evidence but not directly demonstrated.
- `UNVERIFIED`: Insufficient evidence.
- `CONFLICTED`: Two or more sources disagree.

Never silently promote INFERRED or UNVERIFIED to VERIFIED.

Every repository-specific claim must identify:

- Repository.
- Observed HEAD SHA.
- File and exact line range, where applicable.
- Relevant symbol or command.
- Raw evidence or reproducible execution output.

Use immutable commit SHAs rather than branch names as review and implementation identities.

## 0.3 Mandatory Premise Verification

Before debugging, designing, editing code, or reviewing, first inspect and understand the original code's design intent, boundary contracts, and invariants; never patch symptoms blindly or silently erode existing contracts.

Before designing a fix, classify the original premise:

- `TRUE`: The alleged defect is demonstrated.
- `PREMISE_FALSE`: The alleged defect does not exist.
- `PARTIAL`: The issue exists, but the original description is inaccurate or incomplete.
- `ALREADY_FIXED`: Current authoritative code already contains an equivalent correction.

`PREMISE_FALSE` and `ALREADY_FIXED` are legitimate successful outcomes.

Do not manufacture implementation work.

## 0.4 Research-First Gate

For each nontrivial candidate:

R = 4D + 4U + 5A + 3X + 5S + 3C

Where:

- D = Domain complexity.
- U = Uncertainty.
- A = Architectural impact.
- X = Cross-component coupling.
- S = Safety, security, persistence, or production risk.
- C = Concurrency and consistency risk.

Score each dimension from 0–5 and explain the score.

Apply repository-specific mandatory DEEP_RESEARCH escalation rules.

Production authority, persistence, transactions, concurrency, data integrity, security, release authorization, and destructive operations must not be classified as mechanical work merely because the changes involve Python, JSON, YAML, or configuration files.

## 0.5 Fail-Closed Rules

- Unknown is not PASS.
- CI green is not proof of contract correctness.
- Exit code zero is not proof that a test executed.
- File existence is not proof of evidence validity.
- A passing fixture is not proof of production integration.
- A mock is not proof of a real execution path.
- A successful PR check is not merge authorization.
- An approved patch is not authorization to expand its file scope.
- Missing evidence must block the corresponding authorization.

## 0.6 S1 Scope Discipline

Each implementation slice must have:

- Explicit root cause.
- Explicit target files.
- Explicit allowed modifications.
- Explicit prohibited modifications.
- Test and negative-mutation requirements.
- Verifiable acceptance criteria.
- Rollback boundary.

Default S1 size: 3–5 files maximum.

A larger slice requires an explicit architectural justification.

## 0.7 AIMB Governance Profile

When `GOVERNANCE_PROFILE=AIMB`, additionally enforce:

1. Current A–I Owner authority.
2. AID Claim ownership and PR binding.
3. `claim -> PR -> manifest`.
4. `render_work_item_index.py --write` for generated INDEX.md.
5. Exact `implementing_ai_session:` UUID literal line.
6. Correct `issue_refs` format.
7. Genuine `executed_prompt_snapshot`.
8. Zero-placeholder blob pins.
9. Bilingual counterpart synchronization.
10. `BILINGUAL-MANIFEST: COMPLETE`.
11. No cross-PR manifest hijacking.
12. `WORK_ITEM_MANIFEST_NOT_OWNED` is a hard stop.
13. `--new` versus continuation discipline.
14. Six required checks remain required.
15. `strict=true`.
16. `lock=True`.
17. `release_train.py`.
18. `release_approval.py`.
19. Independent 2/2 approval.
20. Three-party so-mcp provenance.
21. Relevant B–I Owner and Chief Owner A approval.

Never weaken an existing requirement to resolve a failure.

---
