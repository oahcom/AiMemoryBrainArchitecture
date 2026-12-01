---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "SESSION_OWNER ruling, round 60, 2026-11-29, chatgpt-session-ops account acct6 reply reply-6b08f751-171718.md, Q3(a): authorized as a no-AID governance design document; body produced by ChatGPT, not edited by the executor"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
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
    canonical_scope_keywords:
      - work-item-id
      - claim-ownership
      - required-check-consistency
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
---

# Work Item ID Dual-Claim System Ownership and Consistency Protocol v1

Normative status: SESSION_OWNER_ACCEPTED / Design Ruling Draft · Version: 1.0 · Date: 2026-11-29

## 0. Purpose and Scope of the Protocol

This protocol addresses Work Item ID ownership across the dual claim systems, concurrent allocation, partial success, historical remnants, and required check consistency in `oahcom/AiMemoryBrainArchitecture`.

This protocol applies to:

- `refs/heads/work-item-claims`: System A;
- `refs/heads/aid-claims/<AID>`: System B;
- `scripts/ci/claim_work_item.py`;
- `scripts/ci/claim_work_item_id.py`;
- `scripts/ci/check_work_item_uniqueness.py`;
- `scripts/ci/check_work_item_claims.py`;
- The Work Item ID uniqueness check embedded in GOV-DOC-002;
- All required checks that consume Work Item ID claim status.

The core ruling of this protocol is:

> **System A is the sole authoritative ownership record for Work Item IDs. System B no longer has independent allocation, independent ID reservation, or independent ownership-granting authority. Existing records in System B are retained as historical compatibility evidence; System B's required check is changed to verify System A's authoritative ownership result, and the existence of a B ref is no longer a condition for establishing ownership.**

This protocol is a protocol design. It does not mean that the relevant code, workflows, or gates have been modified, nor does it mean that deployment has been completed.

---

# Chapter 1: Authority Source and Ownership Contract

## R1 — Sole Authoritative Source

1. `refs/heads/work-item-claims` is the sole authoritative ownership source for Work Item IDs.
2. `14-ai-development/work-items/registry/work-item-claims.yaml` is System A's authoritative record file.
3. System A records are written through the non-mandatory push CAS in `claim_work_item.py`.
4. System B's `refs/heads/aid-claims/<AID>` is no longer an independent authoritative source and must not independently grant, transfer, or revoke Work Item ID ownership.
5. Existing records in System B are historical claim evidence and must not be deleted, overwritten, released, or transferred because of this protocol.
6. After the new protocol takes effect, System B no longer performs independent new ID claim writes. System B's original required check identity is retained, but its decision logic must be changed to call the unified authoritative ownership evaluator and read System A.
7. All required checks must reach the same ownership conclusion for the same candidate Work Item ID, the same PR, the same repository, and the same authoritative ledger SHA.

**Conflict decision rule:**

```text
When the records in System A and System B assign different ownership,
different statuses, or different ownership conclusions to the same Work Item ID,
the valid authoritative record in System A takes precedence.

Conflicting records in System B must not override, overturn, or supplement
ownership in System A.
A record in System B must not independently cause any PR to obtain Work Item ID ownership.

When no valid authoritative record exists in System A, a record in System B
must not be promoted to a claim in System A, nor automatically transcribed as
ownership by any PR.
That ID enters LEGACY_QUARANTINED until a separate audit and explicit ruling
have been completed.
```

### R1.1 — Rationale for Selecting System A

System A currently has:

- An explicit `repository`;
- An explicit `pull_request`;
- An explicit `owner_work_item`;
- `CLAIMED` / `MERGED` statuses;
- CAS concurrent writes;
- `LOST_THE_RACE` failure semantics;
- Claim history;
- An existing basis for same-PR, same-repository ownership determination.

System B's current writer always writes:

```yaml
claim:
  pull_request_number: null
```

This prevents a System B record from independently proving which PR it belongs to. Its create-only ref can only prove that a ref corresponding to a certain ID has been created; it cannot prove that the current PR is the legitimate owner of that ID.

Therefore, System B cannot continue granting ownership alongside System A.

## R2 — Definition of Sole Ownership

For Work Item ID `I`, PR `P`, repository `R`, and authoritative ledger snapshot `L`, define:

```text
Owns(I, P, R, L)
```

The necessary and sufficient conditions for it to hold are:

1. `L` is a successfully read and completely parsed authoritative ledger from System A;
2. Exactly one valid record for `I` exists in `L`;
3. The record's `work_item_id` is exactly equal to `I`;
4. The record's `status` is `CLAIMED` or `MERGED`;
5. The record's `repository` is exactly the same as `R` after normalization;
6. The record's `pull_request` is a non-empty positive integer and is equal to `P`;
7. The record's `owner_work_item` is exactly equal to `I`;
8. No duplicate or mutually contradictory record for the same ID exists in the ledger;
9. Reading, parsing, and integrity checks of the ledger snapshot have all succeeded.

Only when all the above conditions hold may `OWNED_BY_THIS_PR` be returned.

Formal pseudocode:

```text
Owns(I, P, R, L) :=
    Complete(L)
    AND Count(records(L), work_item_id == I) == 1
    AND record(I).status IN {"CLAIMED", "MERGED"}
    AND record(I).repository == NormalizeRepository(R)
    AND record(I).pull_request IS INTEGER
    AND record(I).pull_request > 0
    AND record(I).pull_request == P
    AND record(I).owner_work_item == I
    AND NOT ConflictingDuplicate(I, L)
```

If any condition cannot be verified, `OWNED_BY_THIS_PR` must not be returned.

## R3 — Explicit Semantics of `pull_request: null`

`pull_request: null` means:

```text
The record is not bound to any PR.
The record belongs to no PR.
The record cannot cause any PR's claim ownership check to pass.
The record still occupies the Work Item ID unless there is an independently authorized terminal disposition.
```

Therefore:

| Record status | `pull_request` | Ownership determination for a PR | Does it block other PRs? |
|---|---:|---|---|
| CLAIMED | Current PR number | Current PR may claim ownership after satisfying the other conditions | Yes |
| CLAIMED | Another PR number | Current PR does not own it | Yes |
| CLAIMED | null | No PR owns it | Yes |
| MERGED | Original PR number | Original PR is the historical owner | Yes |
| ABANDONED | Any | Grants ownership to no PR | Yes, tombstone |
| Other status | Any | Process according to the state machine | Must not be inferred independently |

**It is forbidden to interpret null as a wildcard, the current PR, the caller's PR, or a state that can be bound automatically.**

## R4 — `source_branch` Does Not Constitute Ownership Evidence

System B's:

```yaml
claim:
  source_branch: ...
```

is only a provenance clue, not proof of ownership.

The following inferences are forbidden:

```text
source_branch name contains AID
=> claim belongs to the current PR

source_branch corresponds to a PR
=> claim belongs to that PR

source_branch has the same name as the current branch
=> claim belongs to the current PR
```

The reason is that branches can be reused, renamed, deleted, or referenced by other PRs, and a branch name is not an immutable PR ownership binding.

