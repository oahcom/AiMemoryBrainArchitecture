---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2027-061 session evidence and executed prompt snapshot"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The prompt snapshot SHA-256 and UTF-8 byte count were measured from the committed prompt-v1.md bytes; source provenance remains NOT_VERIFIED. The active convergence-authoring session is recorded below; the earlier initial-drafting session identifier was not captured and remains NOT_RECORDED."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "AID-2027-061 session evidence record"
    canonical_scope_id: "ai-development/aid-2027-061-session-evidence"
    canonical_scope_keywords:
      - session-evidence
      - work-item
      - security-governance
      - pr-2865
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-061 session evidence

- Work Item: AID-2027-061
- Tracking Issue: #1872
- Pull Request: #2865
- Role: CORRECTOR
- Date: 2026-12-06
- Attribution: user-authorized operator (delegated by account owner)
- Implementing AI session identifier (historical session; earlier revision only): `6b15a721-2e40-83ee-8844-46d1390ca17c` (RECORDED; independent session readback retrieved a transcript describing an earlier Option C revision at PR head `92e60c2a457073fc0cc07b43078c59a0cae8c153`. This transcript is NOT evidence for the frozen Option B text at PR HEAD `2342107159c22a8d4594316b47495c2a9f3157e8`.)
implementing_ai_session: 6b15a721-2e40-83ee-8844-46d1390ca17c
- Earlier initial-drafting AI session identifier: NOT_RECORDED (it was not captured; no historical UUID is inferred or fabricated)
- Executed prompt source: `D:\code\chatgpt-session-ops\prompts\1872-arch-09-convergence-07.md`
- Snapshot repository path: `14-ai-development/work-items/AID-2027-061/prompt-v1.md`
- Snapshot SHA-256: `7bf58b2d00afd58331f200bba36502f8a969bbb49176d2fdd209cfa91d550a00`
- Snapshot UTF-8 bytes: `5255`
- Snapshot provenance: NOT_VERIFIED (the committed snapshot bytes were measured, but the original external source file was not independently available for byte-for-byte comparison)
- Round 1 independent reviewer reference: `conversation:6b1527e7-25f4-83ee-8872-e5ab35e67b93` (acct6; reviewer result supplied by the operator; direct session readback NOT_VERIFIED)

## Session role / use case

This session prepared a corrective documentation and evidence plan for the Round 1 independent review findings on PR #2865.

The corrective direction is to preserve the six existing canonical/root/EN/ZH-CN Forget and Scope files at their base versions, and move the new Phase 3.6 Forget anti-rollback and Scope Option B material into six new Non-Canonical, Informative, Draft companion documents.

The work-item package records the prompt snapshot supplied by the operator, the ownership boundary with M08, and the exact distinction between document requirements, Owner direction, formal acceptance, implementation and runtime conformance.

## Actual AI input

The exact executed prompt snapshot is not reproduced in this evidence document. It is stored byte-for-byte from the operator-supplied file:

`D:\code\chatgpt-session-ops\prompts\1872-arch-09-convergence-07.md`

at:

`14-ai-development/work-items/AID-2027-061/prompt-v1.md`

The committed snapshot SHA-256 and byte count were measured from the local file bytes and match the manifest. The original external source file was not independently available for byte-for-byte comparison, so source provenance remains NOT_VERIFIED.

## AI-visible repository observations

1. GitHub PR #2865 was read directly through GitHub MCP before this corrective commit.
   - Remote PR state: Open, non-Draft; head branch: `docs/arch-09-security-convergence-1872`.
   - At that readback, the PR reported 10 changed files and `mergeable=true`.
   - The changed-file list comprised the six companion documents, the AID-2027-061 manifest and session evidence, the immutable prompt snapshot, and the generated work-item index.
   - This evidence deliberately does not freeze a HEAD SHA; the live PR is the source of truth for the current head and its CI runs.

2. Prompt/work-item continuity was verified from the committed snapshot.
   - The immutable `prompt-v1.md` contains the historical instruction assigning the work to `AID-2027-048`.
   - The work was subsequently carried forward/reassigned and registered as `AID-2027-061`; the current manifest and this evidence record disclose that relationship.
   - The snapshot is not edited or retroactively relabeled. Its recorded SHA-256 and UTF-8 byte count remain unchanged; source provenance remains `NOT_VERIFIED`.

## Work-item ID registration verification

