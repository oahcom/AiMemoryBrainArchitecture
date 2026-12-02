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
        - "Owner-proxy ruling session: conversation 6b1007be-f9e4-83ec-8ad7-3c1ca55f1ef8"
        - "AID-2026-050 frozen prompt SHA-256: bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338"
        - "AIMB delivery base: 5958ff03824ca0424aba6557023164780b7f17c7"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: 2026-12-02
      last_verification_note: "Each ruling names the evidence it rested on. The claim-ref requirement was withdrawn after measurement showed the ledger begins at AID-2026-389."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
    archival: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: "ai-development/work-item/AID-2026-050/owner-ruling-v1"
    canonical_scope_keywords:
      - "AID-2026-050"
      - "B4 Pilot #2"
      - "owner ruling"
      - "catalog authorization"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "14-ai-development/work-items/AID-2026-050/owner-ruling-v1.md"
    zh-CN: null
---

# OWNER-PROXY RULING — B4 / Pilot #2 / AID-2026-050

## Scope of this record

This record contains the owner-proxy rulings on B4 Pilot #2 for the AIMB `validate_bmcp_message` work item.

These rulings authorize only the explicitly bounded work described below. They do not authorize merge, do not substitute for Independent Verifier or Convergence, and do not grant L3 approval.

The delivery session remains subject to independent verification, cross-repository compatibility convergence, and L3 approval. Self-authorization and self-approval remain prohibited.

The O1 and O5 amendments in this record supersede the corresponding earlier evidence requirements. In particular, the requirement to retrieve a claim-ref target SHA and claim-record blob SHA is explicitly withdrawn.

---

## O1 — AID disposition

**Ruling: ACCEPT WITH AMENDMENTS**

**Chosen option:** (a) Adopt and execute the existing `AID-2026-050` for B4 Pilot #2. Do not create a second AID.

### Evidence

1. `AID-2026-050` already exists in the authoritative AIMB repository.
2. Its manifest identifies the exact `validate_bmcp_message` implementation target.
3. Its status is `DISPATCHED`, its claim is `REGISTERED`, and its prompt is `FROZEN`.
4. No implementation session has been assigned, implementation has not started, and no Issue or implementation PR exists.
5. The existing dispatch branch is documentation-only, not an implementation branch.
6. AID identifiers are permanent and cannot be reused.
7. B4 runbook §3.1 calls for a new AID only after confirming that no existing claim, Issue, PR, or completed work uses the identifier.

The existing registration is the appropriate identity. Creating another AID would unnecessarily introduce competing governance identities.

### Cost of wrong answer

- Creating a second AID introduces permanent duplicate governance history.
- Adopting without verifying the actual claim ref risks relying on unverified registration evidence.
- Treating the documentation-only dispatch branch as an implementation branch risks confusing registration with execution.

### Original amendment text

The B4 acceptance block must contain:

```text
AID: AID-2026-050
Disposition: ADOPT EXISTING REGISTERED WORK ITEM
Second AID: NOT CREATED
```

The original ruling required the coordinator to independently retrieve and verify:

```text
Claim ref:
refs/heads/aid-claims/AID-2026-050

Claim-ref target commit SHA:
REQUIRES_MEASUREMENT

Claim record blob SHA:
REQUIRES_MEASUREMENT
```

The coordinator must verify that the claim ref targets the authoritative registration commit and that the corresponding record is consistent with the existing manifest.

The existing dispatch branch must not be substituted for this evidence.

### Superseding amendment — historical registration evidence

**This amendment supersedes the preceding claim-ref evidence requirement. The claim-ref requirement is withdrawn.**

The measured facts establish:

1. `AID-2026-050` was introduced on 2026-11-23 by commit:

   `9544ebf0931ee302d7f19a50fc9e26df6eb43e59`

2. That commit introduced the manifest, frozen prompt, and INDEX entry.
3. The manifest blob is `c675f89c3adf762fbcf043f93752110c586b4eee`.
4. The frozen prompt blob is `13058407d9b069bc61fad3d2e1aba0e324192fe8`.
5. The manifest records the original prompt SHA-256:

   `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`

