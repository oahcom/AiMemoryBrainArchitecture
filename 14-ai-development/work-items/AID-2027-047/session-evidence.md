---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-047

## Session role / use case

Close the Work Item evidence gap on PR #2884 for Issue #2857. The session independently checked the live PR, current base/head, historical CI jobs and logs, work-item schema, open PR declarations, and authoritative AID claim refs. It registered a unique Work Item ID, created its immutable claim ref bound to PR #2884, and prepared the evidence package and PR-body declaration. This is governance/evidence packaging only; it does not change runtime code or merge the PR.

implementing_ai_session: 6b1517ba-cb90-83ec-83eb-04fa741e3cc2

## Actual AI input

The actual task prompt is preserved in 14-ai-development/work-items/AID-2027-047/prompt-v1.md. The user requested a P0-2857-A2 closeout for PR #2884: independently inspect live repository and CI evidence; select an unused AID numbered at least AID-2027-020; author a schema-conformant manifest, prompt snapshot and session evidence; record the actual conversation ID and issue reference #2857; calculate prompt SHA-256, byte count and Git blob SHA; add the Work Item ID to the PR's field block; inspect the Work item ID claim job rather than infer its failure cause; and report the resulting head, diff, checks and six-question self-review. The user explicitly prohibited merge and modifications to crates/**, benchmarks/**, release-train integration/drift scripts, 00-governance/**, .github/**, and the main required-context configuration.

- Work Item ID: AID-2027-047
- Pull Request: #2884
- Issue: #2857
- Repository: oahcom/AiMemoryBrainArchitecture
- Base Branch: release/2026-12-06
- Base Commit SHA: 8f72263e960dc8bb8272cc297d2d6e3567e1c9ea
- PR head before evidence packaging: 575ddf3212b0b5757b9f97cfbbecb88ddc8f4aa0
- Prompt snapshot path: 14-ai-development/work-items/AID-2027-047/prompt-v1.md
- Prompt SHA-256: 654e7319d44e58083cb66dd24768c721a60b99600d6a04a502cb46bb01632dfa
- Prompt bytes: 3485
- Prompt Git blob: ab540cbf7f63dfdead0f5d346d418a51145eafcf

## AI-visible output

Live GitHub inspection returned PR #2884 as OPEN and MERGEABLE on base release/2026-12-06, with head feat/2857-pure-arch-guard at 575ddf3212b0b5757b9f97cfbbecb88ddc8f4aa0. The prompt's earlier 4798734... head was stale and was not used as the mutation base.

All 53 open PR search results were inspected for AID-2027 identifiers. AID-2027-020 was rejected because its immutable refs/heads/aid-claims/AID-2027-020 already exists but is malformed, not because those three PRs actively declared it. The active Work Item ID fields in the open-PR scan showed PR #2878 describing a prior AID-2027-020 claim as reassigned, PR #2864 declaring AID-2027-038 and noting AID-2027-020 was occupied by a parallel stream, and PR #2874 declaring AID-2027-023. The live claim-ref inventory contained AID-2027-001 through AID-2027-021 (with gaps) and AID-2027-027, -036, -038, -043, -044, -045 and -046; AID-2027-047 was absent. No active Work Item ID field in the open PR scan declared AID-2027-047. The authenticated GitHub login was oahcom.

AID-2027-047 was allocated through the create-only branch ref aid-claims/AID-2027-047. Its immutable record binds pull_request_number 2884 and source_branch feat/2857-pure-arch-guard, with issue_number null because the PR does not declare a closing keyword for #2857. The claim ref points to commit 959891f71329a7a9ba08b7104de1c9b684c308f7; the record was read back from GitHub and its blob SHA is c587ec5055938239883a2b990be583ea63c87cbc.

The Session Evidence job log for PR #2884 reported that the PR body lacked a Work Item ID field and contained no AID identifier. The Work item ID claim job reported NOT_APPLICABLE (checked=0, claim_refs=346, violations=0), not a duplicate-ID violation. The #2876 claim job also reported NOT_APPLICABLE; its self-test log contains expected negative fixtures, not a real PR claim collision.

Prompt byte measurements were independently repeated on the remote node: SHA-256 654e7319d44e58083cb66dd24768c721a60b99600d6a04a502cb46bb01632dfa; 3485 bytes; Git blob ab540cbf7f63dfdead0f5d346d418a51145eafcf. The final evidence package contains the manifest, this session-evidence document, and the prompt snapshot. The Work Item index is synchronized because the repository renderer derives one index row for every AID manifest directory.


Local validation was run against the candidate worktree. Individual manifest validation via scripts.ci.check_work_item_manifest_schema.validate_text returned an empty findings list (exit 0). scripts/ci/check_work_item_documentation_links.py exited 0; scripts/render_work_item_index.py --check exited 0; and scripts/check_document_management.py --require-changed origin/release/2026-12-06 exited 0. The broad legacy workspace schema command exited 1 because it reports 117 pre-existing non-AC4 schema findings: the release base had 415 manifests / 298 compliant / 117 findings, and the candidate workspace has 416 / 299 / 117. The newly added AID-2027-047 manifest is among the compliant manifests and does not increase the legacy finding count.

The first CI cycle for evidence commit 262b33ee4e7fa51cfe1adb075439da81d04662fc produced these verified outcomes: Work item ID claim run 47633679608 succeeded; Work Item manifest schema (read-only baseline), Work Item registry validator, Prompt-to-commit trace, Session identity ratchet, and the listed architecture/test canaries succeeded. Repository hygiene run 47633697080 failed with REVIEW_NODE_MISSING for this manifest; the finding was corrected by adding the required review mapping with status PENDING and explicit unassigned identities. The review state is intentionally PENDING and does not claim reviewer approval.

The official projection-repair command scripts/ci/claim_work_item.py --id AID-2027-047 --pull-request 2884 --repository oahcom/AiMemoryBrainArchitecture --repair-projection exited 0. The work-item-claims ledger now contains AID-2027-047, PR #2884, and reservation ref SHA 959891f71329a7a9ba08b7104de1c9b684c308f7; the B ledger commit is 72f2dbf42dfc3f32860fddee93de876b40a93e. Re-running the local full Work-item uniqueness checker no longer reports a projection-incomplete finding for AID-2027-047.

The dedicated Work-item claim uniqueness job (run 47633679766, job 146031760577) initially failed on the pre-existing AID-2027-020 claim ref at commit efafff2f6cd35cf0343b7fd4f37140f98ecd9643. The canonical scripts/ci/aid-claims/records/AID-2027-020.yaml and attestations/AID-2027-020.yaml paths are both absent; the actual tree entry contains carriage-return characters in its path. No System A ledger row exists, and the active Work Item ID fields in the open-PR scan do not claim AID-2027-020. Under the repository's R14/R15 orphan handling, the exact immutable tip was pinned in scripts/ci/baselines/aid-claim-orphan-refs.txt and the PR body now carries the fixed Work Item ID claim disposition declaration. The claim ref itself was not deleted, rewritten, released, transferred, or abandoned. After this exact-tip pin and the AID-2027-047 B projection, the local full Work-item uniqueness checker exited 0; the final GitHub CI rerun is still pending.

The Session Evidence self-tests for base and head passed in run 47633679552. Its main Session Evidence job had not completed at the time this evidence revision was prepared; the subsequent head's CI verdict must be read from the final run rather than inferred from those self-tests.