`source_branch` is allowed to appear only in audit records and historical investigations; it must not participate in the true determination of `Owns()`.

## R4.1 — Issue Association and Branch Negation for PR_BOUND (Event Schema v2)

A `PR_BOUND` event at `refs/heads/aid-claim-events/<AID>/<event_id>` is the only evidence a pull request binding has. An event with `schema_version: 2` records two identity fields on top of the seven v1 required fields, and obeys two negative checks:

| Field | Writer `bind_claim_to_pull_request.py` | Checker `check_work_item_uniqueness.py` |
|---|---|---|
| `issue_number` | Read from the claim record. When the claim records a number, `--issue` must equal it and it must be a real closing issue reference of the target pull request (GraphQL `closingIssuesReferences`); when the claim records `null`, no number may be supplied | Must equal the claim's `issue_number`. A claim that records a number is not bound by an event without one; a claim that records none is not bound by an event that carries one |
| `source_branch` | Must equal the pull request's real head ref (GraphQL `headRefName`); a mismatch is `BRANCH_MISMATCH` and refuses the binding | Must equal the claim's `source_branch`; a mismatch does not bind |

Both are **negative checks**: they can veto a binding but never establish one. Authorization still requires exactly one `PR_BOUND` event matching `work_item_id`, `related_pr` and `claim_ref_sha` (see R4: an equal branch name is not proof of pull request identity). The writer completes every check before publishing any blob, tree, commit or ref, so a refused binding leaves no write behind.

### R4.1.1 — Compatibility Rule

`PR_BOUND` is an append-only authorization: once a merge relied on it, a later tightening of the schema cannot retroactively make it unauthorized. Therefore:

- `schema_version: 1` events **assert nothing** about `issue_number` or `source_branch`, so there is no contradiction to compare. They stay authorizing under the v1 contract, and both negative checks apply to v2 events only. The dispatch is by version, never by guessing from a missing field.
- `schema_version: 2` is the contract for new events; a v2 event missing either field is malformed (`CLAIM_EVENT_INVALID`), not legacy.
- The writer publishes v2 events only, so there is no legitimate path that creates a new v1 event.

The 2026-12-01 inventory of main (`refs/heads/aid-claim-events/*`) found twelve `PR_BOUND` events, all v1: `AID-2026-448 → #1795`, `AID-2026-465 → #1844`, `AID-2026-466 → #1881`, `AID-2026-477 → #1895`, `AID-2026-478 → #1896`, `AID-2026-488 → #1907`, `AID-2026-489 → #1902`, `AID-2026-493 → #1908`, `AID-2026-494 → #1912`, `AID-2026-522 → #1864`, `AID-2026-540 → #1882`, `AID-2026-546 → #1893`.

`AID-2026-466` is the case that decides the rule: its claim records `issue_number: 1701`, while the v1 event binding it carries no `issue_number` at all. Applying "a claim that records a number must be matched by an event that records it" unconditionally to v1 events would retroactively revoke a binding that already decided the merge of #1881. The rule is therefore: **"a claim that records an issue must be matched by a v2 event that records the same issue"**. For v1 events an absent field means "not asserted" and is never compared with the claim.

Residual: a claim created before `--issue` recorded `issue_number: null` and is immutable, so its binding can only record `issue_number: null` and carries no verifiable issue association. New claims should pass `--issue`.

## R5 — `manifest_path` Does Not Constitute Ownership Evidence

System B's:

```yaml
target:
  manifest_path: ...
```

only indicates the target path declared when the claim was created.

It does not prove:

- Who created the manifest;
- Which PR the manifest currently belongs to;
- Whether the current PR is authorized to use the ID;
- Whether the claim's PR binding has been completed.

Therefore, `manifest_path` must not participate in the true determination of `Owns()`.

## R6 — Uniqueness and Rejection Rules for the Same ID

At most one authoritative record for a Work Item ID may exist in System A.

None of the following cases may be determined to be allocatable:

- The ID already exists in `CLAIMED`;
- The ID already exists in `MERGED`;
- The ID already exists in `ABANDONED`;
- The ID already exists in a `CLAIMED` record without a PR binding;
- Duplicate records exist for the ID;
- The ledger is incomplete or cannot be parsed;
- The ID is occupied by a historical System B ref, but its historical ownership audit has not yet been completed.

For duplicate, corrupted, missing, or unexplainable records, the determination must be `UNRESOLVED` or `LEGACY_QUARANTINED`. A record must not be selected automatically as the winner.

---

# Chapter 2: Unified Determination Across Both Gates

## R7 — Sole Evaluator

A single Work Item ID claim evaluation implementation must be established for all relevant gates to call.

Logical name:

```text
evaluate_work_item_id_ownership
```

This is the logical interface name in the protocol. It does not mean that a function with this name already exists in the current repository.

Inputs:

```text
work_item_id
candidate_repository
candidate_pull_request
candidate_manifest_path
authoritative_ledger_snapshot
legacy_aid_claim_evidence
```

The output must be one of the following enumerated values:

```text
OWNED_BY_THIS_PR
OWNED_BY_OTHER_PR
UNBOUND_CLAIM
UNCLAIMED
LEGACY_QUARANTINED
LEDGER_INCOMPLETE
CONFLICT
INVALID
```

The output must include:

```text
work_item_id
candidate_repository
candidate_pull_request
authoritative_ledger_sha
decision
reason_code
evidence_refs
```

If the ledger SHA cannot be read, fill in:

```text
authoritative_ledger_sha: NOT_RECORDED
```

Do not fabricate a snapshot SHA.

## R8 — Both Required Checks Must Share the Same Determination

The following two required checks:

- `Work-item claim uniqueness`
- `Work item ID claim`

must call the same evaluator or consume the same determination-result artifact.

The Work Item ID uniqueness check embedded in GOV-DOC-002 must also call the same evaluator.

It is forbidden for the three locations to implement different ID ownership rules independently.

The three checks must report the following in their output:

```text
decision
reason_code
authoritative_ledger_sha
work_item_id
candidate_pull_request
```

For the same commit, the same ledger snapshot, and the same input conditions, the decisions of all three checks must be identical.

## R9 — Required Check Result Mapping

| Determination result | Required check result | Meaning |
|---|---|---|
| OWNED_BY_THIS_PR | success | The authoritative record proves that it belongs to the current PR |
| OWNED_BY_OTHER_PR | failure | The ID already belongs to another PR |
| UNBOUND_CLAIM | failure | The ID is occupied but is not bound to a PR |
| UNCLAIMED | failure | There is currently no valid claim |
| LEGACY_QUARANTINED | failure | The historical record has not completed its ownership audit |
| LEDGER_INCOMPLETE | failure | A complete authoritative record cannot be obtained |
| CONFLICT | failure | Duplicate or mutually contradictory records exist |
| INVALID | failure | The input format or declaration is invalid |

`LEDGER_INCOMPLETE`, `CONFLICT`, and `LEGACY_QUARANTINED` must not be downgraded to warnings, nor may they pass because of an old baseline.

## R10 — Migration Semantics for the System B Required Check

