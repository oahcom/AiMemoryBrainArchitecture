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

# Executed prompt snapshot (v1)

Task input for AID-2026-733, recorded once at registration and not rewritten after execution.

## Directive

Re-raise the E2E-VS-01 work as a **focused** pull request against post-#2126 `main`, following the closing comment on PR #2135:

> Branch preserved; if any of the 9 tests carries coverage that main lacks, it should be re-raised as a focused PR against the post-#2126 main.

Measured facts that justify the re-raise:

- `origin/main` carries `crates/brain-cli/tests/e2e_vs_01_vertical_slice.rs` with 4 tests and no `#[ignore]`.
- `origin/main` does **not** carry `crates/brain-cli/src/e2e_vs_01.rs`; `git cat-file -e origin/main:crates/brain-cli/src/e2e_vs_01.rs` exits 128, so the four existing tests cannot exercise the command.
- PR #2135 was additionally red on `Branch freshness`, `GOV-DOC-002 metadata checks`, `Repository hygiene`, `Work item ID claim`, `Work-item claim uniqueness`, `Work Item manifest schema`.

## Scope rules given

- Submit only what `main` lacks: the command implementation, the `e2e-vs-01` dispatch arm, and the CLI-level tests for the command.
- Do not re-introduce or rewrite the four tests that already exist on `main`.
- Do not commit `Cargo.lock`; the stale working-copy delta came from the old base.
- Do not carry the AID-2026-713 carrier, whose manifest describes a different (buildability-fix) session.

## Owner ruling folded into this work item

E2E-VS-01 verification must not pass off unimplemented `renderer` / `injector` / `fallback` as end-to-end capability:

1. Pin the emitted hop set: assert that the hop names the command emits are exactly a declared set, order included, so a stub hop fails loudly.
2. `--max-rendered-bytes` must compare against a real measured byte count, not a constant or an estimate.
3. The pull request must state its coverage boundary explicitly.

## Repository facts

- base branch `main` at `818b700c93204d2b46ff1e95c2aea1269d21cfef`
- repository `oahcom/AiMemoryBrainArchitecture`
- implementation target `crates/brain-cli/`
