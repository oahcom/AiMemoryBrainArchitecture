---
document_metadata:
  domain: ai-development
  role: review-report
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
        - "14-ai-development/work-items/AID-2026-415/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-415/review-r12-prompt.md"
        - "14-ai-development/work-items/AID-2026-415/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The independent r12 report is archived as supplied. Its verdict and findings are preserved as the reviewer's reported conclusions; repository facts and underlying evidence remain subject to independent verification."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Preserved independent r12 exact-head review report for AID-2026-415 and PR #1740."
    canonical_scope_id: "ai-development/aid-2026-415-r12-review-report"
    canonical_scope_keywords:
      - "AID-2026-415"
      - "PR #1740"
      - "r12 exact-head review"
      - "BLOCKED"
      - "F-04"
      - "F-08"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Archival note

This file preserves the independent r12 exact-head review report.

Review session: `6b0d10cb-1498-83ec-a693-1a9bb01c39ce`

Review generation: `r12`

Requested review base:
`ef47699acf11782a677050aec3183234a44dc971`
Requested review head:
`ce73eba3737446ee55cff91afd9f2448ef20d9b7`

Reported verdict: `BLOCKED`

Reported findings: `F-04` through `F-08`

The archival note above is repository-maintained metadata.
It is not part of the independent reviewer's original report.

The original report begins immediately below the separator.
Its wording, structure, findings, verdict, and reviewer statements
must be preserved without modification.

No Owner commentary, correction, interpretation, or retrospective
approval may be inserted into the original report body.

The review report is evidence of the independent review outcome.
It does not authorize a merge, grant an exception, ratify PR #1617,
authorize rollback, or make the proposed post-merge disposition
effective.

---

# Original independent r12 review report

# Independent Exact-Head Review r12 — AID-2026-415 / PR #1740

<badge color="danger">BLOCKED — MERGE-ELIGIBILITY VIOLATION</badge>

**Critical finding: PR #1740 is no longer OPEN.**

The live GitHub retrieval returned the following:

| Field | Independently observed |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| PR | #1740 |
| Title | `fix(governance): archive r11 and record third external merge for AID-2026-415` |
| State | `closed` |
| Merged | `true` |
| Draft | `false` |
| Recorded base | `ef47699acf11782a677050aec3183234a44dc971` |
| Current API base SHA | `ef47699acf11782a677050aec3183234a44dc971` |
| Reviewed head | `ce73eba3737446ee55cff91afd9f2448ef20d9b7` |
| Current API head SHA | `ce73eba3737446ee55cff91afd9f2448ef20d9b7` |
| Merge commit | `733d7ab72518d62026a7f310b45260f23819a5ad` |

Both review coordinates match exactly. However, the PR's live state violates the explicit instruction that PR #1740 must remain OPEN.

The GitHub event history independently records a `merged` event attributed to `oahcom`, with the merge commit above. This is an observed repository event, not authorization supplied by this review.

**Finding F-04 — BLOCKING:** PR #1740 was merged before this review could establish merge eligibility. This review cannot retroactively authorize or ratify that merge. No rollback, revert, or corrective merge is authorized here.

Importantly, the exact-head review remains meaningful as an assessment of the designated commits, but it must not be represented as pre-merge approval.

The review also establishes an important distinction about CI: the latest required-context results are green, but the raw GitHub check history contains an earlier failure on the very same reviewed SHA.

- Raw check runs: 28.
- Distinct expected contexts: 24.
- Latest results across the 24 expected contexts: 24 successful.
- Earlier `Session Evidence` result: failure at `2026-11-30T05:50:26Z`.
- Successful rerun: `2026-11-30T05:54:48Z`.
- Both results reference `ce73eba3737446ee55cff91afd9f2448ef20d9b7`.

The r11 historical failure is independently corroborated too: on `d817bfd873de163b2ec933f0698d3787d3a0d620`, GitHub recorded `Work item ID claim` as failed and `Work-item claim uniqueness` as successful.