After the protocol migration is completed, the System B required check continues to exist, but its name no longer represents an independent ID reservation operation.

Its semantics become:

> Verify whether the current PR owns the unique, complete, valid, same-repository, and same-PR-bound authoritative Work Item ID record in System A.

It must no longer return success solely because:

```text
refs/heads/aid-claims/<AID> exists
```

Old refs in System B are used only for:

1. Identifying historical conflicts;
2. Migration audits;
3. Preventing an old writer from being mistaken as having obtained authoritative ownership under the new protocol;
4. Recording immutable historical evidence.

---

# Chapter 3: Partial Success, Orphan Claims, and Prohibited Operations

## R11 — Write Principle Under the New Protocol

The new protocol no longer uses:

```text
write A first, then B
```

or:

```text
write B first, then A
```

as a two-phase allocation across dual-authority systems.

**The new protocol allows new authoritative claims to be written only to System A. System B no longer performs new claim writes.**

This does not claim that two independent write operations have been made atomic. Instead, it eliminates cross-system dual writes at the protocol level by removing System B's independent ownership writes.

Historical refs in System B are not deleted, transferred, or rewritten.

## R12 — Handling Partial Success

### R12.1 — System A Succeeds, and No Corresponding Ref Exists in the Old System B

Under the new protocol, this is a normal state, not partial success.

```text
A = CLAIMED and bound to current PR
B = no new ref required
```

Determination:

```text
OWNED_BY_THIS_PR
```

The conditions are that all of R2 is satisfied and the R7 evaluator and required check have completed migration to the new protocol.

Before migration is complete, the old System B required check may still require a B ref; therefore, it cannot be declared in advance that this state can pass the existing gates.

### R12.2 — System A Succeeds, and a Ref from Another Source Exists in the Old System B

Ownership in System A still takes precedence, but the B ref is recorded as historical conflict evidence.

If the PR ownership in the B ref is inconsistent with System A:

```text
joint_state = LEGACY_SPLIT
```

The ID must not be used by a new PR, and the B ref must not be rewritten automatically.

If the source of the B ref cannot be determined:

```text
joint_state = LEGACY_UNVERIFIED
```

The ID remains quarantined until the historical audit is complete.

### R12.3 — System A Write Fails

- `REFUSED`: The ID is occupied and must not be rewritten.
- `LOST_THE_RACE`: The latest ledger must be read and re-evaluated; an old snapshot must not be used for a direct retry.
- `INCOMPLETE`: Stop; do not guess whether the ID is free.
- `CONFIGURATION`: Stop; configuration repairs must be separately authorized.

## R13 — Prohibited Compensating Operations

No executor may independently do any of the following because a claim partially succeeded or a gate failed:

1. Delete `refs/heads/aid-claims/<AID>`;
2. Delete or overwrite an existing record in System A;
3. Change a record to `ABANDONED`;
4. Change the `pull_request` in System A from one PR to another;
5. Manually fill in a PR number in System B's `pull_request_number`;
6. Change `source_branch` to the current branch to manufacture ownership;
7. Change `manifest_path` to the current manifest to manufacture ownership;
8. Force-push a claim ref;
9. Interpret a failed claim as an automatic release;
10. Transfer another executor's claim to the current PR.

The above operations require a new, explicit governance protocol and separate authorization; this protocol grants no such permissions.

## R14 — Permitted Operations

Permitted:

- Read both claim systems;
- Save complete pre-read and post-read ref SHAs;
- Perform a dry-run of System A;
- Execute the existing CAS claim writer for System A;
- Re-read the ledger after `LOST_THE_RACE`;
- Perform a complete preflight again for an unoccupied candidate;
- Mark conflicting IDs as `LEGACY_QUARANTINED`;
- Disclose orphan claims in the PR body;
- Record claim status and evidence in audit documents;
- Have a new implementation with separate authorization migrate required-check semantics.

## R15 — Fixed Declaration Format for Orphan Claims

When a remnant appears in System A or System B that cannot form complete and valid ownership with the current PR, the following declaration structure must be used:

```yaml
claim_disposition:
  work_item_id: AID-YYYY-NNN
  protocol_version: 1
  state: ORPHAN
  authoritative_system: A
  system_a:
    ref: refs/heads/work-item-claims
    ledger_sha: NOT_RECORDED
    status: NOT_RECORDED
    pull_request: NOT_RECORDED
  system_b:
    ref: refs/heads/aid-claims/AID-YYYY-NNN
    claim_commit: NOT_RECORDED
    pull_request_number: NOT_RECORDED
    source_branch: NOT_RECORDED
  current_pr: NOT_RECORDED
  reason: NOT_RECORDED
  disposition:
    deleted: false
    released: false
    transferred: false
    abandoned: false
  resolution_status: UNRESOLVED
```

When recording actual data, known facts must replace `NOT_RECORDED`; unknown facts must remain `NOT_RECORDED`.

Do not fill in fields by guessing a PR number, source branch, or ledger SHA.

The corresponding fixed heading in the PR body:

```markdown
### Work Item ID claim disposition
```

---

# Chapter 4: ID Allocation Protocol

## R16 — New ID Allocation Is Prohibited Before the New Protocol Takes Effect

**New Work Item ID allocation must not resume** until all of the following conditions are met:

1. System A has been formally designated as the sole authoritative source;
2. The independent System B writer has stopped producing new authoritative claims;
3. The System B required check has been migrated to the unified determination specified in R7/R8;
4. GOV-DOC-002 has been migrated to the same evaluator;
5. A historical migration inventory of old and new claim records has been created;
6. Relevant offline concurrency tests have passed;
7. The actual required checks on main have passed validation;
8. SESSION_OWNER has issued an acceptance ruling for the exact commit SHA after migration.

Submitting only the protocol document does not satisfy the above conditions.

## R17 — Legitimate ID Allocation Order Under the New Protocol

After the protocol takes effect, each ID allocation must be performed strictly in the following order.

### Step 1: Confirm the PR Carrier

A Draft PR must exist first and must satisfy:

- The PR belongs to `oahcom/AiMemoryBrainArchitecture`;
- The target branch is `main`;
- The PR head SHA has been recorded;
- The PR body explicitly marks the current ID status as `UNRESOLVED`;
- The manifest must not claim that an ID not yet obtained has already been validly claimed.

When there is no real PR number, do not fill in a fabricated number.

### Step 2: Read the Authoritative Ledger

Read:

```text
refs/heads/work-item-claims
```

Save:

```text
ledger_ref_before
ledger_commit_sha
ledger_blob_sha
record_count
duplicate_count
max_work_item_number
```

If any item cannot be confirmed:

```text
STOP: LEDGER_INCOMPLETE
```

### Step 3: Read the Historical System B Conflict Index

Read:

```text
refs/heads/aid-claims/*
```

Check the target ID for:

- Whether a ref already exists;
- The commit SHA pointed to by the ref;
- Whether the corresponding record can be read;
- Whether its provenance can be confirmed;
- Whether there is a historical ownership assignment that conflicts with System A.

When a historical B ref exists and it cannot be proven to be only compatibility evidence for the current System A claim:

