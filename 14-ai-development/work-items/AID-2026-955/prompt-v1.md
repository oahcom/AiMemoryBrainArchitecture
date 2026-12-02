# AID-2026-955 — Execution Prompt v1

## 1. Assignment

Repository: `oahcom/AiMemoryBrainArchitecture`

Branch: `lane-gov/batch`

Base branch: `main`

Base commit:

`dae64771843548bada77024dbfbee50e9d515445`

Work item:

`AID-2026-955`

Task title:

`fix(ci): repair the work-item registry, manifest schema, governance baseline and session-evidence dependency`

Produce the complete governance and CI repair batch consisting of:

- A: Owner ruling decision-record materialization.
- B: BMCP signer evidence separation.
- C: Fail-closed release-policy checker and tests.
- Six work-item review-contract repairs.
- Existing three workflow repairs.
- Work-item INDEX deduplication.
- AID-2026-955 work-item documentation.

## 2. Background and established facts

### 2.1 Owner ruling

The Owner ruling source is:

`OWNER_RULING_20261201.md`

It is 8066 bytes.

Its status is:

`V3_APPROVED_EXECUTION_UNLOCKED`

The ruling contains five decisions:

1. Crate topology alignment: four logical pillars to thirteen physical Crates, with the dynamic addition of `memory-runtime`.
2. BMCP protocol baseline locked at `1.2.17`.
3. Security, identity, reinstatement, and Epoch semantics.
4. D as the unique logical Fence/Cursor authority and FTS5 remaining `TO_VALIDATE`.
5. Context injection hard prerequisites covering visible reasoning, dynamic triggers, and cache-policy tiers.

The ruling also contains `OD-01..OD-04`, the vector-index governance supplement, the Pillar A execution policy, and engineering tracking Issues `#2180`–`#2186`.

### 2.2 Existing consumption register

The repository already contains:

`14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md`

This is the existing consumption register associated with AID-2026-934 / PR #2273.

Its status is `Draft/Unverified`.

It explicitly does not approve, ratify, or amend any Owner ruling.

Do not create a second consumption register.

### 2.3 Dangling decision reference

`OWNER_RULING_20261201` has zero decision-record artifacts in the repository but is referenced 62 times across 17 files.

Materialize the actual ruling as a repository document so the existing references have a stable target.

### 2.4 Duplicate signer evidence

The following two signer lists currently assign the same reference to both signers:

- `canonical_declaration.signers`
- `families[bmcp.coc-jf10-unified].artifacts[1.2.17].signers`

The duplicate reference is:

`OWNER_RULING_20261201#2`

The checker currently verifies only that `signature_ref` is non-empty.

### 2.5 Review-contract debt

Six manifests require repair:

- `AID-2026-919`
- `AID-2026-941`
- `AID-2026-942`
- `AID-2026-943`
- `AID-2026-944`
- `AID-2026-945`

The current repository-hygiene check reports 46 findings across these manifests. All findings are identical in the base tree.

The review baseline is non-growing and must not be expanded to accommodate these findings.

## 3. Required work

### 3.1 A — Materialize the Owner ruling

Create:

`14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md`

Requirements:

1. Use the specified `document_metadata` front matter.
2. Set `domain: ai-development`.
3. Set `role: decision-record`.
4. Preserve the decision status derived from `V3_APPROVED_EXECUTION_UNLOCKED`.
5. Use `canonical_status: Non-Canonical`.
6. Add the stable standalone token:

   `decision_reference_id: OWNER_RULING_20261201`

7. Preserve all five rulings and their substantive content.
8. Preserve `OD-01..OD-04`.
9. Preserve the engineering tracking Issue list `#2180`–`#2186`.
10. Preserve the vector-index governance supplement and Pillar A execution policy.
11. Normalize heading levels to `##` and `###`.
12. Remove machine-specific `file:///D:/...` paths.
13. Use repository-relative paths or plain descriptions.
14. Include `## 内容摘要与规范化说明`.
15. Record `source_bytes: 8066`.
16. Leave `source_sha256` for coordinator backfill.
17. Include `content_digest: sha256:<PLACEHOLDER>`.
18. End with `## 与仓内既有登记的边界`.
19. Explicitly preserve the existing consumption register as a separate artifact.
20. Do not create a second register.

### 3.2 B — Separate signer evidence

Modify:

`08-bmcp-protocol/version-release-policy.yaml`

Both signer lists must use two distinct evidence locators.

Use:

H_OWNER:

`14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md#ruling-2-baseline`

ARCHITECTURE_OWNER:

`14-ai-development/adr/OWNER-RULING-architecture-baseline-2026-12-01.md#ruling-2-phase-2-demotion`

Preserve:

`decision_references[0].id: OWNER_RULING_20261201#2`

Preserve:

`canonical_declaration.decision_reference: OWNER_RULING_20261201#2`

Do not change the decision identity to solve the signature evidence duplication.

### 3.3 C — Strengthen checker validation

Modify:

`08-bmcp-protocol/scripts/check_version_release_policy.py`

Inside `_validate_signers`:

- Preserve current type, role, identity, date, and missing-reference validation.
- Reject duplicate non-empty `signature_ref` values within one signers list.
- Emit a stable error containing:

  `reuses the same signature evidence reference`

Do not introduce unnecessary imports.

Modify:

`08-bmcp-protocol/tests/test_version_release_policy.py`

- Change the `SIGNERS` fixture so the two signers have distinct references.
- Add a positive test proving distinct references do not produce the duplicate-reference diagnostic.
- Add a negative test proving repeated references produce the required diagnostic.
- Preserve existing missing-reference tests.
- Retain existing test behavior.

### 3.4 Repair six review contracts

The only allowed review fields are:

1. `required`
2. `status`
3. `implementation_identity`
4. `reviewer_identity`
5. `evidence_refs`
6. `blocker_reason`
7. `exception_ref`
8. `reviewed_base_sha`
9. `reviewed_head_sha`

Allowed statuses:

- `NOT_REQUIRED`
- `PENDING`
- `BLOCKED`
- `PASSED`

Identity sentinels:

- Reviewer: `NOT_ASSIGNED`
- Implementation: `NOT_AVAILABLE`

`NOT_RECORDED` is invalid.

For `PASSED`:

- Both identities must be real values.
- `evidence_refs` must contain repository-local GitHub PR, Issue, or commit links.

Historical reviewer UUIDs and historical `APPROVED` declarations do not by themselves satisfy the new evidence contract.

Use `PENDING` for all six affected manifests, with no fabricated review evidence.

Use the exact nine-field shape:

```yaml
review:
  required: true
  status: PENDING
  implementation_identity: "AI-assisted author-side implementation"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: NOT_AVAILABLE
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
```

For AID-2026-919, append the missing block.

For AID-2026-941 through AID-2026-945, replace the complete legacy five-field block.

Do not retain legacy fields such as `acceptance_authority`, `independent_review_completed`, or `approval_status` inside `review`.

### 3.5 Existing workflow repairs

Preserve the three workflow repairs already belonging to this batch.

Do not revert them or expand the work to unrelated workflows.

### 3.6 Work-item INDEX

Update:

`14-ai-development/work-items/INDEX.md`

Remove duplicate entries where required and add exactly one AID-2026-955 entry.

The row must follow the existing nine-column table format.

Use coordinator placeholders for prompt SHA, blob SHA, and byte count.

### 3.7 Register AID-2026-955

Create:

`14-ai-development/work-items/AID-2026-955/manifest.yaml`

Use:

- `work_item_id: AID-2026-955`
- `class: GATE/CI/GOVERNANCE`
- `status: DISPATCHED`
- `id_status: PROVISIONAL`
- `base_commit_sha: dae64771843548bada77024dbfbee50e9d515445`

The manifest must include:

- Scope and contract.
- Evidence.
- Documentation relationships using `implementation`, `evidence`, or `reference`.
- Session evidence.
- Implementation summary.
- Exact nine-field review block.
- Stable `OWNER_RULING_20261201` token.

The prompt snapshot must be referenced using:

`14-ai-development/work-items/AID-2026-955/prompt-v1.md`

Use `<SHA256>` and `<BLOB_SHA>` for coordinator backfill.

### 3.8 Session evidence

Create:

`14-ai-development/work-items/AID-2026-955/session-evidence.md`

Include:

- Work-record front matter.
- Actual task input reference.
- AI-visible deliverable description.
- Coordinator verification commands and supplied measured results.
- Unverified provenance and review items.
- Explicit change boundaries.

Do not invent a session UUID, original transcript, or prompt provenance.

## 4. Mandatory governance boundaries

1. Do not modify anything under `crates/`.
2. Do not modify unrelated pull requests.
3. Do not change unrelated work-item claims.
4. Do not change the existing owner-ruling consumption register.
5. Do not alter the approval status of any Owner ruling.
6. Do not treat historical reviewer UUIDs as proof of a valid review.
7. Do not claim `PASSED` without qualifying evidence.
8. Do not grow the review-contract baseline.
9. Do not alter the canonical BMCP decision ID.
10. Do not represent Phase 2 features as Phase 1 requirements.

## 5. Acceptance criteria

### Governance

- The Owner decision record exists.
- `OWNER_RULING_20261201` is grep-visible in the decision record and AID-2026-955 manifest.
- The existing consumption register remains the only consumption register.
- The decision record retains its Non-Canonical status.

### BMCP

- Both signer lists contain distinct evidence references.
- Both references resolve to distinct anchors in the decision record.
- The decision ID remains `OWNER_RULING_20261201#2`.
- Duplicate evidence references fail closed.

### Review contracts

- All six affected manifests contain exactly nine permitted fields.
- All six use truthful `PENDING` status.
- No invalid identity sentinel is introduced.
- No fabricated evidence is introduced.

### CI and documentation

- Existing workflow repairs are retained.
- INDEX has one AID-2026-955 entry.
- The new manifest passes the manifest schema checker.
- Owner governance traceability passes.
- Work-item claims pass.
- Bilingual documentation check passes.
- Release-policy checker and tests pass.
- Repository hygiene reaches zero new review-contract findings after the six repairs.

### Change boundary

No changes under `crates/`.

No changes to unrelated PRs.

## 6. Required verification commands

```bash
python scripts/ci/check_work_item_manifest_schema.py \
  --tree HEAD \
  --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json

python scripts/ci/check_owner_governance_traceability.py \
  --baseline scripts/ci/baselines/owner-governance-traceability.txt

python scripts/ci/check_work_item_claims.py \
  --base-ref origin/main \
  --head-ref HEAD \
  --repository oahcom/AiMemoryBrainArchitecture

python scripts/ci/check_bilingual_docs.py

python 08-bmcp-protocol/scripts/check_version_release_policy.py

python -m pytest \
  08-bmcp-protocol/tests/test_version_release_policy.py -q

python scripts/ci/check_repository_hygiene.py \
  --base <main> \
  --head <head>

cargo fmt --all -- --check
```

Record actual exit codes and outputs. Do not replace unexecuted checks with PASS claims.

## 7. Delivery

Deliver the complete A/B/C repair batch, six review-block replacements, AID-2026-955 four-piece work-item documentation, and INDEX row.

Preserve the supplied measured verification results accurately.

The coordinator performs mechanical application, prompt hash calculation, blob pinning, and final commit verification.