There is also an unresolved historical-evidence limitation: the two specified claim commit objects are retrievable, but the current GitHub reference API does not return either `refs/heads/aid-claims/AID-2026-383` or `refs/heads/aid-claims/AID-2026-415`. This prevents certifying their current live ref bindings. It does not establish that PR #1740 changed or deleted those refs.

## Complete archival report

<text color="secondary" size="xs">Target: `14-ai-development/work-items/AID-2026-415/review-r12-exact-head.md`</text>

---
# Independent Exact-Head Review r12
## AID-2026-415 / PR #1740

**Verdict: BLOCKED**

**Review session identifier:** NOT_AVAILABLE  
**Observation timestamp:** 2026-11-30T05:59Z (UTC, minute precision)  
**Repository:** oahcom/AiMemoryBrainArchitecture  
**PR:** #1740  
**Review type:** Independent exact-head governance review  
**Review status:** Post-merge assessment; not a pre-merge approval

---

## 1. Review identity and authority

This review independently examines the designated PR coordinates, repository records, GitHub API observations, Git objects, check runs, and applicable validation implementations.

The reviewer is not the implementation agent, PR author, repository Owner, or an advocate for merging.

No externally verifiable r12 session UUID was available. No session identifier has been invented.

This review has no authority to:
- Merge or close PR #1740.
- Approve AID-2026-415.
- Sign or activate the proposed disposition.
- Modify historical claims.
- Retroactively ratify any external merge.
- Authorize rollback or revert.

The review verdict is an assessment, not a GitHub action or governance signature.

## 2. Immutable review coordinates

| Field | Value |
|---|---|
| Repository | oahcom/AiMemoryBrainArchitecture |
| PR | #1740 |
| Branch | gov/aid-2026-415 |
| Recorded base | `ef47699acf11782a677050aec3183234a44dc971` |
| Reviewed head | `ce73eba3737446ee55cff91afd9f2448ef20d9b7` |

The exact comparison API independently recognized both commit objects.

Comparison result:
- Status: `ahead`
- Ahead: 18 commits
- Behind: 0 commits
- Merge base: `ef47699acf11782a677050aec3183234a44dc971`

No replacement coordinates were substituted.

## 3. Live PR API observation

Source: GitHub PR API, PR events API, and current main commit API.

Observation timestamp: `2026-11-30T05:59Z` (minute precision).

| Property | Observed value |
|---|---|
| PR state | `closed` |
| Draft | `false` |
| Merged | `true` |
| Current base SHA | `ef47699acf11782a677050aec3183234a44dc971` |
| Current head SHA | `ce73eba3737446ee55cff91afd9f2448ef20d9b7` |
| Merge commit | `733d7ab72518d62026a7f310b45260f23819a5ad` |

Coordinate comparison:

- Recorded base matches current API base: YES.
- Reviewed head matches current API head: YES.

The GitHub event history records:

- Event: `merged`
- Actor: `oahcom`
- Timestamp: `2026-11-30T05:57:36Z`
- Commit: `733d7ab72518d62026a7f310b45260f23819a5ad`

The current main branch tip is the same merge commit.

**FINDING F-04 — BLOCKING**

PR #1740 was merged before this independent review established merge eligibility.

This event violates the explicit review boundary requiring PR #1740 to remain OPEN.

The observed event is not retroactively authorized by this report. No rollback, revert, or corrective merge is authorized.

## 4. Exact diff scope

Source: GitHub compare API using the exact recorded base and reviewed head.

The comparison returned exactly four changed files:

| File | Status | Additions | Deletions |
|---|---|---:|---:|
| `14-ai-development/work-items/AID-2026-415/evidence.md` | Modified | 87 | 1 |
| `14-ai-development/work-items/AID-2026-415/post-merge-disposition.md` | Modified | 28 | 0 |
| `14-ai-development/work-items/AID-2026-415/review-r11-exact-head.md` | Added | 1103 | 0 |
| `14-ai-development/work-items/AID-2026-415/review-r11-prompt.md` | Added | 560 | 0 |

No other changed path was returned.