```text
candidate_state = LEGACY_QUARANTINED
```

Skip that ID; do not attempt to overwrite it.

### Step 4: Select a Candidate

A candidate may be selected only from the latest authoritative ledger in System A.

```text
candidate = next available ID according to the approved registry policy
```

Under the current protocol v1, the registry numbering policy must remain continuous; artificially skipping numbers through OFFSET is not allowed to resolve concurrency.

It is permissible for multiple executors to select the same candidate, because the unique write authority is determined by System A CAS.

### Step 5: Execute a System A Dry-Run

The real PR number must be passed to the writer:

```powershell
python scripts/ci/claim_work_item.py `
  --id <CANDIDATE> `
  --repository oahcom/AiMemoryBrainArchitecture `
  --pull-request <PR_NUMBER> `
  --expires-days 14 `
  --ref refs/heads/work-item-claims `
  --base-commit <FRESH_LEDGER_SHA> `
  --dry-run
```

The dry-run result must exactly match the expected:

- candidate;
- repository;
- PR;
- owner_work_item;
- reservation ref;
- expiry;

Otherwise, stop.

### Step 6: Execute the System A CAS Write

Only after the dry-run passes may the same command be executed with `--dry-run` removed.

Success conditions:

```text
exit code = 0
status = CLAIMED
repository = expected repository
pull_request = expected PR
owner_work_item = candidate
```

Record the ref SHA before and after the write, and the claim commit SHA.

### Step 7: CAS Failure Branches

| Writer result | Action |
|---|---|
| `CLAIMED` / exit 0 | Proceed to Step 8 |
| `REFUSED` / exit 1 | Re-read the ledger and record that the candidate is occupied |
| `INCOMPLETE` / exit 2 | Stop the entire allocation |
| `LOST_THE_RACE` / exit 3 | Re-read the latest ledger and select a candidate again |
| `CONFIGURATION` / exit 4 | Stop the entire allocation |

At most 3 actual CAS write attempts are allowed in the same round.

A dry-run does not count as an actual CAS attempt, but repeated dry-runs must not be used to conceal an incomplete ledger or state drift.

If all three actual attempts fail:

```text
STOP: CLAIM_RETRY_BUDGET_EXHAUSTED
```

Do not automatically expand OFFSET, specify a larger number, or bypass the registry.

### Step 8: Bind the Carrier

After System A succeeds:

1. Update the manifest using the real candidate;
2. Update INDEX;
3. Update the prompt;
4. Update session evidence;
5. Update the PR body;
6. Keep all paths and IDs consistent;
7. Keep the PR in Draft;
8. Do not modify the System A claim record to match an incorrect manifest.

### Step 9: Run the Unified Determination Again

All three gates must return:

```text
OWNED_BY_THIS_PR
```

for the same ledger SHA and PR head, and the following outputs must be consistent:

```text
work_item_id
candidate_repository
candidate_pull_request
authoritative_ledger_sha
```

### Step 10: Retain Evidence

The following must be saved:

- Preflight results for both claim namespaces;
- System A ledger ref SHA before reading;
- System A ledger ref SHA after writing;
- Complete newly added claim record;
- Writer stdout;
- Writer stderr;
- Exit code;
- PR number;
- PR head SHA;
- Final blob SHAs of the manifest and INDEX;
- Run ID, URL, head SHA, and conclusion for the three required checks;
- The unified evaluator's decision and reason code.

If any required evidence is missing, ID allocation must not be declared successful.

## R18 — Independent ID Competition by System B Is No Longer Allowed

After the new protocol takes effect:

```text
claim_work_item_id.py claim
```

must no longer be used as an independent ID allocator.

This command must be disabled, changed to reject new claims, or migrated into a read-only compatibility command. The specific implementation method belongs to a new work item; this protocol does not directly modify code.

Old refs in System B remain immutable.

## R19 — Why Pending Dual Writes Are Not Adopted

This protocol does not adopt:

```text
A = PENDING
B = PENDING
A = CLAIMED
B = CLAIMED
```

as a substitute for a cross-system transaction.

Reasons:

1. A and B have no common transaction coordinator;
2. The pending state itself cannot guarantee that both systems succeed simultaneously;
3. A process interruption can still leave a partially completed state;
4. CAS on the two refs still consists of two independent commits;
5. There is no global commit that can atomically commit both refs;
6. Introducing pending would also require solving leases, timeouts, recovery, owner confirmation, and compensation permissions.

Therefore, v1 chooses to eliminate the second independent writer rather than package two independent write operations as a pseudo-atomic transaction.

---

# Chapter 5: Joint State Machine

## R20 — State Definitions

The joint state is determined by the authoritative state in System A, the historical state in System B, and the current PR ownership determination.

| Joint state | Condition | Permitted actions | Prohibited actions |
|---|---|---|---|
| `UNCLAIMED` | No record in A, no historical conflict in B | Apply according to R17 | Write without preflight |
| `A_CLAIMED` | A has a valid binding to the current PR | Update the carrier, run the unified gate | Independently create a B claim |
| `A_OWNED_B_LEGACY` | A belongs to the current PR, B has a compatible historical record, and there is no known conflict | Retain B, audit | Overwrite B |
| `A_OWNED_B_CONFLICT` | A belongs to the current PR, B points to another source | Quarantine, disclose, audit | Transfer B to the current PR |
| `B_ONLY` | B has a ref, A has no authoritative record | `LEGACY_QUARANTINED` | Automatically import as an A claim |
| `UNBOUND_CLAIM` | A is CLAIMED, but `pull_request=null` | Retain, audit | Automatically bind a PR |
| `OWNED_BY_OTHER_PR` | A is bound to another PR | Reject the current PR | Rewrite pull_request |
| `REFUSED` | Writer finds the ID occupied | Re-evaluate against the latest ledger | Overwrite an existing claim |
| `LOST` | CAS is non-fast-forward | Read the latest ledger | Retry with the old SHA |
| `UNRESOLVED` | Required data is missing or contradictory | Stop, record | Pass the gate |
| `ORPHAN` | One system succeeded, but the other system's historical record cannot be associated with it | Retain, disclose | Delete or transfer |
| `SPLIT` | A and B point to different PRs or different sources | Quarantine, investigate | Automatically select one side and rewrite |
| `LEGACY_QUARANTINED` | B-only or historical ownership is unknown | Retain and prohibit allocation | Reuse as a free ID |
| `MERGED` | A has recorded the merge of the corresponding PR | Read-only historical ownership | Reallocate |
| `ABANDONED` | There is a formally authorized historical tombstone | Read-only, permanently block reuse | Reuse the ID |

## R21 — `ORPHAN` and `SPLIT` Do Not Expire Automatically

`ORPHAN`, `SPLIT`, and `LEGACY_QUARANTINED` must not be automatically released when `expires_at` is reached.

`expires_at` is a field in the original claim record, not authorization for cross-system release.

## R22 — State Transition Restrictions

Allowed:

```text
UNCLAIMED -> A_CLAIMED
UNCLAIMED -> LOST -> UNCLAIMED
UNCLAIMED -> REFUSED -> UNCLAIMED
A_CLAIMED -> MERGED
B_ONLY -> LEGACY_QUARANTINED
A_CLAIMED + conflicting B -> A_OWNED_B_CONFLICT
```

Automatic transitions prohibited:

```text
SPLIT -> A_CLAIMED
ORPHAN -> UNCLAIMED
LEGACY_QUARANTINED -> UNCLAIMED
UNBOUND_CLAIM -> A_CLAIMED
OWNED_BY_OTHER_PR -> A_CLAIMED
ABANDONED -> UNCLAIMED
```

If any of the above prohibited states needs to be migrated, it must be handled through separate and explicit governance authorization.

---

# Chapter 6: Offline Concurrency Acceptance Criteria

## R23 — General Test Requirements

The work item implementing this protocol must add deterministic offline tests.

Tests must not:

- Access GitHub;
- Access the public network;
- Use a real PAT;
- Modify remote claim refs;
- Delete historical claims;
- Depend on the actual current CI state;
- Depend on real-time races.

Concurrency tests must use temporary bare repositories, controllable fake writers, barrier synchronization, and repeatable scheduling.

Each test must assert all of the following:

1. Final authoritative ledger state;
2. Whether a second claim was produced;
3. Whether incorrect PR ownership occurred;
4. Whether an explainable remnant was left;
5. Whether gate output conforms to the unified determination;
6. Whether any unauthorized deletion or overwrite occurred.

## R24 — At Least 12 Offline Tests

### T01 — Two Executors Compete for the Same ID

| Item | Content |
|---|---|
| Initial state | Neither A nor B has the ID |
| Concurrent action | PR-A and PR-B simultaneously execute CAS claim against A |
| Expected outcome | Only one CAS succeeds |
| Expected remnant | Only one CLAIMED record in A |
| Assertion | Loser returns LOST_THE_RACE or REFUSED |
| Gate | Winner OWNED_BY_THIS_PR; loser OWNED_BY_OTHER_PR |

### T02 — Executor Interrupted After A Succeeds

| Item | Content |
|---|---|
| Initial state | Neither A nor B has the ID |
| Concurrent action | Simulate process interruption after A claim succeeds |
| Expected outcome | A record is retained; no new B ref |
| Expected remnant | A_CLAIMED |
| Assertion | No automatic release occurs |
| Gate | Under the new protocol, the unified determination can prove current PR ownership |

### T03 — Old System B Ref Is Created First

| Item | Content |
|---|---|
| Initial state | No record in A |
| Concurrent action | Simulate the old writer creating a B ref, then the new writer applies for the same ID |
| Expected outcome | Candidate is quarantined |
| Expected remnant | B_ONLY / LEGACY_QUARANTINED |
| Assertion | No A claim is created; B is not overwritten |
| Gate | LEGACY_QUARANTINED must be failure |

### T04 — A Record Is Bound to PR-A, and PR-B Attempts to Use It

| Item | Content |
|---|---|
| Initial state | A is CLAIMED and bound to PR-A |
| Concurrent action | PR-B introduces the same ID |
| Expected outcome | PR-B is rejected |
| Expected remnant | A record remains unchanged |
| Assertion | pull_request must not be rewritten |
| Gate | PR-A success; PR-B failure |

### T05 — `pull_request: null`

| Item | Content |
|---|---|
| Initial state | A is CLAIMED, and pull_request is null |
| Concurrent action | PR-A and PR-B simultaneously introduce the ID |
| Expected outcome | Neither owns it |
| Expected remnant | UNBOUND_CLAIM |
| Assertion | null is not interpreted as a wildcard |
| Gate | Both PRs failure |

### T06 — B-only Historical Claim

| Item | Content |
|---|---|
| Initial state | No record in A; an old ref exists in B |
| Concurrent action | PR-A applies for the ID |
| Expected outcome | ID is quarantined |
| Expected remnant | LEGACY_QUARANTINED |
| Assertion | B record is not automatically imported into A |
| Gate | failure, reason is LEGACY_QUARANTINED |

### T07 — Historical A/B Ownership Conflict

| Item | Content |
|---|---|
| Initial state | A is bound to PR-A; B provenance points to PR-B |
| Concurrent action | PR-A and PR-B check simultaneously |
| Expected outcome | A is the sole authoritative source; B conflict is disclosed |
| Expected remnant | A_OWNED_B_CONFLICT |
| Assertion | B is not overwritten; claim is not transferred |
| Gate | PR-A passes based on A; PR-B failure |

### T08 — Re-read After CAS LOST_THE_RACE

| Item | Content |
|---|---|
| Initial state | A ledger SHA is L0 |
| Concurrent action | Another writer updates the ledger first; current writer writes using L0 |
| Expected outcome | Current writer receives LOST_THE_RACE |
| Expected remnant | New ledger L1 remains complete |
| Assertion | Current writer must read L1 and must not directly replay L0 |
| Gate | Recalculate ownership on the new snapshot |

### T09 — Incomplete Ledger

| Item | Content |
|---|---|
| Initial state | Ledger YAML is corrupted or a record is truncated |
| Concurrent action | PR-A checks the claim |
| Expected outcome | LEDGER_INCOMPLETE |
| Expected remnant | Original ledger remains unchanged |
| Assertion | Parse failure is not treated as unoccupied |
| Gate | failure; must not be baseline-suppressed |

### T10 — Duplicate ID Records

| Item | Content |
|---|---|
| Initial state | Two records with the same ID exist in A |
| Concurrent action | PR-A and PR-B check |
| Expected outcome | CONFLICT |
| Expected remnant | Both records are retained as-is |
| Assertion | Do not automatically select the newer or older record |
| Gate | Both PRs failure |

### T11 — Three Gates, Same Snapshot

| Item | Content |
|---|---|
| Initial state | One valid PR-A claim exists in A; a historical ref exists in B |
| Concurrent action | Three required checks use the same inputs and ledger SHA |
| Expected outcome | All three return the same decision and reason code |
| Expected remnant | No writes |
| Assertion | Outputs of all three checks are identical |
| Gate | All three checks are success or all are failure; they must not disagree |

### T12 — Old System B Writer Is Disabled

| Item | Content |
|---|---|
| Initial state | New protocol has been deployed |
| Concurrent action | Simulate a call to the old `claim_work_item_id.py claim` |
| Expected outcome | New claim is explicitly rejected |
| Expected remnant | Neither A nor B changes |
| Assertion | No new B ref is produced |
| Gate | No PR may pass because the old writer returned success |

## R25 — Test Passing Conditions

All 12 tests must pass before implementation acceptance of the protocol may be proposed.

If any test results in:

- Two PRs simultaneously obtaining OWNED;
- `pull_request: null` causing a PR to pass;
- A B-only record causing a PR to pass;
- Three gates reaching opposite conclusions for the same inputs;
- An unreadable ledger being treated as unoccupied;
- The old writer still being able to create a B ref under the new protocol;

the result is:

```text
PROTOCOL_V1_REJECTED
```

Do not make the tests pass by adjusting fixtures or suppressing failed assertions.

---

# Chapter 7: Migration and Recovery

## R26 — Existing 409 Remnant

According to the shared facts in this round:

```text
AID-2026-409:
  system A:
    status: CLAIMED
    pull_request: 1661
  system B:
    ref created for PR #1633
