---
document_metadata:
  domain: ai-development
  role: work-record
  steward: USER-PRINCIPAL-DELEGATED
  lifecycle:
    approval:
      decision_status: Approved
      approver: OWNER-PROXY
      decision_date: 2026-12-02
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Current-Version
      evidence_reference:
        - "Owner-proxy ruling: B4 Pilot #2, O1–O5"
        - "B4 runbook: chatgpt-session-ops archive, conversation 6b0f9106-113238"
        - "AID-2026-050 original registration commit: 9544ebf0931ee302d7f19a50fc9e26df6eb43e59"
        - "AIMB delivery base: 5958ff03824ca0424aba6557023164780b7f17c7"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: 2026-12-02
      last_verification_note: "Registration and historical-exception facts are supplied by the coordinator and accepted by the owner-proxy ruling. The B4 runbook is a local archive artifact, not a Git-tracked repository document."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
    archival: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: "ai-development/work-item/AID-2026-050/b4-pilot-2-continuation-adoption-record"
    canonical_scope_keywords:
      - "AID-2026-050"
      - "B4 Pilot #2"
      - "continuation"
      - "adoption record"
      - "BMCP"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md"
    zh-CN: null
---

# B4 Pilot #2 — AID Continuation and Adoption Record

## 1. Purpose

This record adopts the existing AIMB work item `AID-2026-050` as the registered implementation identity for B4 Pilot #2.

It supplements the original registration with the B4 delivery context. It does not create a new AID, recreate the original registration, replace the original manifest, or alter the frozen prompt.

The adoption is made under the owner-proxy rulings O1–O5 dated 2026-12-02.

## 2. B4 identity and runbook authority

- Workstream: B4
- Pilot: Pilot #2
- Target: AIMB `validate_bmcp_message`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Adopted work item: `AID-2026-050`
- Delivery base: `5958ff03824ca0424aba6557023164780b7f17c7`

The governing B4 runbook is a local archive artifact, not a document tracked in any Git repository.

Runbook citation:

- Archive: `chatgpt-session-ops`
- Path: `scripts/accounts/acct3/replies/reply-6b0f9106-113238.md`
- Conversation: `6b0f9106-113238`
- SHA-256: `5baa5d843ceb3d40d7edc52f279666b62b3af9569d18713f132da1c9b82f0ce6`
- Git tracked: `NO` (`replies/` is gitignored)
- Section: `## 3. B4 — Pilot #2: AIMB validate_bmcp_message`

The runbook is cited as an archive source. This record does not imply that the runbook is present in the AIMB repository.

## 3. Adoption narrative

`AID-2026-050` already identifies the exact `validate_bmcp_message` work item. It is registered, claimed in the historical work-item sense, DISPATCHED, and has a frozen prompt. Its implementing session is `NOT_ASSIGNED`; no implementation PR or Issue existed at the time of the owner ruling.

The original registration predates the create-only claim mechanism introduced at `AID-2026-389`. The absence of a claim ref is therefore a recognized historical condition, not evidence that this pre-existing work item lacks its original registration.

The B4 pilot adopts that existing identity rather than creating a competing identifier.

The original manifest, original prompt, and historical registration evidence remain authoritative for the registration they record. This continuation record adds the B4 adoption and delivery context only.

## 4. Registration and adoption evidence

The following ten evidence fields constitute the B4 continuation/adoption evidence.

### Evidence field 1 — B4 runbook

- Archive: `chatgpt-session-ops`
- Path: `scripts/accounts/acct3/replies/reply-6b0f9106-113238.md`
- Conversation: `6b0f9106-113238`
- SHA-256: `5baa5d843ceb3d40d7edc52f279666b62b3af9569d18713f132da1c9b82f0ce6`
- Section: `## 3. B4 — Pilot #2: AIMB validate_bmcp_message`
- Tracking status: not Git-tracked; `replies/` is gitignored.

### Evidence field 2 — Existing work-item identity

- AID: `AID-2026-050`
- Title: `Add the validate_bmcp_message tool and report the validation state each arm actually reached`
- Original status: `DISPATCHED`
- Original implementing session: `NOT_ASSIGNED`
- Original implementation state: not started
- No implementation PR or Issue existed at the time of the owner ruling.

### Evidence field 3 — Delivery baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Commit: `5958ff03824ca0424aba6557023164780b7f17c7`
- Role: B4 delivery base, not the original registration base.

### Evidence field 4 — Original manifest identity