Specifically:
- `manifest.yaml` was not changed.
- `INDEX.md` was not changed.
- No unrelated work-item manifest was changed.
- No claim-ledger file was changed.
- No validator or workflow implementation was changed.
- No generated binary artifact was reported.
- No deletion or rename was reported.

The exact comparison establishes that the INDEX synchronization did not modify or remove unrelated registry rows.

The four-file scope is independently verified for the designated base/head pair.

## 5. Required-check inventory

Source: GitHub commit check-runs API.

Reviewed SHA for every listed result:

`ce73eba3737446ee55cff91afd9f2448ef20d9b7`

The API returned 28 raw check runs, including reruns. The 24 expected context names were reconciled as follows.

| # | Required context | Final result |
|---:|---|---|
| 1 | audit | SUCCESS |
| 2 | Bilingual docs coverage | SUCCESS |
| 3 | BMCP conformance suite | SUCCESS |
| 4 | BMCP protocol index | SUCCESS |
| 5 | Branch freshness vs base | SUCCESS |
| 6 | GOV-DOC-001 | SUCCESS |
| 7 | GOV-DOC-002 | SUCCESS |
| 8 | Markdown link integrity | SUCCESS |
| 9 | Prompt-to-commit trace | SUCCESS |
| 10 | Repository hygiene | SUCCESS |
| 11 | Rust clippy | SUCCESS |
| 12 | Rust doctests | SUCCESS |
| 13 | Rust format | SUCCESS |
| 14 | rust-workspace-test | SUCCESS |
| 15 | Schema non-empty audit | SUCCESS |
| 16 | Session Evidence | SUCCESS |
| 17 | Session Evidence self-test (base) | SUCCESS |
| 18 | Session Evidence self-test (head) | SUCCESS |
| 19 | Session identity preflight | SUCCESS |
| 20 | Session identity ratchet | SUCCESS |
| 21 | Work item ID claim | SUCCESS |
| 22 | Work Item manifest schema | SUCCESS |
| 23 | Work Item registry validator | SUCCESS |
| 24 | Work-item claim uniqueness | SUCCESS |

### 5.1 Duplicate and historical check results

The 28 raw check runs include duplicate executions of:
- GOV-DOC-001.
- Session Evidence.
- Session Evidence self-test (base).
- Session Evidence self-test (head).

The earlier Session Evidence execution failed:

- Run: `46362164198`
- Conclusion: `failure`
- Completion: `2026-11-30T05:50:26Z`
- Head: `ce73eba3737446ee55cff91afd9f2448ef20d9b7`

The later execution succeeded:

- Run: `46362713673`
- Conclusion: `success`
- Completion: `2026-11-30T05:54:48Z`
- Head: `ce73eba3737446ee55cff91afd9f2448ef20d9b7`

The final successful Session Evidence execution is independently confirmed.

The earlier failed execution remains part of the historical check-run record. It must not be concealed or incorrectly attributed to another commit.

**Final distinct-context result: 24/24 SUCCESS.**

This is a CI conclusion only. It does not authorize a merge or change the work-item governance status.

## 6. Session Evidence PR-body review

Sources:
- Exact PR #1740 API body.
- `scripts/governance/session_evidence/validate.py`.
- GitHub Session Evidence check runs and workflow jobs.

The final PR body contains:

`Related issue(s): #1021`

It does not contain the `## Related issue(s)` heading.

The validator's `parse_related_issues()` function extracts the `Related issue(s)` field through `_extract_field()`.

It then:
1. Requires a parseable Related Issues field.
2. Extracts GitHub Issue URLs or `#number` references.
3. Normalizes the Issue references.
4. Rejects duplicate Issue numbers.

The current body satisfies this parsing contract.

The per-Issue table contains:

`| #1021 | LEGACY_UNDECLARED | N/A |`

The table header is:

`| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`

The PR-level declarations remain:
- Work Item ID: AID-2026-415
- AI-assisted work: YES
- Session evidence reference: `14-ai-development/work-items/AID-2026-415/session-evidence.md`

