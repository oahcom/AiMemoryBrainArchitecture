---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-417/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied task specification; byte-level provenance awaits operator verification."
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
    canonical_scope: "DEF-gates-22, DEF-gates-23 and DEF-gates-25 Owner decision requests"
    canonical_scope_id: "GOVERNANCE-GATE-DECISION-REQUEST-2026-11-29"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-417 — Executed Prompt Snapshot

## 1. Task identity

**Repository:** `oahcom/AiMemoryBrainArchitecture`

**Work Item ID:** `AID-2026-417`

**Base branch:** `main`

**Base commit:**

`b6196c47da929d137e751671787484e489d7d23b`

**Implementing AI session:**

`implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7`

**Task:** Record three governance defects requiring Owner decisions as in-tree Informative decision requests. Do not implement the defects.

## 2. Background and measured facts

All measurements below are supplied by the operator. Preserve the reported numbers, paths, identifiers and output text. Do not represent them as independently reproduced measurements.

### D1 — DEF-gates-22: Two independent work-item claim ledgers

1. `scripts/ci/check_work_item_uniqueness.py` reads the YAML ledger on `refs/heads/work-item-claims`:

   `14-ai-development/work-items/registry/work-item-claims.yaml`

2. This check context is required.

3. PR #1640 successfully claimed `AID-2026-350` using:

   `scripts/ci/claim_work_item.py --id AID-2026-350 --pull-request 1640`

4. Claim commit:

   `e6a377d1dfb2871f337686fb46c38fd886c5d6f7`

5. The required gate became green.

6. Another checker, `scripts/ci/check_work_item_claims.py`, reads Git refs:

   `refs/heads/aid-claims/<AID>`

   This check context is non-required.

7. On the same PR, it reported:

   `VIOLATION: UNCLAIMED_ID AID-2026-350 (14-ai-development/work-items/AID-2026-350/manifest.yaml): no refs/heads/aid-claims/AID-2026-350; claim the id before adding the record`

   `WORK ITEM ID CLAIM: VIOLATION (base=15fb2013... head=017f48c7... claim_refs=3 checked=0 violations=1 mode=changed)`

8. The repository contains 190 work items, while only 3 refs exist under `aid-claims/`.

**Observed consequence:** Two independent ledgers claim to represent the same claim semantics but do not recognize each other's claims. The required check can pass while the non-required check continues to report an unclaimed ID.

**Required Owner decision question:**

Which ledger is the sole authoritative source for work-item ID claims?

**Options and consequences:**

- A: The YAML ledger on `refs/heads/work-item-claims` is the sole authoritative claim source. The `aid-claims/<AID>` refs cease to be an independent claim prerequisite; checker and write semantics must align with the YAML authority.
- B: The `refs/heads/aid-claims/<AID>` refs are the sole authoritative claim source. The YAML ledger and its required checker must be reconciled with that authority.
- C: The two ledgers have explicitly separate governance responsibilities. Their meanings, write ordering and failure semantics must be distinguished rather than treating both as the same claim requirement.

### D2 — DEF-gates-23: Prompt-to-commit trace ratchet only checks the PR increment

1. `Prompt-to-commit trace (ratchet)` is non-required.

2. When PR #1640 introduced `AID-2026-350`, the ratchet reported:

   `RATCHET NEW_FINDINGS:AID-2026-350:NO_TRACE`

3. At that time, base was `15fb2013`, which did not contain the work item.

4. After merge, the same command was executed with:

   - Base: `9ff0221f1`
   - Head: `b6196c47`

5. Its output was:

   `PRIMARY NO_TRACE=181 / TRACEABLE=15 / EXIT=0`

6. There was no `RATCHET` line because the base already contained `AID-2026-350`; the item was no longer new in the PR increment.

**Observed consequence:** A NO_TRACE item can be detected as a new finding during a PR, then disappear from the incremental ratchet output after merge even though the underlying historical debt remains.

The ratchet is also non-required, so this incremental check does not itself constitute a merge-blocking condition.

**Required Owner decision question:**

What visibility policy should apply to unresolved historical NO_TRACE debt?

**Options and consequences:**

- A: Retain the PR-increment-only ratchet. New NO_TRACE items are reported when introduced, but the ratchet does not guarantee continuing visibility after merge.
- B: Preserve visibility of unresolved historical NO_TRACE debt after base advancement. Debt identification, resolution and historical recording rules must be defined.
- C: Maintain both new-finding detection and historical-debt detection as separate reporting dimensions, with separately defined resolution conditions.

### D3 — DEF-gates-25: Governance document and branch-protection payload disagree

1. `14-ai-development/PR-GOVERNANCE-001.md` states:

   `strict: true`

2. It also states:

   `16 platform-required contexts (the governance declaration lists 17 contexts; Protection fingerprint is not yet platform-required)`