```

Under the new protocol, classify it as:

```text
joint_state: A_OWNED_B_CONFLICT
authoritative_owner: PR #1661
legacy_conflict: PR #1633
resolution_status: UNRESOLVED
```

System A is the sole authoritative source; the System B ref is retained as historical conflict.

**Do not delete, transfer, release, rewrite, or set to ABANDONED.**

This clause classifies the reported facts under the protocol; it does not mean that the two remote refs have been independently read or verified.

## R27 — Existing 412 Remnant

According to the shared facts in this round:

```text
AID-2026-412:
  system B:
    claim_commit: b497b8304fe65a7e341f7c32795a1eb358d697d0
    source: this execution's branch
  system A:
    status: CLAIMED
    pull_request: 1663
```

Under the new protocol, classify it as:

```text
joint_state: A_OWNED_B_CONFLICT
authoritative_owner: PR #1663
legacy_conflict: current execution's B ref
resolution_status: UNRESOLVED
```

Do not delete the B ref or modify A's PR binding.

## R28 — Historical Status of 411 and 410

For AID-2026-410 and AID-2026-411, the existing shared facts indicate that System B is occupied by PR #1633; AID-2026-410 also has a System A record bound to PR #1633.

Before obtaining the corresponding historical refs and original records:

```text
AID-2026-410:
  system B: LEGACY_EVIDENCE_REPORTED
  system A: CLAIMED_BY_PR_1633_REPORTED
  exact cross-system record identity: NOT_RECORDED