6. The work-item directory already exists in the authoritative base tree `5958ff03824ca0424aba6557023164780b7f17c7`.
7. The create-only claim mechanism starts at `AID-2026-389`; the earlier AID predates that mechanism.
8. No claim ref or claim event exists for `AID-2026-050`.

**Exception determination: (i) ACCEPTED HISTORICAL EXCEPTION.**

The absence of a claim ref is an accepted historical exception, not a registration defect requiring remediation.

The distinction is important:

- The original registration predates the claim-ref mechanism.
- The identifier already exists in the authoritative main tree.
- The claim checker does not owe a new claim for an existing, untouched identifier.
- The checker explicitly scopes obligations to newly introduced, duplicated, or otherwise qualifying touched/index-added identifiers.

A new claim must not be manufactured merely to make the historical registration resemble a later registration mechanism.

In particular, do not create a `RENEWED` event or invent an alternative claim mechanism. No demonstrated mechanism authorizes creating a claim for this existing identifier while preserving the stated `ID_ALREADY_PRESENT_IN_BASE_TREE` and immutability constraints.

### Cost of incorrect treatment

- Requiring a nonexistent claim ref makes adoption permanently unsatisfiable.
- Manufacturing a claim risks violating create-only registration and immutability rules.
- Creating a second AID introduces unnecessary permanent governance history.

### Superseding evidence requirements

The coordinator must independently verify the following against the authoritative AIMB repository and delivery base:

- Original registration commit: `9544ebf0931ee302d7f19a50fc9e26df6eb43e59`.
- Registration commit message: `aid(050): dispatch validate_bmcp_message against the ruled binding (#737)`.
- Original manifest path: `14-ai-development/work-items/AID-2026-050/manifest.yaml`.
- Original manifest blob SHA: `c675f89c3adf762fbcf043f93752110c586b4eee`.
- Original frozen prompt path: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`.
- Original frozen prompt Git blob SHA: `13058407d9b069bc61fad3d2e1aba0e324192fe8`.
- Original frozen prompt recorded SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`.
- Delivery-base directory presence: independently verify that `14-ai-development/work-items/AID-2026-050/` exists in base tree `5958ff03824ca0424aba6557023164780b7f17c7`.

**Historical claim-mechanism exception**

`AID-2026-050` predates the create-only claim-ref mechanism. Its absence from `refs/heads/aid-claims/` and `refs/heads/aid-claim-events/` is an accepted historical exception.

No claim ref, claim event, RENEWED event, or replacement registration is required or authorized.

The original registration commit, manifest blob, frozen prompt blob, recorded prompt SHA-256, and base-tree presence jointly constitute the required historical registration evidence for B4 adoption.

### Execution boundary

- Existing AID adoption is approved.
- No second AID registration.
- No claim-ref creation or modification.
- No prompt modification.
- Implementation identity remains `AID-2026-050`.
- Actual B4 adoption evidence must be committed separately.
- Do not create a second AID.
- Do not manufacture a claim ref or claim event.
- Do not modify the original registration history.
- Use the verified historical registration evidence in the continuation record.

---

## O2 — Frozen-prompt delivery addendum

**Ruling: ACCEPT WITH AMENDMENTS**

### Evidence

The frozen prompt was authored against base `6212ec754a4e718595e677f03e41594c478644f6`.

Its original measurements are no longer authoritative:

| Measurement | Frozen prompt | Current base |
|---|---:|---:|
| Semantic arms | 1 | 12 |
| Structural arms | 1 | 1 |
| Root-only arms | 20 | 9 |
| Recognized types | 22 | 22 |
| Existing catalog tools | 2 historically | 3 |

The current 12 semantic arms comprise eleven unified 1.2.17 types plus `APPLIED_DELIVERY_EVIDENCE_RECORDED`.

The structural arm remains `Storage.PreparedParticipantReceipt`.

The nine root-only arms are the remaining nine identified in the authoritative repository facts.

The proposed addendum correctly preserves the frozen prompt's identity and SHA-256 while correcting the historical measurements and tool ordinal.

### Cost of wrong answer