- Path: `14-ai-development/work-items/AID-2026-050/manifest.yaml`
- Blob SHA: `c675f89c3adf762fbcf043f93752110c586b4eee`

### Evidence field 5 — Frozen prompt identity

- Path: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`
- Prompt ID: `AID-2026-050-PROMPT`
- Version: `v1`
- Prompt blob SHA: `13058407d9b069bc61fad3d2e1aba0e324192fe8`
- Recorded prompt SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`
- Prompt bytes: `8497`

The prompt blob SHA and recorded content SHA-256 are distinct identifiers and must not be conflated.

### Evidence field 6 — Original registration event

- Registration commit: `9544ebf0931ee302d7f19a50fc9e26df6eb43e59`
- Date: `2026-11-23`
- Pull request: `#737`

This is the historical registration evidence. It is not a claim-ref event.

### Evidence field 7 — Base-tree registration presence

The directory `14-ai-development/work-items/AID-2026-050/` is present in the AIMB base tree:

`5958ff03824ca0424aba6557023164780b7f17c7`

This establishes that the work item is already present at the B4 delivery base.

### Evidence field 8 — Original dispatch branch

The existing remote branch is:

`refs/heads/aid/aid-2026-050-dispatch`

It contains registration documentation only: the manifest, frozen prompt, and registry entry. It is not an implementation branch and is not evidence of completed implementation.

### Evidence field 9 — Historical claim-mechanism exception

The create-only claim mechanism begins at `AID-2026-389`. `AID-2026-050` predates that mechanism.

The owner ruling accepts the absence of a claim ref as a historical exception. The checker does not require a claim ref for an identifier already present in the base tree, as measured at:

- `scripts/ci/check_work_item_claims.py:846`
- `scripts/ci/check_work_item_claims.py:864`

No claim-ref target or claim-record blob is required for this historical work item.

### Evidence field 10 — B4 authorization and supporting records

The B4 continuation is governed by:

- Owner-proxy ruling O1–O5, committed in the same carrier pull request.
- `delivery-addendum-v1.md`, committed in the same carrier pull request.
- EvidenceDossier v2, committed in the same carrier pull request.
- The owner-ruling record, committed in the same carrier pull request.

The in-document references to these three companion documents use their repository paths and the common carrier pull-request number. Their blob SHAs are recorded in the pull-request body and merge commit message, not embedded in one another.

The common carrier pull-request number is assigned when the pull request is opened and must be filled into the PR body and the final reference locations.

## 5. Historical-exception statement

The absence is an accepted historical exception; no `RENEWED` event, replacement claim or manufactured claim is authorized.

No `refs/heads/aid-claims/AID-2026-050` or `refs/heads/aid-claim-events/AID-2026-050` ref is required or to be created.

This record does not create a replacement claim, claim event, renewal event, or claim-ref substitute.

## 6. Incorporation of owner rulings

This continuation record incorporates the owner-proxy rulings as follows:

- **O1 — ACCEPT WITH AMENDMENTS:** B4 Pilot #2 adopts `AID-2026-050`; no second AID is created. The claim-ref requirement is withdrawn and the absence is accepted as a historical exception. Original registration evidence substitutes.
- **O2 — ACCEPT WITH AMENDMENTS:** The separately committed delivery addendum supersedes only the stale tool ordinal and validation-state counts. It corrects AC1 to the fourth tool and AC4 to nine root-only types; requires the eleven unified types to report `semantically_validated`; retains all three validation states; preserves the structural and Applied Delivery Evidence states; prohibits `-32601` for unknown message types; preserves existing-tool error behavior; and leaves the frozen prompt unchanged.
- **O3 — ACCEPT:** Exactly one fourth tool, `validate_bmcp_message`, is authorized with an object-valued `message` argument, dispatching on the contained `message_type` and reusing `parse_dispatch`. The catalog digest must be recomputed from production `tools_catalog()` bytes, never guessed or taken from a fixture. The three byte-identical catalog test expectations must be updated. No other catalog change is authorized, and the three existing tools remain byte-identical.
- **O4 — ACCEPT:** The new tool coexists with `validate_unified_1_2_17_envelope`. The existing unified tool retains its `envelope` argument, its `conditionals_*` success fields, and its `-32602` invalid-JSON behavior. The resulting catalog contains four tools.
- **O5 — ACCEPT WITH AMENDMENTS:** This continuation/adoption record is committed before implementation begins. It uses the historical-exception evidence and the ten evidence fields above; it does not require claim-ref fields and does not recreate the original registration.

