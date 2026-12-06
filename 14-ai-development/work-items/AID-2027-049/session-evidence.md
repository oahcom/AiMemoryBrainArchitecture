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

implementing_ai_session: ses_db566e82cffeKzqOG2KDNk36SF

This session executes the architecture convergence work for Issue #1866 and PR #2849:
Fact/Claim identity, immutable revision binding, Evidence and Provenance independence, and
Principal/Actor/Scope ownership across the root, English and Simplified Chinese domain-model
documents.

The work is limited to documentation and repository-native evidence. It does not authorize
production implementation, governance policy changes, or historical approval-record modification.

## Actual AI input

The executed prompt is snapshotted byte-for-byte in `prompt-v1.md`.

- source: the originating session record of `ses_db566e82cffeKzqOG2KDNk36SF`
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

### Repository hygiene

PR run: 47624325894.

The PR body contained an invalid path claim: `scripts/check_line_endings.py`. The actual repository
path is `scripts/ci/check_line_endings.py`. This is a PR description defect, not a source-code
defect.

### Session Evidence

PR run: 47624325953.

The validator reported: `MISSING: Issue #1866: undeclared historical Issue must use
LEGACY_UNDECLARED and N/A`. Issue #1866 was created on 2026-11-30, before the 2026-12-04 policy
effective date, so the PR mapping now declares it as a legacy undeclared Issue.

### Test reachability canary

Main baseline run: 47512048185. PR run: 47624325999.

Both runs fail in the same unchanged test `test_noop_rerun_keeps_already_released_today_branch_locked`
with the same unexpected `timeout` keyword argument TypeError in `local_remote_run()`. This is
recorded as a pre-existing failure and is not repaired within this documentation-only PR.

### GOV-DOC-002

Main baseline run: 47512048466. PR run: 47624325895.

The baseline already contains four pre-existing provenance findings. The PR additionally produces
twelve changed-document findings. The historical Approved decisions cannot be rewritten under Rule
L1, and the approval-record directory is outside the authorized scope. No GOV-DOC-002 PASS is
asserted.

## Verification boundary

The GitHub workflow logs establish the CI outcomes stated above. They do not establish Owner
approval, independent review, or successful PR merge. No production implementation or release
acceptance is claimed.
