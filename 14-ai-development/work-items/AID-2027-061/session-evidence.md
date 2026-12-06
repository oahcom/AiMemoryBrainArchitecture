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
      last_verification_note: "The prompt snapshot SHA-256 and UTF-8 byte count were measured from the committed prompt-v1.md bytes; source provenance remains NOT_VERIFIED and the implementing session reference remains NOT_RECORDED."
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
- Implementing AI session identifier: NOT_RECORDED (the original platform session identifier was not captured in the evidence record and cannot be independently recovered from the operator-supplied reference)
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

1. GitHub PR #2865 was read directly through GitHub MCP.
   - Remote PR state: Open, non-Draft.
   - Remote head: `bd042b83be12d42c1f1e20c0c3a004d01a915860`.
   - Remote base: `40afc35eb83761aa0f64dac893198bb064542a49`.
   - Remote changed-file count at read time: 9.
   - The remote changed-file list still included the three Principal/Actor/Authorization paths. The operator reports that the local branch has restored all three to `origin/main`; this local change has not yet been pushed and is not reflected in GitHub readback.

2. PR #2874 was read directly.
   - Its changed-file count is 5.
   - It changes the two Principal/Actor/Authorization mirrors under `docs/en` and `docs/zh-CN`, plus three AID-2027-023 work-item files.
   - It does not currently list the root Principal source as a changed path.
   - The operator's ownership instruction assigns the root Principal and the full #1136 axis to M08; PR #2865 does not claim #1136 closure.

3. The `main-required-contexts.json` file was read.
   - Its latest inventory is effective from 2026-12-04.
   - It lists six contexts, but that list differs from the operator-reported current platform list: the file includes `rust-workspace-test` and does not include `Bilingual docs coverage (ratchet)`.
   - The file does not list `GOV-DOC-002 metadata checks`.
   - The GitHub MCP tool set available in this session does not expose a live branch-protection/ruleset read action. The actual platform-required context set is therefore NOT independently verified here.

4. The AID-2026-109 manifest and session-evidence document were read as templates.
   - The manifest's `session_evidence` entry uses `role`, `issue_refs`, `implementing_ai_session`, `executed_prompt_snapshot_file`, `executed_prompt_sha256`, `executed_prompt_bytes`, `executed_prompt_provenance`, `session_reference_status` and `session_evidence_ref`.
   - This record follows that field shape and does not invent a session identifier or prompt hash.

5. The current PR diff was read.
   - It showed the Forget Phase 3.6 D Fence target/projection addendum and the Scope Phase 3.6 aggregate-disclosure addendum.
   - The English root and `docs/en` addendum content is intended to be byte-identical.
   - The original three-path Scope wording is replaced in the companion proposal by explicit Owner-selected Option B / path (3).

## F-02 disposition

The operator supplied a local self-test result of `425/426; 1 skipped`. The sole failure reports a stale wording/status mismatch for the Forget and Scope canonical documents because this PR changed those documents to Draft.

The selected resolution is to restore the six existing root/EN/ZH-CN Forget and Scope documents byte-for-byte to base and move the addenda to six new companion files. Each companion is Non-Canonical, Informative and Draft. No current canonical approval record is altered or fabricated.

This is selected to remove the PR-introduced canonical-status self-test failure. The result must still be verified by rerunning the self-test on the final branch; no pass is claimed in this record.

## F-01 and #1128 direction

- F-01: D remains the sole logical Forget Fence authority. Storage/Consistency is responsible for physical persistence and backup/restore custody and must validate restore candidates against an independent monotonic witness outside the D Fence rollback domain. Missing, stale, rolled-back, unauthenticated, unavailable or mismatched witness evidence fails closed. A reproducible old-snapshot-after-newer-Forget fault-injection test is required. No implementation or test pass is claimed.
- #1128: Owner-selected Option B / convergence path (3) is the sole current direction for this work item. Paths (1) and (2) are unselected alternatives and must not be used as its implementation basis. Partial projections filter all Claim-dependent aggregate fields and use separate projection identity/digest. Scope derives from I-validated authorization and is not itself authorization.

## M08 ownership boundary

M08 owns the Principal/Actor/Authorization axis. PR #2874 currently changes the two English and zh-CN Principal mirrors. The root Principal source and the full #1136 axis are handed to M08 for coordinated treatment. PR #2865 excludes all Principal files and does not claim to close #1136.

## AI-visible output

NOT_RECORDED

The complete response from the original implementing session was not captured as a durable transcript or output artifact. Only the factual summary in this record remains; no transcript is reconstructed or fabricated.

## AI-visible output limitations

- No repository file was written, committed or pushed by this session.
- No PR body was changed.
- No CI workflow was rerun.
- No exact-head CI success is claimed.
- The local six-file restoration is operator-reported and has not yet been read back from the remote PR.
- The prompt snapshot source file is operator-supplied; its contents and hash have not been independently read from the Windows path in this session.
- No Owner approval, domain-owner acceptance, implementation conformance, physical erasure or Global Forget Completion is claimed.
- The Round 1 reviewer result is operator-supplied; direct SMC session readback was not established.

## Pending verification

1. Commit/push the local six-file restoration and six companion documents.
2. Read back PR #2865 changed filenames and verify that its security-document scope is exactly the six companion files.
3. Commit the AID-2027-061 manifest, session evidence and exact prompt snapshot.
4. Run `sha256sum` and `wc -c` on `executed-prompt-snapshot.md`; replace `7bf58b2d00afd58331f200bba36502f8a969bbb49176d2fdd209cfa91d550a00` and `5255` in the manifest and this document with observed values.
5. Run the GOV-DOC-002 self-test on the final branch and record the observed result.
6. Run the final exact-head CI set and retain run/job identifiers and terminal results.
7. Obtain independent review and the applicable D, Storage/Consistency and I Owner acceptance.