The approved delivery addendum is normative for the corrected delivery criteria. The frozen prompt remains authoritative for all compatible requirements not superseded by that addendum.

## 7. Companion-document reference convention

The following companion documents are delivered in the same carrier pull request:

1. `14-ai-development/work-items/AID-2026-050/delivery-addendum-v1.md`
2. `14-ai-development/work-items/AID-2026-050/b4-pilot-2-evidence-dossier-v2.md`
3. `14-ai-development/work-items/AID-2026-050/b4-pilot-2-owner-ruling-record.md`

The common pull-request number is the in-document reference identifier for these companion documents. It is assigned when the pull request is opened.

To avoid circular self-reference, no document in this four-document set embeds the blob SHA of another document in the same set. The four blob SHAs are recorded in the pull-request body and the merge commit message after the blobs exist.

The final committed record must replace the common pull-request-number placeholder with the actual carrier pull-request number. The pull-request body and merge commit message must record all four exact paths and blob SHAs.

## 8. Commit ordering and implementation boundary

The delivery uses two ordered commits on one branch and one carrier pull request.

### Commit 1 — authorization and governance records

Commit the following four documents:

1. This continuation/adoption record.
2. `delivery-addendum-v1.md`.
3. EvidenceDossier v2.
4. The owner-ruling record.

Commit 1 must be present before implementation begins.

The companion-document references use the common pull-request number; the PR body and merge commit message carry the exact blob SHAs.

### Commit 2 — implementation

Only after commit 1 exists may implementation begin.

Commit 2 contains the implementation and its tests, within the exact boundaries authorized by O1–O4 and the delivery addendum.

### Pull-request structure

The two commits may be delivered in one pull request. Separate pull requests are not required: the ordered commits preserve the authorization-before-implementation boundary, while the single carrier PR keeps the approved documents and the implementation under one review and merge record.

The pull request must not merge unless all repository-required checks and governance approvals pass.

## 9. Registry and manifest handling

### 9.1 INDEX.md at commit 1

The existing `AID-2026-050` row is already present and states:

`DISPATCHED — registration only; no implementation exists yet`

Its review cell is:

`NOT_STARTED`

Commit 1 does not change either cell. At that point the implementation has not been delivered or merged, and the adoption documents do not justify representing the work item as implemented or reviewed.

### 9.2 INDEX.md after carrier merge

After the carrier pull request merges, refresh the existing row's Status and Review cells to reflect the actual merged implementation and its actual completed review state.

The Status cell must no longer say that the entry is registration-only or that no implementation exists. It must identify the merged delivery and carrier PR.

The Review cell must be changed from `NOT_STARTED` to the repository-defined completed review value only after the required review has actually completed. Do not record `APPROVED` merely because the PR merged if the required independent or L3 review has not occurred.

The registry refresh must use the status vocabulary and validation rules enforced by the repository at the time of the refresh. It must not invent a new status value.

### 9.3 Manifest

Do not edit `manifest.yaml`.

The manifest is schema-gated. This continuation record and the separately committed addendum provide the B4 adoption and corrected delivery context without mutating the original registration manifest.

The original manifest blob and frozen prompt identity must remain unchanged.

## 10. No second AID

No second AID is created for B4 Pilot #2.

`AID-2026-050` remains the sole work-item identity for this delivery. This record supplements the original registration and does not recreate, renew, replace, or supersede it.

## 11. Final authorization boundary

This record authorizes the B4 continuation/adoption record and establishes the ordered delivery boundary approved by O1–O5.

Implementation is authorized only after this record, the delivery addendum, the EvidenceDossier v2, and the owner-ruling record are committed in commit 1.

The implementation must remain within the approved `validate_bmcp_message` scope and the exact catalog change authorized by O3.

This record does not authorize:

- A second AID.
- A manufactured or renewed claim.
- A change to the original manifest.
- A change to the frozen prompt or its recorded SHA-256.
- Modification, removal, folding, or deprecation of any existing MCP tool.
- Any catalog change beyond the one authorized fourth tool and its computed integrity pin.
- Schema-engine addition, schema migration, transport implementation, or persistence implementation.
- MA or SO-MCP source changes.
- Merge by self-authorization.

Merge remains prohibited until the required CI checks pass, Independent Verifier approves, the Convergence gate passes, and L3 records `APPROVE`.