AID-2026-411:
  system B: LEGACY_EVIDENCE_REPORTED
  system A: NOT_RECORDED
  exact cross-system record identity: NOT_RECORDED
```

Do not automatically upgrade "same PR number" to "same claim record", and do not rewrite history on that basis.

## R29 — Minimal Recovery Steps for PR #1661

According to the shared facts, the current status of PR #1661 is recorded as:

```text
state: OPEN / DRAFT
head: aa26e6e5...
Work Item ID: UNRESOLVED
```

Minimal recovery order:

1. Keep it Draft; do not change it to Ready or merge it.
2. Retain `Work Item ID: UNRESOLVED` in the body.
3. Retain disclosure of the 409 and 412 remnants.
4. Do not continue describing 411 as a valid claim.
5. Do not modify the manifest, INDEX, prompt, or session evidence to manufacture a new ID.
6. Complete implementation and offline acceptance of R1–R25.
7. Deploy the unified ownership evaluator and new required-check semantics on main.
8. Re-run the dual-system historical scan for the current candidate.
9. Obtain a new authoritative claim through System A under R17, explicitly bound to PR #1661.
10. Update the manifest, INDEX, prompt, session evidence, and PR body.
11. Re-run the three required checks.
12. Only when all required gates reach a successful conclusion for the same head and the same ledger snapshot may a Ready review be requested separately.

If any step fails, keep `UNRESOLVED` and Draft.

---

# Chapter 8: Implementation, Migration, and Authorization Boundaries

## R30 — This Protocol Is a Separate Governance Work Item

The implementation required by this protocol involves at least:

```text
scripts/ci/claim_work_item.py
scripts/ci/claim_work_item_id.py
scripts/ci/check_work_item_uniqueness.py
scripts/ci/check_work_item_claims.py
GOV-DOC-002 implementation
shared ownership evaluator
offline concurrency tests
workflow wiring and required-check validation
legacy claim inventory
```

The above paths define the design scope; they are not a list of modifications currently authorized.

This implementation must be handled as a **new, separate governance work item**.

## R31 — Bootstrap Restrictions for a New Work Item ID

ID allocation remains suspended.

Therefore:

- This protocol does not allocate a new Work Item ID by itself;
- It does not specify a particular ID;
- It does not use OFFSET;
- It does not allow a System B ref to be created first and System A to be added afterward;
- It does not allow manually writing a System A record;
- It does not allow a temporary ID in the PR body to be passed off as an obtained claim.

This protocol may first be saved as governance design text, but it cannot be used to claim that a valid implementation Work Item has been created.

Before the new protocol is deployed, the legitimate registration path for the implementation work item is:

```text
NOT_ESTABLISHED
```

SESSION_OWNER must separately approve a bootstrap registration mechanism, or the protocol implementation must first be completed through another existing governance carrier that is both authorized and legitimate. Executors must not invent a third claim system on their own.

## R32 — Implementation Order

Implementation must follow this order:

1. Establish the unified ownership evaluator and its pure offline tests;
2. Explicitly designate System A as the sole authoritative source;
3. Change the System B writer to reject new claims;
4. Migrate the System B required check to consume the unified evaluator;
5. Migrate the GOV-DOC-002 uniqueness check to consume the same evaluator;
6. Establish the historical B ref inventory and quarantine classifications;
7. Execute all R24 tests;
8. Validate all required checks on main;
9. Generate a migration audit report;
10. Have SESSION_OWNER accept against the exact SHA;
11. Only then resume new ID allocation.

Do not resume ID allocation first and add the ownership protocol afterward.

## R33 — Migration Must Not Change Existing Governance Objects

This protocol does not authorize modification of:

- AID-2026-313;
- ops PR #161;
- Issue #1499;
- Issue #1562;
- The Ready / merge status of PR #1661;
- Branch protection;
- Merge queue;
- Deletion, transfer, release, or tombstone status of existing claims.

If any of these objects need to be modified, separate authorization is required.

---

# Chapter 9: Protocol Acceptance and Version Management

## R34 — Conditions for the Protocol to Take Effect

Acceptance of this protocol text does not mean that the protocol has taken effect.

Protocol states are:

```text
DRAFT
DESIGN_ACCEPTED
IMPLEMENTATION_IN_PROGRESS
IMPLEMENTATION_VALIDATED
ACTIVE
SUSPENDED
```

Status for this round:

```text
DESIGN_ACCEPTED
```

`ACTIVE` may be explicitly declared by SESSION_OWNER for the exact main SHA only after R16, R25, and R32 have all been completed.

## R35 — Version Upgrades

The following changes require a protocol version upgrade:

- Changing the sole authoritative source;
- Modifying the necessary and sufficient conditions of Owns();
- Changing the semantics of `pull_request: null`;
- Restoring independent writes by System B;
- Introducing a new claim status;
- Allowing deletion, transfer, release, or `ABANDONED` compensation;
- Modifying candidate numbering allocation rules;
- Changing the shared determination contract of the two required checks.

Without a version upgrade, these semantics must not be changed silently in execution scripts.

---

# Items Not Resolved by This Protocol

The following matters cannot be treated as if they have already been resolved within protocol v1:

1. **Legitimate registration path for the new protocol implementation work item: `NOT_ESTABLISHED`.** The current dual-system ID allocation is suspended, and v1 itself cannot use an ID it has not obtained to automatically create its own implementation work item.

2. **Complete inventory of historical System B refs: `NOT_RECORDED`.** Shared facts exist for some IDs, but there is no complete ref inventory that this protocol can cite, nor the complete commit and original record text for every ref.

3. **Final disposition of historical conflicts for 409 and 412: `UNRESOLVED`.** This protocol requires retention and quarantine; it does not authorize resolution of existing conflicts.

4. **Record-by-record correspondence between System A and System B records for 410 and 411: `NOT_RECORDED`.** Current facts are insufficient to prove that each B ref and A ledger record belong to the same claim lifecycle.

5. **Implementation to disable the System B writer: `NOT_IMPLEMENTED`.** This protocol requires stopping independent new claims, but the specific code changes and deployment mechanism for preventing old executors from continuing to invoke it have not been implemented.

6. **Actual invocation topology of required checks: `NOT_RECORDED`.** An implementation audit is needed to confirm whether the three checks can share one evaluator and how the current workflows pass the ledger snapshot.

7. **Specific file path and API for the unified evaluator: `NOT_ASSIGNED`.** This protocol defines a logical interface and does not fabricate an existing module, function, or invocation method.

8. **Migration classification data for historical B refs: `NOT_RECORDED`.** A read-only scan and audit output are required; ownership must not be automatically claimed by inferring a source branch or manifest path.

9. **Corruption recovery and historical duplicate-record handling for the System A ledger: `NOT_SPECIFIED`.** v1 requires fail-closed behavior but does not specify an automatic repair mechanism or a mechanism for selecting a winning record.

10. **Idempotent retry capability of the claim writer: `NOT_VERIFIED`.** v1 requires CAS as the sole authoritative write mechanism, but the specific idempotent behavior of the writer when a timeout occurs, the client loses its response, or the server has already successfully pushed must be confirmed through implementation review and testing.

11. **Snapshot consistency when the ledger changes while a required check is running: `NOT_IMPLEMENTED`.** The same authoritative ledger snapshot must be used throughout a single determination; the specific artifact or checkout-pinning method is left to implementation design.

12. **Switch-over window for the old protocol: `NOT_SCHEDULED`.** Between disabling the B writer and deploying the new evaluator, it cannot be claimed that the two systems have completed their consistency migration.

---

## SESSION_OWNER Final Ruling Record

```text
SESSION_OWNER_ACCEPTED

