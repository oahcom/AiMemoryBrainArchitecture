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

implementing_ai_session: 6b15b378-9a28-83ee-ba99-49970dda6bb5

This session executes the architecture convergence work for Issue #1866 and PR #2849:
Fact/Claim identity, immutable revision binding, Evidence and Provenance independence, and
Principal/Actor/Scope ownership across the root, English and Simplified Chinese domain-model
documents.

The work is limited to documentation and repository-native evidence. It does not authorize
production implementation, governance policy changes, or historical approval-record modification.

## Actual AI input

The executed prompt is snapshotted byte-for-byte in `prompt-v1.md`.

- source: the originating session record of `6b15b378-9a28-83ee-ba99-49970dda6bb5`
- bytes: 5217
- sha256: 4a2143d802da8e7defb5f759df8c062588784c94f691a725781065b4498161bc
- git blob: 052a755261ec63a8cf3b59d95b0f08c0f0dcc536

The snapshot was copied from the session record without editing, summarising or re-typing, and the
recorded digest and byte count are computed from the committed bytes.

## AI-visible output

The convergence review established these decisions:

1. Fact and Claim are separate canonical identities.
2. Every FactRevision references one or more exact immutable ClaimRevisionRef values (1:N).
3. Evidence independence requires source identity and lineage analysis.
4. Provenance strict-DAG semantics remain OPEN.
5. Principal, Actor and Scope are distinct identities.
6. Memory ownership is assigned to one explicit ownership Scope.
7. Additional Scope references express applicability constraints.
8. I/H authoritative Principal and workload binding remains OPEN.
9. Historical Approved metadata must be preserved under Rule L1.
10. No physical schema, production API or implementation acceptance is inferred from these
    documentation changes.

## CI evidence

### Fact/Claim cardinality convergence

16 body replacements aligned the root, English and Simplified Chinese documents on the V3
`FactRevision -> ClaimRevision` 1:N relationship, and one explicit 1:N sentence was added.

The sentence at `02-domain-model/core-entities.md:132` is preserved verbatim because the
AID-2026-345 carrier data pins that exact path and line; the 1:N statement for the same section
is carried on the following line instead. `scripts/ci/aid_2026_345_carrier_validation.py`
returns `AID-2026-345 CARRIER CHECK PASS`.

### Required contexts

Observed head: `3e9a38759a7aa159d00a3ba052d4bc69c6c2eec5`.

The six contexts pinned in `scripts/ci/config/main-required-contexts.json` pass:
`BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`,
`crate-layering`, `rt-gates` and `rust-workspace-test`. `Session Evidence` also passes.

### Repository hygiene

Run: 47643287496.

The only finding is `'14-ai-development/work-items/AID-2026-1013/manifest.yaml':
REVIEW_NODE_NOT_MAPPING`. The check reports `review_contract_base_findings=1` and
`review_contract_head_findings=1` with `baseline_growth=0`, so the base tree and this head tree
carry the same single finding. `scripts/ci/baselines/review-contract.txt` holds no entries and the
ratchet rule permits it to shrink only, so this is a post-freeze regression in an untouched work
item and is not repaired here.

### Work-item claim uniqueness

Run: 47643287572.

The gate reports `CLAIM_INVALID` for `refs/heads/aid-claims/AID-2027-020` (`efafff2f`) and
`refs/heads/aid-claims/AID-2027-063` (`508f60f2`): neither commit carries `records/` or
`attestations/`. Running the same gate with `--base` and `--head` both set to the origin/main tip
`40afc35eb83761aa0f64dac893198bb064542a49` reproduces both violations with `introduced=0`, so the
failure exists independently of this branch.

### Test reachability canary

Run: 47643287611.

The required `Test reachability` context passes. The canary workflow additionally runs
`test_release_train.py`, `test_release_train_integration.py`, `test_claim_issue.py` and
`test_release_approval.py`; this branch changes 18 files, none under `scripts/`, so any self-test
failure there is inherited and is not repaired within this documentation-only PR.

### GOV-DOC-002

Run: 47643287572.

A detached worktree at the origin/main tip reproduces
`scripts/ci/check_approved_status_provenance.py --baseline-base 40afc35eb83761aa0f64dac893198bb064542a49`
exiting 1 with four pre-existing `APPROVED_WITHOUT_PROVENANCE` findings. This branch adds twelve
changed-document findings because the four root, four English and four Simplified Chinese domain
model documents are Approved and carry no approval record. Historical Approved decisions cannot be
rewritten under Rule L1 and `09-security-governance/approval-records/` is outside the authorized
scope, so no GOV-DOC-002 PASS is asserted.

## Verification boundary

The GitHub workflow logs establish the CI outcomes stated above. They do not establish Owner
approval, independent review, or successful PR merge. No production implementation or release
acceptance is claimed.
