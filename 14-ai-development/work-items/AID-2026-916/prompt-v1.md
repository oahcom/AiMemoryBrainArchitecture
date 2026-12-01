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

# AID-2026-916 — Roadmap crate topology correction and duplicate-section removal

## Work item identification

- Work Item ID: AID-2026-916
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Exact base commit: `ed51226ecb84237e6a2c1100ab1ddd15a9fe4bd0`
- Working branch: `docs/roadmap-dedup-14-crate-topology`
- Target file: `ARCHITECTURE_ROADMAP.md`
- Work type: `DOC/GOVERNANCE`
- Risk: `R1`

## Objective

Correct the roadmap's physical crate topology and eliminate the duplicated `## 2.1 Crate Topology (Owner Ruling 2026-12-01)` section.

The measured Cargo workspace contains fourteen physical crates, not thirteen. The architecture continues to use four logical pillars. This work records a factual correction to Owner Ruling 2026-12-01 decision 1: the original thirteen-physical-crate premise does not match the measured workspace, which additionally contains `crates/memory-runtime`.

The correction preserves the existing architecture's four-pillar organization and authorizes zero code rework.

## Required documentation changes

### 1. Pillar B consolidated mapping

Replace the thirteen-physical-crate mapping with the fourteen-physical-crate mapping.

The corrected mapping must:

- Retain the existing three-column table structure.
- Retain all existing logical pillar assignments.
- Add `crates/memory-runtime` to `brain-context`.
- Describe the context pillar as covering domain, compilation, context, and runtime-retrieval responsibilities.
- Explicitly identify fourteen physical crates as measured in `Cargo.toml` and four logical pillars.
- Record the factual correction to Owner Ruling 2026-12-01 decision 1.
- Preserve the no-code-rework restriction.

### 2. Crate Topology section

Replace the complete duplicated region, beginning at the first `## 2.1 Crate Topology (Owner Ruling 2026-12-01)` heading and ending after the second `**Phase boundary:**` paragraph.

The replacement must contain exactly one `## 2.1 Crate Topology (Owner Ruling 2026-12-01)` heading.

The corrected table must include all fourteen physical workspace crates. The `crates/memory-runtime` row must appear immediately after the `crates/memory-context` row and before the `brain-adapter-sdk` row.

The section must preserve the existing Phase 1 protocol baseline, Phase 2 evolution boundary, FTS5 status, and D Fence/Cursor issuer statement.

## Evidence basis for memory-runtime assignment

The workspace membership and crate implementation establish the following:

- `crates/memory-runtime/Cargo.toml` declares `memory-runtime`, version `0.1.0`, edition `2021`, with an empty dependency section.
- The crate documentation describes runtime retrieval contracts with distinct, non-interchangeable cursors.
- Its public contracts include `RetrievalScopeFilter`, `CandidateRecord`, `CandidateBatch`, `CheckedBatch`, `SuppressionAuthorityState`, and `SuppressionCheckpoint`.
- `candidate_generation` generates candidates using principal, trusted scopes, and index watermark.
- `apply_suppression_checkpoint` applies forget-fence, existing suppression-position, and permission-epoch filtering.
- `emit_results` performs terminal validation and suppresses output when the epoch does not match or the candidate is already suppressed.
- Compile-fail documentation demonstrates that `ForgetFenceCursor` and `PermissionEpoch` are not interchangeable.
- No other crate depends on `memory-runtime`; it is an independent leaf crate.

These contracts establish its architectural relationship to retrieval-time context lifecycle and suppression orchestration. Accordingly, `crates/memory-runtime` belongs to the `brain-context` logical pillar.

## Historical evidence

- Commit `3ed0f068f4b0b2f6a7c5bf9c289587a8308b3897` introduced both identical copies of the 2.1 section in one change.
- Both copies are byte-identical and have the same introduction provenance. Neither is an independently authoritative newer version.
- The earlier occurrence is retained.
- Commit `416a03cbd0d4de9264b6b001f5c1c260ffa331ae` added front matter and modified the Pillar B consolidated mapping but did not introduce another 2.1 section.
- Commit `8464ba3be4` introduced `memory-runtime` through its manifest, library source, and retrieval-suppression tests.

## Scope and non-goals

In scope:

- The two specified replacement blocks in `ARCHITECTURE_ROADMAP.md`.
- The AID-2026-916 work-item record.
- The AID-2026-916 entry appended to `14-ai-development/work-items/INDEX.md`.

Out of scope:

- Modifying, merging, deleting, or refactoring any crate.
- Modifying any `crates/` source or manifest.
- Modifying `docs/en` or `docs/zh-CN`.
- Modifying any workflow.
- Modifying any schema.
- Deleting or rewriting any existing roadmap section other than the two explicitly designated replacement blocks.
- Changing the four-logical-pillar architecture.

## Mandatory constraints

1. Preserve all fourteen physical workspace crates.
2. Preserve all four logical pillars.
3. Assign `crates/memory-runtime` to `brain-context`.
4. Remove both duplicated 2.1 sections as one contiguous replacement operation and leave exactly one corrected section.
5. Describe the count correction as a factual correction to Owner Ruling 2026-12-01 decision 1, not as an overturned or voided ruling.
6. Authorize zero code rework.
7. Preserve the roadmap's UTF-8 without BOM and LF-only line-ending format.
8. Do not modify bilingual mirror files.
9. Do not delete existing roadmap chapters or unrelated content.

## Acceptance commands

Run the following commands against the implementation checkout:

```bash
python -X utf8 scripts/ci/check_work_item_claims.py
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
python -X utf8 scripts/check_bilingual_docs.py
```

The first two checks validate work-item claim registration and manifest blob pin consistency. The third validates the bilingual documentation policy.

`ARCHITECTURE_ROADMAP.md` is a repository-root document outside the `docs/en` and `docs/zh-CN` mirror set. The bilingual checker defines its normative roots through numbered directories, so this root-level roadmap does not require a bilingual counterpart.

## Expected deliverables

- Updated `ARCHITECTURE_ROADMAP.md`.
- `14-ai-development/work-items/AID-2026-916/manifest.yaml`.
- `14-ai-development/work-items/AID-2026-916/prompt-v1.md`.
- `14-ai-development/work-items/AID-2026-916/session-evidence.md`.
- One appended nine-column entry in `14-ai-development/work-items/INDEX.md`.

The final implementation must preserve the factual distinction between fourteen physical crates and four logical pillars, eliminate the duplicated topology section, and introduce no code or workflow changes.
