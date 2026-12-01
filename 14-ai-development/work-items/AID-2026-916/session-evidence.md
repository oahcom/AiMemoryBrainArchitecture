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

# AID-2026-916 — Session evidence

## Work item identification

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `ed51226ecb84237e6a2c1100ab1ddd15a9fe4bd0`
- Working branch: `docs/roadmap-dedup-14-crate-topology`
- Work Item ID: `AID-2026-916`
- Claim reference: `refs/heads/aid-claims/AID-2026-916`
- Target: `ARCHITECTURE_ROADMAP.md`

## Session role and execution

- Session role: Documentation ruling execution and work-record preparation.
- Implementing AI session: `6b0f27f1-e67c-83ea-a246-abf7d1703d22`.
- The ChatGPT session produced the replacement blocks and the associated work-record text.
- The implementation contract requires those blocks to be landed byte-for-byte, without editorial rewriting during mechanical application.
- The executing operator is delegated by the account owner.
- Session evidence records the supplied source facts and the intended implementation. It does not independently establish that repository mutations or validation commands were executed.

## Measured source evidence

### Duplicate topology section

- Commit `3ed0f068f4b0b2f6a7c5bf9c289587a8308b3897` introduced two identical copies of `## 2.1 Crate Topology (Owner Ruling 2026-12-01)` in the same change.
- The two copies are byte-identical and have common provenance.
- The first occurrence is retained; the complete duplicate region is replaced as one contiguous block.
- Commit `416a03cbd0d4de9264b6b001f5c1c260ffa331ae` did not add another 2.1 section. It added front matter and changed the Pillar B consolidated mapping.

### Cargo workspace membership

The measured workspace contains fourteen members:

1. `crates/bmcp-server`
2. `crates/memory-domain`
3. `crates/memory-authorization`
4. `crates/memory-storage`
5. `crates/memory-storage-sqlite`
6. `crates/memory-event-store`
7. `crates/memory-event-store-sqlite`
8. `crates/memory-store`
9. `crates/memory-context`
10. `crates/memory-compiler`
11. `crates/memory-runtime`
12. `crates/agent-integration`
13. `crates/bmcp-protocol`
14. `crates/brain-cli`

The physical workspace count is fourteen. The logical architecture continues to contain four pillars.

### memory-runtime evidence and provenance

- `crates/memory-runtime/Cargo.toml` declares `name = "memory-runtime"`, version `0.1.0`, and edition `2021`.
- Its dependency section is empty.
- The library documentation identifies runtime retrieval contracts with distinct, non-interchangeable cursors.
- Its public API includes typed cursor and epoch contracts, retrieval scope filtering, candidate records and batches, suppression authority state, and suppression checkpoints.
- `candidate_generation` generates candidates using principal, trusted scopes, and index watermark.
- `apply_suppression_checkpoint` filters candidates using forget-fence, existing suppression positions, and permission epoch.
- `emit_results` performs terminal validation before output.
- A compile-fail doctest demonstrates that `ForgetFenceCursor` and `PermissionEpoch` cannot be interchanged.
- No other crate depends on `memory-runtime`; it is an independent leaf crate.
- Introduction commit: `8464ba3be4`, titled `feat(runtime): add memory-runtime typed cursor and retrieval suppression contract (AID-2026-818) (#2108)`.
- The introduction commit file set includes `Cargo.toml`, `src/lib.rs`, and `tests/retrieval_suppression.rs`.

These facts support assigning `crates/memory-runtime` to `brain-context`, because its responsibilities concern retrieval-time candidate generation, context scope, and suppression filtering.

## Ruling interpretation

This work records a factual correction to Owner Ruling 2026-12-01 decision 1.

The original thirteen-physical-crate premise differs from the measured workspace, which contains fourteen physical crates, including `crates/memory-runtime`.

The correction does not overturn or invalidate the four-pillar architecture. It preserves fourteen physical crates, four logical pillars, and zero code rework.

## Implementation record

The intended replacement and resulting difference shapes are:

1. Pillar B consolidated mapping:
   - Retain the existing three-column mapping structure.
   - Change the physical count from thirteen to fourteen.
   - Add `crates/memory-runtime` to the `brain-context` row.
   - Update the context responsibility description to include runtime retrieval.
   - Explicitly identify the count as a factual correction to Owner Ruling 2026-12-01 decision 1.

2. Crate Topology section:
   - Replace the entire region containing both byte-identical 2.1 sections.
   - Retain one corrected 2.1 heading and topology table.
   - Add the `memory-runtime` row immediately after `memory-context`.
   - Preserve the existing phase boundary.
   - Remove the obsolete thirteen-crate hard constraint.

3. Work-item registration:
   - Add the AID-2026-916 work-item record files.
   - Append one nine-column row to `14-ai-development/work-items/INDEX.md`.

No crate source, crate manifest, workflow, schema, or bilingual mirror file is within the implementation scope.

## Verification record

Required commands:

```bash
python -X utf8 scripts/ci/check_work_item_claims.py
python -X utf8 scripts/ci/check_manifest_blob_pins.py --commit HEAD
python -X utf8 scripts/check_bilingual_docs.py
```

Verification result: `PENDING — recorded in commit B (see VERIFICATION-BLOCK)`

Exact verified implementation HEAD: `PENDING`

Execution evidence must be recorded against the actual implementation checkout. No successful execution result is asserted by this session record before that evidence is supplied.

## Session provenance

- Implementing AI session: `6b0f27f1-e67c-83ea-a246-abf7d1703d22`
- Executed prompt snapshot: `14-ai-development/work-items/AID-2026-916/prompt-v1.md`
- Executed prompt SHA-256: `09778719d222c52b5089a0dcd884c826d3cd2e8b926094eda67faa3d9dcd73ca`
- Executed prompt bytes: `7208`
- Executed prompt provenance: `NOT_VERIFIED`
- Session reference status: `RECORDED`