- The authoritative A allocation exists at `refs/heads/aid-claims/AID-2027-061` with claim commit `fb3fe313fa76c933d19de7484265359b43162a35`. Its immutable record binds `AID-2027-061` to PR #2865, branch `docs/arch-09-security-convergence-1872`, and manifest `14-ai-development/work-items/AID-2027-061/manifest.yaml`.
- The B projection exists in `refs/heads/work-item-claims` at registry commit `9ecc71701ab4fe4ffafee8c96eba5691b94082ab`; its `AID-2027-061` row points to the same A claim ref and commit SHA.
- The repository's authorized idempotent repair command was executed from an isolated temporary worktree: `python3 scripts/ci/claim_work_item.py --id AID-2027-061 --pull-request 2865 --repository oahcom/AiMemoryBrainArchitecture --source-branch docs/arch-09-security-convergence-1872 --repair-projection`. Result: `CLAIMED AID-2027-061; existing A authority; B projection updated` (exit 0). The existing matching A ref was not recreated or modified.
- A read-only census of `refs/heads/aid-claims/*` observed `AID-2027-065` as the maximum registered identifier at `2026-12-07T10:09:40Z`; the manifest records that observation separately from the original claim timestamp.

3. The work-item record preserves the M08 ownership boundary.
   - M08 owns the Principal/Actor/Authorization axis.
   - PR #2865 excludes Principal files and does not claim to close #1136.

4. Session history and evidence limits remain explicit.
   - Session identifier `6b15a721-2e40-83ee-8844-46d1390ca17c` remains recorded, but its retrieved transcript describes an earlier Option C revision at PR head `92e60c2a457073fc0cc07b43078c59a0cae8c153`; it is NOT evidence for the frozen Option B text at PR HEAD `2342107159c22a8d4594316b47495c2a9f3157e8`.
   - The earlier initial-drafting session identifier was not captured and remains `NOT_RECORDED`; no historical UUID is inferred.
   - The Round 1 reviewer reference was operator-supplied; direct session readback was not established by the original evidence.
   - No session identifier, Owner approval or external prompt-source provenance is inferred.

## F-02 disposition

The six existing canonical/root/EN/ZH-CN Forget and Scope documents remain outside this corrective change. The six companion documents remain Non-Canonical, Informative and Draft. This update does not fabricate approval or claim a new self-test result.

## F-01 and #1128 direction

- F-01: D remains the sole logical Forget Fence authority. For generation N+1, D durably commits first, then the independent witness durably advances and acknowledges that exact D checkpoint. Until acknowledgement, Forget remains pending and protected reads/recovery remain fail-closed. A crash in the gap requires quarantine and reconciliation against recoverable D-authoritative commit evidence plus the independent witness; generation comparison alone is insufficient. The required fault-injection case restores an older snapshot after a successful D commit but before witness acknowledgement. No implementation or test pass is claimed.
- #1128: Owner-selected Option B / convergence path (3) is the sole current direction for this work item. Paths (1) and (2) are unselected alternatives and must not be used as its implementation basis. Partial projections filter all Claim-dependent aggregate fields and use separate projection identity/digest. Scope derives from I-validated authorization and is not itself authorization.

## M08 ownership boundary

M08 owns the Principal/Actor/Authorization axis. PR #2874 currently changes the two English and zh-CN Principal mirrors. The root Principal source and the full #1136 axis are handed to M08 for coordinated treatment. PR #2865 excludes all Principal files and does not claim to close #1136.

## AI-visible output

NOT_RECORDED

The complete response from the original implementing session was not captured as a durable transcript or output artifact. Only the factual summary in this record remains; no transcript is reconstructed or fabricated.

## AI-visible output limitations

- The three in-scope files in this corrective update are committed through GitHub MCP directly to the PR branch; no local `git push` is used.
- The PR description is updated to remove the stale historical HEAD SHA and avoid duplicating a drifting live HEAD value.
- No CI workflow is rerun by this session; exact-head CI results remain pending until observed on the live PR head.
- The immutable prompt snapshot is preserved; its external source provenance remains `NOT_VERIFIED`.
- The session identifier `6b15a721-2e40-83ee-8844-46d1390ca17c` is recorded, but independent readback shows that its transcript describes an earlier Option C revision at PR head `92e60c2a457073fc0cc07b43078c59a0cae8c153`. It is not evidence for the frozen Option B text at PR HEAD `2342107159c22a8d4594316b47495c2a9f3157e8`. The earlier initial-drafting session remains `NOT_RECORDED`; `review.status` remains `PENDING`.
- No Owner approval, domain-owner acceptance, runtime implementation/conformance, physical erasure or Global Forget Completion is claimed.
- The Round 1 reviewer result remains operator-supplied; direct session readback is not newly established here.

## Pending verification

1. Observe the exact-head required-context and non-required workflow results on the live PR head; record only returned run/job identifiers and terminal results.
2. Obtain independent review of the final PR head.
3. Obtain the applicable D, Storage/Consistency and I Owner acceptance.
4. Implement and execute the separately required anti-rollback fault-injection and partial-Scope regression tests in their authorized implementation workstreams; this documentation PR does not claim those results.