Protocol:
  Work Item ID 双 claim 系统所有权与一致性协议 v1
  version: 1.0
  state: DESIGN_ACCEPTED
  active: false

Authority:
  system A: sole authoritative ownership source
  system B: legacy evidence / no independent new claims

Ownership:
  pull_request_number=null:
    belongs to no PR
    remains ID-blocking
  source_branch:
    not ownership proof
  manifest_path:
    not ownership proof

Consistency:
  all required checks use one evaluator
  GOV-DOC-002 uses the same decision
  incomplete/conflicting evidence fails closed

Partial success:
  no new A+B dual-write protocol
  no release/delete/transfer/ABANDONED authorization

Allocation:
  suspended until implementation and deployment
  no OFFSET
  no specific ID
  no max+1 before ACTIVE

Legacy:
  AID-2026-409: preserve and quarantine conflict
  AID-2026-412: preserve and quarantine conflict
  AID-2026-410 / 411: preserve; exact record linkage NOT_RECORDED

PR #1661:
  OPEN / DRAFT
  Work Item ID: UNRESOLVED
  recovery only after protocol ACTIVE

Implementation:
  separate governance work item required
  ID: NOT_ASSIGNED
  source write authorization: NOT_GRANTED
  PR Ready: NOT_AUTHORIZED
  merge: NOT_AUTHORIZED
