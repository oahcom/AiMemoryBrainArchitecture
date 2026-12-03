---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED (session ses_dc5f9642effefCwV1X2ImVt6bx)"
      approved_version:
        scheme: content-hash
        value: "f8b7f4daa7415e383c613d8fc834b47a3377edf2ccfe9c61928ed0beeb96b6a5"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "origin/main = e3385b8823401d2054d28229e6ee3ac5ebd32079"
        - "GitHub branch protection: strict=false; three required checks"
        - "main check-runs: six consecutive pushes without required-check failure"
        - "2026-12-03 OPEN PR inventory: four PRs; no qualifying PR"
        - "Approval is exercised by the coordinating session on behalf of USER-PRINCIPAL-DELEGATED; this is not third-party independent approval or independent review."
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "Adds a governance change freeze decision without replacing existing decision records."
      effective_date: "2026-12-03, upon merge"
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
---

# Governance Change Freeze

## 1. Decision and Authority Boundary

This document is issued under the identity `USER-PRINCIPAL-DELEGATED`. Owner authority is exercised on behalf of that identity by the coordinating session, session ID `ses_dc5f9642effefCwV1X2ImVt6bx`.

For the avoidance of doubt, this document is issued through the coordinating session acting on behalf of the delegated principal. It does not constitute third-party independent approval or independent review. It does not claim approval or endorsement by any independent party.

The repository has registered self-issued authorization presented as Owner action as a governance defect:

`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`

Its failure mode is recorded verbatim as `Self-issued delegation presented as Owner act`, with status `OPEN` / `NOT_REMEDIATED`. This decision must not be interpreted as remediation, exemption, or status modification of that defect.

## 2. Freeze Scope and Decision

A governance change is a PR that modifies only `.github/workflows/*`, `00-governance/*`, `14-ai-development/*`, and `scripts/ci/*`, without modifying `crates/**`.

The freeze applies to the creation and further advancement of such PRs. It is not a retrospective review or reversal of changes already merged.

Upon merge of this document, governance PRs are suspended during the freeze period, including new PR creation and continued advancement, unless admitted under the itemized whitelist rules in Section 3. A PR not included in the whitelist receives no automatic advancement eligibility based on urgency, historical task status, documentation cleanup, or thematic similarity.

## 3. Whitelist and Admission Evidence

The whitelist admits only PRs that actually fix a required check that is red on main during the freeze period. PR titles, task names, change themes, and author assertions cannot independently establish eligibility.

Branch protection was measured as `strict: false`. Its three required checks are:

1. `rust-workspace-test`
2. `BMCP conformance suite (hard gate)`
3. `GOV-DOC-001 structural checks`

Admission requires itemized measured conclusions for all three required checks and evidence that the target PR actually fixes the corresponding `failure` on main. A `success`, `in_progress`, `MISSING`, or untriggered run alone does not demonstrate remediation of a red main gate.

**Empty as of the measurement time.**

Measurement time: 2026-12-03, same measurement batch; the `origin/main` baseline was `e3385b8823401d2054d28229e6ee3ac5ebd32079` (2026-12-03 12:26:44 +0800).

Measurement method: Read the required-check configuration from GitHub branch protection, then individually read the head commit check-runs for every OPEN PR at that time. Also read the main baseline and preceding consecutive push check-runs to determine whether any required check still had an unremediated `failure`.

Results:

| OPEN PR | Measured conclusions for the three required checks | Admission |
|---|---|---|
| #2438 | All three `MISSING` | Not admitted |
| #2435 | All three `in_progress`, with empty conclusions | Not admitted |
| #2433 (Draft) | All three `success` | Not admitted |
| #2429 (Draft) | All three `in_progress` | Not admitted |

Current baseline `e3385b8823` on main: `rust-workspace-test` was `success`, `GOV-DOC-001 structural checks` was `success`, and `BMCP conformance suite (hard gate)` was still running at that time (no conclusion).

Since `8ebdc7a9b7` (2026-12-03T04:12:59Z), there have been **6** consecutive pushes without any required check `failure` (some commits did not produce a `rust-workspace-test` run because of path filtering; these were untriggered, not failures).

Immediately beforehand, `GOV-DOC-001 structural checks` was `failure` on two main pushes: `9809592b60` (2026-12-03T04:11:05Z) and `275fd03e49` (2026-12-03T04:12:46Z). It turned green starting at `8ebdc7a9b7`. An earlier occurrence of the same red check persisted through multiple main pushes between 2026-12-02T18:20Z and 2026-12-03T02:11Z. It was fixed by `c98d1d9c63` (`fix(ci): give GOV-DOC-001 a real push event mode (AID-2026-982)`, PR #2405), after which it turned green.

Consequently, at the measurement time, no OPEN PR was fixing a required check that was red on main. The whitelist is empty. None of the PRs above may be added merely to populate the whitelist.

The repository has sustained PR traffic, with main receiving a new merge every 1–3 minutes during the measurement window. The whitelist therefore uses dynamic measured admission rather than treating fixed PR numbers as permanent eligibility.

## 4. Unfreeze Conditions

The freeze does not automatically end following one successful run or the merge of any particular PR.

The following machine-verifiable conditions must all be satisfied:

1. All three required checks must produce `success` on **10 consecutive pushes** to main.
2. Each of the three checks must have an explicit `success` conclusion on every counted push. `MISSING`, `in_progress`, `failure`, and any other non-success conclusion do not count.
3. No new governance exemption or baseline change may occur during the complete observation period.
4. Check-runs records covering all 10 consecutive pushes and evidence of governance-configuration differences must be available.

Currently, only **6** consecutive pushes have occurred without a required-check `failure`, and some runs were untriggered because of path filtering. The unfreeze conditions above are therefore not satisfied.

Satisfying the machine-verifiable conditions does not automatically lift the freeze. A new in-repository release decision under Section 6 remains mandatory.

## 5. Limitations and Non-Retroactivity

The constraints of this decision are strictly limited as follows:

1. This freeze is not retroactive and does not require reverting any already merged changes.
2. It does not affect architecture convergence work or implementation PRs under `crates/**`.
3. It does not change the effect or validity of any existing ADR or decision record.
4. It does not change the conclusion `canonical current version: NOT DECLARED` at `08-bmcp-protocol/protocol-index.md:114`.
5. It does not modify any existing baseline, allowlist, exemption, gate threshold, or other governance parameter.

This document itself is outside the scope of this freeze: the freeze takes effect upon its merge, while this document is written to disk before that event. This is solely a statement of the effective-time sequence and does not establish a general exemption for subsequent governance PRs.

## 6. Release Authority and Procedure

This freeze may only be lifted by `USER-PRINCIPAL-DELEGATED` (acting through a coordinating session on its behalf) through a new in-repository decision record. Such release likewise does not constitute independent approval.

The release record must explicitly reference this document, provide complete measured evidence for the unfreeze conditions, and specify the effective release time. No external party, independent review party, or other identity not authorized by this decision may independently declare the freeze lifted.

## 7. Effective Status

`EFFECTIVE UPON MERGE`

This document takes effect when merged into the repository. It imposes no governance PR freeze before that merge; after the merge, it shall be applied as specified herein.

## 8. Relationship to Existing Records

This document does not replace `OWNER-RULING-2026-12-02-V3-APPROVED.md`.

This document does not modify `14-ai-development/governance/owner-ruling-consumption-register-2026-12-02.md`.

This document does not modify any existing file. It follows an append-only principle and adds only this decision and its English mirror. Existing records retain their existing effect and are not automatically invalidated, revised, or reclassified by this addition.