- Rejecting the addendum leaves contradictory acceptance criteria.
- Editing the original prompt destroys frozen-artifact integrity.
- Incomplete correction risks overstating or understating validation strength.
- Failing to distinguish the eleven unified semantic arms from the nine root-only arms produces incorrect implementation and test expectations.

### Amendment text

Approve the proposed addendum with the following additional clarification.

The following text must be appended to its `Interpretation` section:

**Additional dispatch and error-contract clarification**

The structural validation arm remains `structurally_parsed` and must not be reported as either `semantically_validated` or `root_discriminator_only`.

The existing `APPLIED_DELIVERY_EVIDENCE_RECORDED` arm must remain `semantically_validated`.

The implementation must preserve the ADR's prohibition on returning JSON-RPC `-32601` for unknown message types.

The addendum does not independently define or authorize a new malformed-message error envelope. Error behavior must follow the separately approved implementation contract and must not alter the existing three tools' error behavior.

No additional validation capability is implied by the corrected validation-state counts.

The original proposed addendum otherwise remains unchanged.

Its identity must reference:

```text
AID: AID-2026-050
Prompt ID: AID-2026-050-PROMPT
Original prompt SHA-256:
bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338
```

The addendum must receive its own identifiable committed authorization record.

### Execution boundary

- The implementation session must follow the frozen prompt together with the approved delivery addendum.
- The original `prompt-v1.md` remains byte-identical.
- Its SHA-256 must remain unchanged.
- The addendum supersedes only the stale historical counts and tool ordinal, with the clarification above.
- The addendum does not authorize merge.

---

## O3 — Catalog authorization

**Ruling: ACCEPT**

### Evidence

The current production catalog contains exactly three tools:

1. `validate_applied_delivery_evidence`
2. `digest_applied_delivery_evidence`
3. `validate_unified_1_2_17_envelope`

The required fourth tool does not exist at the authoritative base.

The frozen ADR and AID objective require `validate_bmcp_message`.

The existing catalog integrity pin is:

```text
b38579c88b7f0b95c50ceb0cde491524267a90dde46a22a30ed61d7401c2fbd8
```

The repository protects this digest through a gate and three byte-identical test expectations.

The current manifest's `production_authorization: NOT_GRANTED` means production catalog modification cannot proceed without an explicit owner authorization.

This ruling supplies that narrowly bounded authorization.

### Cost of wrong answer

- Changing the digest without authorization undermines the catalog integrity gate.
- Refusing authorization leaves the central work-item acceptance criterion impossible to satisfy.
- Modifying existing tool contracts risks breaking existing consumers.

### Amendment text

The following production catalog changes are explicitly authorized:

**1. Exactly one fourth catalog entry**

```text
Tool name: validate_bmcp_message
Required argument: message
Argument type: object
```

The tool must accept:

```json
{"message": {"message_type": "..."}}
```

It must dispatch using the contained `message_type` and reuse `parse_dispatch`.

**2. Catalog digest recalculation**

Authorize recalculation of:

```text
APPROVED_TOOLS_CATALOG_SHA256
```

The new value must be computed from the actual production `tools_catalog()` bytes after implementation.

The new digest must not be guessed, manually selected, or derived from a test fixture.

**3. Test expectation updates**

Authorize updating the three byte-identical catalog test expectations to the exact authorized four-tool catalog.

All existing behavior assertions must remain intact.

**4. Existing tool contracts remain unchanged**

Explicitly preserve:

- `validate_applied_delivery_evidence`, including its `evidence` argument.
- `digest_applied_delivery_evidence`, including its `evidence` argument.
- `validate_unified_1_2_17_envelope`, including its `envelope` argument.

Their dispatch behavior, result envelopes, error envelopes, and existing functionality must remain unchanged.

**5. Excluded changes**

No additional tools, digest tools, per-message-type tools, schema-engine additions, transport changes, persistence changes, or unrelated catalog changes are authorized.

### Execution boundary

The implementation session may:

- Add exactly one fourth tool.
- Recompute the production catalog digest.
- Update the three catalog test expectations.

It may not change existing tool contracts.

This authorization does not authorize merge, production deployment, or self-approval.

---

