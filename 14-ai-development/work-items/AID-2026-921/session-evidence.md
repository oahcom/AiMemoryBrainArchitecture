---
document_metadata:
  domain: ai-development
  role: work-record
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

# Session role / use case

## Work item

- Work Item ID: AID-2026-921
- Repository: oahcom/AiMemoryBrainArchitecture
- Base branch: main
- Base commit: `818b700c93204d2b46ff1e95c2aea1269d21cfef`
- Target branch: `feat/bmcp-schema-drift-pin`
- Cherry-picked commit on updated base: `579b9b3bd5`
- Original PR: #2124, closed
- Original PR head: `3ea4886d87`

## Purpose

Restore the schema-drift regression coverage originally introduced by closed PR #2124.

The restored change contains three implementation files:

1. `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
2. `crates/bmcp-protocol/tests/unified_1_2_17_schema_drift.rs`
3. `crates/bmcp-protocol/tools/gen_branch_specs.py`

The implementation embeds the authoritative schema into generated Rust source and tests both schema equivalence and message-type table consistency.

This work does not modify the authoritative schema, protocol semantics, recursive schema engine, or canonical envelope fixtures.

## Base advancement and repeated cherry-pick

The initial work was based on:

`1a271c6e1ba8e23e55c02186e3825ae315fde7aa`

After the initial implementation verdict and documentation draft, `origin/main` advanced to:

`818b700c93204d2b46ff1e95c2aea1269d21cfef`

The coordinator repeated the cherry-pick of original PR #2124 head `3ea4886d87` against the updated main base.

Both cherry-picks completed cleanly, without conflicts:

| Attempt | Base | Result |
|---|---|---|
| Initial | `1a271c6e1b` | Clean cherry-pick |
| Updated base | `818b700c93` | Clean cherry-pick |

The updated-base cherry-pick produced commit:

`579b9b3bd5`

It retained the same scope and change statistics: 3 files changed, 45 insertions, 0 deletions.

The base advancement did not introduce new implementation semantics. It is the same original patch reapplied to the newer main revision.

## Session responsibility

The AI produced the implementation review, technical verdict, and proposed work-item documentation in this conversation.

The coordinator performed mechanical application only:

- Created and maintained the target branch from the specified main base.
- Cherry-picked the existing implementation commit.
- Repeated the cherry-pick after main advanced.
- Applied the supplied documentation and prompt-recording structure.
- Updated the manifest base SHA and corrected the invalid documentation relationship enum.
- Ran local verification and recorded the measured results.

The coordinator did not independently author Rust, Python, or documentation implementation content.

## implementing_ai_session

`6b0f9350-41d0-83e8-801e-9dc5c348ce6c`

## Actual AI input

The complete executed user prompt is appended verbatim to:

`14-ai-development/work-items/AID-2026-921/prompt-v1.md`

The prompt file is intended to preserve the complete request, including the task scope, original cherry-pick evidence, seven review questions, required deliverables, governance constraints, and measured validation results.

The prompt digest, Git blob SHA, and byte count are mechanical pinning fields. Their final values must be read from the actual committed prompt file.

## Executed prompt provenance

`executed_prompt_provenance: NOT_VERIFIED`

The prompt snapshot is recorded, but independent verification that the snapshot is byte-for-byte identical to the actual executed prompt has not been established.

The prompt summary is based on the actual prompt file after the coordinator has mechanically materialized it. No independent provenance guarantee is asserted.

## AI-visible output

The AI supplied:

- A technical verdict accepting the original cherry-pick without code modifications.
- A decision on the placement and serialization of `SCHEMA_JSON`.
- A review of the raw-string terminator guard.
- A review of both schema-drift integration tests.
- A compatibility assessment concerning #2112 and #2126.
- The complete proposed integration test source.
- The work-item manifest.
- The prompt front matter.
- This session evidence document.
- The proposed PR description.

The generator implementation and generated Rust source remain the original cherry-picked implementation; the AI did not manually rewrite the generated Rust artifact.

## Coordinator verification (measured, not asserted)

The following results were reported as measured on the updated-base cherry-picked tree:

| Verification | Result |
|---|---|
| `cargo test -p bmcp-protocol` | 149 passed, 0 failed |
| `cargo fmt --all -- --check` | Exit 0 |
| `cargo clippy -p bmcp-protocol --all-targets -- -D warnings` | Exit 0 |
| Generator execution 1 | 482500 bytes, 11 branches, 520 static nodes, 14 definitions |
| Generator execution 2 | 482500 bytes, 11 branches, 520 static nodes, 14 definitions |
| `crates/bmcp-protocol/` after generator execution | `git status --porcelain` empty |
| `cargo test -p bmcp-server` | 4 passed, 0 failed |
| `python -X utf8 scripts/check_traceability.py --index-only` | PASS: 0 requirements, 316 work items, 0 errors, 209 warnings |
| `python -X utf8 scripts/render_work_item_index.py --write` | AID-2026-921 row added to INDEX.md; one added line |
| Manifest schema validation | The sole new error, `documentation[5].relationship`, was corrected to the allowed value `implementation` |
| `python -X utf8 scripts/check_document_management.py` | 18 errors, all confirmed as pre-existing main-branch findings unrelated to this work item |

The 209 traceability warnings were reported as existing T-05/T-06 findings.

The 18 document-management errors were reported against existing files under `05-memory-runtime/runtime-overview.md` and `09-security-governance/`. They concern stale DM-10 approvals on main and do not identify the new work-item files.

The manifest schema check also reported that the prompt and session-evidence files were not yet in the Git tree during the initial check. Those findings were caused by the files not yet being staged at that time and were not treated as manifest content errors.

The actual manifest schema defect was the unsupported relationship value `generated_implementation` for `documentation[5]`, referring to `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`. It has been corrected to the allowed value `implementation`.

## Cargo.lock observation

Cargo commands were observed to modify one line in `Cargo.lock`, reflecting the `bmcp-server` dependency in the `brain-cli` dependency list.

This was attributed to the pre-existing mismatch between main's #2132 `crates/brain-cli/Cargo.toml` and `Cargo.lock`, not to this work item.

The coordinator restored `Cargo.lock` with `git checkout -- Cargo.lock`. It is not part of this PR.

No claim is made that the entire repository working tree was clean. The clean-working-tree observation is limited to `crates/bmcp-protocol/` after generator execution and the relevant work-item directory after its recorded operations.

## Governance and issue references

`Related issue(s): NONE`

No linked Issue is available for this work item.

PR #2124 is a closed pull request, not an Issue reference accepted by the session-evidence validator. The measured validator behavior rejects references resolving to pull requests. Additionally, PR #2124 was created after the effective policy timestamp and did not contain the required AI-assisted work and session-evidence declarations.

Consequently, #2124 is mentioned only as the historical implementation being restored. It is deliberately not listed as a Related Issue.

## Not verified

- Executed prompt provenance remains `NOT_VERIFIED`.
- The final prompt SHA-256, Git blob SHA, byte count, and conversation ID require mechanical pinning.
- Exact-Head CI success is not asserted.
- Independent review has not been declared complete.
- Owner acceptance has not been declared.
- PR merge status is not asserted.

## Review status

`PENDING`

No independent reviewer identity, review evidence, or Owner acceptance evidence is recorded.

## Final evidence classification

- Implementation evidence: coordinator-reported local measurements.
- Prompt recording: RECORDED.
- Prompt provenance: NOT_VERIFIED.
- Session reference status: RECORDED.
- Independent review: PENDING.
- Owner acceptance: NOT_DECLARED.
- Merge status: NOT_DECLARED.