3. The operator measured the following endpoint:

   `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

4. The actual response reported:

   `strict: false`

5. The actual protection payload contained 17 required contexts.

6. The current declaration block:

   `<!-- declared-check-contexts -->`

   contains 19 entries:

   - 17 required contexts.
   - `Protection fingerprint`.
   - `Work-item claim uniqueness`.

7. The existing checker is:

   `scripts/check_declared_check_contexts.py`

8. It checks only context-name set inclusion:

   `required ⊆ declared ⊆ produced`

9. It does not validate `strict` or the prose count assertions.

**Observed consequence:** The governance document describes a protection strength that differs from the actual API payload. Readers may overestimate the effective branch-protection state. The existing context-name checker cannot detect the discrepancy.

**Required Owner decision question:**

Should the target protection state for `main` follow the currently measured protection payload, or should the actual configuration be brought into alignment with the protection strength described in the governance document?

**Options and consequences:**

- A: The actual protection payload is the factual source of current governance state. Documentation must accurately reflect `strict: false` and 17 required contexts. This does not itself approve that state as the permanent target.
- B: The protection strength described in the governance document represents the intended target. The actual configuration must be formally authorized and aligned with that target; editing documentation alone does not establish implementation.
- C: Explicitly distinguish actual protection state from intended target state. Record both and preserve their difference as an outstanding matter.

## 3. Decision and adjudication boundary

The three defects are recorded as governance discrepancies requiring Owner decisions.

The following are not assumed or authorized:

- The YAML claim ledger has not been declared authoritative.
- The Git-ref claim ledger has not been declared authoritative.
- Historical NO_TRACE debt policy has not been selected.
- The required status of the trace ratchet has not been changed.
- The intended `main` branch protection state has not been approved.
- No branch-protection configuration has been modified.
- No CI checker or workflow has been modified.

Each defect must have exactly one named Owner decision question.

Options must state consequences without implying that an option has been chosen.

No implementation recommendation may be presented as an approved decision.

## 4. Delivery contract

All generated repository files must be supplied using explicit file blocks:

`===FILE: <path>|CREATE===`

or:

`===FILE: <path>|REPLACE===`

For replacements, include:

`---OLD---`

`---NEW---`

and terminate with:

`===END===`

Do not use Markdown code fences around file blocks.

The decision request must:

1. Be Informative.
2. State measured facts and their provenance.
3. Have three defect sections.
4. Contain exactly one Owner decision question per defect.
5. List the available options and their consequences.
6. Declare an implementation freeze pending Owner decisions.
7. Avoid claiming any approval, acceptance, authorization or decision has occurred.

The work-item manifest must:

- Use Work Item ID `AID-2026-417`.
- Use base commit `b6196c47da929d137e751671787484e489d7d23b`.
- Use `NOT_RECORDED` when no corresponding tracking Issue is supplied.
- Record the implementing session separately from any unverified prompt provenance.
- Keep prompt SHA-256 and Git blob SHA as placeholders until the operator calculates them after writing the file.

The session-evidence document must include the implementing session identifier and must not claim independent transcript verification.

The INDEX addition must preserve the existing table's column count.

The PR title and body must contain:

- `Work Item ID: AID-2026-417`
- `Related issue(s):`
- `AI-assisted work: YES`
- `Session evidence reference(s):`
- `BILINGUAL-MANIFEST: COMPLETE`
- An Issue mapping table.

Do not fabricate Issue numbers.

## 5. Classification and implementation boundary

The work is documentation-only and classified as `DOC/GOVERNANCE`, risk `R1`.

No implementation changes are in scope.

The following paths and resources must remain unchanged:

- `scripts/`
- `.github/workflows/`
- `refs/heads/work-item-claims`
- `refs/heads/aid-claims/`
- Historical traceability records and baselines.
- GitHub branch protection settings.
- Any implementation associated with DEF-gates-22, DEF-gates-23 or DEF-gates-25.

The decision request must freeze the relevant governance changes until the Owner separately decides all three questions.

Fact collection and review discussion may continue during the freeze.

## 6. Required output files

1. `14-ai-development/work-items/AID-2026-417/decision-request.md`
2. `14-ai-development/work-items/AID-2026-417/manifest.yaml`
3. `14-ai-development/work-items/AID-2026-417/session-evidence.md`
4. `14-ai-development/work-items/AID-2026-417/prompt-v1.md`
5. One registration row in `14-ai-development/work-items/INDEX.md`
6. PR title and PR body.

## 7. Verification and truthfulness requirements

Do not claim that files have been committed, a claim has been registered, a PR has been created, tests have passed, or an Owner decision has been obtained unless independently established.

The operator will calculate and replace:

- `prompt_sha256`
- `prompt_file_blob_sha`

after materializing this prompt snapshot.

The prompt snapshot itself must not invent either digest.

The final work-item record must distinguish authored artifacts from repository-applied, committed, reviewed, merged and accepted artifacts.

## 8. Final implementation-session identity

implementing_ai_session: 6b0bebd1-35b8-83ec-8aac-71bd6c9c13f7

This identifier is supplied for recording in the session evidence. Its inclusion does not independently establish platform transcript authenticity or verification.