```

**The decisive principle of this protocol: A Work Item ID has only one authoritative ownership record; any other system may only provide historical evidence or consume the authoritative determination, and may no longer independently grant ownership.**

### Chinese–English Section Correspondence

| Chinese section title | English section title | Source line range (approx.) |
|---|---|---:|
| Work Item ID 双 claim 系统所有权与一致性协议 v1 | Work Item ID Dual-Claim System Ownership and Consistency Protocol v1 | 48–74 |
| 0. 规范目的与适用范围 | 0. Purpose and Scope of the Protocol | 52–74 |
| 第一章：权威来源与所有权契约 | Chapter 1: Authority Source and Ownership Contract | 75–257 |
| R1 — 唯一权威来源 | R1 — Sole Authoritative Source | 77–128 |
| R1.1 — 选择系统 A 的理由 | R1.1 — Rationale for Selecting System A | 105–128 |
| R2 — 唯一所有权定义 | R2 — Definition of Sole Ownership | 129–167 |
| R3 — `pull_request: null` 的明确语义 | R3 — Explicit Semantics of `pull_request: null` | 168–191 |
| R4 — `source_branch` 不构成所有权证据 | R4 — `source_branch` Does Not Constitute Ownership Evidence | 192–219 |
| R5 — `manifest_path` 不构成所有权证据 | R5 — `manifest_path` Does Not Constitute Ownership Evidence | 220–239 |
| R6 — 同一 ID 的唯一性与拒绝规则 | R6 — Uniqueness and Rejection Rules for the Same ID | 240–257 |
| 第二章：双门禁统一判定 | Chapter 2: Unified Determination Across Both Gates | 258–378 |
| R7 — 唯一判定器 | R7 — Sole Evaluator | 260–315 |
| R8 — 两个 required check 必须共享同一判定 | R8 — Both Required Checks Must Share the Same Determination | 316–340 |
| R9 — Required check 结果映射 | R9 — Required Check Result Mapping | 341–355 |
| R10 — 系统 B required check 的迁移语义 | R10 — Migration Semantics for the System B Required Check | 356–378 |
| 第三章：部分成功、孤儿 claim 与禁止操作 | Chapter 3: Partial Success, Orphan Claims, and Prohibited Operations | 379–524 |
| R11 — 新协议下的写入原则 | R11 — Write Principle Under the New Protocol | 381–402 |
| R12 — 部分成功的处理 | R12 — Handling Partial Success | 403–450 |
| R13 — 禁止的补偿操作 | R13 — Prohibited Compensating Operations | 451–467 |
| R14 — 允许的操作 | R14 — Permitted Operations | 468–482 |
| R15 — 孤儿 claim 的固定声明格式 | R15 — Fixed Declaration Format for Orphan Claims | 483–524 |
| 第四章：取号协议 | Chapter 4: ID Allocation Protocol | 525–771 |
| R16 — 新协议生效前禁止分配新 ID | R16 — New ID Allocation Is Prohibited Before the New Protocol Takes Effect | 527–541 |
| R17 — 新协议下的合法取号顺序 | R17 — Legitimate ID Allocation Order Under the New Protocol | 542–731 |
| R18 — 不再允许系统 B 独立抢号 | R18 — Independent ID Competition by System B Is No Longer Allowed | 732–745 |
| R19 — 为什么不采用 pending 双写 | R19 — Why Pending Dual Writes Are Not Adopted | 746–771 |
| 第五章：联合状态机 | Chapter 5: Joint State Machine | 772–829 |
| R20 — 状态定义 | R20 — State Definitions | 774–795 |
| R21 — `ORPHAN` 和 `SPLIT` 不自动过期 | R21 — `ORPHAN` and `SPLIT` Do Not Expire Automatically | 796–801 |
| R22 — 状态转移限制 | R22 — State Transition Restrictions | 802–829 |
| 第六章：离线并发验收标准 | Chapter 6: Offline Concurrency Acceptance Criteria | 830–1013 |
| R23 — 测试总要求 | R23 — General Test Requirements | 832–856 |
| R24 — 最少 12 个离线测试 | R24 — At Least 12 Offline Tests | 857–990 |
| R25 — 测试通过条件 | R25 — Test Passing Conditions | 991–1013 |
| 第七章：迁移与恢复 | Chapter 7: Migration and Recovery | 1014–1117 |
| R26 — 既有 409 残留 | R26 — Existing 409 Remnant | 1016–1043 |
| R27 — 既有 412 残留 | R27 — Existing 412 Remnant | 1044–1068 |
| R28 — 411 与 410 历史状态 | R28 — Historical Status of 411 and 410 | 1069–1088 |
| R29 — PR #1661 的最小恢复步骤 | R29 — Minimal Recovery Steps for PR #1661 | 1089–1117 |
| 第八章：实施、迁移和授权边界 | Chapter 8: Implementation, Migration, and Authorization Boundaries | 1118–1197 |
| R30 — 本规范属于独立治理工作项 | R30 — This Protocol Is a Separate Governance Work Item | 1120–1139 |
| R31 — 新工作项 ID 的引导限制 | R31 — Bootstrap Restrictions for a New Work Item ID | 1140–1162 |
| R32 — 实施顺序 | R32 — Implementation Order | 1163–1180 |
| R33 — 迁移不得改变既有治理对象 | R33 — Migration Must Not Change Existing Governance Objects | 1181–1197 |
| 第九章：规范验收与版本管理 | Chapter 9: Protocol Acceptance and Version Management | 1198–1239 |
| R34 — 协议生效条件 | R34 — Conditions for the Protocol to Take Effect | 1200–1222 |
| R35 — 版本升级 | R35 — Version Upgrades | 1223–1239 |
| 本规范未解决项 | Items Not Resolved by This Protocol | 1240–1383 |
| SESSION_OWNER 最终裁定记录 | SESSION_OWNER Final Ruling Record | 1270–1383 |
| 决定性原则 | Decisive Principle | 1327–1327 |

---

# Chapter 10: ALLOCATION-GOVERNANCE v2 (supersedes the R1 occupancy semantics)

Effective date: 2026-12-01. Source ruling: `chatgpt-session-ops` account acct1, conversation `6b0e8a5f-2dc8-83ec-ad08-f69df37111e8` (`reply-6b0e8a5f-165232.md`, `reply-6b0e8a5f-192826.md`, `reply-6b0e8a5f-193212.md`, `reply-6b0e8a5f-193924.md`).

This chapter **supersedes the occupancy semantics expressed by R1 item 1** (`refs/heads/work-item-claims` is the sole authoritative ownership source). The historical R1 text is preserved, not rewritten.

## R36 — Occupancy invariant v2

```text
Occupied(x)  ⇔  B(x) ∨ D(x)
```

| Symbol | Definition |
|---|---|
| `B(x)` | the authoritative ledger carries a record for that AID |
| `D(x)` | `14-ai-development/work-items/<AID>/` exists on main |
| `A(x)` | `refs/heads/aid-claims/<AID>` currently exists |

The only duty of `A` is to be the **concurrency linearization lock during allocation**. `A` no longer establishes permanent occupancy, historical existence, or ABANDONED history.

`A only` is **not** occupancy, and it is **not** reuse: it means the claim has not yet been admitted by the authoritative ledger or by a directory, and must enter admission review.

## R37 — The single authoritative location of the ledger

The authoritative location of `14-ai-development/work-items/registry/work-item-claims.yaml` is **main**. From this chapter onward the `work-item-claims` branch is retired as a storage location and is no longer read as a data source by any checker.

Two levels must not be confused:

- `scripts/ci/aid-claims/records/<AID>.yaml` and `scripts/ci/aid-claims/events/<AID>/*.yaml`: **per-claim records and events**, which stay only inside the commits their refs point to, are never committed to main, and are never authoritative from main.
- `registry/work-item-claims.yaml`: the **registry ledger**, which is authoritative on main.

## R38 — Completion predicate

```text
Completed(x)  ⇔  PR(x).mergedAt ≠ null  ∧  D(x)
```

`PR merged` does not mean `the AID was delivered`. A binding whose pull request merged while `D(x)` is false must not be recorded as `MERGED`.

## R39 — Terminal statuses and permanent non-reuse

```text
MERGED | ABANDONED | EXPIRED | INVALIDATED
```

All four are terminal; `reusable_statuses: []`.

```text
ABANDONED(x) ∨ EXPIRED(x) ∨ INVALIDATED(x) ⇒ NeverAllocateAgain(x)
```

This does not change because the claim ref still exists, because the original pull request was reopened, because the directory was later deleted, because the ledger was migrated, or because the claimant left the project.

`INVALIDATED` means **the allocation failed governance admission, or was invalidated by an explicit governance decision**. It does not mean the claim lease expired (that is `EXPIRED`) and it does not mean the bound pull request closed unmerged (that is `ABANDONED`). Every `INVALIDATED` record carries at least one `evidence` entry stating the failed admission or the missing deliverable.

## R40 — Binding lifecycle

```text
PR_BOUND → PR CLOSED(unmerged) → BOUND_TO_CLOSED_PR → UNBOUND_PENDING_REBIND
                                                        ├─ lawful rebind (PR_REBOUND) → PR_BOUND
                                                        └─ deadline passed → ABANDONED
```

Events record the non-overwritable binding history; the record and the ledger are projections of the current state. A lawful rebind publishes the `PR_REBOUND` event, updates the record and updates the ledger in the same change, and the new pull request must be OPEN and must actually modify that AID's directory. Changing only the record or only the ledger is a violation, not a partial rebind.

## R41 — Admission and lease

1. A claim must be made in the same change as its first substantive work carrier: required `manifest.yaml` fields, at least one substantive artifact, the claim ref, and a `CLAIMED` ledger record.
2. Creating only a claim ref does not constitute a lawful claim.
3. Within 24 hours of `claimed_at` a valid carrier pull request must exist (OPEN, actually modifying that AID's directory); otherwise the claim becomes `ABANDONED`.
4. If the lease passes with no carrier, it becomes `EXPIRED`.
5. If the admission condition itself does not hold (no directory, no valid manifest), it becomes `INVALIDATED`; an unexpired TTL never supplies validity to an inadmissible claim.

## R42 — Allocation rights and delivery rights are separate

The right to allocate an identifier is not the right to declare work complete, the right to merge a pull request is not the right to declare delivery, and the permanence of a historical identifier outranks any current claim state. These three are non-negotiable boundaries of this chapter.