No invented Issue or evidence reference was identified.

### Historical failure reconciliation

The failed Session Evidence run and successful rerun are both associated with the exact reviewed head.

The failed job's `Validate session evidence` step failed. The successful rerun's corresponding step passed.

The reported earlier error was:

`MISSING: PR description: no parseable Related Issues`

The validator implementation confirms why a bare heading is not sufficient: it needs a parseable field value.

The current body satisfies the field-based parser contract.

The exact original failure diagnostic could not be independently retrieved from the check-run annotation endpoint. Therefore, the historical failure's precise diagnostic text remains unverified independently, although the failed execution itself is confirmed.

Conclusion: the final body is compliant; the earlier failure is a historical result, not the final result.

## 7. Historical r11 archive integrity

Sources:
- Archived r11 prompt.
- Archived r11 report.
- Exact PR #1722 head check runs.

Archive files:

- `14-ai-development/work-items/AID-2026-415/review-r11-prompt.md`
- `14-ai-development/work-items/AID-2026-415/review-r11-exact-head.md`

The archival note records:

Review session:

`6b0d0797-1ca0-83ec-a7ea-10c110885b6c`

Review generation: `r11`

Reviewed head:

`d817bfd873de163b2ec933f0698d3787d3a0d620`

Review base:

`ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`

The exact required line is present:

`Review base: ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`

Reported verdict:

`BLOCKED`

The archived report preserves the historical verdict and findings.

Independent GitHub check-run retrieval for the r11 head confirms:

- `Work item ID claim`: FAILURE.
- Completion: `2026-11-30T05:16:42Z`.
- SHA: `d817bfd873de163b2ec933f0698d3787d3a0d620`.
- `Work-item claim uniqueness`: SUCCESS.
- Completion: `2026-11-30T05:16:38Z`.
- SHA: `d817bfd873de163b2ec933f0698d3787d3a0d620`.

The archived report's 23-success/1-failure conclusion is consistent with the independently observed failing context.

The original r11 report's own statement that its session identifier was unavailable is not replaced by the later archival metadata. The archival note supplies the session identifier as additional repository-maintained metadata.

### Byte-preservation limitation

The archive contains the original report body following a separate archival note and separator.

However, an independently retrievable pre-archive source blob was not obtained for a byte-for-byte comparison.

Therefore:

- The archive structure and historical coordinates are verified.
- The preserved BLOCKED verdict is verified.
- The exact original report byte identity is NOT independently verified.

This is not evidence that the report was modified; it is a limitation on the available comparison evidence.

## 8. F-02 — PR-body claim distinctions

Source: exact PR #1740 body.

The body distinguishes:

### AID-2026-383

The historical claim-tree mismatch remains a separate unresolved historical condition because the ID already existed in the base tree.

### AID-2026-415

The body explains that:
- The ID already existed in the base tree following the external merge of PR #1673.
- Its historical claim remained bound to PR #1673.
- PR #1722 touched the existing manifest.
- That touch caused the current claim check to evaluate the ID.
- The resulting mismatch was inherited, not newly created.
- The failure nevertheless had a causal relationship to the PR #1722 diff.

This is the correct distinction.

### Work-item claim uniqueness

The body separately identifies the successful `Work-item claim uniqueness` context.

It does not imply that this result resolves or waives either claim-tree mismatch.

### Claim mutation boundary

The body explicitly prohibits deleting, rewriting, expiring, rebinding, replacing, or hiding historical claims.

**F-02 conclusion: RESOLVED.**

No material conflation was identified.

## 9. F-03 — Evidence causality clarification

Source: exact `evidence.md` content.

The revised AID-2026-415 r11 failure explanation states:

1. The ownership conflict predates PR #1722.
2. The ID was already in the base tree following the PR #1673 external merge.
3. The historical claim remained bound to PR #1673.
4. PR #1722 touched the existing manifest.
5. That touch caused the ID to enter the current claim check.
6. The result was an inherited structural mismatch triggered by the manifest touch.
7. It was neither a newly created conflict nor unrelated to the PR #1722 diff.
8. AID-2026-383 is a separate historical issue.
9. Claim uniqueness is a separate successful check.
10. No historical claim mutation is authorized.