## O4 — Third-tool collision

**Ruling: ACCEPT**

**Chosen interpretation: Option A — Coexistence.**

The ADR's phrase "exactly one additional MCP tool" means exactly one additional tool relative to its original historical baseline, not one additional tool relative to the present catalog.

The resulting catalog contains four tools.

### Evidence

1. The ADR explicitly freezes one additional tool: `validate_bmcp_message`.
2. Its historical third-tool criterion predates the existing unified envelope tool.
3. The current catalog already publishes `validate_unified_1_2_17_envelope`.
4. The frozen AID prohibits modifications to existing evidence tools and does not authorize removing existing tools.
5. No consumer-usage measurement establishes that the unified tool is unused.
6. The existing unified tool has an established argument contract and error behavior.
7. The new tool has a different input contract and validation-state reporting objective.

The two tools serve related but distinct interfaces.

| Property | Existing unified tool | New BMCP tool |
|---|---|---|
| Name | `validate_unified_1_2_17_envelope` | `validate_bmcp_message` |
| Argument | `envelope` | `message` |
| Dispatch | Unified envelope validator | `parse_dispatch` |
| Success reporting | Existing envelope and conditional counters | Three-state validation reporting |
| Invalid JSON | JSON-RPC `-32602` | Independently specified contract |

The existence of overlapping validation functionality does not authorize removing an established published contract.

### Cost of wrong answer

- Folding creates an unauthorized breaking change.
- Removing the existing unified tool risks breaking external consumers.
- Treating the ADR's historical ordinal as a current catalog constraint makes the requested addition impossible.
- Failing to define separate contracts creates implementation ambiguity.

### Amendment text

The governing interpretation is:

```text
ADR interpretation: COEXISTENCE

"Exactly one additional MCP tool" means:
one additional tool relative to the ADR's original historical baseline.

Current catalog:
three existing tools.

Authorized delivery catalog:
four tools.

Existing unified tool:
preserved without contract modification.

New validate_bmcp_message:
added as the fourth tool.
```

The new tool must preserve the independently specified three-state success contract.

The existing unified tool must preserve:

- Its `envelope` argument.
- Its existing success envelope.
- `conditionals_total`.
- `conditionals_evaluated`.
- JSON-RPC `-32602` for malformed JSON.

The new tool must not introduce JSON-RPC `-32601` for unknown message types.

### Execution boundary

- Coexistence is approved.
- The unified tool must not be removed, renamed, deprecated, or folded into the new tool.
- No existing tool contract may be modified.
- Any future removal or deprecation requires a separate explicit architecture authorization.
- No consumer migration is authorized by this ruling.

---

## O5 — B4 continuation/adoption record

**Ruling: ACCEPT WITH AMENDMENTS**

### Evidence

The existing AID registration and the B4 continuation/adoption record serve different governance purposes.

The original registration establishes:

- AID identity.
- Original manifest.
- Original frozen prompt.
- Original claim history.

The B4 continuation/adoption record establishes:

- The relationship between B4 Pilot #2 and the existing AID.
- The newly measured delivery baseline.
- The approved delivery addendum.
- The independently verified registration evidence.
- The precise implementation authorization boundary.

The proposed record correctly distinguishes adoption from original registration and explicitly prohibits creating another AID.

Its structure is suitable for the continuation purpose.

However, the supplied facts initially did not include the exact B4 runbook path and commit, EvidenceDossier v2 committed identity, or actual claim-ref target and record blob measurements. Those requirements are amended below.

### Cost of wrong answer

- Omitting the continuation record leaves B4 adoption insufficiently documented.
- Treating the original claim as the B4 adoption artifact conflates registration and continuation.
- Accepting placeholders as verified evidence creates an incomplete audit trail.
- Creating a second AID creates permanent competing identities.

### Original amendment text

Approve the proposed record structure with these mandatory amendments.

**1. Required repository path**

```text
14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md
```

This is a new continuation artifact, not a replacement for the manifest or frozen prompt.

**2. Original claim verification requirement**

The original ruling required the following:

```text
Claim ref:
refs/heads/aid-claims/AID-2026-050

Claim-ref target commit SHA:
<verified authoritative target SHA>

Claim record blob SHA:
<verified authoritative record blob SHA>
```

The coordinator was required to independently retrieve both values from the remote claim ref and verify their relationship to the original registration.

**This claim-ref requirement is withdrawn by the superseding amendment below.**

**3. Required evidence identities**

The original ruling required replacing every `REQUIRES_MEASUREMENT` placeholder with verified values:

| Evidence | Required information |
|---|---|
| B4 runbook | Exact repository path and commit |
| EvidenceDossier v2 | Committed path and blob SHA |
| Approved owner ruling | Committed path and blob SHA |
| Approved delivery addendum | Committed path and blob SHA |
| Claim ref | Authoritative target SHA and record blob SHA |

The EvidenceDossier must identify the nine root-only message types and support the current validation-state measurements.

**4. Required historical distinction**

The record must explicitly preserve:

```text
Original registration base:
6212ec754a4e718595e677f03e41594c478644f6

B4 delivery base:
5958ff03824ca0424aba6557023164780b7f17c7
```

The original AID must not be represented as having been registered at the B4 delivery base.

**5. Required adoption statements**

Retain these explicit statements:

```text
No second AID created.

Original frozen prompt remains unchanged.

Original claim ref and claim history remain unchanged.

This record supplements the original registration;
it does not replace or recreate it.
```

**6. Required implementation boundary**

The record must explicitly incorporate O1–O4 and the approved delivery addendum.

It must not independently broaden their authorizations.

**7. Commitment ordering**

The continuation/adoption record must be committed before implementation begins.

Its evidence links must resolve to committed, identifiable artifacts.

The coordinator must not treat a draft record or unverified claim measurement as completed adoption evidence.

### Superseding amendment — historical registration evidence

**This amendment supersedes the preceding claim-ref verification requirement. The claim-ref target SHA and claim-record blob SHA requirements are withdrawn.**

The measured facts establish:

- Original registration commit: `9544ebf0931ee302d7f19a50fc9e26df6eb43e59` (2026-11-23, PR #737).
- Original manifest: `14-ai-development/work-items/AID-2026-050/manifest.yaml`.
- Original manifest blob SHA: `c675f89c3adf762fbcf043f93752110c586b4eee`.
- Original frozen prompt: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`.
- Original frozen prompt Git blob SHA: `13058407d9b069bc61fad3d2e1aba0e324192fe8`.
- Original frozen prompt recorded SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`.
- Delivery-base directory presence: `14-ai-development/work-items/AID-2026-050/` exists in AIMB base tree `5958ff03824ca0424aba6557023164780b7f17c7`.

**Exception determination: (i) ACCEPTED HISTORICAL EXCEPTION.**

The absence of a claim ref is an accepted historical exception, not a registration defect requiring remediation.

`AID-2026-050` was registered before the create-only claim-ref mechanism began at `AID-2026-389`.

No `refs/heads/aid-claims/AID-2026-050` or corresponding claim-event refs exist.

This absence is accepted historical state, not an outstanding registration defect. No claim ref or claim event is required or authorized.

No `RENEWED` event, replacement claim, or second AID is required.

### Does the record structure satisfy B4 runbook §3.1?

Yes, as a continuation/adoption artifact, provided it records the historical registration evidence and explicitly documents the pre-claim-mechanism exception.

The absence of a claim ref does not invalidate the original registration.

The record must distinguish:

- Original registration in PR #737.
- Historical absence of the later claim mechanism.
- B4 adoption of the already-registered identifier.

### Required repository path

```text
14-ai-development/work-items/AID-2026-050/b4-pilot-2-continuation-adoption-record.md
```

### Must it be committed before implementation?

Yes.

The continuation record and approved delivery addendum must be committed before implementation begins.

### Evidence fields that must be populated before acceptance

1. Original registration commit SHA.
2. Original manifest Git blob SHA.
3. Original frozen prompt Git blob SHA.
4. Original frozen prompt recorded SHA-256.
5. Verified existence of the work-item directory in the delivery base tree.
6. Explicit historical claim-mechanism exception.
7. B4 runbook exact path and commit.
8. EvidenceDossier v2 committed path and blob SHA.
9. Approved owner ruling committed path and blob SHA.
10. Approved delivery addendum committed path and blob SHA.

The former claim-ref target SHA and claim-record blob SHA requirements are deleted.

### Exact replacement text for the continuation record's evidence fields

**Evidence**

- Original registration commit: `9544ebf0931ee302d7f19a50fc9e26df6eb43e59` (2026-11-23, PR #737).
- Original manifest: `14-ai-development/work-items/AID-2026-050/manifest.yaml`.
- Original manifest blob SHA: `c675f89c3adf762fbcf043f93752110c586b4eee`.
- Original frozen prompt: `14-ai-development/work-items/AID-2026-050/prompt-v1.md`.
- Original frozen prompt Git blob SHA: `13058407d9b069bc61fad3d2e1aba0e324192fe8`.
- Original frozen prompt recorded SHA-256: `bdbcd3d2000aca753dcc9ab8a21bbec11270cc7d6c079b740c2244ff94ada338`.
- Delivery-base directory presence: `14-ai-development/work-items/AID-2026-050/` exists in AIMB base tree `5958ff03824ca0424aba6557023164780b7f17c7`.
- Historical claim-mechanism exception: `AID-2026-050` was registered before the create-only claim-ref mechanism began at `AID-2026-389`. No `refs/heads/aid-claims/AID-2026-050` or corresponding claim-event refs exist. This absence is accepted historical state, not an outstanding registration defect. No claim ref or claim event is required or authorized.
- B4 runbook: `REQUIRES_MEASUREMENT: exact repository path and commit`.
- EvidenceDossier v2: `REQUIRES_MEASUREMENT: committed dossier path and blob SHA`.
- Owner ruling: `REQUIRES_MEASUREMENT: committed ruling path and blob SHA`.
- Approved delivery addendum: `REQUIRES_MEASUREMENT: committed addendum path and blob SHA`.

### Additional mandatory adoption statement

The continuation record must include:

```text
Historical registration exception:
AID-2026-050 predates the create-only claim-ref mechanism.
The absence of a claim ref or claim event is accepted historical state.
No RENEWED event, replacement claim, or second AID is required.
```

### Cost of incorrect treatment

Requiring a later claim mechanism retroactively would impose an impossible registration prerequisite and risk violating the permanent identifier and claim immutability controls.

### Execution boundary

- Creating and committing the continuation/adoption record is authorized.
- Its required evidence fields must be populated before acceptance.
- The existing AID claim must not be recreated.
- No claim-ref mutation is authorized.
- No AID re-registration is authorized.
- Implementation may begin only after the continuation record and approved addendum have been committed and the historical registration evidence independently verified.
- The record does not authorize merge or self-approval.

---

## Final authorization summary

The delivery session is authorized to implement B4 Pilot #2 under `AID-2026-050`, after the required historical registration verification, continuation-record commitment, and addendum commitment.

The approved implementation scope is:

1. Add `validate_bmcp_message` as exactly the fourth MCP tool.
2. Reuse `parse_dispatch` and existing validation machinery.
3. Report the actual three-state validation status.
4. Preserve all three existing tools and their contracts.
5. Recompute the production catalog integrity digest.
6. Update the three byte-identical catalog test expectations.
7. Preserve the original frozen prompt byte-for-byte.
8. Use the approved delivery addendum for corrected acceptance criteria.
9. Use the continuation/adoption record to connect the existing registration to B4 Pilot #2.

The following remain prohibited:

- Creating another AID.
- Editing the frozen prompt.
- Modifying or removing existing tools.
- Adding a generic JSON Schema engine.
- Schema migration.
- Transport or persistence implementation.
- Unapproved MA or SO-MCP source changes.
- Unapproved catalog modifications.
- Manufacturing a historical claim ref or claim event.
- Creating a `RENEWED` event or replacement registration for `AID-2026-050`.
- Self-authorization, self-approval, or self-merge.

**Final governance condition:** These rulings authorize the bounded work, not its merge. Independent verification, cross-repository compatibility convergence, and L3 approval remain mandatory.