The evidence also preserves the historical r11 failed context rather than rewriting it as a successful result.

**F-03 conclusion: RESOLVED.**

## 10. Third observed external merge — PR #1722

Sources:
- PR #1722 API.
- PR #1722 event history.
- Merge commit object.
- AID-2026-415 evidence and disposition records.

Independently verified:

| Property | Value |
|---|---|
| PR | #1722 |
| State | closed |
| Merged | true |
| Merged at | `2026-11-30T05:20:09Z` |
| Closed at | `2026-11-30T05:20:09Z` |
| Merge commit | `040e474bcae9875b3f02566c00cd923de6c9d5a5` |
| Head | `d817bfd873de163b2ec933f0698d3787d3a0d620` |
| Recorded base | `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571` |
| Merge event actor | `oahcom` |
| Event timestamp | `2026-11-30T05:20:09Z` |

The PR API and event history independently identify the merge event and actor.

The merge commit is independently retrievable as a Git commit object. Its parent is:

`76fa41bd13574321639d524594ee15ed79b58997`

The recorded PR base and Git parent are distinct pieces of evidence and are not silently substituted for one another.

At the r11 reviewed head:
- Verdict was BLOCKED.
- Work item ID claim failed.
- F-02 and F-03 had not yet been corrected in the merged PR content.

The records correctly classify this as an observed external merge while governance remained BLOCKED.

No evidence establishes that r11 authorized the merge.

The records do not:
- Ratify PR #1722.
- Change the historical r11 verdict.
- Resolve the claim-tree mismatch.
- Authorize rollback or revert.
- Activate the proposed disposition.

**Conclusion: the PR #1722 historical event record is factually supported and non-ratifying.**

The event actor does not, by itself, establish the actor's authority to perform the merge.

## 11. Earlier external merges

Sources: PR APIs, PR event histories, and Git commit objects.

### PR #1617

- State: closed.
- Merged: true.
- Merge time: `2026-11-29T08:06:22Z`.
- Merge commit: `bb759e89869af8114c70322ea9dfdb021b1ead1c`.
- Head: `8c362c40016e81a9b5ead9189e32b70ac4d1372d`.
- Recorded base: `d34f06467f03eb17755b3ae31df9522f7a2ab309`.
- Merge event actor: `oahcom`.

The Git commit object is retrievable. Its parent is `f858f825520bccab316d96dd04e7181fea76fe15`.

### PR #1673

- State: closed.
- Merged: true.
- Merge time: `2026-11-30T03:32:43Z`.
- Merge commit: `3c0626dc167fea1f836e59cd27b34b452a568b8a`.
- Head: `55ee3114d79930914923e3a409c72f51a07339b1`.
- Recorded base: `620c6176a2b30a6931846dc069ef7c4b37086227`.
- Merge event actor: `oahcom`.

The Git commit object is retrievable. Its parent is `620c6176a2b30a6931846dc069ef7c4b37086227`.

### Chronology

| Order | PR | Merge time UTC | Merge commit |
|---:|---|---|---|
| 1 | #1617 | 2026-11-29 08:06:22 | `bb759e89869af8114c70322ea9dfdb021b1ead1c` |
| 2 | #1673 | 2026-11-30 03:32:43 | `3c0626dc167fea1f836e59cd27b34b452a568b8a` |
| 3 | #1722 | 2026-11-30 05:20:09 | `040e474bcae9875b3f02566c00cd923de6c9d5a5` |

All three records remain separate.

No merge is retroactively ratified by this review.

Git ancestry proves commit relationships, not merge authorization.

## 12. Historical claim immutability

Sources:
- Exact PR #1740 diff.
- Historical claim commit objects.
- Current GitHub Git references API.
- Claim validator implementation.

Historical claim commit objects are retrievable:

AID-2026-383:

`8539298179a1263793b2f8c19a3f414855b5976b`

Commit message:

`claim(AID-2026-383): create-only claim record`

AID-2026-415:

`f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4`

Commit message:

`claim(AID-2026-415): record the create-only id claim`

The AID-2026-415 commit date is `2026-11-29T11:23:21Z`.

The exact PR #1740 diff contains no historical claim-ref or claim-record mutation.

### Current ref limitation

At the observation time, direct GitHub API retrieval of these refs returned HTTP 404:

- `refs/heads/aid-claims/AID-2026-383`
- `refs/heads/aid-claims/AID-2026-415`

The current matching-refs listing also did not include either ref.

Consequently, the current live existence and binding of those refs cannot be certified from the accessible API evidence.

This does not establish that PR #1740 deleted either ref. Neither ref is part of the PR's four-file diff, and no historical claim mutation was observed in this PR.

The historical commit objects remain retrievable.

**FINDING F-05 — HIGH**

The current live claim-ref state is not independently verifiable.

The report must not claim that both historical refs have been confirmed to remain live and bound merely because their commit objects exist.

No deletion, rewrite, expiration, rebinding, replacement, or concealment is authorized as a remediation.

## 13. Work Item ID claim versus uniqueness

Sources:
- `scripts/ci/check_work_item_claims.py`
- `scripts/ci/check_work_item_uniqueness.py`
- `.github/workflows/work-item-id-claim.yml`
- Exact PR #1740 compare result.
- Exact-head GitHub check runs.

The Work item ID claim checker constructs candidates from:

- Newly introduced IDs.
- Duplicate declarations.
- IDs newly added to the INDEX.
- IDs whose manifests were touched.

The relevant candidate expression is:

`introduced | duplicated | (index_added & set(head_ids)) | (touched & set(head_ids))`

PR #1722 touched the existing AID-2026-415 manifest. That made the existing ID eligible for evaluation, exposing the inherited claim-tree mismatch.

PR #1740 did not change the AID-2026-415 manifest or INDEX.

Therefore, the current Work item ID claim check did not establish that the historical claim was deleted, rebound, or repaired. Its success is consistent with the existing ID not being included in the candidate set for this change.

The separate Work-item claim uniqueness checker examines duplicate declarations in the candidate and target trees.

These checks answer different questions.

The success of `Work-item claim uniqueness` does not resolve a tree-external claim conflict.

**Conclusion:** the PR #1740 Work item ID claim success must not be treated as proof of historical claim repair.

## 14. INDEX integrity

Source: exact-head `14-ai-development/work-items/INDEX.md` and exact compare result.

The INDEX file was not changed between the recorded base and reviewed head.

The resulting INDEX contains each required entry exactly once:

| Work item | Occurrences |
|---|---:|
| AID-2026-415 | 1 |
| AID-2026-420 | 1 |
| AID-2026-422 | 1 |
| AID-2026-426 | 1 |

Because INDEX is absent from the exact diff, the PR did not remove, duplicate, reorder, or overwrite unrelated registry entries.

AID-2026-415 retains its BLOCKED registry status.

**Conclusion: PASS.**

## 15. Manifest and disposition status

Source: exact-head manifest and post-merge-disposition.md.

The manifest retains:

| Field | Value |
|---|---|
| `status` | `BLOCKED` |
| `review.status` | `BLOCKED` |
| `review.reviewer_identity` | `NOT_AVAILABLE` |
| `review.reviewed_base_sha` | `null` |
| `review.reviewed_head_sha` | `null` |

The proposed disposition remains exactly:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

No r12 review coordinates have been inserted into the manifest.

No approval or signature has been manufactured.

**Conclusion: PASS.**

## 16. Findings and limitations

### F-04 — BLOCKING — PR merged before independent review

Evidence:
- PR API reports closed and merged.
- Merge event records actor `oahcom`.
- Merge event timestamp `2026-11-30T05:57:36Z`.
- Main tip equals the PR merge commit.

Boundary:
- No retroactive authorization.
- No rollback or revert authorization.
- No claim that this review approved the merge.

### F-05 — HIGH — Historical claim refs unavailable

Evidence:
- Both historical commit objects exist.
- Both specified live refs return HTTP 404.
- Neither claim ref appears in the current matching-refs result.

Limitation:
- The timing, cause, and responsible actor for the missing refs are not established.
- No evidence attributes their absence to PR #1740.

Boundary:
- Do not modify historical claims.
- Do not attempt to make the current check green by altering historical claim state.

### F-06 — MEDIUM — r11 byte identity not independently established

Evidence:
- Archived report contains its archival note, exact r11 coordinates, and BLOCKED verdict.
- Historical r11 failure is independently corroborated by GitHub check runs.

Limitation:
- No independently retrievable pre-archive report blob was available for a byte-level comparison.

Boundary:
- Do not rewrite the archived report to conceal this limitation.
- Preserve its existing historical content.

### F-07 — MEDIUM — Earlier Session Evidence diagnostic unavailable

Evidence:
- Earlier failed check run confirmed on the reviewed SHA.
- Later successful rerun confirmed on the same SHA.
- Validator parsing implementation inspected.
- Final PR body satisfies the parser contract.

Limitation:
- The original exact failure annotation could not be retrieved.

Boundary:
- Preserve the earlier failure as historical evidence.
- Do not misclassify the final successful rerun.

### F-08 — INFORMATIONAL — Duplicate check-run history

Evidence:
- 28 raw check runs.
- 24 distinct expected contexts.
- Latest expected-context results are all successful.

Boundary:
- Report the historical failure and successful rerun separately.
- Do not inflate the number of distinct required contexts.

## 17. Four-dimensional assessment

### 17.1 Diff and record correctness

**Assessment: PASS WITH LIMITATIONS**

The exact diff contains four intended governance and archive files.

F-02 and F-03 are accurately clarified.

The three external merges are recorded separately and chronologically, with API metadata and event evidence.

The r11 archival coordinates and BLOCKED verdict are preserved.

Byte-for-byte identity of the original report remains unverified.

### 17.2 Work item governance

**Assessment: BLOCKED**

The manifest remains BLOCKED.

The proposed disposition remains unsigned and ineffective.

The AID-2026-383 and AID-2026-415 historical conditions are distinguished.

The exact current historical claim refs could not be verified. No claim mutation is authorized.

### 17.3 Required checks

**Assessment: PASS — FINAL 24/24**

All 24 distinct expected contexts have successful final results on:

`ce73eba3737446ee55cff91afd9f2448ef20d9b7`

An earlier Session Evidence failure on the same SHA remains in the raw history.

The r11 Work item ID claim failure is independently confirmed on its own exact reviewed head.

### 17.4 Merge eligibility

**Assessment: BLOCKED**

The governance blocker is not cured by successful CI.

PR #1740 has already been merged, contrary to the explicit non-authorization boundary.

The current claim-ref limitation also prevents an unconditional statement that historical claim bindings remain intact.

No approval or retroactive ratification can be inferred.

---

## 18. Overall verdict

# BLOCKED

The overall verdict is BLOCKED because:

1. PR #1740 was externally merged before this independent review established eligibility.
2. The historical claim refs cannot currently be independently verified.
3. The archived r11 report's byte-for-byte identity remains unverified.

The latest 24/24 CI results are acknowledged and independently tied to the reviewed SHA.

They do not supersede the governance findings.

### Explicit non-authorization

This report does not authorize:

- Merging or closing PR #1740.
- Changing AID-2026-415 from BLOCKED to APPROVED.
- Setting either reviewed SHA field.
- Deleting, rewriting, expiring, rebinding, replacing, or hiding historical claims.
- Signing or activating the proposed disposition.
- Retroactively ratifying PR #1617, PR #1673, or PR #1722.
- Rolling back or reverting any external merge.

The PR #1740 merge is recorded as an observed event, not an approved action.

The manifest remains BLOCKED.

The disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

**A review verdict is not a merge action, Owner decision, or disposition signature.**

---

**End of Independent Exact-Head Review r12.**
